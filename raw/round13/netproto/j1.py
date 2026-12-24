import re,json
from lib import *
import lib
SEED=int(sys.argv[1]);N=int(sys.argv[2])
r=random.Random(SEED);_r=lib.run;lib.run=lambda l,exe='pr_np2':_r(l,'pr_np2')
class Bad(Exception):pass
def pc(x): raise Bad()
class Obj(list):pass
class Num(str):pass
class Raw:pass
WS=b' \t\n\r'
def P(b):
    """strict parser -> (value,start,end) tree; objects keep pairs"""
    s=b.decode('utf8')  # may raise
    n=len(s)
    def ws(i):
        while i<n and s[i] in ' \t\n\r': i+=1
        return i
    def st(i):
        j=i+1
        while 1:
            if j>=n: raise Bad()
            c=s[j]
            if c=='"': break
            if ord(c)<32: raise Bad()
            if c=='\\':
                if j+1>=n: raise Bad()
                if s[j+1]=='u':
                    if not re.fullmatch('[0-9a-fA-F]{4}',s[j+2:j+6]): raise Bad()
                    j+=6;continue
                if s[j+1] not in '"\\/bfnrt': raise Bad()
                j+=2;continue
            j+=1
        v=json.loads(s[i:j+1],strict=False)
        if any(0xd800<=ord(c)<0xe000 for c in v): raise Bad()
        return v,j+1
    def val(i,d):
        i=ws(i)
        if i>=n or d>128: raise Bad()
        c=s[i]
        if c=='"': v,e=st(i);return ('s',v,s[i:e]),e
        if c in '[{':
            o=[];e=ws(i+1);cl=']' if c=='[' else '}'
            if e<n and s[e]==cl: return (c,o,s[i:e+1]),e+1
            while 1:
                if c=='{':
                    e=ws(e)
                    if e>=n or s[e]!='"': raise Bad()
                    k,e=st(e);e=ws(e)
                    if e>=n or s[e]!=':': raise Bad()
                    v,e=val(e+1,d+1);o.append((k,v))
                else:
                    v,e=val(e,d+1);o.append(v)
                e=ws(e)
                if e>=n: raise Bad()
                if s[e]==cl: return (c,o,s[i:e+1]),e+1
                if s[e]!=',': raise Bad()
                e+=1
        for w in('true','false','null'):
            if s.startswith(w,i): return (w,None,w),i+len(w)
        m=re.compile(r'-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?').match(s,i)
        if not m: raise Bad()
        return ('n',m[0],m[0]),m.end()
    v,e=val(0,0)
    if ws(e)!=n: raise Bad()
    return v
def oneid(v):
    if v[0]=='null': return None
    if v[0]=='s': return v[1]
    if v[0]=='n' and re.fullmatch('-?[0-9]+',v[1]) and -2**63<=int(v[1])<2**63: return int(v[1])
    raise Bad()
def env(o,kinds):
    d={};dup=set()
    for k,v in o:
        if k in kinds:
            if k in d: dup.add(k)
            else: d[k]=v
    return d,dup
def req(v):
    """-> ('inv',id)|('call',id or NOID,method,params)"""
    if v[0]!='{': return ('inv',None)
    d,dup=env(v[1],('jsonrpc','id','method','params'))
    bad=bool(dup);i=None;has='id' in d
    if has:
        try:i=oneid(d['id'])
        except Bad: bad=True
        if 'id' in dup:i=None
    if 'jsonrpc' not in d or d['jsonrpc'][0]!='s' or d['jsonrpc'][1]!='2.0': bad=True
    if 'method' not in d or d['method'][0]!='s': bad=True
    if 'params' in d and d['params'][0] not in '[{': bad=True
    if bad:return('inv',i)
    return ('call',i if has else NO,d['method'][1],d['params'][2] if 'params' in d else None)
