import random,sys,struct,json,cbor2,numpy as np
from h import *
random.seed(int(sys.argv[1])); N=int(sys.argv[2])
class Bad(Exception): pass
def hd(m,n):
    if n<24: return bytes([m<<5|n])
    for a,l in((24,1),(25,2),(26,4),(27,8)):
        if n<256**l: return bytes([m<<5|a])+n.to_bytes(l,'big')
def pref(f):
    if f!=f: return b'\xf9\x7e\x00'
    with np.errstate(all='ignore'):
        h=np.float16(f)
        if float(h)==f: return b'\xf9'+struct.pack('>e',f)
        g=np.float32(f)
        if float(g)==f: return b'\xfa'+struct.pack('>f',f)
    return b'\xfb'+struct.pack('>d',f)
# parse → node dict: enc(preferred) doc(keep width) det ; flags
class F: pass
def parse(b,p,fl,dp=0):
    if dp>fl.maxd: fl.maxd=dp
    if dp>300: raise Bad
    if p>=len(b): raise Bad
    ib=b[p]; m=ib>>5; ai=ib&31; s=p; p+=1; ind=False
    if ai<24: n=ai
    elif ai<28:
        l=1<<(ai-24)
        if p+l>len(b): raise Bad
        n=int.from_bytes(b[p:p+l],'big'); p+=l
        if m<7 and len(hd(m,n))!=1+l: fl.canon=False
    elif ai==31 and m in(2,3,4,5): ind=True; fl.indef=True
    else: raise Bad
    if m==0 or m==1: e=hd(m,n); return p,e,e,e
    if m in(2,3):
        if ind:
            v=b''
            fl.maxd=max(fl.maxd,dp+1)
            while True:
                if p>=len(b): raise Bad
                if b[p]==0xff: p+=1; break
                if b[p]>>5!=m or b[p]&31==31: raise Bad
                q=parse(b,p,fl,dp+1)[0]
                # payload
                a=b[p]&31; hl=1 if a<24 else 1+(1<<(a-24)); v+=b[p+hl:q]; p=q
        else:
            if p+n>len(b): raise Bad
            v=b[p:p+n]; p+=n
            if m==3:
                try: v.decode()
                except UnicodeDecodeError: raise Bad
        e=hd(m,len(v))+v; return p,e,e,e
    if m in(4,5):
        its=[]; 
        if m==5: spans=[]
        i=0
        while True:
            if ind:
                if p>=len(b): raise Bad
                if b[p]==0xff:
                    if m==5 and i%2: raise Bad
                    p+=1; break
            elif i>=n*(m-3): break
            q,*r=parse(b,p,fl,dp+1)
            if m==5 and i%2==0: spans.append(b[p:q])
            its.append(r); p=q; i+=1
        c=i//(m-3)
        E=[hd(m,c)+b''.join(x[k] for x in its) for k in(0,1)]
        if m==4: D=hd(m,c)+b''.join(x[2] for x in its) if all(x[2] is not None for x in its) else None
        else:
            ks=[x[2] for x in its[::2]]
            for a,c2 in zip(spans,spans[1:]):
                if not a<c2: fl.sorted=False
            if None in ks or any(x[2] is None for x in its): D=None; 
            else:
                if len(set(ks))!=len(ks): D=None
                else: D=hd(m,c)+b''.join(k+v for k,v in sorted(zip(ks,[x[2] for x in its[1::2]])))
            # semantic duplicates
            ck=[x[3] for x in its[::2]]
            if len(set(ck))!=len(ck): fl.dup=True
        C=hd(m,c)+b''.join(x[3] for x in its) if m==4 else hd(m,c)+b''.join(k+v for k,v in sorted(zip([x[3] for x in its[::2]],[x[3] for x in its[1::2]])))
        return p,E[0],E[1],D,C
    if m==6:
        q,*r=parse(b,p,fl,dp+1); h=hd(6,n)
        return (q,)+tuple(None if x is None else h+x for x in r)
    if ai<24: e=bytes([ib]); return p,e,e,e,e
    if ai==24:
        if n<32: raise Bad
        e=bytes([0xf8,n]); return p,e,e,e,e
    raw=b[s:p]; f=struct.unpack('>'+' efd'[ai-24],raw[1:])[0]; e=pref(f)
    if raw!=e: fl.canon=False
    return p,e,raw,e,e
_p=parse
def parse(b,p,fl,dp=0):
    r=_p(b,p,fl,dp); return r if len(r)==5 else r+(r[3],)
def ref(b):
    fl=F(); fl.canon=True; fl.indef=False; fl.sorted=True; fl.dup=False; fl.maxd=0
    try: r=parse(b,0,fl)
    except Bad: return None,fl
    return r,fl
W=[0,1,23,24,25,255,256,65535,65536,2**32-1,2**32,2**63-1,2**63,2**64-1]
def H(m,n):
    k=random.random()
    if k<.85: return hd(m,n)
    o=[(24,1),(25,2),(26,4),(27,8)]; o=[x for x in o if n<256**x[1]]; a,l=random.choice(o)
    return bytes([m<<5|a])+n.to_bytes(l,'big')
