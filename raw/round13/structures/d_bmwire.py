import random,subprocess,sys,struct
from pyroaring import BitMap,BitMap64
L='/home/a3090/blood-r13/lanes/structures/'
rnd=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
class Bad(Exception): pass
def need(b,p,n):
    if p+n>len(b): raise Bad('trunc')
def dec32(b,p):
    s=p
    need(b,p,4); c=struct.unpack_from('<I',b,p)[0]; p+=4
    runs=None
    if c==12346:
        need(b,p,4); n=struct.unpack_from('<I',b,p)[0]; p+=4
        if n>65536: raise Bad('n')
    elif c&0xffff==12347:
        n=(c>>16)+1; m=(n+7)//8; need(b,p,m); runs=b[p:p+m]; p+=m
        if n%8 and runs[-1]>>(n%8): raise Bad('softbits')
    else: raise Bad('cookie')
    hd=[]
    need(b,p,4*n)
    for i in range(n): hd.append(struct.unpack_from('<HH',b,p)); p+=4
    for i in range(1,n):
        if hd[i][0]<=hd[i-1][0]: raise Bad('keys')
    off=None
    if runs is None or n>=4:
        need(b,p,4*n); off=struct.unpack_from(f'<{n}I',b,p); p+=4*n
    vals=BitMap()
    for i,(k,cm) in enumerate(hd):
        card=cm+1
        if off and off[i]!=p-s: raise Bad('off')
        base=k<<16
        if runs is not None and runs[i//8]>>(i%8)&1:
            need(b,p,2); r=struct.unpack_from('<H',b,p)[0]; p+=2; need(b,p,4*r)
            if r==0: raise Bad('zeroruns')
            last=-2;tot=0
            for j in range(r):
                st,l=struct.unpack_from('<HH',b,p); p+=4
                if st<=last+1 and last>=0: raise Bad('runorder')
                if st+l>65535: raise Bad('runoob')
                last=st+l; tot+=l+1; vals.add_range(base+st,base+st+l+1)
            if tot!=card: raise Bad('runcard')
        elif card>4096:
            need(b,p,8192); x=int.from_bytes(b[p:p+8192],'little'); p+=8192
            if x.bit_count()!=card: raise Bad('bscard')
            import numpy as np
            z=np.nonzero(np.unpackbits(np.frombuffer(b[p-8192:p],dtype=np.uint8),bitorder='little'))[0]
            vals|=BitMap((z+base).astype(np.uint32))
        else:
            need(b,p,2*card); a=struct.unpack_from(f'<{card}H',b,p); p+=2*card
            if any(a[j]<=a[j-1] for j in range(1,card)): raise Bad('arr')
            vals|=BitMap([base+z for z in a])
    return vals,p
def dec64(b):
    need(b,0,8); n=struct.unpack_from('<Q',b,0)[0]; p=8; out=[]; last=-1
    if n>2**32: raise Bad('n')
    r=BitMap64()
    for _ in range(n):
        need(b,p,4); h=struct.unpack_from('<I',b,p)[0]; p+=4
        if h<=last: raise Bad('h')
        last=h; v,p=dec32(b,p)
        if len(v)==0: raise Bad('emptybucket')
        r|=BitMap64([h<<32|x for x in v])
    if p!=len(b): raise Bad('trail')
    return r
def mk():
    B=BitMap()
    for _ in range(rnd.choice([0,1,1,2,3,4,5,9,12])):
        k=rnd.choice([0,1,2,3,7,65535,rnd.randrange(65536)])*65536
        c=rnd.random()
        if c<.5: B|=BitMap([k+rnd.randrange(65536) for _ in range(rnd.choice([1,2,5,30]))])
        elif c<.6: B|=BitMap([k+2*i for i in range(rnd.choice([4095,4096,4097]))])
        else:
            for _ in range(rnd.choice([1,2,4])):
                s=rnd.randrange(65536); B.add_range(k+s,min(k+65536,k+s+rnd.choice([1,3,50,5000,65536])))
    if rnd.random()<.6: B.run_optimize()
    return B
def mut(b):
    b=bytearray(b)
    for _ in range(rnd.choice([1,1,1,2])):
        c=rnd.random()
        if not b: break
        i=rnd.randrange(min(len(b),rnd.choice([16,64,len(b)])))
        if c<.4: b[i]^=1<<rnd.randrange(8)
        elif c<.55: b[i]=rnd.choice([0,1,255,rnd.randrange(256)])
        elif c<.65: del b[i:]
        elif c<.75: b+=bytes(rnd.randrange(1,5))
        elif c<.85: del b[i:i+rnd.choice([1,2,4])]
        elif c<.95 and i+1<len(b): 
            j=i&~1; v=(struct.unpack_from('<H',b,j)[0]+rnd.choice([1,-1]))%65536; struct.pack_into('<H',b,j,v)
        else: b[i:i]=b[i:i+2]
    return bytes(b)
cs=[]
for _ in range(N):
    if rnd.random()<.6: b=mk().serialize(); op='rl'
    else:
        op='ql'; hs=sorted(rnd.sample([0,1,5,2**31,2**32-1],rnd.randrange(0,4)))
        b=struct.pack('<Q',len(hs))+b''.join(struct.pack('<I',h)+mk().serialize() for h in hs)
    if rnd.random()<.75: b=mut(b)
    if len(b)>60000: continue
    cs.append((op,b))
p=subprocess.run([L+'pr_bitmap'],input=''.join(f'{o} 0 {b.hex()}\n' for o,b in cs).encode(),capture_output=True)
out=p.stdout.decode().split('\n'); print('rc',p.returncode,p.stderr[-300:],len(out),len(cs))
from collections import Counter
ct=Counter();bad=0
for (o,b),g in zip(cs,out):
    try:
        if o=='rl':
            v,q=dec32(b,0)
            if q!=len(b): raise Bad('trail')
        else: v=dec64(b)
        x='ok'
    except Bad as z: x='err';why=str(z)
    gg=g.split(' ')
    ok=gg[0]==x
    if ok and x=='ok':
        rt=bytes.fromhex(gg[2]); w=dec32(rt,0)[0] if o=='rl' else dec64(rt); ok=w==v
    ct[o+x+('' if x=='ok' else why)]+=1
    if not ok:
        bad+=1
        if bad<10: print('BAD',o,len(b),b[:60].hex(),'got',g[:80],'exp',x,why if x=='err' else '')
print(ct,bad)
