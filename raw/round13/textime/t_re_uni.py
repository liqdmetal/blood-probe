import regex,random,sys,ctypes,collections,re
from tl import *
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 3)
import unicodedata
print('regex module',regex.__version__)
# --- Unicode classes: per-scalar membership, restricted to chars assigned before 16.0 changes: use UCD16 via file
import urllib.request,os
D=L+'ucd/'
def get(n,u):
    p=D+n
    if not os.path.exists(p):open(p,'wb').write(urllib.request.urlopen('https://www.unicode.org/Public/16.0.0/ucd/'+u).read())
    return open(p,encoding='utf-8')
def rng(f,idx=1):
    o=collections.defaultdict(set)
    for ln in f:
        ln=ln.split('#')[0].strip()
        if ln:
            q=[x.strip() for x in ln.split(';')];a,_,b=q[0].partition('..');o[q[idx]].update(range(int(a,16),int(b or a,16)+1))
    return o
GC=rng(get('gc16.txt','extracted/DerivedGeneralCategory.txt'));SC=rng(get('sc16.txt','Scripts.txt'));DC=rng(get('dcp16.txt','DerivedCoreProperties.txt'));PL=rng(get('pl16.txt','PropList.txt'))
AGE=rng(get('age16.txt','DerivedAge.txt'))
C={}
for k,v in GC.items():C['\\p{%s}'%k]=v
for m in 'LMNPSZC':C['\\p{%s}'%m]=set().union(*[v for k,v in GC.items() if k[0]==m])
for k in ['Latin','Greek','Han','Arabic','Common','Inherited','Cyrillic','Thai','Hiragana','Garay','Todhri']:C['\\p{%s}'%k]=SC[k]
for k in ['Alphabetic','Lowercase','Uppercase','ID_Start','XID_Continue','Default_Ignorable_Code_Point','Cased','Math','Grapheme_Extend']:C['\\p{%s}'%k]=DC[k]
for k in ['White_Space','Dash','Hex_Digit','Pattern_Syntax','Variation_Selector']:C['\\p{%s}'%k]=PL[k]
C['\\w']=DC['Alphabetic']|C['\\p{M}']|GC['Nd']|GC['Pc']|PL['Join_Control'];C['\\d']=GC['Nd'];C['\\s']=PL['White_Space']
a=set()
for k in sorted(AGE,key=lambda s:[int(x) for x in s.split('.')]):
    a=a|AGE[k];C['\\p{Age=%s}'%k]=a
ALL=[c for c in range(0x110000) if not 0xd800<=c<0xe000]
CH=[''.join(map(chr,ALL[i:i+40000])) for i in range(0,len(ALL),40000)]
r=Rep('unicode class membership',30);hx=[h(c) for c in CH]
for p,s in C.items():
    o=run(['re 4 %s - %s'%(h('(?s)['+p+']+'),x) for x in hx],exe='pr_tp',timeout=200)
    for ci,(x,c) in enumerate(zip(o,CH)):
        if x[:2]!='OK':r.ck(False,p,x[:200]);break
        b=c.encode();got=set()
        for sp in x.split('|')[1].split()[1:]:
            lo,hi=map(int,sp.split('-'));got|=set(map(ord,b[lo:hi].decode()))
        w={q for q in map(ord,c) if q in s}
        r.ck(got==w,p,'extra',[hex(q) for q in sorted(got-w)[:6]],len(got-w),'missing',[hex(q) for q in sorted(w-got)[:6]],len(w-got))
r.done()
# case-insensitive single chars: (?i)X matches exactly fold class (CaseFolding C+S, 16.0)
cf={}
for ln in get('cf16.txt','CaseFolding.txt'):
    f=[x.strip() for x in ln.split('#')[0].split(';')]
    if len(f)>2 and f[1] in'CS':cf[int(f[0],16)]=int(f[2],16)
cl=collections.defaultdict(set)
for c in set(cf)|set(cf.values()):cl[cf.get(c,c)].add(c)
allc=''.join(chr(c)+' ' for v in cl.values() for c in sorted(v));b=allc.encode()
cs=[c for v in cl.values() for c in v];cs=random.sample(cs,900)
r=Rep('(?i) fold orbit',10)
for (c,x) in zip(cs,run(['re 4 %s - %s'%(h('(?i)'+('\\x{%x}'%c if i%2 else '['+regex.escape(chr(c))+']')),h(b)) for i,c in enumerate(cs)],exe='pr_tp')):
    if x[:2]!='OK':r.ck(False,hex(c),x[:100]);continue
    got={ord(b[int(s.split('-')[0]):int(s.split('-')[1])].decode()) for s in x.split('|')[1].split()[1:]}
    r.ck(got==cl[cf.get(c,c)],hex(c),got,cl[cf.get(c,c)])
