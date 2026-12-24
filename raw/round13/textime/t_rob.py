import random,sys,time,re2,collections,os,tzdata,regex,zoneinfo,io,datetime as DT,subprocess
from tl import *
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 8)
def survive(name,lines,exe,tmo=60,chunk=400):
    r=Rep(name,10);slow=[]
    for i in range(0,len(lines),chunk):
        t=time.time();o=run(lines[i:i+chunk],exe=exe,timeout=tmo);d=time.time()-t
        if d>8:slow.append((round(d,1),i))
        for l_,x in zip(lines[i:i+chunk],o):r.ck(not x.startswith(('CRASH','TIMEOUT')),l_[:600],x)
    r.done()
    if slow:print('  slow chunks',slow)
    return None
# 1. garbage regexes: survive + accept/reject vs re2
TOK=['(',')','[',']','{','}','*','+','?','|','^','$','.','\\','-',',','0','9','1','a','b','(?','(?:','(?P<n>','(?i)','(?-u)','[:alpha:]','[^','\\p{L}','\\x{','\\b','\\d','é','&&','--','~~','{2}','{1,3}','{,3}','(?=','(?!a)','\\Q','\\E','#',' ','(?x)','\\pN','\\u','\\1','{1000}','{99999999999}','[[','<','>','\\b{start}','(?R)','(?s-m:','\n']
G=[''.join(random.choice(TOK) for _ in range(random.randint(1,14))) for _ in range(24000)]
hs=['','ab',' a1é\n','aaaa'];A=' '.join(map(h,hs))
survive('regex garbage patterns (runtime)',['re %d %s %s %s'%(random.choice([4,5,6,12,0,1,2,36,68]),h(g),h('$1${n}$$'),A) for g in G],'pr_tp')
survive('pcre garbage patterns',['pcre %d %s %s'%(random.randint(0,7),h(g),A) for g in G],'pr_tp')
# accept agreement on random plain syntax
TK=['(',')','[',']','*','+','?','|','^','$','.','-','a','b','(?:','{2}','{1,3}','{2,1}','{a}','\\.','[^','(?i)','\\d','[a-','}','{',']']
G=[''.join(random.choice(TK) for _ in range(random.randint(1,8))) for _ in range(30000)]
o=re2.Options();o.log_errors=False;dis=collections.defaultdict(list);n=0;R=Rep('garbage match agreement',10)
for g,x in zip(G,run(['re 4 %s - %s %s'%(h(g),h('ab]-a{b}'),h('.a+b')) for g in G],exe='pr_tp')):
    try:c=re2.compile(g.encode(),o)
    except re2.error as e:c=None;er=str(e)[:40]
    n+=1
    if (x[:2]=='OK')!=(c is not None):dis[('blood-accepts '+er) if c is None else 'blood-refuses '+x.split(' ',2)[2][:45]].append(g)
    elif c:
        for i,t in enumerate(['ab]-a{b}','.a+b']):
            m=c.search(t.encode());gg=x.split('|')[1:][i*6+2].split()[1:];
            R.ck((gg[0].split(',')[0] if gg else None)==(m and '%d-%d'%m.span()),repr(g),t,gg,m)
R.done();print('accept/reject disagreements vs re2',sum(map(len,dis.values())),'of',n)
for k,v in sorted(dis.items(),key=lambda q:-len(q[1])):print('   ',len(v),k,v[:5])
# 2. TZif mutation
base=os.path.join(os.path.dirname(tzdata.__file__),'zoneinfo')
Z=[open(os.path.join(base,z),'rb').read() for z in ['America/New_York','UTC','Asia/Kolkata','Africa/Casablanca','Europe/Dublin','Pacific/Apia']]
L_=[]
for _ in range(6000):
    b=bytearray(random.choice(Z))
    for _ in range(random.choice([1,1,2,5])):
        k=random.random();i=random.randrange(len(b)) if k<.4 else random.randrange(20,44) if k<.6 and len(b)>44 else max(0,len(b)-random.randint(1,30))
        if random.random()<.8:b[i]=random.choice([0,1,255,128,127,random.getrandbits(8)])
        elif random.random()<.5:del b[i:]
        else:b[i:i]=b[i:i+random.randint(1,9)]
        if not b:b=bytearray(b'T')
    L_.append('tz %s u0 l0 u4102444800 l4102444800 u-9223372036854775808 l-9223372036854775808 u9223372036854775807 l9223372036854775807 l1700000000'%bytes(b).hex())
