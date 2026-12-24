import random,subprocess,sys,os
import numpy as np
from pyroaring import BitMap,BitMap64
L='/home/a3090/blood-r13/lanes/structures/'
rnd=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
ops=[];exp=[]
def run(ops):
    p=subprocess.run([L+'pr_bitmap'],input='\n'.join(ops).encode()+b'\n',capture_output=True)
    return p.returncode,p.stdout.decode().split('\n'),p.stderr[-500:]
def e(o,x=''): ops.append(o); exp.append(x)
def b(x): return '1' if x else '0'
def opt(f):
    try: return str(f())
    except Exception: return '-'
CH=[0,1,2,5,6,65534,65535]
def lo():
    c=rnd.random()
    if c<.3: return rnd.choice([0,1,63,64,65,4095,4096,4097,32767,32768,65471,65472,65534,65535])
    if c<.6: return rnd.randrange(300)
    return rnd.randrange(65536)
def val(): return rnd.choice(CH)*65536+lo()
def rng(mx=1<<32):
    a=val(); 
    c=rnd.random()
    if c<.4: z=a+rnd.randrange(0,200)
    elif c<.8: z=a+rnd.randrange(0,70000)
    elif c<.9: z=(a//65536)*65536+65536*rnd.randrange(1,4)
    else: z=a+rnd.randrange(0,3*65536)
    return min(a,mx),min(z,mx)
def mixs(bm,big=False):
    a=np.array(bm.to_array(),dtype=np.uint64) if len(bm) else np.zeros(0,np.uint64)
    i=np.arange(1,len(a)+1,dtype=np.uint64)
    return int(((a+np.uint64(1))*i).sum(dtype=np.uint64)) if len(a) else 0
def bulk():
    c=rnd.random(); ch=rnd.choice(CH)*65536
    n=rnd.choice([1,2,10,100,4000,4096,4097,5000])
    if c<.3: s=[ch+rnd.randrange(65536) for _ in range(n)]
    elif c<.6:
        st=rnd.choice([1,2,3,7,13]); o=rnd.randrange(1000); s=[ch+(o+i*st)%65536 for i in range(n)]
    elif c<.8:
        s=[]
        for _ in range(rnd.choice([1,3,50,300,2050])):
            x=rnd.randrange(65536); s+= [ch+min(65535,x+j) for j in range(rnd.randrange(1,6))]
    else: s=[val() for _ in range(rnd.choice([1,50,500]))]
    return s
R=[BitMap() for _ in range(3)];D=[BitMap() for _ in range(3)];Q=[BitMap64() for _ in range(3)]
chk=[]
def q64():
    h=rnd.choice([0,1,2,0x7fffffff,0x80000000,0xffffffff]); return h<<32|val()
for case in range(N):
    fam=rnd.choice('rrrdq'); k=rnd.randrange(3); a=rnd.randrange(3); t=rnd.randrange(3)
    if rnd.random()<.03:
        e(f'new {k}'); R[k]=BitMap();D[k]=BitMap();Q[k]=BitMap64()
    if fam=='r':
        o=rnd.choice('ri rr rm rs ro rir rrr rfr rfrom ropt runopt rq rq rq rc rc rb rb ru rn rd rx ruw rnw rdw rxw rum rnm re re rtd bnd'.split())
        if o in('ri','rr'):
            x=val(); 
            if len(R[k]) and rnd.random()<.4: x=R[k][rnd.randrange(len(R[k]))]
            w=x in R[k]
            if o=='ri': e(f'ri {k} {x}',b(not w)); R[k].add(x)
            else: e(f'rr {k} {x}',b(w)); R[k].discard(x)
        elif o in('rm','rs','ro'):
            xs=bulk(); 
            if o=='ro': xs.sort()
            e(f'{o} {k} '+' '.join(map(str,xs)))
            if o=='rm': R[k]|=BitMap(xs)
            else: R[k]=BitMap(xs)
        elif o in('rir','rrr','rfr','rfrom','bnd'):
            x,y=rng()
            if o=='bnd':
                # flip near boundaries of existing
                o=rnd.choice(['rir','rrr','rfr'])
                if len(R[k]): x=R[k][rnd.randrange(len(R[k]))]; y=min(1<<32,x+rnd.randrange(1,5000))
            if o=='rfrom': e(f'rfrom {k} {x} {y}','ok'); R[k]=BitMap(range(x,y))
            else:
                e(f'{o} {k} {x} {y}')
                if x<y:
                    if o=='rir': R[k].add_range(x,y)
                    elif o=='rrr': R[k].remove_range(x,y)
                    else: R[k]=R[k]^BitMap(range(x,y))
        elif o=='ropt': e(f'ropt {k}')
        elif o=='runopt': e(f'runopt {k}')
        elif o=='rq':
            x=val(); n=len(R[k]); s=rnd.choice([0,1,max(0,n-1),n,rnd.randrange(n+1)])
            B=R[k]; e(f'rq {k} {x} {s}',' '.join([b(x in B),str(B.rank(x)),opt(lambda:B.next_set_bit(x)),str(B[s]) if s<n else '-',opt(B.min),opt(B.max),str(n),b(n==0)]))
        elif o=='rc':
            x,y=rng(); B=R[k]
            c=B.range_cardinality(x,y) if x<y else 0
            e(f'rc {k} {x} {y}',f'{c} {b(c==max(0,y-x))}')
        elif o=='rb':
            X=R[k];Y=R[a]; e(f'rb {k} {a}',' '.join(map(str,[len(X|Y),len(X&Y),len(X-Y),len(X^Y),b(not len(X&Y)),b(X<=Y),b(X>=Y),b(X==Y)])))
        elif o in('ru','rn','rd','rx'):
            e(f'{o} {k} {a} {t}'); X=R[k];Y=R[a]; R[t]={'ru':X|Y,'rn':X&Y,'rd':X-Y,'rx':X^Y}[o]
        elif o in('ruw','rnw','rdw','rxw'):
            e(f'{o} {k} {a}'); X=R[k];Y=R[a]; R[k]={'ruw':X|Y,'rnw':X&Y,'rdw':X-Y,'rxw':X^Y}[o]
        elif o=='rum': e(f'rum {k}'); R[k]=R[0]|R[1]|R[2]
        elif o=='rnm': e(f'rnm {k}'); R[k]=R[0]&R[1]&R[2]
        elif o=='re': e(f're {k}',('RE',BitMap(R[k]),mixs(R[k])))
        elif o=='rtd':
            if len(R[k]) and R[k].max()>=1<<30: e(f'rtd {k}','err')
            else: e(f'rtd {k}','1'); D[k]=BitMap(R[k])
    elif fam=='d':
        M=1<<30
        o=rnd.choice('di dr dt dir drr dfr dfrom dq dq dc db du dn dd dx de'.split())
        def dv(): 
            return rnd.randrange(4)*65536+lo()
        def dr2():
            x=dv(); return x,x+rnd.choice([0,1,63,64,65,128,rnd.randrange(300),rnd.randrange(70000)])
        if o in('di','dr','dt'):
            x=dv(); 
            if rnd.random()<.05: x=rnd.choice([M,M+1,2**64-1])
            w=x<M and x in D[k]
            if o=='di': r=x<M and not w
            elif o=='dr': r=w
            else: r=x<M and not w
            e(f'{o} {k} {x}',b(r))
            if x<M:
                if o=='di': D[k].add(x)
                elif o=='dr': D[k].discard(x)
                else: D[k]=D[k]^BitMap([x])
        elif o in('dir','drr','dfr','dfrom'):
            x,y=dr2()
            if o!='dfrom' and rnd.random()<.1: y=rnd.choice([0,x]) 
            if o=='drr' and rnd.random()<.2: y=rnd.choice([M,2**64-1,2**40])
            if o=='dfrom': e(f'dfrom {k} {x} {y}','ok'); D[k]=BitMap(range(x,y))
            else:
                e(f'{o} {k} {x} {y}'); y=min(y,M)
                if x<y:
                    if o=='dir': D[k].add_range(x,y)
                    elif o=='drr': D[k].remove_range(x,y)
                    else: D[k]=D[k]^BitMap(range(x,y))
        elif o=='dq':
            x=dv(); 
            if rnd.random()<.1: x=rnd.choice([M-1,M,2**32,2**63,2**64-1])
            B=D[k];n=len(B); s=rnd.choice([0,1,max(0,n-1),n,rnd.randrange(n+1),2**64-1]); xx=min(x,2**32-1)
            e(f'dq {k} {x} {s}',' '.join([b(xx in B),str(B.rank(xx)),opt(lambda:B.next_set_bit(xx)),str(B[s]) if s<n else '-',opt(B.min),opt(B.max),str(n),b(n==0)]))
        elif o=='dc':
            x,y=dr2()
            if rnd.random()<.1: y=rnd.choice([2**64-1,M,M+1,0])
            B=D[k]; c=B.range_cardinality(x,min(y,2**32)) if x<y else 0
            e(f'dc {k} {x} {y}',f'{c} {b(c==max(0,y-x))}')
        elif o=='db':
            X=D[k];Y=D[a]; e(f'db {k} {a}',' '.join(map(str,[len(X|Y),len(X&Y),len(X-Y),len(X^Y),b(not len(X&Y)),b(X<=Y),b(X>=Y),b(X==Y)])))
        elif o in('du','dn','dd','dx'):
            e(f'{o} {k} {a} {t}'); X=D[k];Y=D[a]; D[t]={'du':X|Y,'dn':X&Y,'dd':X-Y,'dx':X^Y}[o]
        elif o=='de': e(f'de {k}',('DE',BitMap(D[k]),mixs(D[k])))
    else:
        o=rnd.choice('qi qi qi qr qr qo qopt qq qq qu qn qd qx qe'.split())
        B=Q[k];n=len(B)
        if o in('qi','qr'):
            x=q64()
            if n and rnd.random()<.4: x=B[rnd.randrange(n)]
            w=x in B; e(f'{o} {k} {x}',b(w if o=='qr' else not w))
            (B.discard if o=='qr' else B.add)(x)
        elif o=='qo':
            xs=sorted((rnd.choice([0,1,2,2**31,2**32-1])<<32)|y for y in bulk()+bulk()); e(f'qo {k} '+' '.join(map(str,xs))); Q[k]=BitMap64(xs)
        elif o=='qopt': e(f'qopt {k}')
        elif o=='qq':
            x=q64(); s=rnd.choice([0,1,max(0,n-1),n,rnd.randrange(n+1),2**64-1])
            e(f'qq {k} {x} {s}',' '.join([b(x in B),str(B.rank(x)),str(B[s]) if s<n else '-',opt(B.min),opt(B.max),str(n),b(n==0)]))
        elif o in('qu','qn','qd','qx'):
            e(f'{o} {k} {a} {t}'); X=Q[k];Y=Q[a]; Q[t]={'qu':X|Y,'qn':X&Y,'qd':X-Y,'qx':X^Y}[o]
        elif o=='qe': e(f'qe {k}',('QE',BitMap64(B),mixs(B)))
rc,out,err=run(ops)
bad=0
optstate={}
sz=0
for i,(o,x) in enumerate(zip(ops,exp)):
    if i>=len(out)-1: print('DIED at',i,o[:200],rc,err); bad+=1; break
    g=out[i]
    if isinstance(x,tuple):
        kind,B,m=x; p=g.split(' ')
        by=bytes.fromhex(p[1])
        ok=p[0]=='1' and int(p[2])==m
        if kind=='RE':
            C=BitMap.deserialize(by); ok=ok and C==B and p[3]=='1'
            if ok and i and ops[i-1]==o.replace('re','ropt'):
                Z=BitMap(B); Z.run_optimize(); sz+=1
                if Z.serialize()!=by: print('NOTE size/bytes differ after run_optimize',i,len(by),len(Z.serialize()))
        elif kind=='QE': ok=ok and BitMap64.deserialize(by)==B
        else:
            import struct
            w=np.frombuffer(by[16:],dtype=np.uint8); 
            bits=np.nonzero(np.unpackbits(w,bitorder='little'))[0] if len(w) else []
            ok=ok and p[3]=='11' and BitMap(list(map(int,bits)))==B and by[:8]==struct.pack('<II',0x534e4442,1) and int.from_bytes(by[8:16],'little')*8==len(w)
    else: ok= g==x
    if not ok:
        bad+=1; print('BAD',i,o[:150],'got',g[:150],'exp',str(x)[:150])
        if bad>8: break
print('seed',sys.argv[1],'ops',len(ops),'bad',bad,'optbytes',sz)
