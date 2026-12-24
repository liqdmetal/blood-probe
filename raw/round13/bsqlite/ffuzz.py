import sys,random,os,collections,shutil,time
from bsqlib import *
import mini
seed=int(sys.argv[1]);N=int(sys.argv[2]);NS=int(sys.argv[3]);show_n=int(sys.argv[4])
D=R+'/db/f%d'%seed; shutil.rmtree(D,ignore_errors=True); os.makedirs(D)
W="run running runs runner ran cat cats caresses ponies flies dying die nationalization relational conditional hopping hoping happy sky Éclair éclair eclair naïve naive ÅNGSTRÖM angstrom straße STRASSE Ünï İstanbul ıstanbul 日本 日本語 東京 привет Привет ПРИВЕТ Ёлка ёлка елка a b c aa ab abc foo bar baz foo_bar x-y it's 3.14 42 e\u0301clair n\u0303 ﬁne ① ² ª ǆ Ǆ σας ΣΑΣ Σίσυφος १२ ٣ 😀 agreed plastered bled motoring sing conflated troubled sized falling hissing fizzed failing filing generalizations oscillators controlling skies ties".split(' ')
def q(s): return "'"+s.replace("'","''")+"'"
def build(k):
    r=random.Random(seed*1000+k); c=r.choice; p=lambda x:r.random()<x
    ctr=[0]
    cols=['a','b','c'][:r.randint(1,3)]
    tok=c(['','',", tokenize='porter'",", tokenize='unicode61 remove_diacritics %d'"%r.randint(0,2),", tokenize='porter unicode61 remove_diacritics %d'"%r.randint(0,2),", tokenize='unicode61'"])
    mode=c(['','','',", content=''",", content='', contentless_delete=1",'ext'])
    st=[c(['PRAGMA journal_mode=WAL','PRAGMA journal_mode=DELETE']),'PRAGMA synchronous=OFF']
    ext=mode=='ext'
    if ext:
        st.append('CREATE TABLE src(id INTEGER PRIMARY KEY, %s)'%','.join(cols)); mode=", content='src', content_rowid='id'"
    st.append('CREATE VIRTUAL TABLE f USING fts5(%s%s%s)'%(', '.join(cols),tok,mode))
    words=r.sample(W,r.randint(4,40))
    def txt():
        n=c([0,1,2,3,5,8,20,60]) 
        if p(.05): return 'NULL'
        if p(.04): return str(r.randint(-5,100))
        return q(''.join(c(words)+c([' ',' ',' ',', ','. ','-','\n']) for _ in range(n)))
    def term():
        w=c(words) if p(.9) else c(W)
        if p(.3): w=w[:r.randint(1,len(w))]
        return '"'+w.replace('"','""')+'"'
    def fq(d=2):
        x=r.random()
        if x<.35: return ' '.join([term()+c(['','*'])]+[c(['AND ',''])+term()+c(['','','*']) for _ in range(r.randint(1,2))])
        if x<.55: return '"%s"'%' '.join(c(words) for _ in range(r.randint(1,3))).replace('"','')+c(['','*'])
        if x<.65:
            w=c(words)
            if w.isascii() and w.isalnum(): return w+c(['','*'])
        return term()+c(['','','*',' *'])
    def sel():
        x=r.random()
        col='rowid' if "content=''" in mode else c(['rowid','*']) if p(.4) else 'rowid'
        if x<.85: return 'SELECT %s FROM f WHERE f MATCH %s%s'%(col,q(fq()),c(['',' ORDER BY rowid',' AND rowid > 5',' ORDER BY rowid DESC LIMIT 4']))
        return 'SELECT rowid FROM f WHERE %s MATCH %s'%(c(cols),q(term()))
    def step():
        x=r.random(); i=r.randint(1,30); vs=[txt() for _ in cols]; ctr[0]+=1; i=i if 'content' not in mode or x>.8 else ctr[0]
        if x<.5: return sel()
        if ext:
            if x<.75: return ['INSERT OR IGNORE INTO src(id,%s) VALUES (%d,%s)'%(','.join(cols),i+1000*r.randint(1,9999),','.join(vs)),'INSERT INTO f(rowid,%s) SELECT id,%s FROM src WHERE id=last_insert_rowid() AND id NOT IN (SELECT rowid FROM f)'%(','.join(cols),','.join(cols))]
            return "INSERT INTO f(f) VALUES('%s')"%c(['rebuild','optimize'])
        if x<.8: return '%s INTO f(rowid,%s) VALUES (%s,%s)'%(c(['INSERT','INSERT','INSERT OR REPLACE'] if 'content' not in mode else ['INSERT']),','.join(cols),c([str(i),'NULL']) if "content=''" not in mode or 'delete=1' in mode else 'NULL',','.join(vs))
        if x<.86 and "content=''" not in mode: return 'UPDATE f SET %s=%s WHERE rowid=%d'%(c(cols),txt(),i)
        if x<.93:
            if mode==", content=''": return 'COMMIT'
            return 'DELETE FROM f WHERE rowid=%d'%i
        if x<.96: return c(["INSERT INTO f(f) VALUES('optimize')","INSERT INTO f(f, rank) VALUES('merge', 5)","INSERT INTO f(f) VALUES('rebuild')"])
        return c(['BEGIN','COMMIT','ROLLBACK'])
    o=[]
    for _ in range(NS):
        s=step(); o+= s if isinstance(s,list) else [s]
    h=len(o)//2
    K=lambda s:('Q' if s.startswith('SELECT') else 'X',s)
    return [K(s) for s in st+o[:h]+['COMMIT']],[K(s) for s in o[h:]+['COMMIT']]