NO=object()
def E(i,c,m): return {'jsonrpc':'2.0','error':{'code':c,'message':m},'id':i}
def disp(q):
    if q[0]=='inv': return E(q[1],-32600,'Invalid Request')
    _,i,m,p=q
    if i is NO: return None
    if m=='fail': return {'jsonrpc':'2.0','error':{'code':7,'message':'bad "x"','data':[1]},'id':i}
    return {'jsonrpc':'2.0','result':None if m=='none' else [m,p if p is not None else '-'],'id':i}
def srv(b):
    try:v=P(b)
    except(Bad,UnicodeDecodeError): return E(None,-32700,'Parse error'),0
    if v[0]=='[':
        if not v[1]: return E(None,-32600,'Invalid Request'),0
        q=[req(x) for x in v[1]];n=sum(x[0]=='call' and x[1] is NO for x in q)
        o=[z for z in map(disp,q) if z is not None]
        return (o or None),n
    q=req(v)
    return disp(q),int(q[0]=='call' and q[1] is NO)
def errobj(v):
    if v[0]!='{': raise Bad()
    d,dup=env(v[1],('code','message','data'))
    if dup or 'code' not in d or 'message' not in d or d['message'][0]!='s' or d['code'][0]!='n' or not re.fullmatch('-?[0-9]+',d['code'][1]) or not -2**31<=int(d['code'][1])<2**31: raise Bad()
    return ' E%d,%s'%(int(d['code'][1]),H(d['message'][1]))+(' ='+H(d['data'][2]) if 'data' in d else ' ~')
def sid(i): return 'n' if i is None else 'i%d'%i if isinstance(i,int) else 's'+H(i)
def resp(v):
    if v[0]!='{': raise Bad()
    d,dup=env(v[1],('jsonrpc','id','result','error'))
    if dup or 'jsonrpc' not in d or d['jsonrpc'][:2]!=('s','2.0') or 'id' not in d: raise Bad()
    i=oneid(d['id'])
    e=errobj(d['error']) if 'error' in d else None
    if ('result' in d)==('error' in d): raise Bad()
    return 'P '+sid(i)+(e if e else ' R'+H(d['result'][2]))
def pk(b):
    try:v=P(b)
    except(Bad,UnicodeDecodeError): return 'ERR -32700'
    try:
        if v[0]=='[':
            if not v[1]: raise Bad()
            return '['+''.join(resp(x)+';' for x in v[1])
        return resp(v)
    except Bad: return 'ERR -32600'
def msg(b):
    try:v=P(b)
    except(Bad,UnicodeDecodeError): return 'ERR -32700'
    try:
        if v[0]!='{': raise Bad()
        ks={k for k,_ in v[1]}
        if 'method' in ks:
            if ks&{'result','error'}: raise Bad()
            q=req(v)
            if q[0]=='inv': raise Bad()
            p=' ='+H(q[3]) if q[3] is not None else ' ~'
            return ('N ' if q[1] is NO else 'Q '+sid(q[1])+' ')+H(q[2])+p
        if 'params' in ks: return '?'
        return resp(v)
    except Bad: return 'ERR -32600'
def ws(): return r.choice(['','','','',' ','\n','\t '])
def rs(s):
    o=''
    for c in s:
        k=r.random()
        o+= '\\u%04x'%ord(c) if k<.08 and ord(c)<65536 else c if c not in '"\\\n' else {'"':'\\"','\\':'\\\\','\n':'\\n'}[c]
    return '"'+o+'"'
def rv(d=0):
    k=r.random()
    if k<.4: return r.choice(['1','-0','1.5','1e3','null','true','false','"a"','"\\ud83d\\ude00"','""','0','"é"','01','1.','"\\ud800"','nul','+1','"\t"'][:r.choice([13,13,13,13,13,18])])
    if k<.7 and d<4: return '['+','.join(rv(d+1) for _ in range(r.randrange(3)))+']'
    if d<4: return '{'+','.join(rs(r.choice('abc'))+ws()+':'+rv(d+1) for _ in range(r.randrange(3)))+'}'
    return '7'
