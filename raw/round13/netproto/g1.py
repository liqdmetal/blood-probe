import struct,re,base64,gzip,zlib
from lib import *
import lib
SEED=int(sys.argv[1]);N=int(sys.argv[2]);W=set(sys.argv[3:]) or {'GM','GT','GS','GF','GE','GB','GA','GQ','GR'}
r=random.Random(SEED);_r=lib.run;lib.run=lambda l,exe='pr_np2':_r(l,'pr_np2')
def pct(b): return re.sub(rb'%([0-9a-fA-F]{2})',lambda m:bytes([int(m.group(1),16)]),b)
def rb(n,al=None): return bytes(r.choice(al) if al else r.randrange(256) for _ in range(n))
AL=b'abc %%%%0123456789ABCDEFabcdefxyz +~\x7f\x00\xc3\xa9\xf0\x9f\x98\x80'
def esc(s):
    b=s.encode();o=b''
    for i,c in enumerate(b):
        o+=b'%%%02X'%c if not 32<=c<=126 or c==37 or (c==32 and i in(0,len(b)-1)) else bytes([c])
    return o
if 'GM' in W:
    cs=[]
    for _ in range(N):
        b=rb(r.choice([0,1,2,3,5,20,21,22,31,32,33,40,62,63,64,65,66,100,255,256,257,300,1400]),r.choice([AL,AL,b'abcdefg h',b'% ',b'ab%41',None]))
        if r.random()<.4: b=esc(b.decode('utf8','replace'))
        cs.append(('GM\t'+b.hex(),pct(b).decode('utf8','replace').encode().hex()+' '+esc(b.decode('utf8','replace')).hex(),repr(b)))
    check('GM',cs)
U={'H':3600*10**9,'M':60*10**9,'S':10**9,'m':10**6,'u':1000,'n':1}
if 'GT' in W:
    cs=[]
    for _ in range(N):
        s=''.join(r.choice('0123456789') for _ in range(r.randrange(0,11)))+r.choice('HMSmunHMSmunhs ')
        if r.random()<.2: s=r.choice(['+','-',' ',''])+s+r.choice(['',' ','n'])
        m=re.fullmatch(r'([0-9]{1,8})([HMSmun])',s)
        cs.append(('GT\t'+H(s),str(min(2**64-1,int(m[1])*U[m[2]])) if m else 'ERR',s))
    check('GT',cs)
