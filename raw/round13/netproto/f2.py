from lib import *
import ipaddress
seed=int(sys.argv[1]); N=int(sys.argv[2]); which=sys.argv[3:] ; r=random.Random(seed)
def on(x): return not which or x in which
tok=rb"[!#$%&'*+\-.^_`|~0-9A-Za-z]+"
TK=re.compile(tok+rb'\Z')
METH=[b'GET',b'HEAD',b'POST',b'PUT',b'DELETE',b'PATCH',b'OPTIONS',b'CONNECT',b'TRACE',b'QUERY']
def hostok(v):
    m=re.match(rb'(\[([^\]]*)\]|(?:[A-Za-z0-9\-._~!$&\'()*+;=]|%[0-9A-Fa-f]{2})+)(?::([0-9]+))?\Z',v)
    if not m: return False
    if m[2] is not None:
        try: 
            if b'%' in m[2]: return False
            ipaddress.IPv6Address(m[2].decode())
        except Exception: return False
    return m[3] is None or 1<=int(m[3])<=65535
pc=rb"(?:[A-Za-z0-9\-._~!$&'()*+,;=:@/]|%[0-9A-Fa-f]{2})*"
qc=rb"(?:[A-Za-z0-9\-._~!$&'()*+,;=:@/?\[\]]|%[0-9A-Fa-f]{2})*"
PQ=re.compile(rb'(/'+pc+rb')(?:\?('+qc+rb'))?\Z'); PQ0=re.compile(rb'((?:/'+pc+rb')?)(?:\?('+qc+rb'))?\Z')
def ows(v): return v.strip(b' \t')
def req(b):
    e=b.find(b'\r\n\r\n')
    if e<0:
        return 'MORE'
    lines=b[:e+2].split(b'\r\n')[:-1]
    m=re.match(rb'('+tok+rb') ([\x21-\x7e]+) HTTP/([0-9])\.([0-9])\Z',lines[0])
    if not m: return 'REF 400'
    if len(lines)-1>32: big=True
    else: big=False
    meth,tg=m[1],m[2]
    if meth not in METH: return 'REF 501'
    if m[3]!=b'1': return 'REF 505'
    minor=int(m[4]); auth=None
    if meth==b'CONNECT':
        if not hostok(tg) or not re.search(rb':[0-9]+\Z',tg): return 'REF 400'
        auth=tg
    elif tg[:1]==b'/':
        mm=PQ.match(tg)
        if not mm: return 'REF 400'
    elif tg==b'*' and meth==b'OPTIONS': pass
    else:
        mm=re.match(rb'(?i:https?)://([^/?]*)(.*)\Z',tg)
        if not mm or not hostok(mm[1]) or not PQ0.match(mm[2]): return 'REF 400'
        auth=mm[1]
    host=0;cl=None;te=False;conn=set();ex=False;up=False;teuns=False;hd={}
    if big: return 'REF 431'
    for l in lines[1:]:
        n,c,v=l.partition(b':')
        if not c or not TK.match(n) or re.search(rb'[\x00-\x08\x0a-\x1f\x7f]',v): return 'REF 400'
        n=n.lower(); v=ows(v); hd.setdefault(n,v)
        if n==b'host':
            if host or not hostok(v): return 'REF 400'
            host=1
        elif n==b'content-length':
            if not re.match(rb'[0-9]+\Z',v) or int(v)>=2**64 or te or (cl is not None and cl!=int(v)): return 'REF 400'
            cl=int(v)
        elif n==b'transfer-encoding':
            if te or cl is not None or minor==0: return 'REF 400'
            cs=[ows(x) for x in v.split(b',')]
            if any(not TK.match(x) for x in cs) or cs[-1].lower()!=b'chunked' or any(x.lower()==b'chunked' for x in cs[:-1]): return 'REF 400'
            te=True; teuns=len(cs)>1
        elif n==b'connection':
            for t in v.split(b','):
                t=ows(t).lower()
                if t==b'': continue
                if not TK.match(t) or t in(b'host',b'content-length',b'transfer-encoding'): return 'REF 400'
                conn.add(t)
        elif n==b'expect' and minor>=1:
            if v.lower()!=b'100-continue': return 'REF 417'
            ex=True
        elif n==b'upgrade':
            if not all(re.match(tok+rb'(/'+tok+rb')?\Z',ows(x)) for x in v.split(b',')): return 'REF 400'
            up=True
    if minor>=1 and not host: return 'REF 400'
    if meth==b'TRACE' and (cl or te): return 'REF 400'
    if te: return 'REF 501'
    if auth is not None: hd[b'host']=auth
    n=cl or 0
    if n>100000: return 'REF 413'
    if len(b)<e+4+n: return 'MORE'
    ka= False if b'close' in conn else True if minor>=1 else b'keep-alive' in conn
    U=minor>=1 and b'close' not in conn and b'upgrade' in conn and up
    out=f"OK {meth.decode()} {tg.hex()}|{minor} {n} {'K' if ka else 'C'}{'E' if ex else '-'}{'U' if U else '-'} {len(lines)-1} {b[len(lines[0])+2:e+2].hex()} {e+4+n}"
    for x in (b'host',b'x-a',b'range',b'accept-encoding',b'if-none-match',b'content-type'):
        out+=' '+('='+hd[x].hex() if x in hd else '~')
    return out
