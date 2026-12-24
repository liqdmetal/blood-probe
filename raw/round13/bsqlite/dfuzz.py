"""stateful DML fuzz. usage: dfuzz.py seed ncases nstmts show [only_k]
phase1: blood on A.db, ref on B.db ; phase2: engines swap files."""
import os,sys,random,time,collections,shutil
from bsqlib import *
from bsqgen import G,T,COLL,TYPES
import bsqgen
from mini import *
seed0=int(sys.argv[1]);ncase=int(sys.argv[2]);nst=int(sys.argv[3]);show_n=int(sys.argv[4])
only=int(sys.argv[5]) if len(sys.argv)>5 else None
D=R+'/db/%d'%seed0; shutil.rmtree(D,ignore_errors=True); os.makedirs(D)
class DG(G):
    def val(s):
        x=s.r.random()
        if x<.35: return str(s.r.randint(0,15))
        if x<.8: return s.lit()
        n=s.c([5,30,100,300,900,3000,9000]) if s.big else s.c([3,30,200])
        if x<.9: return "substr('%s'||hex(zeroblob(%d)),1,%d)"%(s.c('abcABC')*3,n//2+1,n)
        return s.c(["zeroblob(%d)"%n,"CAST(substr('%s'||hex(zeroblob(%d)),1,%d) AS BLOB)"%(s.c('xyz')*4,n//2+1,n)])
    def dschema(s):
        out=[];s.big=s.p(.5)
        if s.p(.5): out.append('PRAGMA page_size=%d'%s.c([512,1024,4096,65536]))
        out.append(s.c(['PRAGMA journal_mode=WAL','PRAGMA journal_mode=DELETE','PRAGMA journal_mode=DELETE']))
        s.fk=s.p(.5)
        if s.fk: out.append('PRAGMA foreign_keys=ON')
        s.pks={}
        for i in range(s.r.randint(2,3)):
            nm='t%d'%(i+1); strict=s.p(.12)
            cols=['a','b','c','d'][:s.r.randint(2,4)]
            defs=[];m=s.r.random();tail=[];wr=False;pk=['id']
            if m<.45: defs.append('id INTEGER PRIMARY KEY'+s.c(['','',' AUTOINCREMENT',' ON CONFLICT REPLACE']))
            elif m<.65: defs.append('id INT PRIMARY KEY'+s.c(['',' DESC']))
            elif m<.85: defs.append('id INT PRIMARY KEY'+s.c(['',' DESC'])); wr=True
            else:
                defs.append('id INT NOT NULL'); wr=s.p(.6); pk=['id',s.c(cols)]
                tail.append('PRIMARY KEY(%s)'%', '.join(c+s.c(COLL)+s.c(['',' DESC']) for c in pk))
            for cn in cols:
                ty=s.c(["INT","TEXT","REAL","BLOB","ANY"]) if strict else s.c(TYPES)
                d=cn+' '+ty+s.c(COLL)
                y=s.r.random()
                if y<.1: d+=' DEFAULT '+s.c(["5","'x'","NULL","(1+1)","-3.5"])
                elif y<.2: d+=' NOT NULL'+s.c(['',' ON CONFLICT IGNORE',' ON CONFLICT REPLACE DEFAULT 7',' DEFAULT 3'])
                elif y<.3: d+=' UNIQUE'+s.c(['','',' ON CONFLICT REPLACE',' ON CONFLICT IGNORE'])
                elif y<.38: d+=' CHECK(%s)'%s.c([cn+' <> 3',cn+" IS NOT 'b'",'length(%s) < 500'%cn,cn+' > -100'])
                defs.append(d)
            allc=cols[:]
            if s.p(.25):
                defs.append('g %s AS (%s) %s'%(s.c(["","INT","TEXT","REAL"]),s.expr([(c,) for c in cols],2,det=True,sub=False),s.c(["STORED","VIRTUAL"]))); allc.append('g')
            if s.p(.2): tail.append('UNIQUE(%s)'%', '.join(s.r.sample(cols,2)))
            if i>0 and s.p(.6):
                p=s.c(s.tables)
                if s.pks[p.name]==['id']:
                    tail.append('FOREIGN KEY(%s) REFERENCES %s%s%s%s%s'%(s.c(cols),p.name,s.c(['','(id)']),s.c(['',' ON DELETE CASCADE',' ON DELETE SET NULL',' ON DELETE SET DEFAULT',' ON DELETE RESTRICT',' ON DELETE NO ACTION']),s.c(['',' ON UPDATE CASCADE',' ON UPDATE SET NULL',' ON UPDATE RESTRICT']),s.c(['',' DEFERRABLE INITIALLY DEFERRED'])))
            opts=(['WITHOUT ROWID'] if wr else [])+(['STRICT'] if strict else [])
            out.append('CREATE TABLE %s(%s)%s'%(nm,', '.join(defs+tail),' '+', '.join(opts) if opts else ''))
            t=T(nm,allc); s.tables.append(t); s.pks[nm]=pk
        s.nidx=0
        for _ in range(s.r.randint(0,4)): out.append(s.newidx())
        if s.p(.5):
            out.append('CREATE TABLE log(n INTEGER PRIMARY KEY, m TEXT, x, y)'); s.haslog=True
            for i in range(s.r.randint(1,3)): out.append(s.trigger(i))
        else: s.haslog=False
        return out
    def newidx(s):
        s.nidx+=1; return s.index(s.nidx,uniq=s.p(.25))
    def trigger(s,i):
        t=s.c(s.tables);ev=s.c(['INSERT','UPDATE','DELETE','UPDATE OF '+s.c([c for c in t.cols if c!='g'])])
        tm=s.c(['BEFORE','AFTER','AFTER'])
        rf=[]
        if 'DELETE' not in ev: rf+=['new.'+c for c in t.cols+['id']]
        if 'INSERT' not in ev: rf+=['old.'+c for c in t.cols+['id']]
        sc=[(x,) for x in rf]
        wh=' WHEN '+s.expr(sc,1,sub=False) if s.p(.3) else ''
        body=[]
        for _ in range(s.r.randint(1,2)):
            x=s.r.random()
            if x<.55: body.append("INSERT INTO log(m,x,y) VALUES ('%s%d',%s,%s)"%(ev[:3],i,s.c(rf),s.expr(sc,1,sub=False)))
            else:
                o=s.c(s.tables); oc=s.c([c for c in o.cols if c!='g'])
                if x<.7: body.append('UPDATE %s SET %s = %s WHERE id = %s'%(o.name,oc,s.c(rf+[s.lit()]),s.c(rf)))
                elif x<.85: body.append('DELETE FROM %s WHERE %s = %s'%(o.name,s.c(['id',oc]),s.c(rf)))
                elif x<.93: body.append("SELECT RAISE(%s) WHERE %s = 5"%(s.c(["ABORT, 'x'","IGNORE"]),s.c(rf)))
                else: body.append('INSERT OR IGNORE INTO %s(id,%s) VALUES (%s,%s)'%(o.name,oc,s.c(rf),s.c(rf)))
        return 'CREATE TRIGGER tr%d %s %s ON %s%s BEGIN %s; END'%(i,tm,ev,t.name,wh,'; '.join(body))
    def ret(s,sc):
        if s.p(.15): return ' RETURNING '+s.c(['*',', '.join(s.expr(sc,s.c([0,1]),sub=False) for _ in range(2)),'id'])
        return ''
    def dml(s):
        t=s.c(s.tables); w=[c for c in t.cols if c!='g']; sc=[(c,) for c in t.cols+['id']]
        x=s.r.random()
        if x<.5:
            pol=s.c(['','','','',' OR REPLACE',' OR IGNORE',' OR ABORT',' OR ROLLBACK'])
            cs=['id']+(w if s.p(.8) else s.r.sample(w,s.r.randint(1,len(w))))
            n=s.c([1,1,1,2,5,12])
            idv=lambda:s.c([str(s.r.randint(1,40))]*6+['NULL',s.c([l for l in bsqgen.LITS if '922337' not in l])])
            if s.p(.12):
                o=s.c(s.tables); osc=[(c,) for c in o.cols]
                body='SELECT id+%d, %s FROM %s%s ORDER BY id'%(s.r.randint(0,20),', '.join(s.expr(osc,s.c([0,0,1]),sub=False) for _ in cs[1:]),o.name,' WHERE '+s.pred(osc,1) if s.p(.5) else ' WHERE 1')+', '+', '.join(o.cols)
            else: body='VALUES '+', '.join('('+', '.join([idv()]+[s.val() for _ in cs[1:]])+')' for _ in range(n))
            q='INSERT%s INTO %s(%s) %s'%(pol,t.name,', '.join(cs),body)
            if s.p(.2):
                xs=sc+[('excluded.'+c,) for c in t.cols+['id']]
                xs=[(t.name+'.'+c if '.' not in c else c,) for (c,) in xs]
                q+=' ON CONFLICT'+s.c(['','(id)','(id)','(id)','(%s)'%s.c(w)])
                if s.p(.3): q+=' DO NOTHING'
                else: q+=' DO UPDATE SET '+', '.join('%s = %s'%(c,s.expr(xs,1,sub=False)) for c in s.r.sample(w,s.r.randint(1,min(2,len(w)))))+(' WHERE '+s.expr(xs,1,sub=False) if s.p(.3) else '')
            return q+s.ret(sc)
        if x<.77:
            q='UPDATE%s %s SET '%(s.c(['','','','',' OR REPLACE',' OR IGNORE']),t.name)
            tg=s.r.sample(w,s.r.randint(1,min(2,len(w))))+(['id'] if s.p(.12) else [])
            q+=', '.join('%s = %s'%(c,('id+%d'%s.r.randint(-3,9) if c=='id' else (s.val() if s.p(.5) else s.expr(sc,1)))) for c in tg)
            if s.p(.9): q+=' WHERE '+(('id %s %d'%(s.c(['=','<','>=','=']),s.r.randint(1,40))) if s.p(.5) else s.pred(sc,1))
            return q+s.ret(sc)
        if x<.9:
            return 'DELETE FROM %s'%t.name+(' WHERE '+(('id %s %d'%(s.c(['=','<','>','=']),s.r.randint(1,40))) if s.p(.6) else s.pred(sc,1)) if s.p(.97) else '')+s.ret(sc)
        return None
    def step(s):
        x=s.r.random()
        if x<.14: return s.c(['BEGIN','COMMIT','COMMIT','ROLLBACK','SAVEPOINT s1','SAVEPOINT s2','RELEASE s1','ROLLBACK TO s1','ROLLBACK TO s2','RELEASE s2','BEGIN IMMEDIATE'])
        if x<.165: return s.newidx()
        if x<.175: return 'DROP INDEX IF EXISTS i%d'%s.r.randint(1,max(1,s.nidx))
        if x<.18: return 'REINDEX'
        if x<.185: return 'VACUUM'
        if x<.19 : return 'ALTER TABLE %s ADD COLUMN %s'%(s.c(s.tables).name,s.c(['zz DEFAULT 5','zy TEXT','zx INT NOT NULL DEFAULT 1','zw REAL DEFAULT 2']))
        while 1:
            q=s.dml()
            if q: return q
def build(k):
    r=random.Random(seed0*100000+k); g=DG(r); st=g.dschema(); s_off=r.random()<.9
    dump=['SELECT * FROM '+t.name for t in g.tables]+(['SELECT * FROM log'] if g.haslog else [])
    if s_off: st.insert(1,'PRAGMA synchronous=OFF')
    ph=[st,(['PRAGMA synchronous=OFF'] if s_off else [])+(['PRAGMA foreign_keys=ON'] if g.fk else [])]
    for p in ph:
        for _ in range(nst//2): p.append(g.step())
    def exp(p):
        o=[]
        for s in p:
            o.append(('R' if ' RETURNING ' in s else ('Q' if s.startswith('PRAGMA page') and 0 else 'X'),s))
            if not s.startswith(('PRAGMA','CREATE')):
                o+= [('Q',d) for d in dump]+[('Q','SELECT total_changes(), last_insert_rowid()')]
        o+=[('X','COMMIT')]+[('Q',d) for d in dump]
        for t in g.tables:
            for c in t.cols: o.append(('Q','SELECT count(*), min(id), max(id) FROM %s WHERE %s >= %s'%(t.name,c,"''" if len(o)%2 else '1')))
        return o+[('Q','PRAGMA integrity_check')]
    e=exp(ph[0]),exp(ph[1])
    if any('VACUUM' in p for p in ph): e=tuple([(a,b.replace(', last_insert_rowid()','')) for a,b in p] for p in e)
    return e
ks=[only] if only is not None else list(range(ncase))
P=[build(k) for k in ks]
cnt=collections.Counter();shown=0;errs=collections.Counter()
def bl(cases):
    try: return run_blood(cases)
    except (RuntimeError,subprocess.TimeoutExpired) as e:
        if len(cases)>1:
            m=len(cases)//2;
            for c in cases:
                for x in ('','-wal','-shm','-journal'):
                    if os.path.exists(c[0]+x): os.unlink(c[0]+x)
                if os.path.exists(c[0]+'.orig'): shutil.copy(c[0]+'.orig',c[0])
            return bl(cases[:m])+bl(cases[m:])
        print('CRASH',cases[0][0],str(e)[:400]); cnt['crash']+=1; return [None]
def compare(k,path,st,rb,where,prev):
    """run ref on path, skipping what blood refused"""
    global shown
    if rb is None: return False
    try: c=ref_conn(path)
    except Exception as e: print(where,k,'ref open',e); return False
    hist=[]
    for (kd,s),b in zip(st,rb):
        if unsup(b):
            cnt['unsup']+=1; errs[s.split()[0]+' '+b[1][:40]]+=1
            continue
        a=ref_exec(c,s)
        cnt['n']+=1
        if b[0]=='err' and a[0]=='err' and kd!='Q': hist.append(s)
        if b[0]=='err' and a[0]=='err': cnt['botherr']+=1; continue
        ok = (a[0]!='err' and b[0]=='ok') or same(softnum(a),softnum(b)) or (s.startswith('PRAGMA') and 'integrity' not in s)
        if not ok and a[0]==b[0]=='rows' and same(nz(a),nz(b)): cnt['negzero']+=1; c.close(); return False
        if not ok:
            cnt['DIFF']+=1
            if shown<show_n:
                shown+=1; print('---- DIFF case %d %s'%(k,where));
                mm=minimise(prev+hist,s)
                if mm is not None: print('MINIMISED'); print('\n'.join('    '+h[:900]+';' for h in mm))
                elif only is not None:
                    for h in prev: print('   P',h[:600]+';')
                    for h in hist: print('   ',h[:600]+';')
                else:
                    for h in hist:
                        if h.startswith(('CREATE','PRAGMA','ALTER')): print('   ',h)
                    print('   ...');
                    for h in hist[-3:]: print('   ',h[:500])
                print(' AT',s[:700])
                if a[0]==b[0]=='rows': print('  ',str(rowdiff(a,b))[:700])
                else: print('  ref',str(a)[:300],'\n   bl',str(b)[:300])
            c.close(); return False
        if kd!='Q': hist.append(s)
    c.close(); return hist
t0=time.time()
A=[D+'/a%d.db'%k for k in ks];B=[D+'/b%d.db'%k for k in ks]
r1=bl([(a,p[0]) for a,p in zip(A,P)])
good=[]
for i,k in enumerate(ks):
    h=compare(k,B[i],P[i][0],r1[i],'phase1',[])
    if h is not False:
        # ref checks blood's file
        try:
            c=ref_conn(A[i]); ic=ref_exec(c,'PRAGMA integrity_check'); c.close()
        except Exception as e: ic=str(e)
        if ic!=('rows',[('t'+b'ok'.hex(),)]): cnt['INTEGRITY']+=1; print('INTEGRITY1',k,A[i],ic if ic[0]!='rows' else showrows(ic[1])); continue
        good.append((i,h))
# swap
for i,h in good: shutil.copy(B[i],B[i]+'.orig')
r2=bl([(B[i],P[i][1]) for i,h in good]) if good else []
for (i,h),rb in zip(good,r2):
    x=compare(ks[i],A[i],P[i][1],rb,'phase2(swapped)',h)
    if x is not False:
        c=ref_conn(B[i]); ic=ref_exec(c,'PRAGMA integrity_check'); c.close()
        if ic!=('rows',[('t'+b'ok'.hex(),)]): cnt['INTEGRITY']+=1; print('INTEGRITY2',ks[i],B[i],showrows(ic[1]) if ic[0]=='rows' else ic); continue
        cnt['casesok']+=1
print(dict(cnt),dict(errs),'%.1fs'%(time.time()-t0))