P=[build(k) for k in range(N)]; cnt=collections.Counter(); errs=collections.Counter(); shown=0
A=[D+'/a%d.db'%k for k in range(N)];B=[D+'/b%d.db'%k for k in range(N)]
def cmp(k,path,st,rb,wh,prev):
    global shown
    c=ref_conn(path); h=[]
    for (kd,s),b in zip(st,rb):
        if unsup(b): cnt['unsup']+=1; errs[s[:28]]+=1; continue
        a=ref_exec(c,s); cnt['n']+=1
        if a[0]==b[0]=='err': cnt['botherr']+=1; continue
        if a[0]=='err' and kd=='Q' and 'syntax' in a[1]: cnt['synt']+=1; continue
        od=' ORDER BY ' in s
        if (a[0]!='err' and b[0]=='ok') or same(a,b,od):
            if kd!='Q': h.append(s)
            continue
        cnt['DIFF']+=1
        if shown<show_n:
            shown+=1; print('--- DIFF',k,wh); mm=None
            try: mm=mini.minimise(prev+h,s)
            except Exception as e: print('mini',e)
            for x in (mm or (prev+h)[:4]+['...(not minimised)']): print('   ',x[:500]+';')
            print(' AT',s); print('  ref',str(a if a[0]=='err' else showrows(a[1]))[:400]); print('  bl ',str(b if b[0]!='rows' else showrows(b[1]))[:400])
        if kd!='Q': c.close(); return None
    c.close(); return h
r1=run_blood([(a,p[0]) for a,p in zip(A,P)]); good=[]
def integ(path,tag,k):
    c=ref_conn(path); x=ref_exec(c,'PRAGMA integrity_check'); y=ref_exec(c,"INSERT INTO f(f) VALUES('integrity-check')"); c.close()
    if x!=('rows',[('t'+b'ok'.hex(),)]) or y[0]=='err': cnt['INTEG']+=1; print('INTEG',tag,k,path,x if x[0]=='err' else showrows(x[1]),y); return False
    return True
for k in range(N):
    h=cmp(k,B[k],P[k][0],r1[k],'p1',[])
    if h is not None and integ(A[k],'p1',k): good.append((k,h))
r2=run_blood([(B[k],P[k][1]) for k,h in good])
for (k,h),rb in zip(good,r2):
    x=cmp(k,A[k],P[k][1],rb,'p2',h)
    if x is not None and integ(B[k],'p2',k): cnt['caseok']+=1
print(dict(cnt),dict(errs))
