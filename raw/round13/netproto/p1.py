import re,struct,json,datetime,math
from decimal import Decimal
from urllib.parse import quote
from lib import *
import lib
SEED=int(sys.argv[1]);N=int(sys.argv[2]);W=set(sys.argv[3:]) or {'PB','ta','ia','by','num','nu','da','ts','uu','js','rg','URL'}
r=random.Random(SEED);_r=lib.run;lib.run=lambda l,exe='pr_np2':_r(l,'pr_np2')
class Bad(Exception):pass
SP=' \t\n\r\v\f'
def pv(k,s,e): return ('PV\t%s\t%s'%(k,H(s)),e,'%s %r'%(k,s))
def junk(s,al):
    s=list(s)
    for _ in range(r.randrange(1,3)):
        i=r.randrange(len(s)+1);m=r.random()
        if m<.4 and i<len(s): del s[i]
        else: s.insert(i,r.choice(al))
    return ''.join(s)
def ta(s):
    # PostgreSQL array_in grammar, 1-D, no surrounding whitespace
    if len(s)<2 or s[0]!='{': raise Bad()
    i=1;o=[]
    def ws(i):
        while i<len(s) and s[i] in SP:i+=1
        return i
    i=ws(i)
    if s[i:]=='}': return o
    while 1:
        i=ws(i)
        if i>=len(s): raise Bad()
        if s[i]=='"':
            i+=1;b=''
            while 1:
                if i>=len(s): raise Bad()
                if s[i]=='\\':
                    if i+1>=len(s): raise Bad()
                    b+=s[i+1];i+=2
                elif s[i]=='"': i+=1;break
                else: b+=s[i];i+=1
            o.append(b);i=ws(i)
        else:
            b='';e=False;t=0
            while 1:
                if i>=len(s): raise Bad()
                c=s[i]
                if c in ',}':break
                if c in '{"': raise Bad()
                if c=='\\':
                    if i+1>=len(s): raise Bad()
                    b+=s[i+1];i+=2;e=True;t=len(b)
                else:
                    b+=c;i+=1
                    if c not in SP:t=len(b)
            b=b[:t]
            if not b: raise Bad()
            o.append(None if not e and b.upper()=='NULL' and b.isascii() else b)
        if i>=len(s): raise Bad()
        if s[i]=='}':
            if i+1!=len(s): raise Bad()
            return o
        if s[i]!=',': raise Bad()
        i+=1
        j=ws(i)
def qa(x):
    if x is None: return 'NULL'
    if x=='' or x.upper()=='NULL' or re.search(r'[\s{},"\\\x00-\x1f\x7f]',x): return '"'+x.replace('\\','\\\\').replace('"','\\"')+'"'
    return x
def word(): return r.choice(['a','NULL','null','',' ','a b','{','}','"','\\','é','x'*31,'x'*32,'y'*33,'z'*70,'a,b','q'*40+' ','nulls','\t','\x7f','1','\v','😀'])+r.choice(['','','','k','"','\\'])
if 'ta' in W:
    cs=[]
    for _ in range(N):
        v=[None if r.random()<.1 else word() for _ in range(r.randrange(0,6))]
        s='{'+','.join(r.choice(['','','',' '])+(qa(x) if r.random()<.85 else (x if x is not None else 'NULL'))+r.choice(['','','',' ']) for x in v)+'}'
        if r.random()<.4:s=junk(s,'{},"\\ aN')
        try:e=ta(s)
        except Bad:e=None
        def chk(o,e=e):
            if e is None:return o=='ERR' or 'want ERR'
            if o=='ERR':return 'want '+repr(e)
            a,b=o.split('|')
            w=''.join(' ~' if x is None else ' ='+H(x) for x in e)
            if a!=w:return w
            return ta(bytes.fromhex(b).decode())==e or 'reenc'
        cs.append(pv('ta',s,chk))
    check('ta',cs)