def g(d):
    r=random.random()
    if d<=0 or r<.5:
        k=random.randrange(8)
        if k<2: return H(k,random.choice(W+[random.randrange(30),random.getrandbits(random.randint(1,64))]))
        if k==2 or k==3:
            def ch():
                v=random.choice([b'',b'a',b'ab',b'z'*random.randint(0,40),'é😀'.encode()*random.randint(1,4),b'a'*random.choice([23,24,255,256])]) 
                if k==2: v+=bytes([random.randrange(256)])
                return H(k,len(v))+v
            if random.random()<.75: return ch()
            return bytes([k<<5|31])+b''.join(ch() for _ in range(random.randint(0,3)))+b'\xff'
        if k==4: return random.choice([b'\xf4',b'\xf5',b'\xf6',b'\xf7',b'\xe0',b'\xf3',b'\xf8\x20',b'\xf8\xff',b'\xf8\x18' if random.random()<.1 else b'\xe5'])
        w=random.choice('efd'); L={'e':2,'f':4,'d':8}[w]
        if random.random()<.5: v=random.getrandbits(8*L).to_bytes(L,'big')
        else:
            x=random.choice([0.0,-0.0,1.0,1.5,65504.0,65520.0,5.960464477539063e-08,2.98e-8,6.1e-5,float('inf'),float('-inf'),float('nan'),1e-45,3.4028234663852886e38,random.randint(0,2048)*2.0**random.randint(-24,5),1.1])
            try: v=struct.pack('>'+w,x)
            except OverflowError: v=struct.pack('>'+w,1.0)
        return bytes([{'e':0xf9,'f':0xfa,'d':0xfb}[w]])+v
    n=random.randint(0,4) if random.random()<.95 else random.randint(20,60)
    if n>5: d=0
    if r<.68:
        b=b''.join(g(d-1) for _ in range(n)); return H(4,n)+b if random.random()<.75 else b'\x9f'+b+b'\xff'
    if r<.92:
        it=[(g(0) if random.random()<.8 else g(d-1),g(d-1)) for _ in range(n)]
        if random.random()<.6:
            it=[(random.choice([hd(0,random.randrange(5)),b'\x61'+bytes([97+random.randrange(4)]),b'\x18\x01',b'\x7f\x61a\xff',b'\xf9\x3c\x00',b'\xfa\x3f\x80\x00\x00',hd(0,random.randrange(5)),k]),v) for k,v in it]
        if random.random()<.6: it.sort()
        b=b''.join(k+v for k,v in it); return H(5,n)+b if random.random()<.75 else b'\xbf'+b+b'\xff'
    return H(6,random.choice(W))+g(d-1)
def mut(b):
    b=bytearray(b)
    for _ in range(random.randint(1,3)):
        i=random.randint(0,len(b)); k=random.random()
        if k<.3: b[i:i]=bytes([random.randrange(256)])
        elif k<.55: del b[i:i+random.randint(1,3)]
        elif b: b[i%len(b)]=random.choice([random.randrange(256),b[i%len(b)]^(1<<random.randrange(8)),0xff,0x9f,0xbf,0x5f,0x7f])
    return bytes(b)
cs=[bytes.fromhex(x['hex']) for x in json.load(open(B+'corpus/test-vectors-master/appendix_a.json'))]
for _ in range(N):
    r=random.random(); x=g(random.randint(0,4))
    cs.append(x if r<.65 else mut(x) if r<.95 else random.randbytes(random.randint(0,12)))
R=[ref(b) for b in cs]
print(len(cs),'wellformed',sum(r is not None for r,_ in R))
def cmp(m,n,want,name=None):
    out=run([(m,n,b) for b in cs]); bad=0
    for b,(r,fl),o in zip(cs,R,out):
        if o is None or fl.maxd>55: continue
        w=want(b,r,fl)
        g=(w is False and o.startswith(b'ERR')) or (w is not False and o==w)
        if not g:
            bad+=1
            if bad<6: print(m,n,b.hex()[:200],'want',w.hex()[:100] if w else w,'got',(o if o.startswith(b'ERR') else o.hex())[:100])
    print(m,n,'bad',bad); return out
full=lambda b,r:r is not None and r[0]==len(b)
cmp('cv',0,lambda b,r,f:full(b,r) and r[1]); cmp('cd',0,lambda b,r,f:full(b,r) and r[2])
cmp('cD',0,lambda b,r,f:full(b,r) and r[3] is not None and r[3]); cmp('cV',0,lambda b,r,f:full(b,r) and r[3] is not None and r[3])
def pol(n):
    def w(b,r,f):
        if r is None or (r[0]!=len(b) and not n&16): return False
        if n&1 and f.indef or n&2 and not f.canon or n&4 and not f.sorted or n&8 and f.dup: return False
        return True
    return w
def okk(n): 
    p=pol(n); return lambda b,r,f: b'ok' if p(b,r,f) else False
for n in range(32):
    cmp('ck',n,okk(n))
for n in (0,4,8,15,16): cmp('cj',n,okk(n)); cmp('cd',n,(lambda p:lambda b,r,f:r[2] if p(b,r,f) else False)(pol(n)))
# streams
for n in (0,4,8,12,15):
    pull=run([('cp',0,b) for b in cs]); 
    for ch in (1,3,1000):
        out=run([('cs',ch*100+n,b) for b in cs]); bad=0
        p=pol(n)
        for b,(r,fl),o,q in zip(cs,R,out,pull):
            if fl.maxd>55 or len(b)==0: continue
            a=b'ERR' not in o; w=p(b,r,fl)
            if a!=w or (w and o!=q): bad+=1; bad<5 and print('cs',n,ch,b.hex()[:200],w,o[-80:],q[-80:])
        print('cs',n,ch,'bad',bad)
# cbor2 sanity
c=0
for b,(r,fl) in zip(cs[:20000],R):
    if full(b,r) and fl.maxd<50:
        try: a=cbor2.loads(r[1]); 
        except Exception: continue
        c+=1
print('cbor2 decoded',c)
