import json,random,sys
from tl import *
D=L+'ucd/'
def parse(o):
    if not o.startswith('OK'): return None if o.startswith('ERR') else o
    f=o.split(' ')[1:]
    g=lambda i:us(f[i])
    d=dict(href=g(0),protocol=g(1)+':',username=g(2),password=g(3),hostname=g(4),port='' if f[5]=='N' else f[5],pathname=g(6),search='' if f[7] in'N-' else '?'+g(7),hash='' if f[8] in 'N-' else '#'+g(8),origin=g(9))
    return d
# WPT
T=[t for t in json.load(open(D+'urltestdata.json')) if isinstance(t,dict)]
cs=[];ts=[]
for t in T:
    try: t['input'].encode()
    except UnicodeEncodeError: continue
    ts.append(t); cs.append('url '+h(t['input']) if t.get('base') is None else 'urlr %s %s'%(h(t['base']),h(t['input'])))
r=Rep('wpt-urltestdata',60)
for t,o in zip(ts,run(cs)):
    d=parse(o)
    if t.get('failure'): r.ck(d is None,'should fail',repr(t['input']),t.get('base'),d)
    elif not isinstance(d,dict): r.ck(False,'should pass',repr(t['input']),t.get('base'),t['href'],o)
    else:
        diff={k:(d[k],t[k]) for k in d if k in t and d[k]!=t[k]}
        r.ck(not diff,repr(t['input']),t.get('base'),diff)
r.done()
for fn in ['toascii.json','IdnaTestV2.json']:
    T=[t for t in json.load(open(D+fn)) if isinstance(t,dict)]
    ts=[]
    for t in T:
        try:t['input'].encode();ts.append(t)
        except UnicodeEncodeError:pass
    ts=[t for t in ts if t['input']]
    # wpt skips some for test-only '?'/'#'
    ts=[t for t in ts if not any(c in t['input'] for c in '/?#\\:@')]
    r=Rep('wpt-'+fn,25)
    for t,o in zip(ts,run(['url '+h('https://%s/x'%t['input']) for t in ts])):
        d=parse(o)
        got=d['hostname'] if isinstance(d,dict) else d
        r.ck(got==t['output'],ascii(t['input']),'want',t['output'],'got',got,t.get('comment'))
    r.done()
# fuzz vs ada
import ada_url
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 1)
sch=['http:','https:','ftp:','file:','ws:','wss:','foo:','HTTP:','mailto:','blob:','javascript:','data:','a+b-.1:','1x:','','non-special:']
sep=['//','/','///','\\\\','','\\','//\\','/\t/']
host=['example.com','EXAMPLE.com','1.2.3.4','0x7f.1','127.1','0300.0.0.1','1.2.3.4.5','256.1','4294967295','4294967296','1.2.3.','[::1]','[1::2:3]','[::ffff:1.2.3.4]','[1:2:3:4:5:6:7:8]','[1:2:3:4:5:6:7::]','[::1','[v1.x]','','ex%41mple','ex%zz','a b','a\u00adb','\u00e9.fr','\uff0e.com','xn--fa-hia','a..b','.a','a.','%00','a^b','a|b','C:','C|','localhost','LOCALHOST','%6cocalhost','0','09.1','0x','0x.0x','1..2','a.0x4','a.09','::1','1e2','[0:0:1::]','[::1.2.3]','[1:0:0:2:0:0:0:3]','%31.2','[::%31]']
user=['','','','','u@','u:p@','u:@',':p@','a@b@','u;:p:q@','@',':@','%41 é@',"'\"<>@"]
port=['','','',':',':80',':443',':0',':65535',':65536',':00080',':8a',':21',':-1',': 80',':0'*30+'80']
path=['','/','/a','/a/b','/./a','/../a','/a/../b','/a/./','/%2e/','/%2E%2e/x','/.%2e','/a b','/é','/"<>`{}^|','/C:/x','/C|/','/C:/..','/..//','//x','/a//../b','\\a\\b','/a%','/%zz','/a;b=1','/\x01','/\x7f',"/'",'/~','a/b','./x','../y','.','..','/....','/[]','/$&+,=@!*()','/ ',' ']
q=['','','?','?a=b','?a b','?é','?"<>\'','?#','?`{}|^','?a?b','?\x00',"?%zz+",'?/../']
fr=['','','#','#x','#a b','#"<>`','#é#','#{}|^\\','#\x00']
A='abc:/?#@[]\\.%20 \t\n\x00\x1f"<>^`{|}é\u200d-0129xX'
def gen():
    if random.random()<.12: return ''.join(random.choice(A) for _ in range(random.randint(0,14)))
    s=random.choice(sch)+random.choice(sep)+random.choice(user)+random.choice(host)+random.choice(port)+random.choice(path)+(random.choice(path) if random.random()<.3 else '')+random.choice(q)+random.choice(fr)
    while random.random()<.25 and s:
        i=random.randrange(len(s)+1);k=random.random()
        s=s[:i]+random.choice(A)+s[i:] if k<.5 else s[:i]+s[i+1:] 
    return s
def ref(s,b=None):
    try:x=ada_url.URL(s,b) if b is not None else ada_url.URL(s)
    except ValueError:return None
    return dict(href=x.href,protocol=x.protocol,username=x.username,password=x.password,hostname=x.hostname,port=x.port,pathname=x.pathname,search=x.search,hash=x.hash,origin=x.origin)
N=60000
ins=[]
for _ in range(N):
    ins.append((gen(),None) if random.random()<.45 else (gen() if random.random()<.6 else random.choice(sep)+random.choice(host)+random.choice(path)+random.choice(q)+random.choice(fr) if random.random()<.4 else random.choice(path)+random.choice(path)+random.choice(q)+random.choice(fr),gen()))
r=Rep('fuzz-vs-ada',40)
for (s,b),o in zip(ins,run(['url '+h(s) if b is None else 'urlr %s %s'%(h(b),h(s)) for s,b in ins])):
    d=parse(o);w=ref(s,b)
    if d is None or w is None or isinstance(d,str): r.ck(d==w,repr(s),repr(b),'blood',d and (d if isinstance(d,str) else d['href']),'ada',w and w['href'])
    else:
        df={k:(d[k],w[k]) for k in d if d[k]!=w[k]}
        r.ck(not df,repr(s),repr(b),df)
r.done()