if 'ia' in W:
    cs=[]
    for _ in range(N):
        v=[r.choice([r.randrange(-99,99),2**63-1,-2**63,2**63,10**17,10**18,-10**18+1,r.randrange(-2**63,2**63)]) for _ in range(r.randrange(0,6))]
        s='{'+','.join(r.choice(['']*9+[' '])+str(x) for x in v)+'}'
        if r.random()<.3:s=junk(s,'{},"\\ 0-+.N')
        try:
            e=ta(s);z=[]
            for x in e:
                if x is None or not re.fullmatch('[+-]?[0-9]+',x) or not -2**63<=int(x)<2**63: raise Bad()
                z.append(int(x))
            e=''.join(' %d'%x for x in z)+'|'+H('{'+','.join(map(str,z))+'}')
        except Bad:e='ERR'
        cs.append(pv('ia',s,e))
    check('ia',cs)
if 'by' in W:
    cs=[]
    for _ in range(N):
        if r.random()<.5: s='\\x'+bytes(r.randrange(256) for _ in range(r.randrange(0,40))).hex()
        else: s=''.join(r.choice(['a','é','\\\\','\\%03o'%r.randrange(256),'\\400','\\0','x','\\x']) if r.random()<.3 else 'b' for _ in range(r.randrange(0,40)))
        if r.random()<.3:s=junk(s,'\\x0189aFg ')
        b=s.encode()
        if b[:2]==b'\\x': e=b[2:].hex() if False else (b[2:].decode().lower() if re.fullmatch(rb'([0-9a-fA-F]{2})*',b[2:]) else 'ERR')
        elif re.fullmatch(rb'([^\\]|\\\\|\\[0-3][0-7][0-7])*',b,re.S): e=re.sub(rb'\\(\\|[0-3][0-7][0-7])',lambda m:b'\\' if m[1]==b'\\' else bytes([int(m[1],8)]),b).hex()
        else:e='ERR'
        cs.append(pv('by',s,e))
    check('by',cs)
if 'num' in W:
    cs=[]
    for _ in range(N):
        k,n=r.choice([('i2',15),('i4',31),('i8',63)])
        s=str(r.choice([r.randrange(-2**n,2**n),2**n,2**n-1,-2**n,-2**n-1,0]))
        if r.random()<.2:s=junk(s,'0+- .xe')
        cs.append(pv(k,s,str(int(s)) if re.fullmatch('[+-]?[0-9]+',s) and -2**n<=int(s)<2**n else 'ERR'))
        k=r.choice(['f8','f4'])
        f=struct.unpack('<d',struct.pack('<Q',r.randrange(2**64)))[0] if r.random()<.6 else r.uniform(-1e4,1e4)
        if k=='f4':
            try:f=struct.unpack('<f',struct.pack('<I',r.randrange(2**32)))[0]
            except:pass
        s=r.choice(['NaN','Infinity','-Infinity','1e-46','1e39','3.4028236e38','7e-46','1.4e-45']) if r.random()<.05 else repr(f).replace('inf','Infinity')
        if k=='f4' and f==f and abs(f)!=math.inf and 'I' not in s and 'N' not in s: s='%.9g'%f if r.random()<.5 else s
        if r.random()<.15:s=junk(s,'0+- .xe_')
        def chk(o,s=s,k=k):
            ok=re.fullmatch(r'[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?|nan|[+-]?infinity|[+-]?inf',s,re.I|re.A)
            if not ok:return o=='ERR' or 'want ERR'
            f=float(s)
            if k=='f4':
                if f==f and abs(f)!=math.inf:
                    import numpy as np
                    f=float(np.float32(s))
            if f!=f:return o=='nan' or 'nan'
            return o==str(struct.unpack('<Q',struct.pack('<d',f))[0]) or repr(f)
        cs.append(pv(k,s,chk))
    check('num',cs)
