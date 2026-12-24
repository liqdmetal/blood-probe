# header mutations with checksums repaired
import sys; seed=int(sys.argv[1]);NN=int(sys.argv[2]); sys.argv=['x',str(seed),'0','raw']
exec(open('t2.py').read().split("cases=[];meta=[]")[0])
import xxhash
crc=lambda b:struct.pack('<I',zlib.crc32(b))
def vli(n,pad=0):
    o=b''
    while n>=128: o+=bytes([n&127|128]); n>>=7
    if pad: return o+bytes([n|128,0])
    return o+bytes([n])
def m1(b,p=.3):
    b=bytearray(b)
    if R.random()<p and b:
        for _ in range(R.choice([1,1,2])): i=R.randrange(len(b)); b[i]=R.choice([b[i]^(1<<R.randrange(8)),R.randrange(256),0,1])
    return bytes(b)
def xz(d):
    chk=R.choice([0,1,4,10]); cs={0:0,1:4,4:8,10:32}[chk]
    fl=m1(bytes([0,chk]),.05); out=b'\xfd7zXZ\0'+fl+crc(fl); idx=[]; 
    parts=[d[i:i+R.choice([50,1000])*1] for i in [0]] if R.random()<.5 else [d[:len(d)//2],d[len(d)//2:]]
    if parts[0]!=d and len(parts)==1: parts=[d]
    for p in parts:
        ds=R.choice([0,4,8,12,18]); raw=lzma.compress(p,format=lzma.FORMAT_RAW,filters=[dict(id=lzma.FILTER_LZMA2,dict_size=4096 if R.random()<.5 else 65536)])
        h=bytes([0]); c=R.random()<.5; u=R.random()<.5; h=bytes([(64 if c else 0)|(128 if u else 0)])
        if c: h+=vli(len(raw)+(R.random()<.05),R.random()<.05)
        if u: h+=vli(len(p)+(R.random()<.05),R.random()<.05)
        h+=b'\x21\x01'+bytes([ds]); h=m1(h,.1); tot=(len(h)+1+4+3)//4*4+4*R.choice([0,0,1,30]); h=bytes([tot//4-1])+h; h+=bytes(tot-4-len(h)); 
        if R.random()<.05: h=h[:-1]+b'\1'
        h+=crc(h); ck={0:b'',1:crc(p),4:lzma_crc64(p),10:__import__('hashlib').sha256(p).digest()}[chk]; ck=m1(ck,.05)
        out+=h+raw+m1(bytes(-len(raw)%4),.05)+ck; idx.append((len(h)+len(raw)+cs,len(p)))
    ix=b'\0'+vli(len(idx)+(R.random()<.03),R.random()<.03)+b''.join(vli(a+(R.random()<.03),R.random()<.03)+vli(b+(R.random()<.03)) for a,b in idx); ix+=bytes(-len(ix)%4); ix=m1(ix,.05); ix+=crc(ix)
    ft=struct.pack('<I',len(ix)//4-1+(R.random()<.03))+m1(fl,.03); return out+ix+crc(ft)+ft+b'YZ'+R.choice([b'']*8+[bytes(4),bytes(3)])
T64=[]
for i in range(256):
    c=i
    for _ in range(8): c=(c>>1)^(0xC96C5795D7870F42 if c&1 else 0)
    T64.append(c)
def lzma_crc64(b):
    c=2**64-1
    for x in b: c=T64[(c^x)&255]^(c>>8)
    return struct.pack('<Q',c^(2**64-1))
def xzref(b):
    return lzma.decompress(b)
def lz4fr(d):
    flg=0x40; fl=[R.random()<.5 for _ in range(5)]; ind,bc,cs,cc,di=fl; di=di and R.random()<.3
    flg|=ind<<5|bc<<4|cs<<3|cc<<2|di; bd=R.choice([4,4,5,6,7])<<4
    if R.random()<.06: flg^=1<<R.randrange(8)
    if R.random()<.06: bd=R.randrange(256)
    h=bytes([flg,bd]); h+=struct.pack('<Q',len(d)+(R.random()<.05)) if flg&8 else b''; h+=struct.pack('<I',R.choice([0,7])) if flg&1 else b''
    out=b'\x04\x22\x4d\x18'+h+bytes([(xxhash.xxh32(h).intdigest()>>8)&255]); mx={4:65536,5:262144,6:1<<20,7:1<<22}.get(bd>>4&7,65536)
    p=0
    while p<len(d):
        q=p+R.choice([mx,R.randrange(1,3000)]); c=d[p:min(q,p+mx)]; hist=b'' if ind else d[max(0,p-65535):p]
        z=lz4.block.compress(c,store_size=False,dict=hist) if hist else lz4.block.compress(c,store_size=False)
        if R.random()<.3 or len(z)>=mx: z=c; sz=len(z)|1<<31
        else: sz=len(z)
        out+=struct.pack('<I',sz)+z+(struct.pack('<I',xxhash.xxh32(z).intdigest()^(R.random()<.03)) if flg&16 else b''); p+=len(c)
    return out+b'\0\0\0\0'+(struct.pack('<I',xxhash.xxh32(d).intdigest()^(R.random()<.03)) if flg&4 else b'')
def crc32c(b,T=[]):
    if not T:
        for i in range(256):
            c=i
            for _ in range(8): c=(c>>1)^(0x82F63B78 if c&1 else 0)
            T.append(c)
    c=0xffffffff
    for x in b: c=T[(c^x)&255]^(c>>8)
    c^=0xffffffff; return ((c>>15|c<<17)+0xa282ead8)&0xffffffff
def snf(d):
    out=b'\xff\x06\0\0sNaPpY';p=0;ok=True
    while p<len(d) or R.random()<.3:
        r=R.random()
        if r<.1: out+=b'\xff\x06\0\0sNaPpY'
        elif r<.25: t=R.choice([0x80,0xfd,0xfe,0x99,2,0x7f] if R.random()<.1 else [0x80,0xfd,0xfe]); l=R.choice([0,3,70000]); out+=bytes([t])+struct.pack('<I',l)[:3]+bytes(l); ok&=t>=0x80
        elif p<len(d):
            c=d[p:p+R.choice([65536,R.randrange(1,2000)])]; k=struct.pack('<I',crc32c(c)); cm=R.random()<.6; z=snappy.compress(c) if cm else c
            out+=bytes([0 if cm else 1])+struct.pack('<I',len(z)+4)[:3]+k+z; p+=len(c)
    return out,ok
C=collections.Counter()
for r in range(NN):
    cs=[];rf=[]
    for _ in range(100):
        d=gen(R,R.choice([10,300,3000])); b=xz(d); 
        try: q=(0,xzref(b))
        except Exception as e: q=(1,str(e))
        cs.append((16,MX,0,b'',b)); rf.append(q)
        d=gen(R,R.choice([10,3000,200000])); b=lz4fr(d)
        try: q=(0,lz4f(b))
        except Exception as e: q=(1,str(e))
        for op,m in((10,MX),(11,len(d)+R.choice([0,1,100]))): cs.append((op,m,0,b'',b)); rf.append(q)
        d=gen(R,R.choice([10,3000,30000])); b,ok=snf(d)
        for op,m in((13,MX),(14,MX),(17,len(d))): cs.append((op,m,R.choice([1,7,5000]) if len(b)<5000 else 5000,b'',b)); rf.append((0,d) if ok else (1,'unskippable'))
    for c,q,(s,o) in zip(cs,rf,call(cs)):
        if (s,o if s==0 else 0)==(q[0],q[1] if q[0]==0 else 0): C[c[0],'agree',s]+=1; continue
        k=(c[0],'ref',q[0],q[1][:70] if q[0] else '','blood',s,o[:60] if s else 'data same' if o==q[1] else 'data'); C[k]+=1
        if C[k]==1: print(k,len(c[4]),c[4][:90].hex())
print(seed); [print(v,k) for k,v in sorted(C.items(),key=str)]
