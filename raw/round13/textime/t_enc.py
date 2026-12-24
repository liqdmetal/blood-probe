import random,base64,urllib.parse,re,string,uuid
from tl import *
random.seed(5)
def rb(n): return bytes(random.getrandbits(8) for _ in range(n))
B=[rb(n) for n in range(0,200)]+[rb(random.randint(0,300)) for _ in range(1500)]+[bytes(random.choice(b'abc -_~!*%+/') for _ in range(random.randint(0,120))) for _ in range(1500)]
A=string.ascii_letters+string.digits+'-._'
K=[A+'~',A+"~/:@!$&'()*+,;=",A+"~/?:@!$'()*,;",A+'*']
def pct(b,k):
    s=''.join(chr(c) if chr(c) in K[k] else '%%%02X'%c for c in b)
    return s.replace('%20','+') if k==3 else s
def encs(b):
    s=base64.b64encode(b).decode();t=base64.urlsafe_b64encode(b).decode();x=base64.b32encode(b).decode();y=base64.b32hexencode(b).decode()
    return [s,s.rstrip('='),t,t.rstrip('='),x,x.rstrip('='),y,y.rstrip('='),b.hex().upper()]+[pct(b,k) for k in range(4)]+['ab'+s+y+b.hex()]
r=Rep('encode-all')
for b,o in zip(B,run(['benc '+h(b) for b in B])):
    g=[us(x) for x in o.split()];w=encs(b);r.ck(g==w,b,[(i,a,c) for i,(a,c) in enumerate(zip(g,w)) if a!=c])
r.done()
# strict decoders vs model: accept iff re-encoding gives same text
def cases(alpha,encf,n):
    for _ in range(n):
        s=encf(rb(random.choice([random.randint(0,12),random.randint(0,150)])))
        for _ in range(random.choice([0,0,1,1,2])):
            i=random.randint(0,len(s));k=random.random();c=random.choice(alpha+'=\n -_+/@[`{az09\x80\xff')
            s=s[:i]+c+s[i:] if k<.3 else s[:i]+c+s[i+1:] if k<.8 else s[:i]+s[i+1:]
        yield s.encode('latin1')
def b64model(s,k):
    al=(string.ascii_uppercase+string.ascii_lowercase+string.digits+('+/' if k<2 else '-_')).encode()
    d=s
    if k in(0,2):
        if len(s)%4:return None
        d=s.rstrip(b'=');
        if len(s)-len(d)!=(-len(d))%4: return None
    elif len(d)%4==1:return None
    if any(c not in al for c in d):return None
    std=bytes(b'+/'[al.index(c)-62] if al.index(c)>61 else c for c in d)
    v=base64.b64decode(std+b'='*(-len(d)%4))
    e=base64.b64encode(v).rstrip(b'=')
    return v if e==std else None
def b64len(s,k):
    al=(string.ascii_uppercase+string.ascii_lowercase+string.digits+('+/' if k<2 else '-_')).encode()
    d=s.split(b'=')[0]
    if any(c not in al for c in d) or len(d)%4==1:return None
    std=bytes(b'+/'[al.index(c)-62] if al.index(c)>61 else c for c in d)
    return base64.b64decode(std+b'='*(-len(d)%4))
r=Rep('b64-decode');r2=Rep('b64-lenient')
for k in range(4):
    C=list(cases(string.ascii_letters,lambda b:encs(b)[k],6000))
    for s,o in zip(C,run(['b64d %d %s'%(k,h(s)) for s in C])):
        a,b=o.split();w=b64model(s,k);r.ck((None if a[0]=='E' else u(a))==w,k,s,a,w)
        w=b64len(s,k);r2.ck((None if b[0]=='E' else u(b))==w,k,s,b,w)