if 'nu' in W:
    cs=[]
    for _ in range(N):
        s=r.choice(['','-','+'])+'0'*r.choice([0,0,1,3])+r.choice(['',str(r.randrange(10**r.randrange(1,30)))])+r.choice(['','.','.'+'0'*r.randrange(4)+r.choice(['',str(r.randrange(1000))])])
        if r.random()<.1:s=r.choice(['NaN','nan','infinity','-Infinity','+infinity','-NaN','1e5'])
        if r.random()<.2:s=junk(s,'0+-. e')
        m=re.fullmatch(r'([+-]?)([0-9]*)(?:\.([0-9]*))?',s)
        l=s.lower()
        if l=='nan':e='NaN'
        elif l in('infinity','+infinity'):e='Infinity'
        elif l=='-infinity':e='-Infinity'
        elif m and (m[2] or m[3]):
            e=(m[2].lstrip('0') or '0')+('.'+m[3] if m[3] else '')
            if m[1]=='-' and e.strip('0.'):e='-'+e
        else:e='ERR'
        cs.append(pv('nu',s,e))
    check('nu',cs)
D0=datetime.date(1970,1,1)
def civ(z):
    z+=719468;era=z//146097;doe=z-era*146097;yoe=(doe-doe//1460+doe//36524-doe//146096)//365;y=yoe+era*400;doy=doe-(365*yoe+yoe//4-yoe//100);mp=(5*doy+2)//153;d=doy-(153*mp+2)//5+1;m=mp+3 if mp<10 else mp-9
    return y+(m<=2),m,d
def pgd(y,m,d): return '%04d-%02d-%02d'%(1-y if y<=0 else y,m,d),y<=0
if 'da' in W:
    cs=[]
    for _ in range(N):
        s='%04d-%02d-%02d'%(r.choice([r.randrange(0,10000),2000,1900,2024]),r.choice([r.randrange(0,14),2]),r.choice([r.randrange(0,33),29]))
        if r.random()<.15:s=junk(s,'0-1 ')
        try:
            if not re.fullmatch(r'\d{4}-\d\d-\d\d',s,re.A): raise ValueError
            d=datetime.date(int(s[:4]),int(s[5:7]),int(s[8:]));e='%d %s'%((d-D0).days,s)
        except ValueError:e='ERR'
        cs.append(pv('da',s,e))
        n=r.choice([r.randrange(-2**31,2**31),r.randrange(-800000,-700000),r.randrange(2900000,2940000),2**31-1,-2**31])
        y,m,d=civ(n);t,bc=pgd(y,m,d)
        cs.append(('PV\tdd\t'+H(str(n)),(lambda o,w=t+(' BC' if bc else ''):o.split('|')[0]==w or w),str(n)))
    check('da',cs)
