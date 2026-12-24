import sys; seed=int(sys.argv[1]);NN=int(sys.argv[2]); sys.path.insert(0,'/home/a3090/blood-r13/lanes/compress')
from lib import *
import zstandard as Z, pyarrow as pa, pyarrow.ipc as ipc, io, re, collections, zipfile
R=random.Random(seed)
def fields(o):
    r=[];a=0
    while a<len(o): n=struct.unpack_from('<I',o,a)[0]; r.append(o[a+4:a+4+n]); a+=4+n
    return r
B=collections.Counter();T=collections.Counter()
def bad(k,*x):
    B[k]+=1
    if B[k]<4: print('##',k,*x)
cs=[];ck=[]
def add(n,c,f): cs.append(c); ck.append((n,f))
gb=lambda d,i:d[i>>3]>>(i&7)&1
def pk(l): 
    b=bytearray((len(l)+7)//8)
    for i,x in enumerate(l): b[i>>3]|=x<<(i&7)
    return bytes(b)
def ub(b,n): return [gb(b,i) for i in range(n)]
for _ in range(NN):
    d=gen(R,3000); c=Z.ZstdCompressor(level=R.randrange(1,20),write_checksum=R.random()<.5,write_content_size=R.random()<.6).compress(d); 
    p=Z.get_frame_parameters(c)
    def f(s,o,p=p,c=c):
        t=o.decode(); g=lambda k:re.search(k+r': ([^,}]*(\{[^}]*\})?)',t).group(1)
        cs_=None if p.content_size==2**64-1 else p.content_size
        assert s==0 and int(g('window'))==p.window_size and int(g('dict_id'))==p.dict_id and (g('has_checksum')=='true')==p.has_checksum,(t,p.window_size)
        assert ('None' in g('content_size')) if cs_ is None else str(cs_) in g('content_size'),(t,cs_)
        return True
    add('insp',(2,0,0,b'',c),f); add('scan',(1,0,0,b'',c+b'xx'),lambda s,o,c=c:s==0 and int(o.split()[-1])==len(c))
    # bits
    d=R.choice([R.randbytes(R.randrange(1,200)),b'\xff'*R.randrange(1,100),bytes(R.randrange(1,100))]); nb=len(d)*8; off=R.randrange(nb+1) if R.random()<.7 else R.randrange(9)%nb; ln=R.randrange(nb-off+1); o2=R.randrange(ln+1); l2=R.randrange(ln-o2+1); o3=R.randrange(nb-l2+1)
    A=ub(d,nb); a=A[off:off+ln]; b=a[o2:o2+l2]; q=[x&y for x,y in zip(b,A[o3:o3+l2])]
    def f(s,o,a=a,b=b,q=q):
        g=fields(o); assert s==0,o
        assert int(g[0])==sum(a),'csb'; assert ub(g[1],len(a))==a and len(g[1])==(len(a)+7)//8,'copy'; assert g[1]==pk(a),'copypad'
        assert int(g[2])==len(a)-sum(a); assert int(g[3])==len(b)-sum(b)==int(g[7]); 
        if sum(b)<len(b) : assert ub(g[4],len(b))==b,'ipc'
        elif g[4]: assert ub(g[4],len(b))==b,'ipc2'
        assert int(g[5])==len(q)-sum(q),'and'; 
        if g[6] or sum(q)<len(q): assert ub(g[6],len(q))==q,'and2'
        return True
    add('bits',(3,0,0,struct.pack('<5Q',off,ln,o2,l2,o3),d),f)
    e=[(R.randrange(256) if R.random()<.5 else R.randrange(9),R.randrange(4)) for _ in range(R.randrange(12))]
    x=[];y=[]
    for n,k in e:
        x+=[1 if k==1 else 0]*n if k<2 else [k-2]; y+=[k]*n if k<2 else [k-2]
    def f(s,o,x=x,y=y):
        g=fields(o); assert g[0]==b'%d %d'%(len(x),sum(x)),g[0]; assert ub(g[1],len(x))==x,'bits'; assert g[2]==b'%d %d'%(len(y),len(y)-sum(y)),'n'
        assert (not g[3] and all(y)) or ub(g[3],len(y))==y,'nulls'; return True
    add('bitb',(4,0,0,b'',b''.join(bytes(z) for z in e)),f)
    v=[None if R.random()<.2 else R.choice(['','a','ab','needle','needle2','x'*33,'needl\u00e9']) for _ in range(R.randrange(100))]
    if R.random()<.4: v=['needle' if z is None else z for z in v]
    a=pa.array(v,R.choice([pa.string(),pa.large_string()])); f_=io.BytesIO(); rb=pa.record_batch([a],['a']); w=ipc.new_stream(f_,rb.schema); w.write_batch(rb); w.close(); off=R.randrange(len(v)+1); ln=R.randrange(len(v)-off+1); nd=R.choice(['','a','needle','x'*33]); z=[t for t in v[off:off+ln] if t is not None]
    add('strscan',(5,off,ln,nd.encode(),f_.getvalue()),lambda s,o,z=z,nd=nd:s==0 and o==b'%d %d'%(z.count(nd),sum(len(t.encode()) for t in z)))
    # builders
    rows=[];s_=b''
    for _ in range(R.randrange(40)):
        k=R.choice([0,1,1,2,9,100]); q=R.randrange(-2**62,2**62); s_+=struct.pack('<Bq',k,q); by=struct.pack('<q',q); w_=struct.unpack('<i',by[:4])[0]; fl=by
        if k==0: rows.append([None]*9)
        elif k==1: rows.append([q,w_,fl,str(q),str(w_),by[0]>100,by[0],by[0]&127,by[:3]])
        else: rows+=[[q,w_,fl,str(w_),'',True,7,-7,b'abc']]*k
    def f(s,o,rows=rows):
        assert s==0,o; r=ipc.open_stream(io.BytesIO(o)).read_next_batch(); r.validate(full=True)
        for j,c in enumerate(r.columns):
            g=c.to_pylist(); 
            if j==2: g=[None if t is None else struct.pack('<d',t) for t in g]
            e=[t[j] for t in rows]
            assert g==e or (j==2 and all((a is None)==(b is None) and (a==b or struct.unpack('<d',a)[0]!=struct.unpack('<d',a)[0]) for a,b in zip(g,e))),j
        return True
    add('build',(6,0,0,b'',s_),f)
for i in range(0,len(cs),500):
    for c,(n,f),(s,o) in zip(cs[i:],ck[i:],call(cs[i:i+500],'pr_misc')):
        T[n]+=1
        try: ok=f(s,o)
        except Exception as e: ok=False; bad(n,repr(e)[:300],s,c[:4]); continue
        if not ok: bad(n,s,o[:200],c[:3])
# zip long op sequences
for _ in range(8):
    m={};ops=b''
    for _ in range(4000):
        n='k%d'%R.randrange(R.choice([30,3000])); k=R.choice([0,1,2,2]); d=R.randbytes(R.randrange(4)) if k<2 else b''
        if k==2: m.pop(n,None)
        else: m[n]=d
        ops+=struct.pack('<BII',k,len(n),len(d))+n.encode()+d
    s,o=call([(3,0,0,b'',ops)],'pr_arch')[0]; z=zipfile.ZipFile(io.BytesIO(o)); T['zipops']+=1
    if [(i.filename,z.read(i)) for i in z.infolist()]!=list(m.items()): bad('zipops',0)
print(seed,dict(T),'BAD',dict(B))
