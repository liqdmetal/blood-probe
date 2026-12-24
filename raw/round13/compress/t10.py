import sys; seed=int(sys.argv[1]);NN=int(sys.argv[2]); sys.argv=['x',str(seed),'0','raw']
exec(open('t2.py').read().split("cases=[];meta=[]")[0])
def zdec(b): 
    o=zstandard.ZstdDecompressor(max_window_size=1<<31).decompressobj(); r=o.decompress(b); assert o.eof and not o.unused_data; return r
def raw(b): 
    o=zlib.decompressobj(-15); r=o.decompress(b); assert o.eof and not o.unused_data; return r
enc={50:(raw,30),51:(zlib.decompress,31),52:(gzip.decompress,32),53:(zdec,33),54:(None,40),55:(lz4.frame.decompress,None),56:(snappy.decompress,42),57:(lambda b:snappy.StreamDecompressor().decompress(b) if len(b)>10 else b'',35),58:(None,41),67:(zdec,None)}
dcd={60:'raw',61:'zlib',62:'zstd',63:'lz4f',64:'snap',65:None,66:'zstd',68:'zlib',69:'raw'}
bad=collections.Counter();tot=collections.Counter()
def B(k,c,*x):
    bad[k]+=1
    if k==(65,'dec') and x[1]==b'Error.BadMagic': print('HEX',c[4].hex())
    if bad[k]<0: print('##',k,c[:3],len(c[3]),len(c[4]),*x)
for rnd in range(NN):
    cs=[];mt=[];cmpc=[]
    for _ in range(250):
        op=R.choice(list(enc)+list(dcd)); d=gen(R,R.choice([10,300,1100,5000,40000,200000]))
        if op in enc:
            a=gen(R,70000) if op==58 else b''; l=R.randrange(11) if op in(50,51,52) else 1; st=R.choice([7,1000,40000,10**6]) if len(d)<20000 else 50000
            cs.append((op,l,st,a,d)); mt.append(d); cmpc.append((enc[op][1] or 255,l,0,a,d))
        else:
            if op==65:
                b=snappy.StreamCompressor().add_chunk(d) if d else b'\xff\x06\0\0sNaPpY'
                if R.random()<.5: b=mut(b)
                try: ref=(0,snappy.StreamDecompressor().decompress(b)) ; ref=(0,d) if ref[1]==d else None
                except Exception: ref=(1,)
                if ref!=(0,d): ref=None
            else:
                b=fam[dcd[op]][0](d)
                if R.random()<.5 and len(b)<70000: b=mut(b)
                try: ref=(0,fam[dcd[op]][1](b)) if b else (1,)
                except Exception: ref=(1,)
            mx=MX if R.random()<.8 else R.randrange(len(d)+2)
            cs.append((op,mx,R.choice([1,100,65536]) if len(b)<9000 else 65536,b'',b)); mt.append((ref,mx)); cmpc.append((255,0,0,b'',b''))
    out=call(cs,'pr_state'); o2=call(cmpc,'pr_comp')
    for c,m,(st,o),(_,q) in zip(cs,mt,out,o2):
        op=c[0]; tot[op]+=1
        if st==9: B((op,'CRASH'),c,o); continue
        h,b=o.split(b'\n',1)
        if b[:3]!=b'PFX': B((op,'PFX'),c); continue
        b=b[3:]
        if op in enc:
            if st: B((op,'err'),c,h); continue
            if op!=67 and int(h)!=len(b): B((op,'count'),c,h,len(b))
            if enc[op][1] and q!=b: B((op,'not identical'),c,len(q),len(b))
            try:
                r=enc[op][0](b) if enc[op][0] else lib.__dict__.setdefault('x',0) or lz4.block.decompress(b,uncompressed_size=len(m),dict=c[3])
                if r!=m: B((op,'WRONG'),c)
            except Exception as e: B((op,'refrej'),c,repr(e))
        else:
            ref,mx=m
            if ref is None: continue
            if st and b: B((op,'not truncated on error'),c,h,len(b))
            if op in(68,69):
                if ref[0]==0:
                    r=ref[1]
                    if len(r)<=mx: ok=st==0 and b==r and b'Complete' in h
                    else: ok=st==0 and b==r[:mx] and b'PrefixReached' in h
                    if op==68 and ok and b'Complete' in h: pass
                    if not ok: B((op,'prefix'),c,st,h,len(b),len(r),mx)
                elif st==0 and b'Complete' in h: B((op,'complete on bad'),c,h)
                continue
            if ref[0]==0 and len(ref[1])<=mx:
                if st or b!=ref[1]: B((op,'dec'),c,st,h,len(b),len(ref[1]))
                elif int(h)!=len(b): B((op,'cnt'),c,h)
            elif ref[0]==0:
                if st==0 or (b'TooLarge' not in h): B((op,'cap'),c,st,h,len(ref[1]),mx)
            elif st==0: B((op,'accepts bad'),c,len(b))
print(seed,sum(tot.values()),dict(tot),'BAD',dict(bad))
