import sys,random,collections
sys.path.insert(0,'/home/a3090/blood-r13/lanes/netproto')
from lib import run,H
import hpack
r=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
fr=lambda t,f,i,p:len(p).to_bytes(3,'big')+bytes([t,f])+i.to_bytes(4,'big')+p
REQ=[(':method','POST'),(':scheme','https'),(':authority','a'),(':path','/s/m'),('content-type','application/grpc'),('te','trailers')]
def case():
    mode=r.choice('BSZG'); e=hpack.Encoder(); wm={}
    h=lambda i,end,l=REQ:fr(1,4|end,i,e.encode(l))
    pre=b'PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n'+fr(4,0,0,b'')+h(1,1)
    ops=['f,%s,'%pre.hex()]
    ops.append(('r,1,3a737461747573-323034,,' if mode=='B' else 'h,1,3a737461747573-323034,1'))
    p2=h(3,0)+h(5,1)+h(7,1)+h(9,0)+fr(3,0,9,(8).to_bytes(4,'big'))
    acked=r.random()<.8
    if acked: p2+=fr(4,1,0,b'')
    ops.append('f,%s,'%p2.hex()); ops.append('x,7')
    base=len(ops)
    t=r.randrange(0,12); i=r.choice([0,1,3,3,3,5,7,9,11,11,13,2]); fl=r.choice([0,1,4,5,8,9,12,13,0x24,0x25,0x2d,255,r.randrange(256)])
    BAD=[REQ[:3]+REQ[4:],REQ+[('X-a','1')],REQ+[('connection','close')],REQ+[('te','gzip')],REQ+[(':path','/')],REQ+[('a','b\n')],[('a','b')]+REQ,REQ+[('content-length','5')],REQ+[('content-length','x')],REQ+[('transfer-encoding','chunked')],REQ+[(':status','200')],[(':method','POST'),(':scheme','https'),(':authority','a'),(':path','')],REQ+[('','x')],REQ+[('a',' b')]]
    exp=None; pl=b''; ncl=False
    def pad(b):
        if not fl&8: return b
        k=r.random()
        if k<.7: n=r.randrange(0,20); return bytes([n])+b+bytes(n)
        if k<.8: return b''
        n=r.randrange(1,255); return bytes([n])+bytes(max(0,n-1-r.randrange(0,2)))   # pad>=len
    def padchk(p):
        if not fl&8: return p,None
        if not p: return None,'0:6'
        if p[0]>=len(p): return None,'0:1'
        return p[1:len(p)-p[0]],None
    idle=lambda:i in(11,13,2)
    W=lambda:'0:5' if i in(1,9) else None
    if t==0:
        pl=pad(r.randbytes(r.choice([0,1,50]))); b,x=padchk(pl)
        exp='0:1' if i==0 else x or ('0:1' if idle() else W() or ('5:5' if i==5 else None))
    elif t==1:
        k=r.random(); lst=REQ if k<.4 else [('x-t','1')] if k<.7 else r.choice(BAD); good=lst is REQ
        b=e.encode(lst); 
        dec=None
        if r.random()<.1: b+=r.choice([b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff',b'\x80',b'\x7f\xff\x7f']); dec='0:9'
        body=(b'\0\0\0\0\1' if fl&32 else b'')+b
        if fl&32 and r.random()<.1: body=b'\0\0\0'; 
        pl=pad(body); p,x=padchk(pl)
        if i==0: exp='0:1'
        elif x: exp=x
        elif fl&32 and len(p)<5: exp='0:6'
        elif p[5 if fl&32 else 0:]!=b and not(fl&32): exp='skip'
        elif not fl&4: exp=None
        elif dec: exp=dec
        elif i==7: exp=None
        elif i==2: exp='0:1'
        elif i in(1,9): exp='0:5'
        elif i==5: exp='5:5'
        elif i==3: exp=None if lst==[('x-t','1')] and fl&1 else '3:1'
        else:
            exp=None if good else '%d:1'%i
            if lst==BAD[7] and not fl&1: exp=None
            if lst==BAD[3] and 0: exp=None
    elif t==2: pl=bytes(r.choice([5,5,4,6,0])); exp='0:1' if i==0 else None if len(pl)==5 else '%d:6'%i
    elif t==3: pl=bytes(r.choice([4,4,3,5,0])); exp='0:1' if i==0 else '0:6' if len(pl)!=4 else '0:1' if idle() else None
    elif t==4:
        fl&=1 if r.random()<.9 else 255
        vals=[]
        for _ in range(r.randrange(0,4)):
            k,v=r.choice([(1,0),(1,2**32-1),(2,0),(2,1),(2,2),(3,0),(4,0),(4,2**31-1),(4,2**31),(4,2**32-1),(5,16383),(5,16384),(5,2**24-1),(5,2**24),(6,0),(99,7)]); vals.append((k,v))
        pl=b''.join(k.to_bytes(2,'big')+v.to_bytes(4,'big') for k,v in vals)
        if r.random()<.15: pl+=b'\0'*r.randrange(1,6)
        if i and r.random()<.7: i=0
        if i: exp='0:1'
        elif fl&1: exp='0:6' if pl else ('0:1' if acked else None)
        elif len(pl)%6: exp='0:6'
        else: exp=next((c for c in('0:3' if k==4 and v>=2**31 else '0:1' if (k==2 and v>1) or(k==5 and not 16384<=v<2**24) else None for k,v in vals) if c),None)
    elif t==5: pl=pad(b'\0\0\0\2'+e.encode(REQ)); b,x=padchk(pl); exp='0:1' if i==0 else x or '0:1'
    elif t==6: pl=bytes(r.choice([8,8,7,9,0])); i=i if r.random()<.3 else 0; exp='0:1' if i else None if len(pl)==8 else '0:6'
    elif t==7: pl=bytes(r.choice([8,8,7,9,30])); i=i if r.random()<.3 else 0; exp='0:1' if i else None if len(pl)>=8 else '0:6'
    elif t==8:
        n=r.choice([0,1,2**31,2**31+5,2**31-1,2**31-1-65535,2**31-65535]); pl=n.to_bytes(4,'big')+(b'x' if r.random()<.1 else b''); inc=n&(2**31-1)
        exp='0:6' if len(pl)!=4 else '0:1' if i and idle() else '%d:1'%i if inc==0 else ('%d:3'%i if inc+65535>=2**31 and i in(0,3,5) else None)
    elif t==9: pl=e.encode(REQ); exp='0:1'
    else: pl=r.randbytes(r.randrange(30)); exp=None
    b=fr(t,fl,i|(r.getrandbits(1)<<31),pl)
    c='.'.join(map(str,range(1,len(b)))) if r.random()<.3 else ''
    ops.append('f,%s,%s'%(b.hex(),c)); pend=t==1 and not fl&4 and exp is None
    ops.append('f,%s,'%fr(6,0,0,b'12345678').hex())
    return 'H2\tS\t%s\t100,100000,65535,65535\t%s'%(mode,';'.join(ops)),exp,base,(mode,'t%d fl%x id%d'%(t,fl,i),pl.hex()[:200]),pend
cs=[case() for _ in range(N)]; bad=0; C=collections.Counter()
for (l,exp,base,d,pend),o in zip(cs,run([c[0] for c in cs],'pr_np3')):
    if exp=='skip': continue
    ps=o.split('|'); a=ps[1+base]; b=ps[2+base] if len(ps)>2+base else ''
    errs=[x[2:] for x in a.split('>')[0].split() if x[:2]=='E:']
    g=errs[0] if errs else None
    if d[0]=='G' and exp and exp[0]!='0' and g is None and d[1][:2]=='t1': # grpc mode reports header errors via head
        g=exp if '03' in a and a.split('>')[-1][6:8]=='03' else g
    pong=(fr(6,1,0,b'12345678').hex() in b)
    want=not(exp and exp[0]=='0') and not pend
    C[exp]+=1
    if g!=exp or (pong!=want and not(pend)):
        bad+=1
        if bad<=12: print(d,'got',g,'want',exp,'pong',pong,want,a[:200],'||',b[:100])
print('frames',N,'bad',bad,C.most_common(30))
