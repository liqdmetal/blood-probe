import sys; sys.path.insert(0,'/home/a3090/blood-r13/lanes/compress')
from lib import *
import gzip,lzma,zstandard,lz4.frame,lz4.block,snappy,brotli,collections
seed=int(sys.argv[1]); N=int(sys.argv[2]); R=random.Random(seed)
MX=1<<28
cases=[];chk=[];names=[]
def add(name,op,p1,p2,a,d,f): cases.append((op,p1,p2,a,d)); chk.append(f); names.append(name)
def zc(d,l,w,m,s):
    c=zlib.compressobj(l,8,w,m,s); r=b''
    p=0
    while p<len(d):
        q=p+R.choice([len(d),R.randrange(1,40000)]); r+=c.compress(d[p:q]); p=q
        if R.random()<.2: r+=c.flush(R.choice([zlib.Z_SYNC_FLUSH,zlib.Z_FULL_FLUSH,zlib.Z_PARTIAL_FLUSH,zlib.Z_BLOCK]))
    return r+c.flush()
def zstdenc(d,dd=None):
    P=zstandard.ZstdCompressionParameters.from_level(R.choice([-5,1,3,5,7,9,12,16,19,22]),window_log=R.choice([10,12,15,17,20,23]),write_checksum=R.random()<.5,write_content_size=R.random()<.5,write_dict_id=R.random()<.7, enable_ldm=R.random()<.2,hash_log=R.choice([6,12,17]),chain_log=R.choice([6,12,16]), min_match=R.choice([3,4,5,6,7]),strategy=R.randrange(1,10))
    c=zstandard.ZstdCompressor(compression_params=P,dict_data=dd)
    if R.random()<.5: return c.compress(d)
    o=c.compressobj(); r=b'';p=0
    while p<len(d):
        q=p+R.choice([len(d),R.randrange(1,40000)]); r+=o.compress(d[p:q]); p=q
        if R.random()<.2: r+=o.flush(zstandard.COMPRESSOBJ_FLUSH_BLOCK)
    return r+o.flush()
def zdec(b,dd=None): 
    o=zstandard.ZstdDecompressor(dict_data=dd,max_window_size=1<<31).decompressobj(); r=o.decompress(b); assert o.eof and not o.unused_data; return r
eq=lambda d:(lambda st,o: st==0 and o==d)
def dec(f,d):
    def g(st,o):
        if st!=0: return False
        return f(o)==d
    return g
def rdef(o):
    x=zlib.decompressobj(-15); r=x.decompress(o); assert x.eof and not x.unused_data; return r
def lz4u(b,n,a=b''): return lz4.block.decompress(b,uncompressed_size=n,dict=a)
def snst(b):
    return snappy.StreamDecompressor().decompress(b)
