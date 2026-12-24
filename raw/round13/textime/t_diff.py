import random,subprocess,os,tempfile,sys,difflib
from tl import *
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 3)
V=[b'a',b'b',b'c',b'd',b'',b'e e',b'f\r',b'g',b'- x',b'+ y',b'@@ -1 +1 @@',b'--- a',b'\xff\x00',b'\\ No newline at end of file']
def doc(n):
    v=random.choice([V[:3],V,V[:8]]);L_=[random.choice(v) for _ in range(random.randint(0,n))]
    b=b'\n'.join(L_)
    return b+(b'\n' if L_ and random.random()<.8 else b'')
def mut(b,k=None):
    L_=b.split(b'\n')
    for _ in range(random.randint(0,4) if k is None else k):
        i=random.randint(0,len(L_));r=random.random()
        if r<.35:L_[i:i]=[random.choice(V)]*random.randint(1,3)
        elif r<.7:del L_[i:i+random.randint(1,4)]
        elif i<len(L_):L_[i]=random.choice(V)
    if random.random()<.05:return b'\n'.join(L_).rstrip(b'\n')
    return b'\n'.join(L_)
Q=[]
for _ in range(12000):
    a=doc(random.choice([3,10,40,200]));b=mut(a) if random.random()<.8 else doc(20);Q.append((a,b,random.choice([0,1,2,3,3,5,2**64-1])))
def lcs(a,b):
    A=a.splitlines(True) if 0 else [x+b'\n' for x in a.split(b'\n')[:-1]]+([a.split(b'\n')[-1]] if a.split(b'\n')[-1] else []);B=[x+b'\n' for x in b.split(b'\n')[:-1]]+([b.split(b'\n')[-1]] if b.split(b'\n')[-1] else [])
    p=[0]*(len(B)+1)
    for x in A:
        q=[0]
        for j,y in enumerate(B):q.append(p[j]+1 if x==y else max(p[j+1],q[j]))
        p=q
    return len(A),len(B),p[-1]
r=Rep('diff roundtrip');rp=Rep('patch(1) applies blood diff');rs=Rep('stats consistent');ra=Rep('blood applies diff -u',10);sub=0
td=tempfile.mkdtemp(dir=L);patches=[]
def W(n,b):open(os.path.join(td,n),'wb').write(b)
outs=run(['diff %s %s %d'%(h(a),h(b),c) for a,b,c in Q],exe='pr_tp')
for k,((a,b,c),x) in enumerate(zip(Q,outs)):
    f=x.split();p=u(f[0])
    if a==b:r.ck(p==b'' and f[1]=='ERR',a,b,x);continue
    r.ck(f[1]!='ERR' and u(f[1])==b,a,b,c,f[1],p)
    ad,de,eq=map(int,f[2].split(','));na,nb,l=lcs(a,b)
    rs.ck(eq+de==na and eq+ad==nb and eq<=l,a,b,f[2],na,nb,l);sub+=eq<l
    if k<1500:
        W('a',a);W('b',b);q=subprocess.run(['patch','-s','--binary','-F0','-o','o','a'],input=p,cwd=td,capture_output=True)
        try:o=open(td+'/o','rb').read();os.remove(td+'/o')
        except OSError:o=None
        rp.ck(q.returncode==0 and (o==b or (o is None and b==b'')),a,b,c,p,q.stdout,o)
        d=subprocess.run(['diff','-a','-U%d'%min(c,1000),'a','b'],cwd=td,capture_output=True).stdout
        patches.append((a,b,d))
for (a,b,d),x in zip(patches,run(['patch %s %s'%(h(a),h(d)) for a,b,d in patches],exe='pr_tp')):ra.ck(x[:4]!=' ERR' and u(x.strip())==b,a,b,d,x)
for v in(r,rs,rp,ra):v.done()
print('non-minimal',sub)
# fuzzed patches never misapply: if blood accepts, GNU patch -F0 without offset must give same
Z=[]
for a,b,d in patches:
    if not d:continue
    e=bytearray(d)
    for _ in range(random.randint(1,2)):
        i=random.randrange(len(e));e[i:i+1]=random.choice([b'',bytes([random.choice(b' +-@\\\n0123,ab')]),bytes(e[i:i+1])*2])
    Z.append((a,bytes(e)))
rz=Rep('mutated patches',12);acc=0
for (a,d),x in zip(Z,run(['patch %s %s'%(h(a),h(d)) for a,d in Z],exe='pr_tp')):
    if x[:4]==' ERR':continue
    acc+=1
    W('a',a);q=subprocess.run(['patch','-s','--binary','-f','-F0','-o','o','a'],input=d,cwd=td,capture_output=True)
    try:o=open(td+'/o','rb').read();os.remove(td+'/o')
    except OSError:o=None
    rz.ck(o==u(x.strip()) or(o is None and x.strip()=='-'),a,d,'blood',u(x.strip()),'gnu',o,q.returncode,q.stdout)
rz.done();print('accepted',acc)
# merge3 vs diff3 -m / properties
have=subprocess.run(['which','diff3'],capture_output=True).returncode==0
r=Rep('merge3',15);r2=Rep('merge3 props');Q=[]
for _ in range(6000):
    o=doc(random.choice([4,12,40]));Q.append((o,mut(o),mut(o),random.randint(0,2)))
cf=0
for k,((o,a,b,st),x) in enumerate(zip(Q,run(['m3 %s %s %s %d'%(h(o),h(a),h(b),st) for o,a,b,st in Q],exe='pr_tp'))):
    n,t=x.split();n=int(n);t=u(t);cf+=n>0
    if a==o:r2.ck(n==0 and t==b,'theirs',o,a,b,x,t)
    if b==o:r2.ck(n==0 and t==a,'ours',o,a,b,x,t)
    if a==b:r2.ck(n==0 and t==a,'same',o,a,b,x,t)
    if have and k<2500 and st!=2:
        W('o',o);W('a',a);W('b',b);q=subprocess.run(['diff3','-a','-m' if st else '-m','-L','o','-L','b','-L','t','a','o','b'],cwd=td,capture_output=True)
        if n==0 and q.returncode==0:r.ck(q.stdout==t,o,a,b,'blood',t,'diff3',q.stdout)
r.done();r2.done();print('conflicts',cf,'diff3',have)
