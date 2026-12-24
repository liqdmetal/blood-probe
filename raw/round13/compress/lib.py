import struct,subprocess,random,os,zlib
L='/home/a3090/blood-r13/lanes/compress/'
def call(cases, exe='pr_comp'):
    """cases: (op,p1,p2,aux,data)->[(st,bytes)]; bisects on death"""
    if not cases: return []
    s=b''.join(struct.pack('<BIIII',o,p1,p2,len(a),len(d))+a+d for o,p1,p2,a,d in cases)
    try: r=subprocess.run([L+exe],input=s,capture_output=True,timeout=100 if len(cases)>1 else 20)
    except subprocess.TimeoutExpired: r=None
    if r is None or r.returncode!=0:
        if len(cases)==1: return [(9,b'TIMEOUT' if r is None else b'rc=%d '%r.returncode+r.stderr[-300:])]
        m=len(cases)//2
        return call(cases[:m],exe)+call(cases[m:],exe)
    o=r.stdout; at=0; res=[]
    while at<len(o):
        st,n=struct.unpack_from('<BI',o,at); res.append((st,o[at+5:at+5+n])); at+=5+n
    assert len(res)==len(cases),(len(res),len(cases))
    return res
TXT=open(L+'../../b1/src/std/compress/deflate.blood','rb').read()+open(L+'../../b1/src/pkg/zip/README.md','rb').read()
BIN=open(L+'pr_comp','rb').read()
def gen(R,maxn=300000):
    k=R.randrange(10)
    n=R.choice([0,1,2,3,4,5,8,R.randrange(20),R.randrange(300),R.randrange(5000),R.randrange(70000),R.randrange(maxn),R.choice([64,255,256,257,1023,1024,1025,4095,4096,4097,32767,32768,32769,65534,65535,65536,65537,131071,131072,131073,262144])])
    n=min(n,maxn)
    if k==0: return R.randbytes(n)
    if k==1: return bytes([R.randrange(256)])*n
    if k==2: 
        p=R.randbytes(R.randrange(1,40)); return (p*(n//len(p)+1))[:n]
    if k==3: 
        o=R.randrange(len(TXT)); return (TXT[o:]+TXT)[:n]
    if k==4:
        o=R.randrange(len(BIN)-n); return BIN[o:o+n]
    if k==5:
        a=R.randrange(1,20); return bytes(R.choices(range(a),[2.0**-i for i in range(a)],k=n))
    if k==6: # mutated copies
        b=bytearray(R.randbytes(R.randrange(1,200)))
        while len(b)<n:
            l=R.randrange(1,min(len(b),70000)+1); d=R.randrange(l,len(b)+1); st=len(b)-d
            b+=b[st:st+l]
            if R.random()<.7: b+=R.randbytes(R.randrange(1,9))
        return bytes(b[:n])
    if k==7: # far repeat
        a=R.randbytes(min(n,R.choice([200,32768-R.randrange(5),32768+R.randrange(300),65535,65536-3,131072-R.randrange(3)]))); return (a*(n//max(1,len(a))+1))[:n]
    if k==8: return b''.join(struct.pack('<I',i*R.randrange(1,4)) for i in range(n//4))+b'x'*(n%4)
    s=bytearray()
    while len(s)<n:
        s+= R.choice([R.randbytes(R.randrange(1,3000)),bytes([R.randrange(256)])*R.randrange(1,3000),TXT[(o:=R.randrange(len(TXT))):o+R.randrange(3000)]])
    return bytes(s[:n])
