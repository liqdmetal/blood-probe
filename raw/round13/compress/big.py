import sys; sys.path.insert(0,'/home/a3090/blood-r13/lanes/compress')
import lib; from lib import *
import time,lzma,zstandard,lz4.frame,lz4.block,snappy,brotli,gzip
R=random.Random(3)
def big(n,k):
    if k==0: return R.randbytes(n)
    if k==1: return bytes(n)
    if k==2: a=R.randbytes(9_000_000); return (a+TXT*20+a+R.randbytes(1000)+a)[:n]
    if k==3: 
        b=bytearray()
        while len(b)<n: b+=R.choice([TXT[(o:=R.randrange(len(TXT))):o+R.randrange(4000)],bytes(R.choices(b'abcd',k=500))]); 
        return bytes(b[:n])
    return b''.join(struct.pack('<IQ',i,i*i%1000003) for i in range(n//12))
def zdec(b): return zstandard.ZstdDecompressor(max_window_size=1<<31).decompressobj().decompress(b)
MX=(1<<30)
for k in range(5):
    d=big(40_000_000 if k in(1,2) else 12_000_000,k); n=len(d); T=time.time()
    enc=[(30,1,0),(30,6,0),(30,9,0),(31,3,0),(32,4,0),(33,0,0),(43,23,1<<20),(43,20,77777),(34,3,7),(34,0,0),(40,0,0),(42,0,0),(35,0,0),(37,4,0),(45,50,0)]
    res=[call([(o,a,b,b'\x07' if o==43 else b'',d)])[0] for o,a,b in enc]
    f={30:lambda o:zlib.decompress(o,-15),31:zlib.decompress,32:gzip.decompress,33:zdec,43:zdec,34:lz4.frame.decompress,40:lambda o:lz4.block.decompress(o,uncompressed_size=n),45:lambda o:lz4.block.decompress(o,uncompressed_size=n),42:snappy.decompress,35:lambda o:snappy.StreamDecompressor().decompress(o),37:lzma.decompress}
    for (o,a,b),(st,q) in zip(enc,res):
        try: ok=st==0 and f[o](q)==d
        except Exception as e: ok=repr(e)
        if ok is not True: print('ENC',k,o,a,st,ok,q[:50] if st else '')
    P=lambda l,w,**kw:zstandard.ZstdCompressionParameters.from_level(l,window_log=w,**kw)
    dec=[(6,zstandard.ZstdCompressor(compression_params=P(3,27,enable_ldm=True)).compress(d)),(7,zstandard.ZstdCompressor(compression_params=P(3,27,enable_ldm=True)).compress(d)),(7,zstandard.ZstdCompressor(compression_params=P(6,24)).compress(d)),(7,zstandard.ZstdCompressor(compression_params=P(1,10)).compress(d)),
     (1,zlib.compress(d,6,-15)),(4,gzip.compress(d,1)),(9,lz4.block.compress(d,store_size=False)),(10,lz4.frame.compress(d,block_size=7,block_linked=True)),(12,snappy.compress(d)),(15,brotli.compress(d,quality=5,lgwin=24)),(16,lzma.compress(d,preset=1)),(16,lzma.compress(d,preset=3)[:])]
    for o,q in dec:
        r=call([(o,n,99999,b'',q)])[0]
        if r!=(0,d): print('DEC',k,o,r[0],r[1][:40],len(r[1]))
    print(k,len(d),'ok',time.time()-T)
for op,sz,rep in ((70,60_000_000,85),(71,60_000_000,85),(72,30_000_000,170)):
    d=big(sz,3); T=time.time(); print(op,call([(op,rep,0,b'',d)],'pr_state'),time.time()-T)