survive('tzif mutated',L_,'pr_tp',chunk=200)
F=[]
v=b'TZif3'+b'\0'*15+(0).to_bytes(4,'big')*4+(1).to_bytes(4,'big')+(4).to_bytes(4,'big')+(0).to_bytes(4,'big',signed=True)+b'\0\0UTC\0'
for _ in range(8000):
    f=''.join(random.choice(['EST','<','>','+','-','5','0','24','167','168',':','30',',','M','3','.','2','J','365','/','EDT','<+0>','M3.2.0','M13.1.1']) for _ in range(random.randint(0,12)))
    F.append('tz %s u0 l0 u4102444800 l4102444800 u-9223372036854775808 l-9223372036854775808 u9223372036854775807 l9223372036854775807'%(v+v+b'\n'+f.encode()+b'\n').hex())
survive('tz footer garbage',F,'pr_tp')
# 3. urls bytes, cron, semver, diff patch garbage
T=lambda n:''.join(random.choice(':/?#@[]\\%.0129xaAé\u200d\uff0e -\t\n|C') for _ in range(random.randint(0,n)))
survive('url garbage',[l for _ in range(12000) for l in('url '+h(T(16)),'urlr %s %s'%(h('http://a/b'),h(T(10))),'view '+h('a://'+T(14)),'asc '+h(T(8)),'uni0 '+h('xn--'+''.join(random.choice('az09-A') for _ in range(random.randint(0,60)))))],'pr_tt',chunk=6000)
survive('patch garbage',['patch %s %s'%(h('a\nb\nc\n'),h('--- a\n+++ b\n'+''.join(random.choice(['@@ -1,3 +1,3 @@\n','@@ -','18446744073709551615',',','+',' a\n','-b\n','+c\n',' b\n',' c\n','\\ No newline at end of file\n','@@\n','\n','1','@@ -1 +1 @@\n','diff --git a b\n','--- x\n']) for _ in range(random.randint(0,9))))) for _ in range(20000)],'pr_tp',chunk=5000)
# 4. splitter vs regex module
P=[r"'s|'t|'re|'ve|'m|'ll|'d| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+",r"(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\r\n\p{L}\p{N}]?\p{L}+|\p{N}{1,3}| ?[^\s\p{L}\p{N}]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+",r"[^\r\n\p{L}\p{N}]?+\p{L}+|\p{N}| ?[^\s\p{L}\p{N}]++[\r\n]*|\s*[\r\n]|\s+(?!\S)|\s+",r"\s+|\w+|[\s\S]",r"ab|a+b?|[\s\S]"]
r=Rep('splitter vs regex',8)
S=['a','b','ab',' ','  ',"'s","'LL","'re",'\n','\r\n','1','2345','é','中','!','...','\t','\u00a0','ſ','_','İ','😀','ß',"'"]
Q=[(p,''.join(random.choice(S) for _ in range(random.randint(0,25)))) for p in P for _ in range(4000)]
for (p,t),x in zip(Q,run(['split %s %s'%(h(p),h(t)) for p,t in Q],exe='pr_tp')):
    if x[:2]!='OK':r.ck(False,p,x);continue
    w=[len(t[:m.end()].encode()) for m in regex.finditer(p,t)];r.ck(list(map(int,x.split()[1:]))==w,p,repr(t),x,w)
r.done()
