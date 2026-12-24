import sys,random,json,subprocess,tomllib
try: import tomli
except ImportError: tomli=None
from tgen import *
L='/home/a3090/blood-r13/lanes/structures/'
rnd=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
def big(r):
    return r[0]=='i' and not -2**63<=r[1]<2**63 or r[0]=='A' and any(map(big,r[1])) or r[0]=='T' and any(big(x) for _,x in r[1])
def ref(b,v11):
    try: s=b.decode()
    except UnicodeDecodeError: return None
    if re.search(r':60|0000-',s): return 'SKIP'
    try:
        r=norm((tomli if v11 else tomllib).loads(s))
        return None if big(r) else r
    except (tomllib.TOMLDecodeError,*( (tomli.TOMLDecodeError,) if tomli else ())): return None
    except RecursionError: return 'SKIP'
    except ValueError as e: return 'SKIP'
cs=[]
for i in range(N):
    v11=rnd.randrange(2) if tomli else 0
    g=G(rnd,v11); t,d=g.doc(); b=d.encode()
    if rnd.random()<.5:
        a=bytearray(b)
        for _ in range(rnd.randrange(1,3)):
            p=rnd.randrange(len(a)+1); r=rnd.random()
            if r<.45: a[p:p]=rnd.choice([b'"',b"'",b'\n',b'\r',b'.',b',',b'=',b'[',b']',b'{',b'}',b'_',b'0',b'\\',b'#',b' ',b'-',b'+',b'e',b'\0',b'\x7f',b'\xc3',b'\xed\xa0\x80',b'""',b"''",b'[a]\n',b'a=1\n',b'\\x41',b'\\e',b'\\u00',b'\xef\xbb\xbf'])
            elif r<.75: del a[p:p+rnd.randrange(1,3)]
            elif len(a): q=rnd.randrange(len(a)); a[p:p]=a[q:q+rnd.randrange(12)]
        b=bytes(a); exp=ref(b,v11)
    else:
        exp=norm(t)
    cs.append((b,v11,exp))
p=subprocess.run([L+'pr_toml'],input=''.join(f'p {v} {b.hex()}\n' for b,v,_ in cs).encode(),capture_output=True)
got=p.stdout.decode().split('\n')[:-1]
if p.returncode or len(got)!=N: print('rc',p.returncode,p.stderr[-300:],len(got))
bad=0;acc=0
for (b,v,e),g in zip(cs,got):
    if e=='SKIP': continue
    if g.startswith('OK '): r=norm(tagd(json.loads(g[3:]))); acc+=1
    elif g.startswith('ERR'): r=None
    else: r='?'
    if r!=e:
        bad+=1
        if bad<=int(sys.argv[3]): print('BAD v11=%d'%v,b[:400],'\n  got',g[:200],'\n  exp',str(e)[:200])
print('seed',sys.argv[1],'n',N,'bad',bad,'accepted',acc,'tomli',bool(tomli))
