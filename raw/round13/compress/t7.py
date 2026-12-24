import sys; sys.path.insert(0,'/home/a3090/blood-r13/lanes/compress')
from lib import *
import re, pyarrow as pa, pyarrow.ipc as ipc, pyarrow.parquet as pq, pyarrow.compute as pc, io, collections, datetime,decimal,math
seed=int(sys.argv[1]);N=int(sys.argv[2]);R=random.Random(seed)
P=[pa.int8(),pa.int16(),pa.int32(),pa.int64(),pa.uint8(),pa.uint16(),pa.uint32(),pa.uint64(),pa.float32(),pa.float64(),pa.date32(),pa.date64(),pa.time32('s'),pa.time32('ms'),pa.time64('us'),pa.time64('ns'),pa.timestamp('s'),pa.timestamp('ms','UTC'),pa.timestamp('us','Europe/Paris'),pa.timestamp('ns'),pa.duration('ms'),pa.duration('ns'),pa.decimal128(10,2),pa.decimal128(38,-3)]
V=[pa.string(),pa.large_string(),pa.binary(),pa.large_binary(),pa.binary(5),pa.binary(1),pa.bool_(),pa.null()]
def ty(dep=0):
    k=R.randrange(10)
    if dep>2 or k<5: return R.choice(P+V+V)
    if k==5: return pa.list_(pa.field('item',ty(dep+1)))
    if k==6: return pa.large_list(pa.field('item',ty(dep+1)))
    if k==7: return pa.list_(pa.field('item',ty(dep+1)),R.randrange(0,4))
    if k==8: return pa.struct([pa.field('s%d'%i,ty(dep+1)) for i in range(R.randrange(0,4))])
    return pa.dictionary(R.choice([pa.int8(),pa.int16(),pa.int32(),pa.int64(),pa.uint8(),pa.uint16(),pa.uint32(),pa.uint64()]),R.choice([pa.string(),pa.int64(),pa.float64(),pa.binary(3),pa.large_binary(),pa.bool_()]),ordered=R.random()<.3)
def arr(t,n,nul=None):
    nul=R.choice([0,0,.1,.5,1]) if nul is None else nul
    m=pa.array([R.random()<nul for _ in range(n)],pa.bool_())
    if pa.types.is_null(t): return pa.nulls(n)
    if pa.types.is_dictionary(t):
        k=R.randrange(1,20); d=arr(t.value_type,k,0); ix=pa.array([None if R.random()<nul else R.randrange(k) for _ in range(n)],t.index_type); return pa.DictionaryArray.from_arrays(ix,d,ordered=t.ordered)
    if pa.types.is_boolean(t): return pa.array([None if R.random()<nul else R.random()<.5 for _ in range(n)],t)
    if pa.types.is_string(t) or pa.types.is_large_string(t): return pa.array([None if R.random()<nul else R.choice(['','a','é日','x'*R.randrange(40)]) for _ in range(n)],t)
    if pa.types.is_fixed_size_binary(t): return pa.array([None if R.random()<nul else R.randbytes(t.byte_width) for _ in range(n)],t)
    if pa.types.is_binary(t) or pa.types.is_large_binary(t): return pa.array([None if R.random()<nul else R.randbytes(R.randrange(20)) for _ in range(n)],t)
    if pa.types.is_struct(t):
        if t.num_fields==0: return pa.array([None if R.random()<nul else {} for _ in range(n)],t)
        return pa.StructArray.from_arrays([arr(f.type,n) for f in t],fields=list(t),mask=m)
    if pa.types.is_fixed_size_list(t):
        return pa.FixedSizeListArray.from_arrays(arr(t.value_type,n*t.list_size),type=t,mask=m) if t.list_size else pa.array([None if R.random()<nul else [] for _ in range(n)],t)
    if pa.types.is_list(t) or pa.types.is_large_list(t):
        o=[0]; 
        for _ in range(n): o.append(o[-1]+R.randrange(4))
        c=pa.ListArray if pa.types.is_list(t) else pa.LargeListArray
        return c.from_arrays(pa.array(o,pa.int32() if c is pa.ListArray else pa.int64()),arr(t.value_type,o[-1]),type=t,mask=m)
    if pa.types.is_decimal(t): return pa.array([None if R.random()<nul else decimal.Decimal(R.randrange(-10**9,10**9)).scaleb(-t.scale) for _ in range(n)],t)
    w=t.bit_width//8; 
    if pa.types.is_floating(t) : return pa.array([None if R.random()<nul else R.choice([0.0,-0.0,1.5,-3.25,float('inf'),R.random()*1e6]) for _ in range(n)],t)
    if pa.types.is_integer(t):
        s=pa.types.is_signed_integer(t); lo,hi=(-(1<<(8*w-1)),(1<<(8*w-1))-1) if s else (0,(1<<(8*w))-1); sm=R.random()<.6
        return pa.array([None if R.random()<nul else (R.randrange(0,100) if sm else R.choice([lo,hi,R.randrange(lo,hi+1)])) for _ in range(n)],t)
    b=pa.py_buffer(b''.join((R.randrange(0,80000)*(86400000 if t==pa.date64() else 1)).to_bytes(w,'little') for _ in range(n))); 
    a=pa.Array.from_buffers(t,n,[None,b]); return pc.if_else(m,pa.scalar(None,t),a) if nul else a