def mkreq():
    m=r.choice(METH+[b'GET']*8+[b'get',b'FOO',b'G@T'])
    t=r.choice([b'/',b'/a/b?c=d',b'/'+b'x'*r.randrange(0,70),b'/a%20b?x=%zz',b'/[x]',b'/a?b[c]=d',b'*',b'http://a.com/x?y',b'HTTPS://[::1]:80',b'http://a:0/',b'http://h?q',b'http://u@h/',b'a.com:443',b'[::1]:1',b'a.com',b'/a#b',b'/a|b',b'//x/..',b'/a?'+b'q'*r.randrange(0,60)+b'?/:@',b'http:///x',b'ftp://a/',b'/%4',b'?x'])
    h=[]
    if r.random()<.95: h.append(b'Host: '+r.choice([b'a.com']*5+[b'A-b.c:8080',b'[::1]',b'[::1]:99',b'[1::2::3]',b'a,b',b'a b',b'',b'a:',b'a:0',b'a:65536',b'a:00080',b'%41',b'%4',b'1.2.3.4',b'x'*r.randrange(1,60),b'u@h',b'[fe80::1%25a]',b'[::ffff:1.2.3.4]',b':80',b'a_b']))
    for _ in range(r.choice([0,0,1,2,3,3,5,8,33])):
        h.append(r.choice([b'X-A: '+b'v'*r.randrange(0,70),b'x-a:y',b'X-A:\t  z \t',b'Content-Length: 3',b'content-length:3',b'Content-Length: 03',b'Content-Length: +3',b'Content-Length: 3, 3',b'Content-Length: 5',b'CONTENT-LENGTH: 0',b'Content-Length:',b'Content-Length: 99999999999999999999',b'Content-Length: 18446744073709551616',b'Content-Length: 18446744073709551619',b'Content-Length: 000000000000000000003',b'Content-Length: 200000',
          b'Transfer-Encoding: chunked',b'transfer-encoding: CHUNKED ',b'Transfer-Encoding: gzip, chunked',b'Transfer-Encoding: chunked, chunked',b'Transfer-Encoding: identity',b'Transfer-Encoding:',b'Transfer-Encoding: chunked;a=b',b'Transfer-Encoding: \x0bchunked',
          b'Connection: close',b'Connection: Keep-Alive',b'Connection: upgrade, x',b'connection: , ,close',b'Connection: a b',b'Connection: host',b'Connection: Transfer-Encoding',b'Connection:',
          b'Upgrade: websocket',b'Upgrade: h2c, a/1.1',b'Upgrade:',b'Upgrade: a/',b'Expect: 100-continue',b'Expect: 100-CONTINUE',b'Expect: x',b'Range: bytes=0-1',b'Accept-Encoding: gzip',b'If-None-Match: "a"',b'if-modified-since: x',b'If-Range: z',
          b'Content-Type: a/b',b'Cookie: a=b; c=d',b'User-Agent: '+b'u'*r.randrange(0,50),b' folded',b'\tfolded',b'Name : v',b'No-colon',b': v',b'\xff: v',b'N\x00: v',b'V: \x00',b'V: \xff\x80',b'V: a\rb',b'V: a\nb',b'Host: b',b'X-Host: q',b'hosu: q',b'Hosts: q',b'content-lengtg: 9',b'Transfer_Encoding: chunked',b"!#$%&'*+-.^_`|~: ok"]))
    if r.random()<.3: r.shuffle(h)
    b=m+b' '+t+b' HTTP/'+r.choice([b'1.1']*8+[b'1.0',b'1.0',b'1.2',b'2.0',b'1.10',b'1.',b'1.1 ',b'0.9'])+b'\r\n'+b''.join(x+b'\r\n' for x in h)+b'\r\n'
    return b+b'x'*r.choice([0,0,3,3,3,5,2,8])
