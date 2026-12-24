import subprocess
R='/home/a3090/blood-r13/'
E=["-a","-0.0","-(0.0)","- -0.0","-(-a)","-(-0.0)","-t","-'0'","-'0.0'","-'-0.0'","-(+0.0)","+(-0.0)","-abs(a)","-cast(0 as real)","-cast('0' as real)","-(a+0)","-(a*1)","-sum(a)","-max(a)","-i","-(i*1.0)","-9223372036854775808","-(-9223372036854775807-1)","-n","-null","-1e-400","-(1e-400)","-c","0-a","a*-1","-a*1","-coalesce(a,1)","-z","-round(0.0)","-0.0*1","-0e0","-.0","-(0.0) collate nocase"]
for w in ("select","insert","update","gen"):
  for e in E:
    base="create table t(a REAL,t TEXT,i INT,n,c REAL,z); insert into t values(0.0,'0.0',0,null,-0.0,-0.0); "
    if w=="select": q=base+f"create table r(b INT); insert into r select {e} from t; select b,typeof(b) from r"
    elif w=="insert": q=base+f"create table r(b INT); insert into r values({e if not any(ch in e for ch in ()) else e}); select b,typeof(b) from r"
    elif w=="update": q=base+f"create table r(b INT,a REAL,t,i,n,c,z); insert into r values(1,0.0,'0.0',0,null,-0.0,-0.0); update r set b={e}; select b,typeof(b) from r"
    else: q=f"create table r(a REAL,t TEXT,i INT,n,c REAL,z,b INT AS ({e}) STORED); insert into r(a,t,i,n,c,z) values(0.0,'0.0',0,null,-0.0,-0.0); select b,typeof(b) from r"
    o=[]
    for b in (R+'lanes/bsqlite/reflib/sqlite3',R+'tools/bsqlitecli',R+'lanes/verify0/bin_neg2'):
        p=subprocess.run([b,':memory:',q],capture_output=True,text=True); o.append(p.stdout.replace('\t','|').strip() or 'ERR')
    if o[0]!=o[1] or o[0]!=o[2]: print(w,e,o)
print(len(E)*4,'cases')
