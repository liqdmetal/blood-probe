# mutation: accept/reject + output agreement
import sys; sys.path.insert(0,'/home/a3090/blood-r13/lanes/compress')
import lib; from lib import *
import lzma,zstandard,lz4.frame,lz4.block,snappy,brotli,collections,gzip
seed=int(sys.argv[1]); N=int(sys.argv[2]); R=random.Random(seed); MX=1<<24
def zraw(b,w):
    o=zlib.decompressobj(w); r=o.decompress(b,MX)
    if not o.eof: raise ValueError('trunc')
    return r
def gz(b):
    r=b''
    first=True
    while b:
        if not first and not b.strip(b'\0'): break
        o=zlib.decompressobj(31); r+=o.decompress(b); 
        if not o.eof: raise ValueError('trunc')
        b=o.unused_data; first=False
    if first: raise ValueError('empty')
    return r
def zs(b):
    r=b''; 
    while b:
        m=int.from_bytes(b[:4],'little')
        if m>>4==0x184d2a5:
            if len(b)<8: raise ValueError
            n=int.from_bytes(b[4:8],'little'); 
            if len(b)<8+n: raise ValueError
            b=b[8+n:]; continue
        o=zstandard.ZstdDecompressor(max_window_size=1<<27).decompressobj(); r+=o.decompress(b)
        if not o.eof: raise ValueError('trunc')
        b=o.unused_data
    return r
def lz4f(b):
    r=b''
    while b:
        m=int.from_bytes(b[:4],'little')
        if m>>4==0x184d2a5:
            n=int.from_bytes(b[4:8],'little')
            if len(b)<8+n: raise ValueError
            b=b[8+n:]; continue
        o=lz4.frame.LZ4FrameDecompressor(); r+=o.decompress(b)
        if not o.eof: raise ValueError('trunc')
        b=o.unused_data or b''
    return r
def bro(b): return brotli.decompress(b)
fam={
'raw':(lambda d:zlib.compress(d,R.randrange(1,10),-15),lambda b:zraw(b,-15),[1]),
'zlib':(lambda d:zlib.compress(d,R.randrange(1,10)),lambda b:zraw(b,15),[2]),
'gz':(lambda d:gzip.compress(d,R.randrange(1,10)),gz,[4]),
'zstd':(lambda d:zstandard.ZstdCompressor(level=R.randrange(1,20),write_checksum=R.random()<.3).compress(d),zs,[6,7]),
'lz4b':(lambda d:lz4.block.compress(d,store_size=False),lambda b:lz4.block.decompress(b,uncompressed_size=200000),[9]),
'lz4f':(lambda d:lz4.frame.compress(d,block_linked=R.random()<.5,store_size=R.random()<.5,content_checksum=False,block_checksum=False),lz4f,[10,11]),
'snap':(snappy.compress,snappy.decompress,[12]),
'brotli':(lambda d:brotli.compress(d,mode=R.randrange(3),quality=R.randrange(12),lgwin=R.randrange(10,25)),bro,[15]),
'xz':(lambda d:lzma.compress(d,check=lzma.CHECK_NONE,filters=[dict(id=lzma.FILTER_LZMA2,dict_size=R.choice([4096,65536]),lc=R.randrange(3),lp=R.randrange(3),pb=R.randrange(5))]),lambda b:lzma.decompress(b),[16]),
}
only=sys.argv[3].split(',') if len(sys.argv)>3 else list(fam)
def mut(b):
    b=bytearray(b)
    for _ in range(R.choice([1,1,1,2,4])):
        if not b: b=bytearray(R.randbytes(3))
        k=R.randrange(8); i=R.randrange(len(b)) if R.random()<.5 else R.randrange(min(len(b),40))
        if k<3: b[i]^=1<<R.randrange(8)
        elif k==3: b[i]=R.randrange(256)
        elif k==4: del b[i:i+R.randrange(1,4)]
        elif k==5: b[i:i]=R.randbytes(R.randrange(1,4))
        elif k==6: b=b[:i]
        else: b[i]=R.choice([0,1,255,128,127])
    return bytes(b)
cases=[];meta=[]
for nm in only:
    e,dref,ops=fam[nm]
    for i in range(N):
        d=gen(R,R.choice([50,400,4000,40000])); b=e(d)
        for _ in range(4):
            m=mut(b)
            try: r=dref(m); ref=(0,r)
            except Exception as x: ref=(1,str(x))
            for op in ops:
                p1=MX if op not in(9,11) else 200000
                if op==11: p1=len(ref[1]) if ref[0]==0 else 200000
                cases.append((op,p1,R.choice([1,5,1000]),b'',m)); meta.append((nm,op,ref))
bad=collections.Counter();tot=collections.Counter();acc=collections.Counter()
for i in range(0,len(cases),400):
    for c,(nm,op,ref),(st,o) in zip(cases[i:],meta[i:],call(cases[i:i+400])):
        tot[nm,op]+=1; acc[nm,op]+=ref[0]==0
        if st==9: key=(nm,op,'CRASH',o[:80])
        elif (st==0)!=(ref[0]==0): key=(nm,op,'blood '+('acc' if st==0 else 'rej '+o.decode()),str(ref[1])[:60] if ref[0] else 'ok')
        elif st==0 and o!=ref[1]: key=(nm,op,'DIFF')
        else: continue
        bad[key]+=1
        fn=L+f'mut_{nm}_{op}_{abs(hash(key))%9999}'
        if bad[key]<=1 or len(c[4])<os.path.getsize(fn): open(fn,'wb').write(c[4])
        if bad[key]==1: print(key,fn,len(c[4]),c[4][:60].hex())
print(seed,sum(tot.values()),dict(tot),'refacc',dict(acc)); print(*sorted(bad.items(),key=str),sep='\n')