def mut(b,alpha=b'\r\n 0:\x00\t\xff,-aA'):
    b=bytearray(b)
    for _ in range(r.choice([1,1,2])):
        k=r.random(); i=r.randrange(len(b)+1)
        if k<.35 and i<len(b): b[i]=r.choice(alpha)
        elif k<.6: b[i:i]=bytes([r.choice(alpha)])
        elif k<.85: del b[i:i+1]
        else: b=b[:i]
    return bytes(b)
def norm(o):
    # drop path/query fields: OK meth target path query minor...
    if not o.startswith('OK '): return o
    f=o.split(' '); return ' '.join(f[:3])+'|'+' '.join(f[5:])
if on('RQ'):
    cs=[]
    for i in range(N):
        b=mkreq() or b'G'
        if r.random()<.4: b=mut(b)
        w=req(b)
        def ck(o,w=w,b=b):
            if len(o)<6 and b in(b'',b'G'): return True
            a,c=o.split('\t')
            if a!=c and not (c.startswith('REF') and a.startswith('REF')): return 'INCONS '+w
            if w=='MORE' : return True if a=='MORE' or a.startswith('REF') else w
            if norm(a)==w: return True
            if w.startswith('REF') and a.startswith('REF'): return True
            return w
        cs.append((f'RQ\t{H(b)}\t{cuts(r,len(b))}',ck,repr(b)))
    check('request',cs)
