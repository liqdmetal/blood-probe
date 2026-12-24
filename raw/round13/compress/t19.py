import sys; sd=sys.argv[1]; n_=int(sys.argv[2]); sys.argv=['x',sd,'0']; exec(open('t7.py').read())
import polars as pl
C=collections.Counter()
old=ty
def ty(dep=0):
    if R.random()<.3: return pa.dictionary(R.choice([pa.int8(),pa.int32(),pa.uint16()]),old(dep+1))
    return old(dep)
cs=[];fs=[]
for i in range(n_):
    s=pa.schema([pa.field('c%d'%j,ty()) for j in range(R.randrange(1,4))])
    try: bs=[batch(s,R.choice([rn(),R.randrange(3000)])) for _ in range(R.randrange(1,4))]; raw=wr(s,bs,0,ipc.IpcWriteOptions(compression=R.choice([None,'lz4','zstd']),emit_dictionary_deltas=R.random()<.5)); ref=rd(raw,0)
    except Exception as e: C['gen',str(e)[:60]]+=1; continue
    cs.append((20,R.choice([8,64])|R.randrange(3)<<8,0,b'',raw)); fs.append((ref,str(s)))
    b=ref[0]; n=b.num_rows; off=R.randrange(n+1); l=R.randrange(n-off+1)
    r1=wr(b.schema,[b],0); cs.append((21,R.randrange(2),0,struct.pack('<QQ',off,l),r1)); fs.append(([b.slice(off,l)],'slice '+str(s)))
    # polars
    t=[R.choice([pa.int8(),pa.int64(),pa.uint32(),pa.float32(),pa.float64(),pa.date32(),pa.large_string(),pa.large_binary(),pa.bool_(),pa.timestamp('us'),pa.duration('ms'),pa.large_list(pa.int64()),pa.struct([pa.field('q',pa.int32()),pa.field('w',pa.large_string())])]) for _ in range(3)]; n=rn()
    try:
        df=pl.from_arrow(pa.table([arr(x,n) for x in t],names=list('abc'))); f=io.BytesIO(); (df.write_ipc_stream if (k:=R.random()<.5) else df.write_ipc)(f,compression=R.choice(['uncompressed','lz4','zstd']),compat_level=pl.CompatLevel.oldest()); raw=f.getvalue(); ref=rd(raw,0 if k else 1)
    except Exception as e: C['polars',str(e)[:80]]+=1; continue
    cs.append((20,8,0 if k else 2,b'',raw)); fs.append((ref,'polars '+str(t)))
for i in range(0,len(cs),300):
    for c,(ref,z),(s,o) in zip(cs[i:],fs[i:],call(cs[i:i+300],'pr_col')):
        kind=z.split()[0] if z[:1] in 'sp' else 'nested'
        if s: C[kind,'rej',o]+=1; 
        else:
            try: ok=same(rd(o,0),ref); 
            except Exception as e: ok=repr(e)[:120]
            C[kind,ok]+=1
            if ok is True: continue
        if sum(v for k,v in C.items() if k[0]==kind and k[1] is not True)<=4: print('##',c[:3],s,o[:60] if s else ok,len(c[4]),z.replace('\n',';')[:300]); open(L+'nest_%s_%d'%(sd,len(c[4])),'wb').write(c[4])
[print(v,k) for k,v in sorted(C.items(),key=str)]
