import sys; sys.path.insert(0,'/home/a3090/blood-r13/lanes/compress')
import lib; from lib import *
import time,resource,zstandard as Z,lz4.frame,lz4.block,snappy,brotli,gzip,lzma,xxhash
R=random.Random(1); MX=1<<30
def t(n,c,exp=None,exe='pr_comp'):
    T=time.time(); r=call([c],exe)[0]; dt=time.time()-T
    print('%-34s %.2fs in=%d out=%d st=%d %s %s'%(n,dt,len(c[4]),len(r[1]),r[0],r[1][:40] if r[0] else '',('' if exp is None else 'OK' if r[1]==exp else 'MISMATCH')),flush=True)
rnd=R.randbytes(2_000_000); tx=(TXT*60)[:3_000_000]; z0=bytes(8_000_000)
for nm,d in(('rnd',rnd),('txt',tx)):
    t('gz step1 '+nm,(4,MX,1,b'',gzip.compress(d,6)),d); t('zstd step1 '+nm,(7,MX,1,b'',Z.ZstdCompressor(level=3).compress(d)),d); t('snappy step1 '+nm,(14,MX,1,b'',snappy.StreamCompressor().add_chunk(d)),d); t('gz bounded',(21,MX,1,b'',gzip.compress(d,6)),d); t('zstd bounded',(22,MX,1,b'',Z.ZstdCompressor(level=3).compress(d)),d)
    t('zstd enc step1 w23 '+nm,(43,23,1,b'\2',d)); t('zstd enc step100+flush w23 '+nm,(43,23,100,b'\6',d)); t('snappy enc step1',(36,1,0,b'',d))
t('gz bomb stream 8M step1',(4,MX,1,b'',gzip.compress(z0*10)),z0*10)
t('gz bounded bomb',(21,MX,60000,b'',gzip.compress(z0)),z0)
t('zstd bounded bomb',(22,MX,60000,b'',Z.ZstdCompressor(write_checksum=True).compress(z0)),z0)
# linked lz4 1-byte blocks
n=1_000_000; h=bytes([0x40,0x40]); f=b'\x04\x22\x4d\x18'+h+bytes([(xxhash.xxh32(h).intdigest()>>8)&255])
f0=f+struct.pack('<I',65536|1<<31)+rnd[:65536]+(struct.pack('<I',1|1<<31)+b'x')*n+bytes(4); t('lz4 linked 1-byte blocks',(10,MX,0,b'',f0),rnd[:65536]+b'x'*n)
t('lz4 empty frames x500k',(10,MX,0,b'',(f+bytes(4))*500000),b'')
t('lz4 slice linked',(11,66000+n,0,b'',f0),rnd[:65536]+b'x'*n)
t('deflate empty stored blocks',(1,MX,0,b'',b'\0\0\0\xff\xff'*999000+b'\x03\0'),b''); t('gz empty stored blocks',(4,MX,65536,b'',b'\x1f\x8b\x08'+bytes(7)+b'\0\0\0\xff\xff'*2000000+b'\x03\0'+bytes(8)),b'')
t('gz empty members',(4,MX,65536,b'',gzip.compress(b'')*300000),b'')
c=zlib.compressobj(9,8,-15); b=b''.join(c.compress(x:=R.randbytes(2)*4)+c.flush(zlib.Z_BLOCK) for _ in range(200000))+c.flush(); t('tiny blocks',(1,MX,0,b'',b))
t('zstd skippable x1M',(6,MX,0,b'',struct.pack('<II',0x184d2a50,0)*1000000+Z.compress(b'a')),b'a'); t('zstd 0-raw blocks',(7,MX,65536,b'',b'\x28\xb5\x2f\xfd\0\x58'+b'\0\0\0'*2000000+b'\1\0\0'),b'')
t('zstd empty frames',(6,MX,0,b'',Z.compress(b'')*400000),b''); t('brotli',(15,MX,0,b'',brotli.compress(z0)),z0)
t('xz many streams',(16,MX,0,b'',lzma.compress(b'')*20000),b''); t('xz bomb',(16,MX,0,b'',lzma.compress(z0*4)),z0*4)
per=[bytes(3_000_000),(b'ab'*2_000_000),(rnd[:300]*10000),(rnd[:32000]*90),b''.join(b'abcdefgh'+bytes([i&255,i>>8&255]) for i in range(300000)),b''.join(b'a'*R.randrange(1,200)+R.choice([b'b',b'c']) for _ in range(30000)),b''.join((b'a'*250+bytes([i&255,i>>8])) for i in range(12000))]
for i,d in enumerate(per):
    for o,p in((30,1),(30,3),(30,5),(30,9),(33,0),(37,4),(40,0),(42,0)):
        T=time.time(); call([(o,p,0,b'',d)]); dt=time.time()-T
        if dt>.5: print('ENC slow',i,o,p,'%.2f'%dt)