if 'ts' in W:
    cs=[]
    for _ in range(N):
        a=(r.randrange(0,10000) if r.random()<.5 else r.choice([1,1969,1970,9999,2000]),r.randrange(1,13),r.randrange(1,32),r.randrange(0,25),r.randrange(0,61),r.randrange(0,61))
        fr=r.choice(['','','.5','.123456','.000001','.1234567','.','.999999'])
        z=r.choice(['Z','+00','-05','+05:30','-00:00:01','+23:59:59','z','+24','','-03:60','+1','+0530'])
        s='%04d-%02d-%02d'%a[:3]+r.choice(' Tt ')+'%02d:%02d:%02d'%a[3:]+fr+z
        if r.random()<.1:s=junk(s,'0-1:. +Z')
        m=re.fullmatch(r'(\d{4})-(\d\d)-(\d\d)[ Tt](\d\d):(\d\d):(\d\d)(?:\.(\d+))?(?:[Zz]|([+-])(\d\d)(?::(\d\d)(?::(\d\d))?)?)',s,re.A)
        try:
            if not m: raise ValueError
            d=datetime.date(int(m[1]),int(m[2]),int(m[3]));h,mi,se=int(m[4]),int(m[5]),int(m[6])
            if h>23 or mi>59 or se>59:raise ValueError
            of=0
            if m[8]:
                oh,om,os=int(m[9]),int(m[10] or 0),int(m[11] or 0)
                if oh>23 or om>59 or os>59:raise ValueError
                of=(oh*3600+om*60+os)*(-1 if m[8]=='-' else 1)
            S=(d-D0).days*86400+h*3600+mi*60+se-of
            if not -62135596800<=S<=253402300799:raise ValueError
            us=S*10**6+int(((m[7] or '')+'000000')[:6])
            x=datetime.datetime(1970,1,1)+datetime.timedelta(microseconds=us)
            e='%d %04d-%02d-%02dT%02d:%02d:%02d'%((us,)+x.timetuple()[:6])+(('.%06d'%x.microsecond).rstrip('0') if x.microsecond else '')+'Z'
        except ValueError:e='ERR'
        cs.append(pv('ts',s,e))
        n=r.choice([r.randrange(-2**63,2**63),r.randrange(-2**57,2**57),-2**63,2**63-1,-1,-62135596800*10**6-1])
        dy,rem=divmod(n,86400*10**6);y,mo,d=civ(dy);t,bc=pgd(y,mo,d);sec,us=divmod(rem,10**6)
        t+=(' ' if bc else 'T')+'%02d:%02d:%02d'%(sec//3600,sec//60%60,sec%60)+(('.%06d'%us).rstrip('0') if us else '')+('+00 BC' if bc else 'Z')
        cs.append(('PV\ttm\t'+H(str(n)),(lambda o,w=t:o.split('|')[0]==w or w),str(n)))
    check('ts',cs)
if 'uu' in W:
    import uuid;cs=[]
    for _ in range(N//3):
        u=str(uuid.UUID(int=r.getrandbits(128)));s=r.choice([u,u.upper(),u.replace('-','')])
        if r.random()<.3:s=junk(s,'-0gG')
        cs.append(pv('uu',s,str(uuid.UUID(s)) if re.fullmatch('[0-9a-f]{8}-([0-9a-f]{4}-){3}[0-9a-f]{12}|[0-9a-f]{32}',s,re.I|re.A) else 'ERR'))
    check('uu',cs)
def rg(s):
    if s.lower()=='empty':return 'empty'
    if not s or s[0] not in '[(':raise Bad()
    i=1;o=[]
    for k in(0,1):
        end=',' if k==0 else ')]'
        if i<len(s) and s[i] in end: o.append(None);
        else:
            b='';q=False;
            while 1:
                if i>=len(s):raise Bad()
                c=s[i]
                if not q and c in ',()[]':break
                i+=1
                if c=='\\':
                    if i>=len(s):raise Bad()
                    b+=s[i];i+=1
                elif c=='"':
                    if not q:q=True
                    elif i<len(s) and s[i]=='"':b+='"';i+=1
                    else:q=False
                else:b+=c
            o.append(b)
        if i>=len(s) or s[i] not in end:raise Bad()
        i+=1
    if i!=len(s):raise Bad()
    f=lambda x,inc:'U' if x is None else ('I' if inc else 'X')+H(x)
    return f(o[0],s[0]=='[')+' '+f(o[1],s[-1]==']')
if 'rg' in W:
    cs=[]
    def q(x): return '"'+x.replace('\\','\\\\').replace('"',r.choice(['""','\\"']))+'"' if x=='' or re.search(r'[\s()\[\],"\\]',x) else x
    for _ in range(N):
        s=r.choice('[(')+r.choice(['',q(word())])+','+r.choice(['',q(word())])+r.choice(')]')
        if r.random()<.3:s=junk(s,'()[],"\\ a')
        if r.random()<.02:s=r.choice(['empty','EMPTY','emptyy'])
        try:e=rg(s)
        except Bad:e='ERR'
        def chk(o,e=e,s=s):
            if o=='ERR':return e=='ERR' or bool(re.search(r'[^,(\[\\]"',s[1:-1]) and 'partial-quote '+e) or e
            if e=='ERR':return 'want ERR'
            a,b=o.split('|')
            return a==e and rg(bytes.fromhex(b).decode())==e or e
        cs.append(pv('rg',s,chk))
    check('rg',cs)
if 'PB' in W:
    cs=[]
    def cstr(b,p):
        i=b.find(b'\0',p)
        if i<0:raise Bad()
        try:b[p:i].decode()
        except UnicodeDecodeError:raise Bad()
        return b[p:i],i+1
    def un(f,b,p):
        n=struct.calcsize(f)
        if len(b)<p+n:raise Bad()
        return struct.unpack_from(f,b,p)+(p+n,)
    def ref(t,b):
        t=chr(t)
        def end(p):
            if p!=len(b):raise Bad()
        if t=='R':
            c,p=un('>I',b,0)
            if c==0:end(p);return 'AuthOk'
            if c==3:end(p);return 'AuthClear'
            if c==5:end(p+4);return 'Md5 '+b[4:].hex()
            if c==10:
                o='Sasl'
                while 1:
                    if p>=len(b):raise Bad()
                    if b[p]==0:end(p+1);return o
                    m,p=cstr(b,p);o+=' '+m.hex()
            if c==11:return 'SCont '+b[4:].hex()
            if c==12:return 'SFin '+b[4:].hex()
            return 'AuthU %d'%c
        if t=='S':
            a,p=cstr(b,0);v,p=cstr(b,p);end(p);return 'PS %s %s'%(a.hex(),v.hex())
        if t=='K': a,c,p=un('>II',b,0);end(p);return 'KD %d %d'%(a,c)
        if t=='Z':
            if len(b)!=1 or b not in(b'I',b'T',b'E'):raise Bad()
            return 'Z '+b.decode()
        if t=='T':
            n,p=un('>h',b,0);o='T'
            if n<0:raise Bad()
            for _ in range(n):
                m,p=cstr(b,p);x=un('>IhIhiH',b,p);p=x[-1]
                if x[5]>1:raise Bad()
                o+=' %s,%d,%d,%d,%d,%d,%d'%((m.hex(),)+x[:6])
            end(p);return o
        if t=='D':
            n,p=un('>h',b,0);o='D'
            if n<0:raise Bad()
            for _ in range(n):
                l,p=un('>i',b,p)
                if l==-1:o+=' ~';continue
                if l<0 or len(b)-p<l:raise Bad()
                o+=' ='+b[p:p+l].hex();p+=l
            end(p);return o
        if t=='C':
            a,p=cstr(b,0);end(p)
            m=re.fullmatch(rb'(?:INSERT [^ ]+|SELECT|UPDATE|DELETE|MOVE|FETCH|COPY|MERGE) ([0-9]+)',a)
            v=int(m[1]) if m else 0
            return 'C %s %d'%(a.hex(),v if v<2**63 else 0)
        if t in 'EN':
            p=0;F={}
            while 1:
                if p>=len(b):raise Bad()
                k=b[p];p+=1
                if k==0:end(p);break
                v,p=cstr(b,p);F[chr(k)]=v
                if k==80 and (not re.fullmatch(rb'\+?[0-9]+',v) or int(v)>=2**32):raise Bad()
            g=lambda k:F.get(k,b'').hex()
            return t+' '+' '.join([g('V') if 'V' in F else g('S')]+[g(k) for k in 'CMDHstcn'])+' %d'%int(F.get('P',b'0'))
        if t=='A': a,p=un('>I',b,0);c,p=cstr(b,p);d,p=cstr(b,p);end(p);return 'A %d %s %s'%(a,c.hex(),d.hex())
        if t in 'GH':
            f,n,p=un('>Bh',b,0)
            if f>1 or n<0:raise Bad()
            x=un('>%dH'%n,b,p);end(x[-1])
            if any(y>1 for y in x[:-1]):raise Bad()
            return '%s %d'%(t,f)+''.join(' %d'%y for y in x[:-1])
        if t=='d':return 'd '+b.hex()
        if t in 'I12n3sc':end(0);return 'simple'
        return 'U %d'%ord(t)
    cz=lambda:r.choice([b'',b'a',b'abc','é'.encode(),b'x'*40])+b'\0'
    for _ in range(N):
        t=r.choice('RSKZTDCENAGHdI12n3scXTDCEN')
        if t=='R':
            c=r.choice([0,3,5,10,11,12,7,10]);b=struct.pack('>I',c)+(b'1234' if c==5 else b'SCRAM-SHA-256\0SCRAM-SHA-256-PLUS\0\0' if c==10 else b'r=abc' if c in(11,12) else b'')
        elif t=='S':b=cz()+cz()
        elif t=='K':b=struct.pack('>II',r.getrandbits(32),r.getrandbits(32))
        elif t=='Z':b=r.choice([b'I',b'T',b'E',b'E',b'x'])
        elif t=='T':
            n=r.randrange(0,5);b=struct.pack('>H',n)+b''.join(cz()+struct.pack('>IhIhiH',r.getrandbits(32),r.randrange(-5,9),r.getrandbits(32),r.choice([-1,-2,4,8]),r.choice([-1,20,-2**31]),r.choice([0,1,0,1,0,1,0,1,2])) for _ in range(n))
        elif t=='D':
            n=r.randrange(0,5);b=struct.pack('>H',n)
            for _ in range(n):
                x=r.choice([None,b'',b'ab',b'z'*50]);b+=struct.pack('>i',-1) if x is None else struct.pack('>i',len(x))+x
        elif t=='C':b=r.choice(['INSERT 0 5','INSERT 5','SELECT 12','UPDATE 0','DELETE 9223372036854775807','MOVE 3','FETCH 1','COPY 7','MERGE 77','CREATE TABLE','SELECT','UPDATE x','SELECT 9223372036854775808','INSERT 0 123456789012345678901','COPY','BEGIN','DELETE 0000000000000000000000012','FETCH 5 ','insert 0 1']).encode()+b'\0'
        elif t in 'EN':b=b''.join(k.encode()+(cz() if k!='P' else r.choice([b'5\0',b'4294967296\0',b'x\0',b'\0'][:r.choice([1,1,4])])) for k in r.sample('SVCMDHPpqWstcdnFLR',r.randrange(0,9)))+b'\0'
        elif t=='A':b=struct.pack('>I',r.getrandbits(32))+cz()+cz()
        elif t in 'GH':n=r.randrange(0,5);b=struct.pack('>BH',r.choice([0,1,0,1,2]),n)+b''.join(struct.pack('>H',r.choice([0,1,0,1,0,1,2])) for _ in range(n))
        elif t=='d':b=bytes(r.randrange(256) for _ in range(9))
        else:b=b''
        if r.random()<.25:
            b=bytearray(b);m=r.random();i=r.randrange(len(b)+1)
            if m<.35 and i<len(b):b[i]=r.choice([0,255,128,1,b[i]^1])
            elif m<.6:b=b[:i]
            else:b.insert(i,r.choice([0,0,65,255]))
            b=bytes(b)
        try:e=ref(ord(t),b)
        except Bad:e='ERR'
        cs.append(('PB\t'+(t.encode()+b).hex(),e,repr((t,b))))
    check('PB',cs)
if 'URL' in W:
    cs=[]
    al='ab:/@?#&=+ %é[]"'
    for _ in range(N):
        w=lambda:''.join(r.choice(al) for _ in range(r.randrange(1,6)))
        Q=lambda s:quote(s,safe='')if r.random()<.8 else quote(s,safe='+=')
        u,p,db,an,op=w(),w(),w().replace('/','x'),w(),w();h=r.choice(['h','EX.com','127.0.0.1','[::1]']);po=r.choice([None,1,65535])
        s='postgres'+r.choice(['','ql'])+'://'+Q(u)+':'+Q(p)+'@'+h+(':%d'%po if po else '')+'/'+Q(db)+'?application_name='+Q(an)+'&options='+Q(op)
        cs.append(('PU\t'+H(s),' '.join(map(H,[h.strip('[]').lower(),u,p,db,an,op]))+' %d'%(po or 5432),s))
        n=r.choice([0,3,15,4294967295])
        s='redis'+r.choice(['','s'])+'://'+Q(u)+':'+Q(p)+'@'+h+(':%d'%po if po else '')+r.choice(['/%d'%n+'?','?db=%d&'%n])+'client_name='+Q(an)
        cs.append(('RU\t'+H(s),' '.join(map(H,[h.strip('[]').lower(),u,p,an]))+' %d %d'%(po or 6379,n),s))
    check('URL',cs)
