import sys; sys.path.insert(0,'/home/a3090/blood-r13/lanes/compress')
from lib import *
import re,zipfile,tarfile,io,collections
seed=int(sys.argv[1]);N=int(sys.argv[2]);R=random.Random(seed)
def fields(o):
    r=[];a=0
    while a<len(o): n=struct.unpack_from('<I',o,a)[0]; r.append(o[a+4:a+4+n]); a+=4+n
    return r
class NS(io.RawIOBase):
    def __init__(s): s.b=bytearray()
    def writable(s): return True
    def seekable(s): return False
    def write(s,d): s.b+=bytes(d); return len(d)
def nm(mx=60):
    k=R.randrange(6)
    if k==0: return 'é/日本'+str(R.randrange(999))
    if k==1: return '/'.join(R.choice(['a','bb','ccc'])*R.randrange(1,20) for _ in range(R.randrange(1,8)))+str(R.randrange(99))
    if k==2: return 'x'*R.choice([1,98,99,100,101,102,154,155,156,157,254,255,256,257,300])
    if k==3: return 'd'*R.choice([50,100,154,155,156])+'/'+'f'*R.choice([1,99,100,101])
    return 'f%d'%R.randrange(10**6)
def mkzip():
    raw=R.random()<.4; f=NS() if raw else io.BytesIO(); m={}
    z=zipfile.ZipFile(f,'w',allowZip64=True)
    for _ in range(R.randrange(6)):
        n=nm()
        if R.random()<.15: n+='/'
        if n in m: continue
        d=gen(R,R.choice([10,1000,70000])) if n[-1]!='/' else b''
        zi=zipfile.ZipInfo(n,(R.randrange(1980,2108),1,2,3,4,6)); zi.compress_type=R.choice([0,8]); zi.external_attr=R.randrange(1<<32); zi._compresslevel=R.randrange(1,10)
        if R.random()<.3: zi.extra=struct.pack('<HH',0x7875,3)+b'abc'
        if R.random()<.2: zi.comment=b'cc'*R.randrange(90)
        if R.random()<.7:
            with z.open(zi,'w',force_zip64=R.random()<.4) as w:
                p=0
                while p<len(d): q=p+R.randrange(1,50000); w.write(d[p:q]); p=q
        else: z.writestr(zi,d)
        m[n]=(d,zi.compress_type,zi.external_attr)
    if R.random()<.2 : z.comment=R.randbytes(R.randrange(100))
    z.close(); return (bytes(f.b) if raw else f.getvalue()),m
def chkz(b,m):
    z=zipfile.ZipFile(io.BytesIO(b)); assert z.testzip() is None
    assert {i.filename:(z.read(i),i.compress_type,i.external_attr) for i in z.infolist()}==m,'content'
    return True
def mktar():
    fmt=R.choice([tarfile.USTAR_FORMAT,tarfile.GNU_FORMAT,tarfile.PAX_FORMAT]); f=io.BytesIO(); m=[]
    t=tarfile.open(fileobj=f,mode='w',format=fmt,pax_headers=dict(uname='glob') if fmt==2 and R.random()<.2 else None)
    for _ in range(R.randrange(6)):
        ti=tarfile.TarInfo(nm()); ti.type=R.choice([tarfile.REGTYPE]*4+[tarfile.DIRTYPE,tarfile.SYMTYPE,tarfile.LNKTYPE,tarfile.AREGTYPE])
        big=fmt!=0 
        ti.mode=R.choice([0o644,0o755,0o4755,0,0o7777]); ti.uid=R.choice([0,1000,2097151]+[2097152,4294967294,10**12]*big); ti.gid=R.choice([0,1000,2097151]+[2097152,4294967294]*big)
        ti.mtime=R.choice([0,1,10**9,8589934591]+[8589934592,-1,-10**9]*big+[1.5,1234567890.125,-0.25]*(fmt==2)); ti.uname=R.choice(['','root','u'*31]+['u'*40,'é']*(fmt==2)); ti.gname=R.choice(['','root'])
        if ti.type in(b'1',b'2'): ti.linkname=nm()
        d=gen(R,R.choice([10,600,3000,100000])) if ti.type in(b'0',b'\0') else b''; ti.size=len(d)
        try: t.addfile(ti,io.BytesIO(d))
        except ValueError: continue
        m.append((ti,d))
    t.close(); return f.getvalue(),fmt
