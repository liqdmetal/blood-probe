# container fuzz for crashes, hangs; and agreement stats
import sys; which=sys.argv[1]; seed0=int(sys.argv[2]); N0=int(sys.argv[3])
src={'zip':'t5.py','tar':'t5.py','arrow':'t7.py','parquet':'t8.py'}[which]
sys.argv=['x',str(seed0),'0']; exec(open(src).read())
import resource,time
def mut(b):
    b=bytearray(b)
    for _ in range(R.choice([1,1,2,3,6])):
        if not b: return b'x'
        r=R.random()
        if which=='arrow': i=R.randrange(len(b)) 
        elif which=='tar': i=R.randrange(len(b)//512+1)*512+R.randrange(512) if r<.7 else R.randrange(len(b)); i=min(i,len(b)-1)
        elif which=='zip': i=len(b)-1-min(len(b)-1,int(R.expovariate(1/80))) if r<.7 else R.randrange(len(b))
        else: i=len(b)-1-min(len(b)-1,int(R.expovariate(1/200))) if r<.6 else R.randrange(len(b))
        k=R.randrange(9)
        if k<3: b[i]^=1<<R.randrange(8)
        elif k==3: b[i]=R.randrange(256)
        elif k==4: del b[i:i+R.randrange(1,9)]
        elif k==5: b[i:i]=R.randbytes(R.randrange(1,9))
        elif k==6 and R.random()<.3: b=b[:i]
        elif k==7: b[i&~7:(i&~7)+8]=struct.pack('<q',R.choice([-1,0,1,2**63-1,-2**63,2**31,len(b),len(b)-8]))[:len(b[i&~7:(i&~7)+8])]
        else: b[i]=R.choice([0,1,255,128,127])
    if which=='tar' and R.random()<.8:  # fix checksums
        for o in range(0,len(b)-511,512):
            if b[o+257:o+262]==b'ustar':
                s=sum(b[o:o+148])+256+sum(b[o+156:o+512]); b[o+148:o+156]=b'%06o\0 '%s
    return bytes(b)
def seedf():
    if which=='zip': return mkzip()[0]
    if which=='tar': return mktar()[0]
    if which=='arrow':
        while 1:
            try: s=sch(R.randrange(1,4)); return wr(s,[batch(s,R.choice([1,5,30])) for _ in range(R.randrange(1,3))],0,ipc.IpcWriteOptions(compression=R.choice([None,'lz4','zstd'])))
            except Exception: pass
    n=R.choice([5,60,400]); T=[pa.int32(),pa.uint64(),pa.float64(),pa.string()]; f=io.BytesIO()
    pq.write_table(pa.table([col(t,n)[1] for t in T],names=list('abcd')),f,compression=R.choice(['none','snappy','zstd','gzip']),use_dictionary=R.random()<.6,data_page_version=R.choice(['1.0','2.0']),**({} )); return f.getvalue()
C=collections.Counter(); ex={}
t0=time.time()
for r in range(N0):
    cs=[]
    for _ in range(40):
        s=seedf()
        for _ in range(8):
            m=mut(s)
            if which=='zip': cs+=[(1,0,0,b'',m),(2,0,0,b'',m)]
            elif which=='tar': cs+=[(10,R.randrange(3),R.choice([13,512,100000]),b'',m)]
            elif which=='arrow': cs+=[(20,8,0,b'',m),(23,0,0,struct.pack('<QQq',0,1,3),m)]
            else: cs+=[(30,j,0,b'',m) for j in range(4)]+[(31,1,0,struct.pack('<IIIIq',0,4,0,8,3),m)]
    for c,(st,o) in zip(cs,call(cs,'pr_arch' if which in('zip','tar') else 'pr_col')):
        k=(c[0],st,re.sub(rb'\d+',b'N',o)[:200] if st else ''); C[k]+=1
        if st==9 and (k not in ex or len(ex[k][4])>len(c[4])): ex[k]=c
        if st==0 and which in('zip','arrow'):
            try:
                if which=='zip' : 
                    if c[0]==2: zipfile.ZipFile(io.BytesIO(o))
                elif c[0]==20: rd(o,0)
            except Exception as e:
                k=(c[0],'BADOUT',str(e)[:80]); C[k]+=1
                if k not in ex or len(ex[k][4])>len(c[4]): ex[k]=c
print(which,sum(C.values()),time.time()-t0,resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss//1024,'MB max child')
print({k:v for k,v in C.items() if k[1]==9})
for i,(k,c) in enumerate((k,c) for k,c in ex.items() if k[1]==9): fn=L+f'fz_{which}_{seed0}_{i}'; open(fn,'wb').write(struct.pack('<BIIII',*c[:3],len(c[3]),len(c[4]))+c[3]+c[4]); print(k,fn,len(c[4]))
