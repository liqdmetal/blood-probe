"""queries with literals replaced by bound parameters"""
import sys,re,random,collections
from bsqlib import *
import bsqgen
from bsqgen import G
seed=int(sys.argv[1]);N=int(sys.argv[2]);sh=int(sys.argv[3]); cnt=collections.Counter()
val=ref_conn(':memory:'); val.text_factory=str
class PG(G):
    on=False
    def lit(s):
        l=G.lit(s)
        if s.on and s.p(.6): s.vals.append(val.execute('SELECT '+l).fetchone()[0]); return '?%d'%len(s.vals)
        return l
cases=[];refs=[]
for k in range(N):
    g=PG(random.Random(seed*100000+k)); st=[('X',s) for s in g.schema()]
    for t in g.tables:
        for i in range(1,13): st.append(('X',g.insert(t,[i])))
    st.append(('X',"SELECT 1")); meta=[None]*len(st); ps=[None]*len(st); g.on=True
    for _ in range(40):
        g.vals=[]; q,lo=g.select(); mp={}; use=[]
        def f(m):
            n=int(m.group(1))
            if n not in mp: mp[n]=len(mp)+1; use.append(g.vals[n-1])
            return '?%d'%mp[n]
        q=re.sub(r'\?(\d+)',f,q); st.append(('P',q)); meta.append(lo); ps.append(use)
    c=ref_conn(':memory:'); rr=[]
    import sqlite3
    for (kd,s),p in zip(st,ps):
        if p is None: rr.append(ref_exec(c,s)); continue
        try: rr.append(('rows',[tuple(('t'+v.hex()) if isinstance(v,Txt) else canon(v) for v in r) for r in c.execute(s,p).fetchall()]))
        except (sqlite3.Error,OverflowError) as e: rr.append(('err',str(e)))
    cases.append((st,ps)); refs.append((rr,meta))
inp=[]
for k,(st,ps) in enumerate(cases):
    inp.append('O :memory:')
    for (kd,s),p in zip(st,ps):
        inp.append(('X' if p is None else ('Q' if k%2 else 'R'))+' '+s.encode().hex()+''.join(' '+canon(v) for v in (p or [])))
pr=subprocess.run([R+'/pr_bsq_p'],input=('\n'.join(inp)+'\n').encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE); out=pr.stdout.decode().split('\n')
print(pr.returncode,len(out)-1,len(inp),pr.stderr[-300:]); i=0;shown=0
for (st,ps),(rr,meta) in zip(cases,refs):
    i+=1; setup=[]
    for (kd,s),p,a,m in zip(st,ps,rr,meta):
        b=parse(out[i]); i+=1
        if p is None: 
            if b[0]!='err': setup.append(s)
            continue
        if unsup(b): cnt['unsup']+=1; continue
        if a[0]==b[0]=='err': cnt['botherr']+=1; continue
        if same(a,b,False,m): cnt['ok']+=1; continue
        if a[0]==b[0] and same(nz(a),nz(b),False,m): cnt['nz']+=1; continue
        if 'overflow' in str(a)+str(b): cnt['ovf']+=1; continue
        cnt['DIFF']+=1
        if shown<sh:
            shown+=1; print('--- DIFF'); print('\n'.join(x for x in setup if x.startswith('CREATE'))); print('Q',s,p); mm=None if p else __import__('mini').minimise(setup,s); print('MINI','\n   '.join(mm or [])); print(rowdiff(a,b) if a[0]==b[0] else (str(a)[:300],str(b)[:300]))
print(dict(cnt))