r.done();r2.done()
def b32model(s,k):
    al=(string.ascii_uppercase+'234567' if k<2 else '0123456789ABCDEFGHIJKLMNOPQRSTUV').encode()
    d=s
    if k in(0,2):
        if len(s)%8:return None
        d=s.rstrip(b'=')
        if len(s)-len(d)!=(-len(d))%8:return None
    if len(d)%8 in(1,3,6):return None
    if any(c not in al for c in d):return None
    n=0
    for c in d:n=n*32+al.index(c)
    bits=len(d)*5;ex=bits%8
    if n&((1<<ex)-1):return None
    return (n>>ex).to_bytes(bits//8,'big')
r=Rep('b32-decode')
for k in range(4):
    C=list(cases(string.ascii_uppercase,lambda b:encs(b)[4+k],6000))
    for s,o in zip(C,run(['b32d %d %s'%(k,h(s)) for s in C])):
        a=o.strip();w=b32model(s,k);r.ck((None if a[0]=='E' else u(a))==w,k,s,a,w)
r.done()
C=[c.decode('latin1') for c in cases('abcdefABCDEFgG',lambda b:''.join(random.choice([x,x.upper()]) for x in b.hex()),8000)]
r=Rep('hex-decode')
for s,o in zip(C,run(['hexd '+h(s) for s in C])):
    a=o.strip();w=bytes.fromhex(s) if re.fullmatch('([0-9a-fA-F]{2})*',s) else None;r.ck((None if a[0]=='E' else u(a))==w,s,a)
    if w is None:
        e=len(s.encode()) if len(s.encode())%2 else next(i for i,c in enumerate(s.encode()) if chr(c) not in string.hexdigits)
        r.ck(a=='E%d'%e,'offset',s,a,e)
r.done()
# percent decode
C=[]
for _ in range(12000):
    n=random.choice([4,20,90])
    C.append(b''.join(random.choice([b'a',b'+',b'%41',b'%c3%A9',b'\xc3\xa9',b'%2B',b'%2b',b'%',b'%4',b'%zz',b'%ff',b'%00','中'.encode(),b'%F0%9f%98%80',b'z'*9] if random.random()<.25 else [b'a',b'+',b'%41',b'%c3%A9',b'%E4%B8%AD',b'\xc3\xa9',b'%2B',b'q'*random.randint(1,30)]) for _ in range(random.randint(0,n))))
def pd(s,plus):
    o=bytearray();i=0
    while i<len(s):
        if s[i]==37:
            if not re.fullmatch(b'[0-9a-fA-F]{2}',s[i+1:i+3]):return i
            o.append(int(s[i+1:i+3],16));i+=3
        else:o.append(32 if plus and s[i]==43 else s[i]);i+=1
    return bytes(o)
r=Rep('percent-decode')
for s,o in zip(C,run(['pctd '+h(s) for s in C])):
    f=o.split()
    for j,pl in((0,0),(1,1)):
        w=pd(s,pl);r.ck(f[j]==('E%d'%w if isinstance(w,int) else h(w)),s,f[j],w)
    w=pd(s,0)
    good=isinstance(w,bytes)
    if good:
        try:w.decode()
        except UnicodeDecodeError:good=False
    r.ck((f[2]==h(b'q'+w)) if good else f[2][0]=='E','push',s,f[2],w)
    w=urllib.parse.unquote_to_bytes(s.replace(b'+',b' ')).decode('utf-8','replace');r.ck(us(f[3])=='q'+w,'lossy',s,us(f[3]),w)
r.done()
C=[s.decode() for s in C[:4000]]+[''.join(random.choice(['a','=','&','&','+','%26','%3d','é','%C3%A9','b','%']) for _ in range(random.randint(0,40))) for _ in range(12000)]
r=Rep('next_param')
for s,o in zip(C,run(['params '+h(s) for s in C])):
    w=[]
    for p in s.split('&'):
        if not p:continue
        a,_,b=p.partition('=');x=pd(a.encode(),1);y=pd(b.encode(),1)
        try:
            assert isinstance(x,bytes) and isinstance(y,bytes);x.decode();y.decode()
        except Exception:w.append('ERR');break
        w+=[h(x),h(y)]
    g=o.split()[1:]
    if 'ERR' in g:g=g[:g.index('ERR')+1]
    r.ck(g==w,s,g,w)
r.done()
# utf8/utf16
def ru8():
    return b''.join(random.choice([b'a',b'abcdefghijklmnopqr','é'.encode(),'中'.encode(),'😀'.encode(),b'\xff',b'\xe4\xb8',b'\xf0\x9f\x98',b'\xc3',b'\x80',b'\xed\xa0\xbd',b'\xed\xb8\x80',b'\xc0\x80',b'\xf4\x90\x80\x80',b'\xe0\x9f\xbf',b'\xf4\x8f\xbf\xbf',b'\x00']) for _ in range(random.randint(0,12)))
C=[ru8() for _ in range(30000)]
r=Rep('utf8-lossy/utf16')
for s,o in zip(C,run(['u8 '+h(s) for s in C])):
    f=o.split();w=s.decode('utf-8','replace');r.ck(us(f[0])==w,s,us(f[0]),w);r.ck(u(f[1])==w.encode('utf-16-be'),s)
    try:x=s.decode('utf-8','surrogatepass');bad=re.search('[\ud800-\udbff][\udc00-\udfff]',x)
    except UnicodeDecodeError:bad=True
    r.ck(f[2][0]=='E' if bad else u(f[2])==x.encode('utf-16-be','surrogatepass'),'wtf8',s,f[2])
r.done()
C=[]
for _ in range(30000):
    C.append(b''.join(random.choice([b'\0a',b'\0a'*17,b'\0\xe9',b'\x4e\x2d',b'\xd8\x3d',b'\xde\x00',b'\xd8\x3d\xde\x00',b'\xff\xff',b'\xdf\xff',b'\xdb\xff']) for _ in range(random.randint(0,12))))
r=Rep('utf16-dec');Q=[(c,random.randint(0,len(c)//2)) for c in C]
for (s,k),o in zip(Q,run(['u16 %s %d'%(h(s),k) for s,k in Q])):
    f=o.split()
    try:w=h(s.decode('utf-16-be'))
    except UnicodeDecodeError as e:w='E%d'%(e.start//2)
    r.ck(f[0]==w,'strict',s.hex(),f[0],w)
    x=s.decode('utf-16-be','surrogatepass');ww=x.encode('utf-8','surrogatepass')
    r.ck(us(f[1])==re.sub('[\ud800-\udfff]','\ufffd',x),'lossy',s.hex());r.ck(u(f[2])==ww==u(f[3]),'wtf8',s.hex(),k,f[2],f[3])
r.done()
# uuid
C=[]
for _ in range(6000):
    s=str(uuid.UUID(int=random.getrandbits(128)))
    if random.random()<.3:s=s.upper()
    if random.random()<.5:
        i=random.randint(0,len(s));c=random.choice('0gG-:@/`aF é{');s=random.choice([s[:i]+c+s[i:],s[:i]+c+s[i+1:],s[:i]+s[i+1:]])
    C.append(s)
r=Rep('uuid')
for s,o in zip(C,run(['uuid '+h(s) for s in C])):
    ok=re.fullmatch('[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',s)
    r.ck(o.startswith('OK '+s.lower()+' %d '%int(s[14],16)) if ok else o[:3]=='ERR',s,o)
r.done()
Q=[(random.getrandbits(48),random.getrandbits(12),random.getrandbits(62)) for _ in range(2000)]
r=Rep('uuid7')
for (a,b,c),o in zip(Q,run(['u7 %d %d %d'%q for q in Q])): r.ck(o==str(uuid.UUID(int=a<<80|7<<76|b<<64|2<<62|c))+' 7',a,b,c,o)
r.done()