r.done()
# word flag vs python regex lookarounds
A='aab1_ -.é中\n'
def pat(d):
    k=random.random()
    if d==0 or k<.4:return random.choice(['a','b','ab','a+','[ab]+','-','\\.','a|ab','é','中+','\\w+','\\W','a.*b','a-','-a','[^a]','1?a','a{2}','\\s','_+?a','b*?-'])
    if k<.7:return pat(d-1)+pat(d-1)
    return '(?:'+pat(d-1)+'|'+pat(d-1)+')'
Q=[(pat(2),[''.join(random.choice(A) for _ in range(random.choice([1,3,6,15,40]))) for _ in range(8)]) for _ in range(5000)]
r=Rep('word:true captures vs lookaround',12);r2=Rep('word is_match')
for (p,hs),x in zip(Q,run(['re 6 %s - %s'%(h(p),' '.join(map(h,hs))) for p,hs in Q],exe='pr_tp')):
    if x[:2]!='OK':r.ck(False,p,x[:200]);continue
    rx=regex.compile(r'(?<!\w)(?:'+p+r')(?!\w)');ps=x.split('|')[1:]
    for i,t in enumerate(hs):
        w=['%d-%d'%(len(t[:m.start()].encode()),len(t[:m.end()].encode())) for m in rx.finditer(t)]
        g=ps[i*6+2].split()[1:];r.ck(g==w,repr(p),repr(t),g,w);r2.ck((ps[i*6+1].split()[3]=='true')==bool(w),repr(p),repr(t))
r.done();r2.done()
# POSIX dialects vs glibc regexec (leftmost-longest group 0)
libc=ctypes.CDLL(None)
class M(ctypes.Structure):_fields_=[('so',ctypes.c_int),('eo',ctypes.c_int)]
import locale;locale.setlocale(locale.LC_ALL,'C')
def gl(p,ere):
    b=ctypes.create_string_buffer(256)
    return b if libc.regcomp(b,p.encode(),1 if ere else 0)==0 else None
def gx(b,t):
    m=(M*10)();return None if libc.regexec(b,t.encode(),10,m,0) else (m[0].so,m[0].eo)
ch=['a','a','b','b','c','.','[ab]','[^a]','[]a]','[^]a]','[a\\]','[[:alpha:]]','[[:digit:]a]','\\.','\\*','\\[','1','-','[a-c-]','{','[.]']
def ps(d,ere):
    o=''
    for _ in range(random.randint(1,4)):
        if d and random.random()<.35:
            x='|'.join(ps(d-1,ere) for _ in range(random.randint(1,3))) if ere else ps(d-1,ere)
            t='('+x+')' if ere else '\\('+x+'\\)'
        else:
            t=random.choice(ch)
            if ere and t=='{':t='\\{'
            if random.random()<.05:t=random.choice(['^','$','\\\\',')' if 0 else 'a'])
        if random.random()<.35 and t not in'^$':t+=random.choice(['*','+','?','{2}','{1,2}','{2,}','{0,1}'] if ere else ['*','\\{2\\}','\\{1,2\\}','\\{2,\\}','+','?'])
        o+=t
    return o
Q=[]
while len(Q)<9000:
    e=random.random()<.5;p=ps(2,e)
    if random.random()<.1:p=random.choice(['^','^*','*'] if not e else ['^'])+p
    if random.random()<.1:p+='$'
    Q.append((p,e,[''.join(random.choice('aaabbc1-.*[]{\\+?^$') for _ in range(random.choice([0,1,2,4,8,16]))) for _ in range(8)]))
r=Rep('posix vs glibc first match',25);ref=collections.Counter();ga=0
for (p,e,hs),x in zip(Q,run(['re %d %s - %s'%((32 if e else 64)|1|4|8,h(p),' '.join(map(h,hs))) for p,e,hs in Q],exe='pr_tp')):
    c=gl(p,e)
    if x[:2]!='OK':
        if c:ref[x.split(' ',2)[2][:60]]+=1;ref['ex '+x.split(' ',2)[2][:60]+' '+repr(p)]=0
        continue
    if not c:ga+=1;ref['glibc rejects: '+p[:50]]=0;continue
    s=x.split('|')[1:]
    for i,t in enumerate(hs):
        w=gx(c,t);g=s[i*6+1].split()[1];r.ck(g==('N' if w is None else '%d-%d'%w),'ERE' if e else 'BRE',repr(p),repr(t),g,w)
r.done();print('glibc rejects, blood accepts',ga,[k for k in ref if ref[k]==0][:14],[k for k in ref.items() if k[1]>0])