# ------------- replies
from f1ref import chunked
def rep(b,head):
    e=b.find(b'\r\n\r\n')
    if e<0: return 'ERR'
    lines=b[:e+2].split(b'\r\n')[:-1]
    m=re.match(rb'HTTP/1\.([01]) ([1-9][0-9][0-9]) ([^\x00-\x08\x0a-\x1f\x7f]*)\Z',lines[0])
    if not m: return 'ERR'
    minor=int(m[1]); st=int(m[2]); cl=None;te=False
    for l in lines[1:]:
        n,c,v=l.partition(b':')
        if not c or not TK.match(n) or re.search(rb'[\x00-\x08\x0a-\x1f\x7f]',v): return 'ERR'
        n=n.lower(); v=ows(v)
        if n==b'content-length':
            if not re.match(rb'[0-9]+\Z',v) or int(v)>=2**64 or te or (cl is not None and cl!=int(v)): return 'ERR'
            cl=int(v)
        elif n==b'transfer-encoding':
            if te or cl is not None or minor==0 or v.lower()!=b'chunked': return 'ERR'
            te=True
        elif n==b'connection':
            for t in v.split(b','):
                t=ows(t)
                if t and not TK.match(t): return 'ERR'
    if len(lines)-1>10**9: return 'ERR'
    if st<200 and (cl is not None or te) or st==204 and te or st in(204,205) and cl: return 'ERR'
    body=b[e+4:]; tr=b''
    if head or st in(204,304) or st<200: body=b''
    elif te:
        s,o,p=chunked(body)
        if s!='DONE': return 'ERR'
        k=body[:p]; 
        # trailers
        q=0
        while 1:
            x=k.find(b'\r\n',q); n=int(re.match(rb'[0-9a-fA-F]+',k[q:x])[0],16); q=x+2
            if n==0: break
            q+=n+2
        tr=k[q:-2]; body=o
    elif cl is not None:
        if len(body)<cl: return 'ERR'
        body=body[:cl]
    if st==205 and body: return 'ERR'
    hs=b[len(lines[0])+2:e+2]
    f=lambda z: z.decode('utf8','replace').encode().hex()
    return f'OK {st} {f(hs)} {body.hex()} {f(tr)}'
if on('RP'):
    cs=[]
    for i in range(N):
        h=[]
        for _ in range(r.choice([0,1,1,2,3])):
            h.append(r.choice([b'Content-Length: 3']*3+[b'Transfer-Encoding: chunked']*3+[b'Content-Length: 0',b'content-length: 3 ',b'Content-Length: 3x',b'Transfer-Encoding: gzip, chunked',b'transfer-ENCODING:Chunked',b'X: \xff\xe9',b'Connection: transfer-encoding',b'Connection: a b',b'X-Y: 1',b'Date : x',b' f',b'Server: a\x01',b'Set-Cookie: a=b']))
        b=r.choice([b'HTTP/1.1 ']*8+[b'HTTP/1.0 ',b'HTTP/2.0 ',b'http/1.1 '])+r.choice([b'200 OK']*8+[b'204 N',b'304 N',b'205 R',b'101 S',b'999 ',b'099 x',b'200',b'2000 x',b'404 \xffx',b'500 ',b'20 x'])+b'\r\n'+b''.join(x+b'\r\n' for x in h)+b'\r\n'
        if any(b'hunked' in x for x in h): b+=r.choice([b'3\r\nabc\r\n0\r\n\r\n',b'3;x=y\r\nabc\r\n1\r\nz\r\n0\r\nT: v\r\nU: \xff\r\n\r\n',b'0\r\n\r\n',b'3\r\nab'])
        else: b+=r.choice([b'abc',b'abcdef',b'',b'ab'])
        if r.random()<.3: b=mut(b)
        hd=r.random()<.1; w=rep(b,hd)
        def ck(o,w=w,b=b,hd=hd):
            if len(o)<6 and b in(b'',b'G'): return True
            a,c=o.split('\t')
            if a=='ERR' and re.search(rb'[ \t]\r\n',b) and b'hunked' in b: return True
            if a!=w: return w
            st=re.match(rb'HTTP/1.. 1(?!01)',b)
            if st: return True
            if c!=a and not (a=='ERR' and c in('MORE','ERR2')): return 'INCONS '+w
            return True
        cs.append((f'RP\t{H(b)}\t{int(hd)}\t{cuts(r,len(b))}',ck,repr(b)))
    check('reply',cs)
def rds(p):
    out='';i=p
    while i:
        if i.startswith('../'): i=i[3:]
        elif i.startswith('./'): i=i[2:]
        elif i.startswith('/./'): i=i[2:]
        elif i=='/.': i='/'
        elif i.startswith('/../'): i=i[3:]; out=out[:out.rfind('/')] if '/' in out else ''
        elif i=='/..': i='/'; out=out[:out.rfind('/')] if '/' in out else ''
        elif i in('.','..'): i=''
        else:
            k=i.find('/',1); k=len(i) if k<0 else k
            out+=i[:k]; i=i[k:]
    return out