bsz=[lz4.frame.BLOCKSIZE_MAX64KB,lz4.frame.BLOCKSIZE_MAX256KB,lz4.frame.BLOCKSIZE_MAX1MB,lz4.frame.BLOCKSIZE_MAX4MB]
def lz4fe(d): return lz4.frame.compress(d,compression_level=R.choice([-3,0,3,9,12]),block_size=R.choice(bsz),block_linked=R.random()<.5,content_checksum=R.random()<.5,block_checksum=R.random()<.5,store_size=R.random()<.5)
for i in range(N):
    d=gen(R); n=len(d); st=R.choice([1,2,3,7,100,4096,65535,65536,10**7]) if n<20000 else R.choice([777,4096,65536,10**7])
    w=R.randrange(9,16); par=(R.randrange(0,10),w,R.randrange(1,10),R.randrange(0,5))
    b=zc(d,par[0],-w,par[2],par[3]); add('inflate',1,MX,0,b'',b,eq(d)); add('inflate-exactcap',1,n,0,b'',b,eq(d))
    if n: add('inflate-undercap',1,n-1,0,b'',b,lambda s,o:s==1 and b'TooLarge' in o)
    b=zc(d,*par); add('zlib',2,MX,0,b'',b,eq(d)); add('zlib-exact',3,n,0,b'',b,eq(d)); 
    add('zlib-prefix',20,n,0,b'',b,lambda s,o,d=d:s==0 and o.split(b'\n',1)[1]==d and b'Complete' in o)
    if n>1: add('zlib-prefix2',20,n//2,0,b'',b,lambda s,o,d=d,n=n:s==0 and o.split(b'\n',1)[1]==d[:n//2])
    add('zlib-cons',23,n,0,b'',b+b'junk',lambda s,o,d=d,b=b:s==0 and o.split(b'\n',1)[1]==d and str(len(b)).encode() in o)
    d2=gen(R,2000); g=b''.join(zc(x,R.randrange(10),R.randrange(25,32),R.randrange(1,10),R.randrange(5)) for x in (d,d2)); 
    if R.random()<.3: g+=b'\0'*R.randrange(20)
    add('gz-stream',4,MX,st,b'',g,eq(d+d2)); add('gz-bounded',21,MX,max(st,n//50),b'',g,eq(d+d2)) if n<20000 else 0
    z=zstdenc(d)
    if R.random()<.4: z=struct.pack('<II',0x184d2a50+R.randrange(16),5)+b'hello'+z+zstdenc(d2); dz=d+d2
    else: dz=d
    add('zstd',6,MX,0,b'',z,eq(dz)); add('zstd-stream',7,MX,st,b'',z,eq(dz)); add('zstd-cap',6,len(dz),0,b'',z,eq(dz))
    if n<20000: add('zstd-bounded',22,MX,st,b'',z,eq(dz))
    dct=gen(R,70000)
    if len(dct)>=8 and dct[:4]!=b'\x37\xa4\x30\xec':
        dd=zstandard.ZstdCompressionDict(dct,dict_type=zstandard.DICT_TYPE_RAWCONTENT)
        m=dct[R.randrange(len(dct)):][:5000]+d
        z=zstdenc(m,dd); add('zstd-dict',8,MX,0,dct,z,eq(m)); add('zstd-dict-stream',19,MX,st,dct,z,eq(m))
        add('zstd-dictcomp',44,R.choice([10,12,17,20,23]),0,dct,m,dec(lambda o,dd=dd:zdec(o,dd),m))
    m=dct[R.randrange(len(dct)+1):][:5000]+d
    if m: add('lz4-dict',18,len(m),0,dct[-65535:],lz4.block.compress(m,store_size=False,dict=dct),eq(m))
    add('lz4-dictcomp',41,0,0,dct,m,dec(lambda o,n=len(m),a=dct:lz4u(o,n,a),m))
    b=lz4.block.compress(d,mode=R.choice(['default','fast','high_compression']),store_size=False,**({}))
    add('lz4-block',9,n,0,b'',b,eq(d)); add('lz4-comp',40,0,0,b'',d,dec(lambda o,n=n:lz4u(o,n),d)); add('lz4-acc',45,R.choice([1,2,9,100,65537]),0,b'',d,dec(lambda o,n=n:lz4u(o,n),d))
    b=lz4fe(d); 
    if R.random()<.3: b+=struct.pack('<II',0x184d2a50+R.randrange(16),3)+b'abc'+lz4fe(d2); dz=d+d2
    else: dz=d
    add('lz4-frame',10,MX,0,b'',b,eq(dz)); add('lz4-frame-slice',11,len(dz),0,b'',b,eq(dz))
    add('lz4-framec',34,R.randrange(4),R.randrange(8),b'',d,dec(lz4.frame.decompress,d))
    b=snappy.compress(d); add('snappy',12,n,0,b'',b,eq(d)); add('snappyc',42,0,0,b'',d,dec(snappy.decompress,d))
    b=snappy.StreamCompressor().add_chunk(d) if d else b'\xff\x06\0\0sNaPpY'
    add('snappy-frame',13,n,0,b'',b,eq(d)); add('snappy-fs',14,n,st,b'',b,eq(d)); add('snappy-fslice',17,n,0,b'',b,eq(d))
    if n: add('snappy-fc',35,0,0,b'',d,dec(snst,d)); add('snappy-fsc',36,st,0,b'',d,dec(snst,d))
    b=brotli.compress(d,mode=R.randrange(3),quality=R.randrange(12) if n<30000 else R.randrange(10),lgwin=R.randrange(10,25),lgblock=R.choice([0,16,18,20,24]))
    add('brotli',15,MX,0,b'',b,eq(d)); add('brotli-cap',15,n,0,b'',b,eq(d))
    pb=R.randrange(5);lc=R.randrange(5);lp=R.randrange(5-lc)
    F=[dict(id=lzma.FILTER_LZMA2,preset=R.randrange(10) if n<50000 else R.randrange(5),lc=lc,lp=lp,pb=pb,dict_size=R.choice([4096,65536,1<<18,1<<20,3<<20]),mf=R.choice([lzma.MF_HC3,lzma.MF_HC4,lzma.MF_BT2,lzma.MF_BT4]),nice_len=R.choice([4,8,64,273]) ,mode=R.choice([1,2]))]
    try: b=lzma.compress(d,check=R.choice([0,1,4,10]),filters=F)
    except lzma.LZMAError: b=lzma.compress(d)
    if R.random()<.3: b+=bytes(4*R.randrange(5))+lzma.compress(d2)+bytes(4*R.randrange(5)); dz=d+d2
    else: dz=d
    add('xz',16,MX,0,b'',b,eq(dz)); add('xzc',37,R.choice([0,1,4,10]),0,b'',d,dec(lzma.decompress,d))
    l=R.randrange(11); add('deflate',30,l,0,b'',d,dec(rdef,d)); add('deflate-zlib',31,l,0,b'',d,dec(zlib.decompress,d)); add('gzip',32,l,0,b'',d,dec(gzip.decompress,d))
    add('zstdc',33,0,0,b'',d,dec(zdec,d)); fl=R.randrange(8); add('zstd-enc',43,R.choice([0,10,11,15,17,19,23,31]),max(1,st,n//200),bytes([fl]),d,dec(zdec,d))
bad=collections.Counter();tot=collections.Counter()
CH=400
for i in range(0,len(cases),CH):
    for c,f,nm,(st,o) in zip(cases[i:],chk[i:],names[i:],call(cases[i:i+CH])):
        tot[nm]+=1
        try: ok=f(st,o)
        except Exception as e: ok=False; o=repr(e).encode()+b' '+o[:40]
        if not ok:
            bad[nm]+=1
            if bad[nm]<=3:
                fn=L+f'fail_{nm}_{seed}_{bad[nm]}'; open(fn,'wb').write(struct.pack('<BIIII',*c[:3],len(c[3]),len(c[4]))+c[3]+c[4]); print(nm,c[:3],len(c[3]),len(c[4]),st,o[:100])
print(seed,sum(tot.values()),dict(tot)); print('BAD',dict(bad))
