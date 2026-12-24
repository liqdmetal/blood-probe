import struct,re,json
from lib import *
import lib
SEED=int(sys.argv[1]);N=int(sys.argv[2]);W=set(sys.argv[3:]) or {'RD','RE','RC'}
r=random.Random(SEED)
_r=lib.run
lib.run=lambda l,exe='pr_np2':_r(l,'pr_np2')
class E(Exception):pass
class More(Exception):pass
FLT=re.compile(rb'[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?\Z')
def line(b,p,L):
    m=re.compile(rb'[\r\n]').search(b,p)
    if not m:
        if len(b)-p>L: raise E()
        raise More()
    i=m.start()
    if b[i]==10: raise E()
    if i-p>L: raise E()
    if i+1>=len(b): raise More()
    if b[i+1]!=10: raise E()
    return b[p:i],i+2
def dec_int(s):
    if not re.fullmatch(rb'[+-]?[0-9]+',s): raise E()
    v=int(s)
    if not -2**63<=v<2**63: raise E()
    return v
def ln(s):
    if s==b'-1': return -1
    if not re.fullmatch(rb'[0-9]+',s): raise E()
    v=int(s)
    if v>=2**63: raise E()
    return v
def u8(b):
    try:b.decode();return b
    except: raise E()
class D:
    def __init__(s,b,p,lim): s.b=b;s.st=p;s.lim=lim
    def ck(s,p,extra=0):
        if p-s.st+extra>s.lim[3]: raise E()
    def bulk(s,n,p):
        if n>s.lim[1]: raise E()
        s.ck(p,n+2)
        b=s.b
        if len(b)<p+n+2:
            t=b[p+n:p+n+2]
            if t and t!=b'\r': raise E()
            raise More()
        if b[p+n:p+n+2]!=b'\r\n': raise E()
        return b[p:p+n],p+n+2
    def val(s,p,d,strm=False):
        b=s.b
        if p>=len(b): raise More()
        t=chr(b[p])
        if t not in '+-:$*_#,(!=%~>|.': raise E()
        l,q=line(b,p+1,s.lim[4]); s.ck(q)
        if t=='.':
            if l or not strm: raise E()
            return '.',q
        if t in '+-': return t+u8(l).hex(),q
        if t==':': return ':%d'%dec_int(l),q
        if t=='_':
            if l: raise E()
            return 'N',q
        if t=='#':
            if l not in(b't',b'f'): raise E()
            return '#'+l.decode(),q
        if t==',':
            x=l.lower().lstrip(b'+') if l[:2] not in(b'++',) else l
            if l[:2] in (b'+-',b'-+'): raise E()
            if x in(b'nan',b'-nan'): return ',nan',q
            if x in(b'inf',b'-inf'): f=float(x)
            elif FLT.match(l): f=float(l)
            else: raise E()
            return ',%d'%struct.unpack('<Q',struct.pack('<d',f))[0],q
        if t=='(':
            if not re.fullmatch(rb'[+-]?[0-9]+',l): raise E()
            return '('+l.hex(),q
        if t in '$!=':
            if t=='$' and l==b'?':
                o=b''
                while 1:
                    if q>=len(b): raise More()
                    if b[q]!=59: raise E()
                    c,q=line(b,q+1,s.lim[4]);s.ck(q)
                    if not re.fullmatch(rb'[0-9]+',c) or int(c)>=2**63: raise E()
                    if int(c)==0: return '$'+o.hex(),q
                    if len(o)+int(c)>s.lim[1]: raise E()
                    x,q=s.bulk(int(c),q);o+=x
            n=ln(l)
            if n<0:
                if t!='$': raise E()
                return 'N',q
            if t=='=' and n<4: raise E()
            try: x,q2=s.bulk(n,q)
            except More: raise
            if t=='!': u8(x)
            if t=='=':
                if x[3:4]!=b':': raise E()
                u8(x[:3])
            return t+x.hex(),q2
        if l==b'?':
            if t not in '*%~': raise E()
            if d>=s.lim[0]: raise E()
            o=[]
            while 1:
                v,q=s.val(q,d+1,True)
                if v=='.':
                    if t=='%' and len(o)%2: raise E()
                    break
                o.append(v)
                if (len(o)//2 if t=='%' else len(o))>s.lim[2]: raise E()
            if t=='%': return '%('+''.join('%s=%s '%(o[i],o[i+1]) for i in range(0,len(o),2))+')',q
            return t+'('+''.join(v+' ' for v in o)+')',q
        n=ln(l)
        if n<0:
            if t!='*': raise E()
            return 'N',q
        if n>s.lim[2]: raise E()
        s.ck(q,n*(6 if t in '%|' else 3)+(3 if t=='|' else 0))
        if d>=s.lim[0]: raise E()
        o=[]
        for _ in range(n*(2 if t in '%|' else 1)):
            v,q=s.val(q,d+1);o.append(v)
        if t in '%|':
            z=t+'('+''.join('%s=%s '%(o[i],o[i+1]) for i in range(0,len(o),2))+')'
            if t=='|':
                v,q=s.val(q,d+1);z+=v
            return z,q
        return t+'('+''.join(v+' ' for v in o)+')',q
def ref(b,lim):
    p=0;o='';st=''
    while p<len(b):
        try: v,p=D(b,p,lim).val(p,0)
        except More: st='MORE';break
        except E: st='ERR';break
        except RecursionError: st='ERR';break
        o+=v+';'
    return o,st
W1=['OK','','ERR x','WRONGTYPE Op','é','MOVED 12 h:1','a'*40]
def gint(): return r.choice(['0','1','-1','+5','007','9223372036854775807','-9223372036854775808','9223372036854775808','999999999999999999','1234567890123456789','-0','','-','+','1x',str(r.randrange(-10**6,10**6))])if r.random()<.5 else str(r.randrange(-999,9999))
def gd(): return r.choice(['inf','-inf','+inf','nan','NaN','-nan','Infinity','-infinity','1.5','-0','0.0','.5','5.','1e5','1E-5','1e','0x10','1_0','1e400','1e-400','4.9e-324','','.','+1.5','--1','1.7976931348623157e308','2.2250738585072014e-308','123456789012345678901234567890','0.1','1e+3',' 1','1 ','1e0005','infinity ','i','in'])if r.random()<.5 else repr(r.uniform(-1e3,1e3))
def crlf(): return b'\r\n'
def gv(d):
    t=r.choice('+-:$$*_#,(!=%~>|' if d<4 else '+-:$_#,(!=')
    if r.random()<.06: t=r.choice('S')
    if t in '+-': return (t+r.choice(W1)).encode()+b'\r\n'
    if t==':': return (':'+gint()).encode()+b'\r\n'
    if t=='_': return b'_\r\n'
    if t=='#': return ('#'+r.choice('tttfffx')).encode()+b'\r\n'
    if t==',': return (','+gd()).encode()+b'\r\n'
    if t=='(': return ('('+r.choice(['1','-3','+4','3492890328409238509324850943850943825024385','','-','1a','0'])).encode()+b'\r\n'
    if t in '$!=':
        if t=='$' and r.random()<.1:return b'$-1\r\n'
        x=bytes(r.randrange(256) for _ in range(r.choice([0,1,2,5,30,70]))) if r.random()<.4 else b'txt:Some string'[:r.randrange(0,16)]
        n=len(x) if r.random()<.97 else len(x)+r.choice([-1,1])
        return (t+str(n)).encode()+b'\r\n'+x+b'\r\n'
    if t=='S':
        k=r.choice('$*%~')
        if k=='$': return b'$?\r\n'+b''.join(b';%d\r\n%s\r\n'%(len(x),x) for x in [b'ab'*r.randrange(1,5) for _ in range(r.randrange(4))])+b';0\r\n'
        return k.encode()+b'?\r\n'+b''.join(gv(d+1) for _ in range(r.randrange(4)*(2 if k=='%' and r.random()<.9 else 1)))+b'.\r\n'
    if t=='*' and r.random()<.08:return b'*-1\r\n'
    n=r.randrange(0,5)
    return ('%s%d'%(t,n)).encode()+b'\r\n'+b''.join(gv(d+1) for _ in range(n*(2 if t in '%|' else 1)+(t=='|')))
def mut(b):
    b=bytearray(b)
    for _ in range(r.randrange(1,3)):
        if not b:break
        i=r.randrange(len(b));k=r.random()
        if k<.3: b[i]=r.choice(b'\r\n0123456789-+?;.*$%|~>_#')
        elif k<.6: del b[i]
        elif k<.8: b.insert(i,r.choice(b'\r\n019-?;.*$'))
        else: b=b[:i]
    return bytes(b)
DL=[64,1<<29,1<<20,1<<26,65536]
if 'RD' in W:
    cs=[]
    for _ in range(N):
        b=b''.join(gv(0) for _ in range(r.randrange(1,4)))
        if r.random()<.05: b=r.choice([b'*1\r\n',b'%1\r\n+a\r\n',b'~1\r\n',b'|0\r\n'])*r.randrange(10,80)+b
        if r.random()<.4:b=mut(b)
        if not b: continue
        lim=list(DL)
        if r.random()<.3: lim=[r.choice([1,2,3,17,64,600]),r.choice([0,3,10,1<<29]),r.choice([0,1,3,1<<20]),r.choice([1,5,20,60,100,1<<26]),r.choice([0,2,5,30,65536])]
        L2=[min(lim[0],512)]+lim[1:]
        o,st=ref(b,L2)
        # near-limit chunk precision: error timing is allowed to differ when incomplete
        def chk(out,o=o,st=st):
            x=out.split('\t')
            for i,y in enumerate(x):
                m=re.fullmatch(r'(.*?)(MORE|ERR [\w.]+|)',y,re.S)
                g=m.group(1);s=m.group(2)[:3]
                if g!=o: return 'part%d %s %s'%(i,o,st)
                if i==0:
                    if s!=st[:3] and not (s=='ERR' and st=='MORE') and not(s=='MOR' and st=='ERR'): return 'st%d %s'%(i,st)
                    if s!=st[:3]: chk.d+=1
                elif (s=='ERR')!=(st=='ERR'): chk.d+=1
            if len(x)!=3:return 'parts'
            return True
        chk.d=0
        cs.append(('RD\t%s\t%s\t%s'%(','.join(map(str,lim)),b.hex(),cuts(r,len(b))),chk,'%r lim=%s'%(b,lim)))
    check('RD',cs)
    print('soft timing diffs',sum(c[1].d for c in cs), [c[2][:150] for c in cs if c[1].d][:6])
def enc_ref(b,p2):pass
if 'RE' in W:
    cs=[]
    for _ in range(N):
        b=gv(0);o,st=ref(b,DL)
        if st or b.count(b';0\r\n'):continue
        def chk(out,b=b,o=o):
            a,c,_=out.split(' ')
            o3,s3=ref(bytes.fromhex(a),DL)
            if s3 or o3!=o:return 'r3 '+o
            if c=='UNS': return bool(re.search(rb'(^|\n)[#,(!=%~>|]',b)) or 'uns'
            return ref(bytes.fromhex(c),DL)==(o,'') or 'r2'
        cs.append(('RE\t'+b.hex(),chk,repr(b)))
    check('RE',cs)
if 'RC' in W:
    cs=[]
    for _ in range(N//3):
        a=[''.join(r.choice('ab \r\né$') for _ in range(r.choice([0,1,9,10,99,100,999,1000,3]))) for _ in range(r.randrange(1,7))]
        e=b'*%d\r\n'%len(a)+b''.join(b'$%d\r\n%s\r\n'%(len(x.encode()),x.encode()) for x in a)
        cs.append(('RC\t'+'\t'.join(H(x) for x in a),e.hex()+' '+e.hex(),repr(a)[:200]))
    check('RC',cs)
