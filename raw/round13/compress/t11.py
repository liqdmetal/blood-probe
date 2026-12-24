import sys; seed=int(sys.argv[1]); sys.argv=['x',str(seed),'0','raw']
exec(open('t2.py').read().split("cases=[];meta=[]")[0])
import subprocess
cs=[];ex=[]
Z=zstandard
def zd(b,dd): 
    o=Z.ZstdDecompressor(dict_data=dd,max_window_size=1<<31).decompressobj(); r=o.decompress(b); assert o.eof; return r
for t in range(12):
    m=R.randrange(4)
    def smp():
        if m==0: return b'{"id":%d,"name":"user%d","tags":["%s"],"ok":%s}'%(R.randrange(10**6),R.randrange(999),R.choice([b'red',b'blue',b'green']),R.choice([b'true',b'false']))
        if m==1: o=R.randrange(len(TXT)); return TXT[o:o+R.randrange(20,800)]
        if m==2: o=R.randrange(len(BIN)-3000); return BIN[o:o+R.randrange(50,3000)]
        return bytes(R.choices(range(40),[2.0**-(i/3) for i in range(40)],k=R.randrange(30,500)))
    S=[smp() for _ in range(R.choice([200,800]))]
    try: dd=Z.train_dictionary(R.choice([512,2000,16384,100000]),S,dict_id=R.choice([0,0,1,300,70000]),level=R.choice([1,3,19]))
    except Exception as e: continue
    db=dd.as_bytes()
    for _ in range(60):
        d=R.choice([smp(),smp()+gen(R,3000),gen(R,30000),b''.join(smp() for _ in range(30)),b'']); 
        P=Z.ZstdCompressionParameters.from_level(R.choice([1,3,9,19]),write_checksum=R.random()<.5,write_dict_id=R.random()<.8,window_log=R.choice([10,14,17,22]))
        c=Z.ZstdCompressor(compression_params=P,dict_data=dd).compress(d)
        for op in(8,19): cs.append((op,MX,R.choice([1,13,1000,99999]) if len(c)<3000 else 9999,db,c)); ex.append(lambda s,o,d=d:s==0 and o==d)
        cs.append((44,R.choice([10,12,17,20,23]),0,db,d)); ex.append(lambda s,o,d=d,dd=dd:s==0 and zd(o,dd)==d)
bad=0
for i in range(0,len(cs),300):
    for c,f,(s,o) in zip(cs[i:],ex[i:],call(cs[i:i+300])):
        try: ok=f(s,o)
        except Exception as e: ok=0; print(repr(e)[:200])
        if not ok: 
            bad+=1
            if bad<6: print(c[:3],len(c[3]),len(c[4]),s,o[:50])
print('dict',seed,len(cs),'bad',bad)
# CLI
def cli(a,d): return subprocess.run(a,input=d,capture_output=True).stdout
n=0;bad=0
for i in range(60):
    d=gen(R,R.choice([100,300000]))+gen(R,300000)
    for a,op,w in [(['xz','-c','-T4','--block-size=%d'%R.choice([4096,50000]),'-%d'%R.randrange(3),'--check='+R.choice(['none','crc32','crc64','sha256'])],16,'')]+[(['zstd','-c','-q','-%d'%R.randrange(1,19),*R.choice([['--long=27'],['--no-check'],['--rsyncable'],['-B%d'%R.choice([1024,40000])],['--ultra','-20'],['-T4','-B600000'],['--target-compressed-block-size=1500'] ,['--no-compress-literals'],['--compress-literals'],['--zstd=strat=9,mml=3,slog=1,clog=20']])],R.choice([6,7]),'')]:
        b=cli(a,d)
        if not b: print('noout',a); continue
        s,o=call([(op,MX,R.choice([999,70000]),b'',b)])[0]; n+=1
        if (s,o)!=(0,d): bad+=1; print('CLI',a,op,s,o[:60],len(d))
print('cli',n,bad)