def rid(): return r.choice(['1','0','-5','"a"','""','null','"1"','9223372036854775807','9223372036854775808','-9223372036854775808','1.0','1.5','1e2','-0','[]','{}','true','"é\\n"','"\\ud800"','""','"abcdefghijklmnopqrstuvwxyz0123456789"','12','13','14'])
def rob(t):
    F=[]
    if r.random()<.95:F.append(('jsonrpc',r.choice(['"2.0"']*20+['"2.\\u0030"','2.0','"1.0"','"2"','null','"2.00"'])))
    if r.random()<.75:F.append(('id',rid()))
    if t=='q':
        if r.random()<.95:F.append(('method',r.choice(['"echo"']*6+['"fail"']*3+['"none"','""','"f\\u0061il"','"é"','1','null','"a\\"b"'])))
        if r.random()<.5:F.append(('params',r.choice([None]*6+['1','"x"','null','[]','{}']) or r.choice(['['+rv()+' , '+rv()+']','{"a" :'+rv()+'}'])))
    else:
        k=r.random()
        if k<.5 or k>.95:F.append(('result',rv()))
        if k>=.5:
            G=[('code',r.choice(['-32600','1','2147483647','2147483648','1.0','"1"','-1'][:r.choice([3,3,3,7])])),('message',r.choice(['"m"','"\\u00e9\\"x"','""','null'][:r.choice([3,3,4])]))]
            if r.random()<.5:G.append(('data',rv()))
            if r.random()<.1:G.append(r.choice(G))
            if r.random()<.1:G.pop(0)
            if r.random()<.2:G.append(('zz',rv()))
            r.shuffle(G)
            F.append(('error','{'+','.join(ws()+rs(a)+':'+b for a,b in G)+'}' if r.random()<.95 else rv()))
    if r.random()<.1:F.append((r.choice(['extra','ID','par','resul','i','methods','JSONRPC','abcdefg']),rv()))
    if F and r.random()<.05:F.append(r.choice(F))
    if r.random()<.4:r.shuffle(F)
    return ws()+'{'+','.join(ws()+rs(k)+ws()+':'+ws()+v+ws() for k,v in F)+'}'+ws()
def pay(t):
    k=r.random()
    if k<.6:s=rob(t)
    elif k<.95:s=ws()+'['+','.join(rob(t) if r.random()<.92 else rv() for _ in range(r.randrange(0,5)))+']'+ws()
    else:s=rv()
    b=s.encode()
    if r.random()<.15 and b:
        b=bytearray(b);i=r.randrange(len(b));m=r.random()
        if m<.4:del b[i]
        elif m<.8:b.insert(i,r.choice(b'"{}[],:0 \\\x00\xff'))
        else:b=b[:i]
        b=bytes(b)
    return b
def depth(b): return 0
cs=[]
for _ in range(N):
    b=pay('q');e,n=srv(b)
    def chk(o,e=e,n=n):
        x,y=o.split(' ')
        if int(y)!=n:return 'notes %d'%n
        if e is None:return x=='-' or 'none'
        if x=='-':return 'got none '+json.dumps(e)
        g=json.loads(bytes.fromhex(x))
        return g==e or json.dumps(e)
    cs.append(('JS\t'+b.hex(),chk,repr(b)))
check('JS',cs)
cs=[]
for _ in range(N):
    b=pay('p');cs.append(('JP\t'+b.hex(),pk(b),repr(b)))
check('JP',cs)
cs=[]
for _ in range(N):
    b=pay(r.choice('pq'));e=msg(b)
    def chk(o,e=e):
        if e=='?':return True
        x=o.split('|')
        if x[0]!=e:return e
        if len(x)>1:
            return msg(bytes.fromhex(x[1]))==e or 'reenc '+e
        return True
    cs.append(('JM\t'+b.hex(),chk,repr(b)))
check('JM',cs)
