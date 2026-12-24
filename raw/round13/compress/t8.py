import sys; sys.path.insert(0,'/home/a3090/blood-r13/lanes/compress')
from lib import *
import pyarrow as pa, pyarrow.parquet as pq, io, collections, math, re
seed=int(sys.argv[1]);N=int(sys.argv[2]);R=random.Random(seed)
IT=[pa.int8(),pa.int16(),pa.int32(),pa.int64(),pa.uint8(),pa.uint16(),pa.uint32(),pa.uint64(),pa.date32(),pa.timestamp('us'),pa.time32('ms')]
def col(t,n):
    nul=R.choice([0,0,.05,.5,.95,1]); sh=R.randrange(7)
    def val():
        if pa.types.is_floating(t): return R.choice([0.0,-0.0,1.5,-2.5,R.random(),float('inf'),-float('inf')]+([float('nan')]*2 if nanok else []))
        if pa.types.is_string(t): return R.choice(['','a','ab','b','é','zz'*R.randrange(30)]) if sh<4 else str(R.randrange(10**6))
        if pa.types.is_binary(t): return R.choice([b'',b'\0',b'\xff',b'\x7f',b'\x80',R.randbytes(R.randrange(30))]) if sh<4 else R.randbytes(9)
        w=t.bit_width; s=not pa.types.is_unsigned_integer(t); lo,hi=(-(1<<w-1),(1<<w-1)-1) if s else (0,(1<<w)-1)
        if sh==0: return R.choice([lo,hi,0,1])
        if sh==1: return R.randrange(lo,hi+1)
        if sh==2: return R.randrange(0,100)
        if sh==3: return max(lo,min(hi,R.randrange(-3,4)))
        if sh==4: return R.randrange(lo//2,lo//2+99) if s else R.randrange(hi-50,hi+1)
        if sh==5: cnt[0]+=R.randrange(3); return cnt[0]%(hi+1)
        return const
    nanok=R.random()<.3; cnt=[0]; const=R.randrange(0,100)
    v=[None if R.random()<nul else val() for _ in range(n)]
    if R.random()<.3: # runs
        i=0
        while i<n: l=R.randrange(1,40); v[i:i+l]=[v[i]]*len(v[i:i+l]); i+=l
    if pa.types.is_integer(t) or pa.types.is_floating(t) or t in(pa.string(),pa.binary()): return v,pa.array(v,t)
    it=pa.int32() if t.bit_width==32 else pa.int64(); return v,pa.array(v,it).cast(t)
cs=[];fs=[];nms=[];inf=[]
def add(n,c,f,i): cs.append(c);fs.append(f);nms.append(n);inf.append(i)
OPS=[lambda a,b:a==b,lambda a,b:a!=b,lambda a,b:a<b,lambda a,b:a<=b,lambda a,b:a>b,lambda a,b:a>=b]
def dec(x):
    return re.sub(rb'x','',x)
for i in range(N):
    n=R.choice([0,1,7,8,9,64,R.randrange(300),R.randrange(5000),R.randrange(30000)]) ; k=R.randrange(1,5)
    T=[R.choice(IT*2+[pa.float64()]*5+[pa.string()]*3+[pa.binary()]*3) for _ in range(k)]
    if R.random()<.2: T.append(pa.bool_()) 
    data=[]; arrs=[]; fl=[]
    for j,t in enumerate(T):
        if t==pa.bool_(): v=[R.random()<.5 for _ in range(n)]; a=pa.array(v,t)
        else: v,a=col(t,n)
        data.append(v); arrs.append(a); fl.append(pa.field('c%d'%j,t,nullable=None in v or R.random()<.5))
    tb=pa.Table.from_arrays(arrs,schema=pa.schema(fl))
    dic=R.choice([True,False,['c0']]); kw=dict(version=R.choice(['1.0','2.4','2.6']),data_page_version=R.choice(['1.0','2.0']),compression=R.choice(['none','snappy','zstd','gzip']),use_dictionary=dic,write_statistics=R.random()<.8,data_page_size=R.choice([64,1000,10000,1<<20]),dictionary_pagesize_limit=R.choice([64,1000,1<<20]),row_group_size=R.choice([1,50,1000,1<<20]) if n<2000 else R.choice([999,1<<20]),write_batch_size=R.choice([1,17,1024]),write_page_index=R.random()<.2,write_page_checksum=R.random()<.2,store_schema=R.random()<.5)
    if dic is False and R.random()<.6: kw['column_encoding']={'c%d'%j:'DELTA_BINARY_PACKED' if pa.types.is_integer(t) or t in(pa.date32(),pa.timestamp('us'),pa.time32('ms')) else 'PLAIN' for j,t in enumerate(T) if t!=pa.bool_()}
    f=io.BytesIO(); 
    if n==0: kw['row_group_size']=100
    pq.write_table(tb,f,**kw); raw=f.getvalue()
    for j,t in enumerate(T):
        if t==pa.bool_(): continue
        v=data[j]; nn=[x for x in v if x is not None]
        isint=not(pa.types.is_floating(t) or t in(pa.string(),pa.binary()))
        def chk(st,o,nn=nn,nu=len(v)-len(nn),isint=isint,t=t):
            if st: return False
            L3=o.split(b'\n'); 
            if isint and (L3[0]!=b'%d %d'%(len(nn),nu) or int(L3[1])!=sum(nn)): return 0
            s=o.split(b'\n',2)[2].decode()
            g=lambda k:re.search(r'\b'+k+r': ([^,}\]]*)',s).group(1).strip()
            if int(g('count'))!=len(nn) or int(g('nulls'))!=nu: return 0
            if isint:
                if not nn: return g('has_int')=='false' and g('has_uint')=='false'
                if g('has_int')=='true' and (int(g('min_int')),int(g('max_int')))!=(min(nn),max(nn)): return 0
                if pa.types.is_unsigned_integer(t) and 'has_uint: true' in s: return (int(g('min_uint')),int(g('max_uint')),g('has_uint'))==(min(nn),max(nn),'true') and (g('has_int')=='true')==(max(nn)<2**63)
                return g('has_int')=='true' and (not pa.types.is_unsigned_integer(t) or t==pa.uint32())
            if t==pa.float64():
                fn=[x for x in nn if x==x]
                if not fn: return g('has_float')=='false' or 'nan-only'
                return float(g('min_float').replace('Infinity','inf'))==min(fn) and float(g('max_float').replace('Infinity','inf'))==max(fn)
            b=[x.encode() if isinstance(x,str) else x for x in nn]
            if not b: return g('has_bytes')=='false'
            pb=lambda k:bytes(int(x) for x in re.search(k+r': \[([^\]]*)\]',s).group(1).split(',') if x.strip())
            return pb('min_bytes')==min(b) and pb('max_bytes')==max(b)
        add('stat',(30,j,0,b'',raw),chk,(str(t),fl[j].nullable,kw,n))
    for _ in range(4):
        ps=b'';desc=[];sel=list(range(n))
        for _ in range(R.randrange(0,4)):
            j=R.randrange(k); t=T[j]; v=data[j]; op=R.randrange(6); nn=[x for x in v if x is not None]
            if t==pa.float64(): x=R.choice(nn+[0.0,1.0,-0.0,float('nan'),float('inf')]); pl=struct.pack('<d',x); ty=1
            elif t in(pa.string(),pa.binary()):
                x=R.choice(nn[:50]+[b'',b'm',b'\xff\xff']); x=x.encode() if isinstance(x,str) else x; pl=x; ty=2; v=[y.encode() if isinstance(y,str) else y for y in v]
            else: x=R.choice([y+R.choice([-1,0,0,1]) for y in nn[:50]]+[0,-1,2**63-1,-2**63]); x=max(-2**63,min(2**63-1,x)); pl=struct.pack('<q',x); ty=0
            ps+=struct.pack('<IIII',j,op,ty,len(pl))+pl; desc.append((j,str(t),op,x)); sel=[r for r in sel if v[r] is not None and OPS[op](v[r],x)]
        ij=[j for j in range(k) if T[j]!=pa.float64() and T[j] not in (pa.string(),pa.binary())]; sj=R.choice(ij) if ij and R.random()<.8 else 9999
        exp=[len(sel)]
        if sj<1000: q=[data[sj][r] for r in sel if data[sj][r] is not None]; exp+=[bool(q),sum(q)]
        def ck(st,o,exp=exp):
            g=o.split(b'\n'); return st==0 and int(g[0])==exp[0] and (len(exp)==1 or ((g[1]==b'true')==exp[1] and int(g[2])==exp[2]))
        add('filt',(31,sj,0,ps,raw),ck,(desc,exp,sj,kw,n,[str(x) for x in T]))
bad=collections.Counter();tot=collections.Counter();rej=collections.Counter()
for i in range(0,len(cs),400):
    for c,f,n,z,(st,o) in zip(cs[i:],fs[i:],nms[i:],inf[i:],call(cs[i:i+400],'pr_col')):
        tot[n]+=1; rej[n,o if st else 0]+=st!=0
        try: ok=f(st,o)
        except Exception as x: ok=False; o=repr(x).encode()[:300]+o[:200]
        if ok=='nan-only': rej['nanonly',o.split(b'\n',2)[2][-60:]]+=1
        if not ok:
            bad[n]+=1
            if bad[n]<=5: 
                fn=L+f'pq_{n}_{seed}_{bad[n]}'; open(fn,'wb').write(struct.pack('<BIIII',*c[:3],len(c[3]),len(c[4]))+c[3]+c[4]); print('##',n,st,o[:350],len(c[4]),z)
print(tot,'\nREJ',rej,'\nBAD',bad)
