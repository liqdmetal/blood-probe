import os,sys,random,time,collections
from bsqlib import *
from bsqgen import G
import mini
from mini import *
FULL='FULL' in os.environ; BIG='BIG' in os.environ; KIND=os.environ.get('KIND','Q'); VIEWS='VIEWS' in os.environ
seed0=int(sys.argv[1]); ncase=int(sys.argv[2]); nq=int(sys.argv[3]); show_n=int(sys.argv[4]) if len(sys.argv)>4 else 15
cases=[];refs=[]
for k in range(ncase):
    r=random.Random(seed0*100000+k); g=G(r)
    setup=[]
    for s in g.schema(): setup.append(('X',s))
    for t in g.tables:
        nch=r.choice([1,2,5]) if not BIG else r.choice([20,100,300])
        if BIG:
            for lo in range(1,nch*4,50): setup.append(('X',g.insert(t,range(lo,min(lo+50,nch*4+1)))))
            continue
        for chunk in range(nch):
            for i in range(chunk*4+1,chunk*4+5):
                setup.append(('X',g.insert(t,[i])))
    qs=[('X' ,s[1]) for s in setup]; meta=[None]*len(qs)
    for t in g.tables: qs.append(('Q','SELECT * FROM %s'%t.name)); meta.append(False)
    if VIEWS:
        for vi in range(2):
            tt=r.choice(g.tables); base=[(c,) for c in tt.cols]
            cs=['a','b','c'][:r.randint(2,3)]
            f,sc,ids=g.source(2)
            qs.append(('X','CREATE VIEW v%d(id,%s) AS SELECT x0.id*%d, %s FROM %s%s'%(vi,','.join(cs),1 if len(ids)==1 else 1,', '.join(g.expr(sc,r.choice([0,0,1,2]),sub=False) for _ in cs),f,' WHERE '+g.pred(sc,1) if r.random()<.5 else ''))); meta.append(None)
            from bsqgen import T
            g.tables.append(T('v%d'%vi,cs)); g.tables.append(T('v%d'%vi,cs))
    for _ in range(nq):
        q,lo=g.select(); qs.append((KIND,q)); meta.append(lo)
    c=ref_conn(':memory:'); rr=[]
    ok=[]
    for (kd,s),m in zip(qs,meta):
        rr.append(ref_exec(c,s))
    cases.append((':memory:',qs)); refs.append((rr,meta))
t0=time.time()
res=[]
def go(cs):
    try: return run_blood(cs)
    except (RuntimeError,subprocess.TimeoutExpired) as e:
        if len(cs)>1:
            m=len(cs)//2; return go(cs[:m])+go(cs[m:])
        p,st=cs[0]
        # find the crashing statement
        print('CRASH',str(e)[:300])
        lo,hi=0,len(st)
        while hi-lo>1:
            mid=(lo+hi)//2
            try: run_blood([(p,st[:mid])],20); lo=mid
            except Exception: hi=mid
        print('  at',st[hi-1][1]);
        return [[('err','CRASH unsupported')]*len(st)]
res=go(cases)
cnt=collections.Counter(); shown=0
errs=collections.Counter()
for (p,qs),rr,(ref,meta) in zip(cases,res,refs):
    setup=[]
    bad=False
    for (kd,s),b,a,m in zip(qs,rr,ref,meta):
        if kd=='X':
            if a[0]=='rows' and b[0]!='err': setup.append(s); continue
            if s.startswith('CREATE VIEW') and unsup(b): cnt['unsupview']+=1; bad=True; break
            if a[0]=='err' and b[0]=='err': continue
            cnt['setupdiff']+=1
            print('\n'.join(x+';' for x in setup)); print('SETUPDIFF',s,'\n  ref',a,'\n  bl ',b)
            if s.startswith('CREATE TABLE') or 1: bad=True;break
        if unsup(b): cnt['unsup']+=1; errs[b[1][:60]]+=1; continue
        if a[0]=='err' and b[0]=='err': cnt['botherr']+=1; continue
        if same(a,b,(not m) and ', x0.id' in s and ' ORDER BY ' in s,m) : cnt['ok']+=1; continue
        if same(nz(a),nz(b),False,m): cnt['negzero']+=1; continue
        if a[0]=='rows' and b[0]=='err' and '9007199254740993' in s: cnt['bigint?']+=1; continue
        if 'integer overflow' in str(b)+str(a): cnt['ovf']+=1; continue
        cnt['DIFF']+=1
        if shown<show_n:
            shown+=1
            print('---- DIFF'); print('\n'.join(x+';' for x in setup if not x.startswith('INSERT') or FULL )); print(' Q:',s); mm=minimise(setup,s); print('MINI',mm and '\n     '.join(x[:400]+';' for x in mm))
            if a[0]==b[0]=='rows' and sorted(a[1])!=sorted(b[1]): print(str(rowdiff(a,b))[:900]); continue
            print(' ref',a if a[0]=='err' else showrows(a[1])[:12]); print(' bl ',b if b[0]=='err' else showrows(b[1])[:12])
print(cnt,errs,'%.1fs'%(time.time()-t0))
