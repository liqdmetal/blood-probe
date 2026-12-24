import random,subprocess,sys,os,tempfile
L='/home/a3090/blood-r13/lanes/verifyb1'; S='/home/a3090/blood-r13/lanes/bsqlite/reflib/sqlite3'
r=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
d=tempfile.mkdtemp(dir=L)
def run(c,setup,qs):
    db=d+'/x.db'
    for e in ('','-wal','-journal','-shm'):
        try: os.remove(db+e)
        except OSError: pass
    out=[]
    p=subprocess.run(c+[db,setup+''.join(qs)],capture_output=True,text=True,timeout=120)
    return p.stdout.replace('|','\t'),p.stderr
def cmp(name,setup,qs,B=100):
    st=dict(n=0,basebad=0,newbad=0,regress=0); ex=[]
    for i in range(0,len(qs),B):
        ch=[f"select '#{j}';"+q for j,q in enumerate(qs[i:i+B])]
        o=[run(c,setup,ch) for c in ([S],[L+'/base/bsqlite'],[L+'/new/bsqlite'])]
        if any(x[1] for x in o): print(name,'STDERR',[x[1][:200] for x in o])
        def sp(t):
            m={};k=None
            for l in t.split('\n'):
                if l.startswith('#'): k=int(l[1:]); m[k]=[]
                elif k is not None: m[k].append(l)
            return m
        a,b,c=[sp(x[0]) for x in o]
        for j,q in enumerate(qs[i:i+B]):
            st['n']+=1; x,y,z=a.get(j),b.get(j),c.get(j)
            if y!=x: st['basebad']+=1
            if z!=x:
                st['newbad']+=1; ex.append((q,x,y,z))
                if y==x: st['regress']+=1
    print(name,st)
    for e in ex[:6]: print('   ',e)
# neg
def ex(dep):
    c=r.randrange(9)
    if dep==0 or c<3: return r.choice(['0.0','-0.0','0','1.5','2','-3','null','a','b','c',"'0'","'-0.0'","x'30'",'9223372036854775808','1e400','0.0e5'])
    if c<7: return '-('+ex(dep-1)+')' if r.random()<.7 else '- '+ex(dep-1)
    return '('+ex(dep-1)+r.choice([' + ',' * ',' - ',' || '])+ex(dep-1)+')'
setup="create table t(a REAL,b INT,c);insert into t values(0.0,0,0.0),(-0.0,1,-0.0),(1.5,-2,'0.0'),(null,null,null);create table u(i INT,r REAL,x);"
qs=[]
for _ in range(N):
    e=ex(3); m=r.randrange(4)
    if m==0: qs.append(f"select {e}, typeof({e}), quote({e}) from t;")
    elif m==1: qs.append(f"delete from u;insert into u select {e},{e},{e} from t;select i,typeof(i),r,x,typeof(x) from u;")
    elif m==2: qs.append(f"select max(-a),min(-a),sum(-a),count(*) from t where {e} is not null;")
    else: qs.append(f"delete from u;insert into u values({e.replace('a','0.0').replace('b','0').replace('c','1') if 'null' not in e else 1},1,1);update u set i=-r*0, x=-r;select i,typeof(i),x from u;")
cmp('neg',setup,qs)
# upsert
qs=[]
for _ in range(N//4):
    v=r.choice(['0.0','-0.0','1.5','0']); w=r.choice(['-v','-excluded.v','-(0.0)','-0.0','-(-v)'])
    qs.append(f"delete from k;insert into k values(1,{v});insert into k values(1,{r.choice(['0.0','2.0'])}) on conflict(id) do update set v={w},n={w};select id,v,n,typeof(n) from k;")
cmp('upsert',"create table k(id integer primary key,v REAL,n INT);",[q.replace('insert into k values','insert into k(id,v) values') for q in qs])
# fts
qs=[]
def term():
    return r.choice(['"foo"','"bar"','"baz"','"foo bar"','"-"','"--"','""','"-"','foo','bar','ba*','"ba"*','"-"*'])
for _ in range(N):
    t=[term()]
    for _ in range(r.randrange(5)): t+= ([r.choice(['AND',''])] if r.random()<.7 else [])+[term()]
    e=' '.join(x for x in t if x).replace("'","''")
    qs.append(f"select rowid from f where f match '{e}' order by rowid;")
cmp('fts',"create virtual table f using fts5(a);insert into f values('foo bar'),('bar foo'),('foo'),('baz bar foo'),('baz'),('');",qs)
# dates
qs=[]
def num():
    k=r.randrange(8)
    if k==0: return r.choice(['.5','5.','+.25','1e2','1.5e1','2.5E-1','00012.5000','+-5','- 5','1e','0x10','1e400','.','','5.5.5'])
    return r.choice(['+','-',''])+(f"{r.uniform(0,10**r.randrange(5)):.{r.randrange(1,17)}f}" if k<6 else f"{r.randrange(10000)/10000}")
for _ in range(N):
    u=r.choice(['seconds','second','minutes','hours','days','day','months','years','sec',''])
    dt=r.choice(["2024-01-01","1970-01-01 00:00:00.123","0000-01-01","9999-12-31 23:59:59","2459000.5"])
    f=r.choice(["strftime('%Y-%m-%d %H:%M:%f',{})","julianday({})","datetime({})","unixepoch({},'subsec')"])
    qs.append("select "+f.format(f"'{dt}','{num()} {u}'")+";")
cmp('datemod','',qs)
qs=[]
for _ in range(N):
    v=r.choice([f"{r.uniform(0,5373484):.{r.randrange(1,12)}f}",f"'{r.randrange(10000):04}-{r.randrange(1,13):02}-{r.randrange(1,29):02} {r.randrange(24):02}:{r.randrange(60):02}:{r.randrange(60):02}.{r.randrange(1000):03}'"])
    qs.append(f"select julianday({v}), strftime('%J',{v}), julianday({v},'+1 day');")
cmp('julian','',qs)