if 'GS' in W:
    cs=[]
    for _ in range(N):
        n=min(2**64-1,max(0,r.choice([r.randrange(2**64),r.randrange(10**r.randrange(1,20)),r.randrange(1,10**5)*r.choice(list(U.values())),r.choice([10**8,10**11,10**14,10**17])+r.randrange(-3,3),99999999*r.choice(list(U.values()))+r.randrange(-2,3)])))
        def chk(o,n=n):
            m=re.fullmatch(r'([0-9]{1,8})([HMSmun])',o)
            if not m: return 'form'
            v=int(m[1])*U[m[2]]
            best=min(-(-n//u)*u for u in U.values() if -(-n//u)<10**8)
            return v==best or 'best %d got %d'%(best,v)
        cs.append(('GS\t%d'%n,chk,str(n)))
    check('GS',cs)
if 'GF' in W:
    cs=[]
    for _ in range(N):
        g=r.random()<.5;b=b'';outs=[];bad=None
        for _ in range(r.randrange(0,5)):
            p=rb(r.choice([0,1,3,10,100,600]),b'abcd')
            f=r.random()<.5 and g
            w=gzip.compress(p,mtime=0) if f else p
            if f and r.random()<.1: w+=gzip.compress(b'zz',mtime=0);p+=b'zz'
            k=r.random()
            fl=int(f)
            if k<.03: fl=r.choice([2,1,255,0])
            if k>.97 and w: w=w[:-1]+bytes([w[-1]^1])
            ln=len(w)
            if .03<k<.05: ln+=1
            if .05<k<.06: ln=4*2**20+1
            b+=struct.pack('>BI',fl,ln)+w
        if r.random()<.1:b=b[:r.randrange(len(b)+1)]
        # ref
        p=0;st='FIN'
        while p<len(b):
            if len(b)-p<5: st='ST13';break
            fl,ln=struct.unpack('>BI',b[p:p+5])
            if fl>1 or (fl==1 and not g): st='ST13';break
            if ln>4*2**20+(1700 if fl else 0): st='ST8';break
            if len(b)-p-5<ln: st='ST13';break
            x=b[p+5:p+5+ln]
            if fl:
                try:x=gzip.decompress(x)
                except Exception: st='ST13';break
                if ln==0: st='ST13';break
            outs.append(x);p+=5+ln
        # early detection of bad flag with partial header is same class
        cs.append(('GF\t%s\t%s\t%s'%(b.hex(),cuts(r,len(b)),'g' if g else 'i'),st+''.join(' '+x.hex() for x in outs),'%r g=%s'%(b,g)))
    check('GF',cs)
if 'GE' in W:
    cs=[]
    for _ in range(N//4):
        p=rb(r.choice([0,1,10,300,5000]),r.choice([b'ab',None]));g=r.random()<.5
        def chk(o,p=p,g=g):
            x=bytes.fromhex(o);f,l=struct.unpack('>BI',x[:5])
            if l!=len(x)-5:return 'len'
            return (gzip.decompress(x[5:]) if f else x[5:])==p and (g or not f) or 'body'
        cs.append(('GE\t%s\t%s'%(p.hex(),'gi'[not g]),chk,repr(p[:60])))
    check('GE',cs)
def b64ok(s):
    if not re.fullmatch(rb'[A-Za-z0-9+/]*={0,2}',s): return None
    t=s.rstrip(b'=');pad=len(s)-len(t)
    if len(t)%4==1:return None
    if pad and (len(s)%4 or pad!=(-len(t))%4):return None
    d=base64.b64decode(t+b'='*(-len(t)%4))
    if base64.b64encode(d).rstrip(b'=')!=t: return ('nc',d)
    return d
if 'GB' in W:
    cs=[];SK={'te','content-type','host'}
    for _ in range(N):
        F=[];exp={};err=None;cnt=0;nc=False
        ks=['a','x-b','k-bin','z_1.x','-bin','q-bin','grpc-foo','te','content-type','user-agent','A','a b','bin',':path','é']
        for _ in range(r.randrange(0,6)):
            k=r.choice(ks[:7]+ks[:5]*3+ks)
            if k.endswith('-bin') :
                segs=[]
                for _ in range(r.choice([1,1,2,3])):
                    d=rb(r.randrange(0,40));e=base64.b64encode(d)
                    if r.random()<.6:e=e.rstrip(b'=')
                    if r.random()<.08:e=rb(r.randrange(1,8),b'AB=/+_-  \t')
                    segs.append(e)
                v=b','.join(segs)
            else: v=rb(r.randrange(0,20),b'abc ,;"')
            F.append((k,v))
        def chk(o,F=F):
            exp={};cnt=0;err=False;nc=False
            for k,v in F:
                if k.startswith((':','grpc-')) or k in('te','content-type'): continue
                if not re.fullmatch(r'[0-9a-z_.-]+',k): err=True;break
                if k.endswith('-bin'):
                    for s in v.split(b','):
                        d=b64ok(s)
                        if d is None: err=True;break
                        if type(d) is tuple: nc=True;d=d[1]
                        exp.setdefault(k,[]).append(d);cnt+=1
                    if err:break
                else: exp.setdefault(k,[]).append(v);cnt+=1
            if err or nc: return o.startswith('ST') or nc or 'want err'
            e='%d'%cnt+''.join(' |'+''.join(' '+x.hex() for x in exp.get(k,[])) for k in Q)
            return o==e or e
        Q=['a','x-b','z_1.x','k-bin','q-bin','-bin','user-agent']
        cs.append(('GB\t'+';'.join(H(k)+':'+v.hex() for k,v in F)+'\t'+'\t'.join(map(H,Q)),chk,repr(F)))
    check('GB',cs)
if 'GA' in W:
    cs=[]
    for _ in range(N//4):
        v=rb(r.randrange(0,70))
        cs.append(('GA\t%s\t%s'%(H('k-bin'),v.hex()),(lambda o,v=v:o.split(' ')[-1]==H('k-bin')+':'+base64.b64encode(v).rstrip(b'=').hex() or 'x'),repr(v)))
    check('GA',cs)
if 'GQ' in W:
    cs=[]
    for _ in range(N):
        F=[(':method',r.choice(['POST']*20+['GET','post'])),(':scheme',r.choice(['http','https'])),(':path',r.choice(['/a.b/C']*20+['/','a/b','/a/b/c','//x','/a/','/a b/c','','/s/m?x','/%20/x','/é/m'])),(':authority','h:1')]
        F=[f for f in F if r.random()>.02]
        ct=r.choice(['application/grpc']*6+['application/grpc+proto']*4+['application/grpc;charset=utf-8','application/grpc+json','application/grpc-web','Application/GRPC','application/grpc+proto; x=y','application/grpcx','text/plain','application/grpc ;a=b','application/grpc+','application/grpc;','application/grpc+proto ']);F.append(('content-type',ct))
        F.append(('te','trailers'))
        to=enc=None;acc=False
        if r.random()<.5: to=r.choice(['1S','100m','99999999H','0n','123456789S','S','1s','-1S','1 S']);F.append(('grpc-timeout',to))
        if r.random()<.5: enc=r.choice(['gzip','identity','deflate','GZIP','','gzip ']);F.append(('grpc-encoding',enc))
        if r.random()<.5: a=r.choice(['gzip','identity,gzip','identity, deflate , gzip','deflate','gzipx','identity,GZIP',' gzip','','gzip;q=1']);F.append(('grpc-accept-encoding',a));
        F.append(('x-k','v'))
        cs.append(('GQ\t'+';'.join(H(k)+':'+H(v) for k,v in F),lambda o:True,F))
    out=lib.run([c[0] for c in cs]);from collections import defaultdict
    T=defaultdict(set)
    for c,o in zip(cs,out):
        d=dict(c[2]);base={':method':'POST',':path':'/a.b/C'}
        odd=[(k,v) for k,v in c[2] if not(k in(':method',':path') and base[k]==v or k in(':scheme',':authority','te','x-k') or (k=='content-type' and v in('application/grpc','application/grpc+proto')))]
        if len(c[2])-len(odd)>=6 and len([1 for k,_ in odd])==1 and all(k in d for k in(':method',':path',':scheme',':authority')): T[odd[0]].add(o)
    for k in sorted(T): print(k,T[k])
if 'GR' in W:
    cs=[]
    for _ in range(N):
        code=r.choice([str(r.randrange(17))]*4+['17','00','','-1','1 ','99','+1']);msg=rb(r.randrange(0,30),AL)
        F=[('grpc-status',code.encode())]*(1 if r.random()<.95 else r.choice([0,2]))+[('grpc-message',msg)]*(1 if r.random()<.9 else r.choice([0,2]))
        r.shuffle(F);ns=sum(k=='grpc-status' for k,_ in F);nm=len(F)-ns
        if ns>1 or nm>1 or (ns and code not in map(str,range(17))): e='ERR ST13'
        elif ns==0: e='ST2 '+H('missing grpc-status')
        else: e='ST%s %s'%(code,pct(msg).decode('utf8','replace').encode().hex() if nm else '')
        cs.append(('GR\t'+';'.join(H(k)+':'+v.hex() for k,v in F),e,repr(F)))
    check('GR',cs)