def tl(b,strict=True):
    t=tarfile.open(fileobj=io.BytesIO(b)); r=[]
    for i in t:
        r.append((i.name.rstrip('/') ,i.linkname,{b'0':'Regular',b'\0':'Regular',b'5':'Directory',b'2':'Symlink',b'1':'Hardlink'}[i.type],i.size,i.mode&0o7777,i.uid,i.gid,round(i.mtime*1000),i.uname,i.gname,t.extractfile(i).read() if i.isreg() else b''))
    return r
def btl(o):
    f=fields(o); r=[]
    for i in range(0,len(f),12):
        p,l,k,s,mo,u,g,mt,ns,un,gn,d=f[i:i+12]
        r.append((p.decode().rstrip('/'),l.decode(),k.decode().split('.')[-1],int(s),int(mo)&0o7777,int(u),int(g),int(mt)*1000+int(ns)//10**6,un.decode(),gn.decode(),d))
    return r
cs=[];fs=[];nms=[]
def add(n,c,f): cs.append(c);fs.append(f);nms.append(n)
for i in range(N):
    b,m=mkzip()
    def f(st,o,m=m):
        assert st==0
        x=fields(o); r={}
        for i in range(0,len(x),5): r[x[i].decode()]=(x[i+4],{b'S':0,b'D':8}[x[i+1].split(b'.')[-1][:1]],int(x[i+3]))
        return r==m
    add('zread',(1,0,0,b'',b),f); add('zrewrite',(2,0,0,b'',b),lambda st,o,m=m:st==0 and chkz(o,m))
    ops=b'';mm={}
    for _ in range(R.randrange(8)):
        k=R.choice([0,1,1,2]); n=nm() if R.random()<.7 or not mm else R.choice(list(mm)); d=gen(R,3000)
        if k==2: mm.pop(n,None); d=b''
        else: mm[n]=(d,k*8,0)
        e=n.encode(); ops+=struct.pack('<BII',k,len(e),len(d))+e+d
    add('zbuild',(3,0,0,b'',ops),lambda st,o,m=mm:st==0 and [i.filename for i in zipfile.ZipFile(io.BytesIO(o)).infolist()]==list(m) and chkz(o,m))
    b,fmt=mktar()
    try: e=tl(b)
    except tarfile.ReadError: continue
    add('tread',(10,2,R.choice([1,7,511,512,513,10**6]) if len(b)<30000 else 4097,b'',b),lambda st,o,e=e:st==0 and btl(o)==e)
    for f in range(3): add('twrite%d'%f,(11,f,0,b'',b),lambda st,o,e=e,f=f:(st==1 and f>0) or (st==0 and tl(o)==e))
bad=collections.Counter();tot=collections.Counter();rej=collections.Counter()
for i in range(0,len(cs),400):
    for c,f,n,(st,o) in zip(cs[i:],fs[i:],nms[i:],call(cs[i:i+400],'pr_arch')):
        tot[n]+=1; rej[n]+=st!=0
        try: ok=f(st,o)
        except Exception as x: ok=False; o=repr(x).encode()+o[:80]
        if not ok:
            bad[n]+=1
            if bad[n]<=4: 
                fn=L+f'arch_{n}_{seed}_{bad[n]}'; open(fn,'wb').write(c[4]); print(n,st,o[:200],len(c[4]))
print(tot,'\nREJ',rej,'\nBAD',bad)
