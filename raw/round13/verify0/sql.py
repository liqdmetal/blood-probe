import random,subprocess,sys
R='/home/a3090/blood-r13/';mode,pat=sys.argv[1:3];r=random.Random(77)
S=R+'lanes/bsqlite/reflib/sqlite3'
Q=[]
if mode=='date':
    for _ in range(4000):
        x='%s%d.%s'%(r.choice('+-'),r.randint(0,99),''.join(r.choice('0123456789') for _ in range(r.choice([4,4,4,1,2,3,5,6,7]))))
        Q.append("select strftime('%%Y-%%m-%%d %%H:%%M:%%f','2024-01-01','%s %s')"%(x,r.choice(['seconds']*8+['minutes','hours','days','months','years'])))
elif mode=='jd':
    for _ in range(4000): Q.append("select julianday(%s)=%s"%((lambda v:(v,'%s'))('%.*f'%(r.randint(3,9),r.uniform(1,5373484)))))
if mode=='jd':
    vals=[q.split('(')[1].split(')')[0] for q in Q]
    out=subprocess.run([S,':memory:'],input='\n'.join('select printf(\'%%!.17g\',julianday(%s));'%v for v in vals),capture_output=True,text=True).stdout.split()
    Q=["select julianday(%s)=%s"%(v,o) for v,o in zip(vals,out)]
if mode=='fts':
    pre="create virtual table f using fts5(a); insert into f values('foo bar'),('foo'),('bar baz'),('baz foo bar'),('x');"
    for _ in range(4000):
        n=r.randint(1,6);s=''
        for i in range(n):
            if i: s+=r.choice([' ',' ',' AND '])
            s+=r.choice(['"foo"','"bar"','"-"','"-"','"baz"','"foo bar"','"!"*','"ba"*'])
        Q.append("select group_concat(rowid) from (select rowid from f where f match '%s' order by rowid)"%s)
else: pre=''
def run(b): return subprocess.run([b,':memory:'],input=pre+';\n'.join(Q)+';',capture_output=True,text=True)
a,b,c=[run(x) for x in(S,R+'tools/bsqlitecli',pat)]
A,B,C=[x.stdout.split('\n') for x in(a,b,c)];print(len(Q),len(A),len(B),len(C),a.stderr[:100],b.stderr[:100],c.stderr[:100])
nz=lambda s:'' if s=='NULL' else s
pr=[i for i in range(len(Q)) if nz(A[i])!=nz(B[i])];po=[i for i in range(len(Q)) if nz(A[i])!=nz(C[i])]
print(mode,'pristine diffs',len(pr),'patched',len(po),'regress',len(set(po)-set(pr)))
for i in po[:4]: print(Q[i],A[i],B[i],C[i])