def sch(k): return pa.schema([pa.field('c%d'%i,ty(),metadata={'k':'v'} if R.random()<.2 else None) for i in range(k)],metadata={'meta':'é'} if R.random()<.3 else None)
def rn(): return R.choice([0,1,2,7,8,9,63,64,65,R.randrange(300)])
def batch(s,n):
    c=[arr(f.type,n) for f in s]
    if R.random()<.3 and n:  # sliced arrays with offsets
        c=[]
        for f in s:
            o=R.randrange(1,12); a=arr(f.type,n+o+3).slice(o,n); c.append(a)
    return pa.RecordBatch.from_arrays(c,schema=s) if len(s) else pa.RecordBatch.from_arrays([],schema=s)
def wr(s,bs,kind,opt=None):
    f=io.BytesIO(); w=(ipc.new_stream if kind==0 else ipc.new_file)(f,s,options=opt)
    for b in bs: w.write_batch(b)
    w.close(); return f.getvalue()
def rd(o,kind): 
    r=(ipc.open_stream if kind==0 else ipc.open_file)(io.BytesIO(o)); r=[b for b in r] if kind==0 else [r.get_batch(i) for i in range(r.num_record_batches)]
    for b in r: b.validate(full=True)
    return r
def same(a,b):
    if len(a)!=len(b): return False
    for x,y in zip(a,b):
        if not x.schema.equals(y.schema,check_metadata=True) or x.num_rows!=y.num_rows: return False
        for u,v in zip(x.columns,y.columns):
            if not u.equals(v) : return False
    return True
