import random,re,posixpath,ntpath,sys
from tl import *
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 6)
AL=['a','a','b','b','c',' ','\n','\r\n','\r','\t',',','é','中','\u00a0','😀','-','A','B','\x0b','\x0c','\u2028','\x1c']
def s(n):return ''.join(random.choice(AL) for _ in range(random.randint(0,n)))+random.choice(['','','x'*random.randint(1,70)])+''.join(random.choice(AL) for _ in range(random.randint(0,n//2)))
def nd(t):
    k=random.random()
    if k<.5 and t:
        i=random.randint(0,len(t)-1);return t[i:i+random.choice([1,1,2,3,20])]
    return random.choice(['a','aa','ab',',','é','中','','xx','x','\n','ba','x'*17,'"','x'*40])
Q=[]
for _ in range(30000):
    t=s(random.choice([3,10,30,80]));Q.append((t,nd(t),random.choice(['','a','é','zzzz','aa','y'*30])))
WS=' \t\n\r\x0b\x0c'
def osa(a,b):
    a=a.encode();b=b.encode();d=[[0]*(len(b)+1) for _ in range(len(a)+1)]
    for i in range(len(a)+1):d[i][0]=i
    for j in range(len(b)+1):d[0][j]=j
    for i in range(1,len(a)+1):
        for j in range(1,len(b)+1):
            d[i][j]=min(d[i-1][j]+1,d[i][j-1]+1,d[i-1][j-1]+(a[i-1]!=b[j-1]))
            if i>1 and j>1 and a[i-1]==b[j-2] and a[i-2]==b[j-1]:d[i][j]=min(d[i][j],d[i-2][j-2]+1)
    return d[-1][-1]
R={k:Rep('text '+k,6) for k in('find/rfind/count','replace','split','splitn','lines','words','trim','trim_matches','osa')}
def ck(k,ok,*i):R[k].ck(ok,*i)
isws=lambda c:c in ' \t\n\r\x0c\x0b'
for (t,n,r),x in zip(Q,run(['txt '+' '.join(map(h,q)) for q in Q])):
    try:
        i=x.index(' S');head=x[:i].split();rest=x[i:]
        g=lambda a,b:[us(y) for y in rest[rest.index(' '+a)+2:(rest.index(' '+b) if b else len(rest))].split()]
        tb=t.encode();nb=n.encode()
        ck('find/rfind/count',[int(v) for v in head[:3]]==[tb.find(nb) if nb in tb else 999999,tb.rfind(nb) if nb in tb else 999999,tb.count(nb) if nb else 0],t,n,head)
        ck('replace',us(head[3])==(t.replace(n,r) if n else t),t,n,r,us(head[3]))
        if n:ck('split',g('S','M')==t.split(n),t,n,g('S','M'));ck('splitn',g('M','L')==t.split(n,2),t,n,g('M','L'))
        w=t.split('\n')
        w=[(y[:-1] if y.endswith('\r') else y) for y in w]
        if w and w[-1]=='' and (t=='' or t.endswith('\n')):w.pop()
        ck('lines',g('L','V')==w==g('V','W'),repr(t),g('L','V'),w)
        W=re.split('[ \t\n\r\x0b\x0c]+',t.strip(WS));W=[y for y in W if y]
        W2=re.split('[ \t\n\r\x0c]+',t);W2=[y for y in W2 if y]
        ck('words',g('W','T') in(W,W2),repr(t),g('W','T'),W)
        f=rest[rest.index(' T')+2:].split()
        ck('trim',us(f[0]) in(t.strip(WS),t.strip(' \t\n\r\x0c')),repr(t),us(f[0]))
        ck('trim_matches',us(f[1])==(t.strip(n) if n else t),repr(t),repr(n),us(f[1]))
        if len(t)<50 and len(n)<50:ck('osa',f[2]==str(osa(t,n)),repr(t),repr(n),f[2],osa(t,n))
    except (ValueError,IndexError) as e:print('EXC',e,repr(t),repr(n),x[:300])
for v in R.values():v.done()
Q=[]
for _ in range(20000):
    a=''.join(random.choice('abcAB01') for _ in range(random.randint(0,random.choice([3,9,20,40]))));b=a
    for _ in range(random.randint(0,5)):
        i=random.randint(0,len(b));b=random.choice([b[:i]+b[i+1:],b[:i]+random.choice('abAz\x01"é')+b[i:],b[:i]+b[i+1:i+2]+b[i:i+1]+b[i+2:],b.swapcase()])
    if random.random()<.3:b=random.choice(['0','18446744073709551615','18446744073709551616','9223372036854775807','9223372036854775808','-9223372036854775808','-9223372036854775809','+5','-0','+','-','','00012','1_0',' 1','99999999999999999999999','1x','٣',str(random.getrandbits(64)),'-'+str(random.getrandbits(63))])
    if random.random()<.1:a+=random.choice(['é\x7f\x85','\n\t\r\0\\"','中'])
    Q.append((a,b))
def quo(t):
    o=''
    for c in t:o+={'\\':'\\\\','"':'\\"','\n':'\\n','\r':'\\r','\t':'\\t','\0':'\\0'}.get(c,'\\x%02x'%ord(c) if ord(c)<32 or ord(c)==127 else c)
    return '"'+o+'"'
def pi(t,lo,hi,neg):
    if not re.fullmatch(r'[+-]?[0-9]+' if neg else r'\+?[0-9]+',t):return 'N'
    v=int(t);return str(v) if lo<=v<=hi else 'N'
def lowa(t):return ''.join(chr(ord(c)+32) if 'A'<=c<='Z' else c for c in t)
r=Rep('text misc')
w1252=lambda b:''.join(bytes([c]).decode('cp1252') if c not in(0x81,0x8d,0x8f,0x90,0x9d) else chr(c) for c in b)
for (a,b),x in zip(Q,run(['misc %s %s'%(h(a),h(b)) for a,b in Q])):
    d=osa(a,b);A,B=a.encode(),b.encode()
    w=[str(d) if d<=k else 'N' for k in(0,1,2,3,5)]+['<' if A<B else '=' if A==B else '>',h('z'+a.rjust(7,'é')+b.ljust(9,'-')),h(quo(a)),h(w1252(A)),pi(b,0,2**64-1,0),pi(b,-2**63,2**63-1,1),h(a*3)]+[','.join(str(q).lower() if isinstance(q,bool) else str(q) for q in(b in a,a.startswith(b),a.endswith(b),len(a),lowa(a)==lowa(b)))]
    r.ck(x.split()==w,repr(a),repr(b),[(i,g,q) for i,(g,q) in enumerate(zip(x.split(),w)) if g!=q])
r.done()
Q=[]
for _ in range(20000):
    a=''.join(random.choice('abABkKsS -éÉ') for _ in range(random.randint(0,80)));n=random.choice(['a','Ab','k','é','kS','  ','','-a','bAbab']) if random.random()<.5 or not a else a[(i:=random.randrange(len(a))):i+random.randint(1,30)].swapcase().replace('É','é')
    Q.append((a,n))
r=Rep('find_fold')
for (a,n),x in zip(Q,run(['eqf %s %s'%(h(a),h(n)) for a,n in Q])):
    A=lowa(a).encode();N=lowa(n).encode();w=str(A.find(N)) if N in A else 'N';r.ck(x.split()[1]==w,repr(a),repr(n),x,w)
r.done()
# paths
def comp(win):return random.choice(['a','b','A','a.txt','.bashrc','..','.','','...','x.tar.gz','a.','.a.b','é','a b','lib','..a','a.txt.'])
def path(win):
    sp=random.choice(['\\','/','\\']) if win else '/'
    p=''
    for i in range(random.randint(0,random.choice([3,6]))):p+=(random.choice(['\\','/',sp,sp+sp] if i else ['']) if win else random.choice(['/','/','/','//']) if i else '')+comp(win)
    p=random.choice(['','','/','/','//','../','./'] if not win else ['','C:\\','C:','c:/','\\','\\\\srv\\sh\\','D:\\','../','\\\\?\\C:\\','//srv/sh/','\\\\.\\COM1'])+p
    return p+random.choice(['','','/'] if not win else ['','','\\'])
def suf(p):
    f=posixpath.basename(p.rstrip('/'))
    if f in('','.','..'):return None,None
    i=f.rfind('.')
    return f,(f[i+1:] if i>0 else None)
R={k:Rep('posix '+k,6) for k in('normalize','join','relative','parent','file_name','ext','is_abs','is_under')}
Q=[(path(0),path(0)) for _ in range(40000)]
def nrm(p):
    q=posixpath.normpath(p);return q[1:] if q.startswith('//') else q
for (p,q),x in zip(Q,run(['path p %s %s'%(h(p),h(q)) for p,q in Q])):
    f=x.split();g=[us(y) for y in f[:7]]
    R['normalize'].ck(g[0]==nrm(p),p,g[0],nrm(p))
    R['join'].ck(nrm(g[1])==nrm(posixpath.join(p,q)),p,q,g[1],posixpath.join(p,q))
    a,b=nrm(p),nrm(q)
    if a.startswith('/')==b.startswith('/'):
        ups=lambda z:len([c for c in z.split('/') if c=='..'])
        w='' if not a.startswith('/') and ups(a)>ups(b) else posixpath.relpath(b,a) if a.startswith('/') else posixpath.relpath('/r/s/t/u/v/w/x/y/z/'+b,'/r/s/t/u/v/w/x/y/z/'+a)
        R['relative'].ck(g[2]==w,p,q,g[2],w)
    fn,e=suf(p)
    R['file_name'].ck(g[4]==(fn or 'NONE'),p,g[4],fn)
    if fn and not(fn.endswith('.')):R['ext'].ck(g[5]==(e or 'NONE'),p,g[5],e)
    R['is_abs'].ck((f[7]=='1')==p.startswith('/'),p,f[7])
    pt=p.rstrip('/')
    if pt:
        d=posixpath.dirname(pt).rstrip('/') or ('/' if pt.startswith('/') else '.')
        R['parent'].ck(nrm(g[3])==nrm(d),p,g[3],d)
    if '..' not in p.split('/') and '..' not in q.split('/') and p and q and p.startswith('/')==q.startswith('/') and '.' not in p.split('/') and '.' not in q.split('/') and '//' not in p+q:
        R['is_under'].ck((f[8]=='1')==(a!=b and (a.startswith(b.rstrip('/')+'/'))),p,q,f[8])
for v in R.values():v.done()
R={k:Rep('win '+k,10) for k in('normalize','join','relative','file_name')}
Q=[(path(1),path(1)) for _ in range(30000)]
for (p,q),x in zip(Q,run(['path w %s %s'%(h(p),h(q)) for p,q in Q])):
    f=x.split();g=[us(y) for y in f[:7]]
    if p[:4]=='\\\\?\\' or p[:4]=='\\\\.\\' or q[:4] in('\\\\?\\','\\\\.\\'):continue
    N=ntpath.normpath
    R['normalize'].ck(g[0].rstrip('\\')==N(p).rstrip('\\') or p=='',repr(p),g[0],N(p))
    R['join'].ck(N(g[1]).lower()==N(ntpath.join(p,q)).lower(),repr(p),repr(q),g[1],ntpath.join(p,q))
    da,db=ntpath.splitdrive(N(p)),ntpath.splitdrive(N(q))
    if da[0].lower()==db[0].lower() and da[0] and da[1][:1]=='\\'==db[1][:1]:
        w=ntpath.relpath(N(q),N(p));R['relative'].ck(g[2]==w,repr(p),repr(q),g[2],w)
for v in R.values():v.done()
# RFC3986 view
def uri():
    A='abc:/?#@[]\\.%20 %4a-!$&\'()*+,;=é^|"'
    s_=random.choice(['http','HTTP','a+b.c-1','1a','','mailto','urn'])+random.choice([':','://','://','://',''])+random.choice(['','u@','u:p@','u%41@','a:b:c@','u%4@'])+random.choice(['h','ex.com','EX.COM','[::1]','[v1.a:b]','[::1','[::g]','[1:2:3:4:5:6:7:8]','[1:2:3:4:5:6:7:8:9]','[::ffff:1.2.3.4]','[1::2::3]','[::1.2.3.256]','','a%20b','a%zz','h_x','~h','127.1','[]','[v.a]','[1:2:3:4:5:6:7::]','[::1%25eth0]',"a!$&'()*+,;=b"])+random.choice(['','',':',':80',':0',':65535',':65536',':8a',':00080'])+random.choice(['','/','/a/b','/a%20b','/a b','/%zz','/:@!$&\'()*+,;=~-._','/[','a','//'])+random.choice(['','?','?a=b/?:@','?a?b','?[','?%4','?^'])+random.choice(['','#','#a/?:@','#a#b','#%zz','#['])
    if random.random()<.15:
        i=random.randint(0,len(s_));s_=s_[:i]+random.choice(A)+s_[i:]
    return s_
P=r"[^\x00-\x20\\\\\x7f/?#]"
import ipaddress
def rv(s):
    m=re.fullmatch(rf"([A-Za-z][A-Za-z0-9+.\-]*):(?://(?:((?:[A-Za-z0-9\-._~!$&'()*+,;=:]|%[0-9A-Fa-f]{{2}})*)@)?(\[[^\]]*\]|(?:[A-Za-z0-9\-._~!$&'()*+,;=]|%[0-9A-Fa-f]{{2}})*)(?::([0-9]*))?((?:/{P}*)*)|(/?(?:{P}+(?:/{P}*)*)?))(?:\?((?:{P}|[/?])*))?(?:#((?:{P}|[/?#])*))?",s,re.A)
    if not m:return None
    sc,ui,ho,po,p1,p2,q,f=m.groups()
    if ho and ho[0]=='[':
        i=ho[1:-1]
        if not re.fullmatch(r"[vV][0-9A-Fa-f]+\.[A-Za-z0-9\-._~!$&'()*+,;=:]+",i):
            if '%' in i:return None
            try:ipaddress.IPv6Address(i)
            except ValueError:return None
    if po and int(po)>65535:return None
    return [sc,ui or '',ho or '',po.lstrip('0') or '0' if po else 'N',(p1 or '/') if ho is not None else p2,q,f]
Q=[uri() for _ in range(40000)];r=Rep('url parse_view RFC3986',15);n=0
for s_,x in zip(Q,run(['view '+h(s_) for s_ in Q])):
    w=rv(s_)
    if w is None:r.ck(x[:3]=='ERR',repr(s_),x);continue
    n+=1
    if x[:2]!='OK':r.ck(False,repr(s_),x,w);continue
    f=x.split()[1:];g=[us(f[0]),us(f[1]),us(f[2]),f[3],us(f[4])]+[None if y=='N' else us(y) for y in f[5:]]
    r.ck(g==w,repr(s_),g,w)
r.done();print('valid',n)