URE=re.compile(r'^(?:([^:/?#]+):)?(?://([^/?#]*))?([^?#]*)(?:\?([^#]*))?(?:#(.*))?',re.S)
def resolve(base,ref):
    bs,ba,bp,bq=base
    s,a,p,q,f=URE.match(ref).groups()
    if s is not None: return s.lower(),a,rds(p),q
    if a is not None: return bs,a,rds(p),q
    if p=='': return bs,ba,bp,(q if q is not None else bq)
    if p[0]=='/': return bs,ba,rds(p),q
    return bs,ba,rds((bp[:bp.rfind('/')+1] if bp else '/')+p),q
if on('RL'):
    cs=[]
    seg=['a','b','..','.','','...','a.b','.a','%2e%2e','..a','c;d']
    def path(): return '/'.join(r.choice(seg) for _ in range(r.randrange(1,7)))
    for i in range(N):
        bp='/'+path(); 
        bq=r.choice([None,None,'x=1/../2','']) 
        base='http://h.com'+r.choice(['',':8080'])+bp+('' if bq is None else '?'+bq)
        ref=r.choice([path(),'/'+path(),'/'+path(),'//z.org/'+path(),'https://z.org/'+path(),'','http://q.net','//w.net','//w.net:81'])
        if r.random()<.3: ref+='?'+r.choice(['','q','a/../b','x:y'])
        if r.random()<.2: ref+='#'+r.choice(['','f','a/../b?c'])
        ba=base[7:].split('/')[0]
        if ref=='' : continue
        if ref.startswith('//') and re.match(r'//(/|[?#]|$)',ref): continue
        
        if ref.startswith('//') and not re.match(r'//[zw]\.',ref): continue
        s,a,p,q=resolve(('http',ba,bp,bq),ref)
        host,_,port=a.partition(':'); port=int(port or (443 if s=='https' else 80))
        if p=='': p='/'
        t=p+('' if q is None else '?'+q)
        cs.append((f'RL\t{H(base)}\t{H(ref)}',f'OK {s} {H(host)} {port} {H(t)}',base+' + '+ref+' => '+t))
    check('resolve',cs)
if on('UR'):
    cs=[]
    for i in range(N):
        u=r.choice(['http://','https://','HTTP://','Https://','ftp://','http:/','//',''])+r.choice(['a.com','A.Com','[::1]','[::1','1.2.3.4','a_b.c','','é.com','u@h','u:p@h','a%41','x-y.z.','a b'])+r.choice(['','',':80',':443',':8080',':0',':65536',':',':08080',':000080',':x'])+r.choice(['','/','/a/b','?q','/?','/a?b#c','#f','/a#b?c','/a b','/é','/%zz','/a\\b','/a[b]','/x?[y]','/"','/a/../b'])
        m=re.match(r'(?i)(https?)://([^/?#]*)([^?#]*)(\?[^#]*)?(#.*)?$',u,re.S); 
        w='ERR'
        amb=False
        if m:
            s=m[1].lower(); a=m[2]; mm=re.match(r'([^:\[\]]+|\[::1\])(?::([0-9]*))?$',a)
            if mm and '@' not in a:
                p=int(mm[2]) if mm[2] else (443 if s=='https' else 80)
                if 0<p<65536: w=f'OK {s} {H(mm[1].lower())} {p} {H((m[3] or "/")+(m[4] or ""))}'
        def ck(o,w=w,u=u):
            o1=' '.join(o.split(' ')[:5])
            if o1==w: return True
            if o=='ERR' and re.search(r'[é "\\\[\]%_]|:$|:/|:\?|:#',u[8:]): return True
            return w
        cs.append(('UR\t'+H(u),ck,u))
    check('url',cs)
