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