cs=[];fs=[];nms=[];info=[]
def add(n,c,f,i=None): cs.append(c);fs.append(f);nms.append(n);info.append(i)
for i in range(N):
    s=sch(R.randrange(0 if R.random()<.1 else 1,5)); bs=[batch(s,rn()) for _ in range(R.randrange(4))]
    opt=ipc.IpcWriteOptions(compression=R.choice([None,None,'lz4','zstd']),emit_dictionary_deltas=R.random()<.5)
    inf=str(s)
    try: raw=wr(s,bs,0,opt)
    except Exception as e: continue
    p1=R.choice([8,64])|R.randrange(3)<<8
    add('s2s',(20,p1,0,b'',raw),lambda st,o,bs=bs:st==0 and same(rd(o,0),bs),inf)
    add('s2f',(20,p1,1,b'',raw),lambda st,o,bs=bs:(st==0 and same(rd(o,1),bs)) or (st==1 and o),inf)
    try: rf=wr(s,bs,1,opt)
    except Exception: rf=None
    if rf: add('f2s',(20,p1,2,b'',rf),lambda st,o,bs=bs:st==0 and same(rd(o,0),bs),inf)
    if bs:
        b=bs[0]; n=b.num_rows; off=R.randrange(n+1); l=R.randrange(n-off+1); r1=wr(s,[b],0)
        for k in (0,1): add('slice%d'%k,(21,k,0,struct.pack('<QQ',off,l),r1),lambda st,o,b=b,off=off,l=l:st==0 and same(rd(o,0),[b.slice(off,l)]),inf+f' {n} {off} {l}')
    fsch=pa.schema([pa.field('c%d'%i,R.choice(P+[pa.string(),pa.large_string(),pa.binary(),pa.large_binary(),pa.bool_(),pa.null()])) for i in range(R.randrange(4))]+[pa.field('m',pa.bool_())]); b=batch(fsch,rn())
    add('filter',(22,0,0,b'',wr(fsch,[b],0)),lambda st,o,b=b:st==0 and same(rd(o,0),[b.filter(b.column(b.num_columns-1))]),str(fsch))
    # compute
    n=rn(); t=R.choice([pa.int64(),pa.int32(),pa.float64()]); a=arr(t,n); 
    if t==pa.int64() and R.random()<.7: a=pa.array([None if x.as_py() is None else (x.as_py()%2001-1000) for x in a],t)
    if t==pa.float64(): a=pa.array([None if x.as_py() is None else R.choice([0.5,-1.25,3.0,float('nan'),float('inf'),R.randrange(100)*1.0][:R.choice([3,3,6])]) for x in a],t)
    k=pa.array([None if R.random()<.1 else R.randrange(-5,5) for _ in range(n)],pa.int64()); b=pa.record_batch([a,k],['a','k']); off=R.randrange(n+1); l=R.randrange(n-off+1); th=R.randrange(-5,5)
    al=a.slice(off,l).to_pylist(); kl=k.slice(off,l).to_pylist(); nn=[x for x in al if x is not None]; ex=None
    I64=lambda x:-2**63<=x<2**63
    so=lambda x:'Option.None' if x is None else 'Option.Some { value: %s }'%x
    mk=lambda f:''.join('N' if x is None else '01'[f(x)] for x in al)
    if t==pa.int64():
        S=sum(nn); e=[(so(S) if nn else so(None)) if I64(S) else so((S+2**63)%2**64-2**63),so(min(nn) if nn else None),so(max(nn) if nn else None),mk(lambda x:x>th),mk(lambda x:x>=th),mk(lambda x:x<th),mk(lambda x:x==th)]
        q=[x for x,y in zip(al,kl) if x is not None and y is not None and y>th]; e.append((sum(q),len(q))); aux=struct.pack('<QQq',off,l,th); kd=0
    elif t==pa.int32(): S=sum(nn); e=[so(S) if nn else so(None),so((S+2**31)%2**32-2**31) if nn else so(None)]; aux=struct.pack('<QQq',off,l,0);kd=1
    else: e=[sum(nn) if nn else None,mk(lambda x:x>1.0)]; aux=struct.pack('<QQd',off,l,1.0);kd=2
    def f(st,o,e=e,kd=kd):
        g=o.decode().split('\n')[:-1]; 
        if st: return False
        if kd==2:
            v=None if 'None' in g[0] else float(g[0].split('value: ')[1].strip(' }').replace('Infinity','inf')); 
            return g[1]==e[1] and (v==e[0] or (v is not None and e[0] is not None and (math.isnan(v) and math.isnan(e[0]) or abs(v-e[0])<1e-6)))
        if kd==0 and len(g)==8: 
            if e[7][0] is not None and I64(e[7][0]) and str(e[7]).replace(' ','')!=g[7].replace(' ',''): return False
            return g[:7]==e[:7]
        return g==e
    add('comp%d'%kd,(23,0,kd,aux,wr(b.schema,[b],0)),f,(al[:20],e))
bad=collections.Counter();tot=collections.Counter();rej=collections.Counter()
for i in range(0,len(cs),400):
    for c,f,n,z,(st,o) in zip(cs[i:],fs[i:],nms[i:],info[i:],call(cs[i:i+400],'pr_col')):
        tot[n]+=1; rej[n,o if st else 0]+=st!=0
        try: ok=f(st,o)
        except Exception as x: ok=False; o=repr(x).encode()[:300]+o[:60]
        if not ok:
            bad[n]+=1
            if bad[n]<=5: 
                fn=L+f'col_{n}_{seed}_{bad[n]}'; open(fn,'wb').write(struct.pack('<BIIII',*c[:3],len(c[3]),len(c[4]))+c[3]+c[4]); print('##',n,st,o[:250],len(c[4]),z)
print(tot,'\nREJ',rej,'\nBAD',bad)
