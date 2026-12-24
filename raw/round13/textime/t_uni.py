import re,random,json
from tl import *
D=L+'ucd/'
# IDNA
def unesc(s): return re.sub(r'\\u([0-9A-Fa-f]{4})|\\x\{([0-9A-Fa-f]+)\}',lambda m:chr(int(m[1] or m[2],16)),s)
rows=[]
for ln in open(D+'IdnaTestV2.txt',encoding='utf-8'):
    ln=ln.split('#')[0].strip('\n')
    if not ln.strip(): continue
    f=[x.strip() for x in ln.split(';')]
    f=[ '' if x=='""' else unesc(x) for x in f]
    src=f[0]; toU=f[1] or src; us_=f[2]; toA=f[3] or toU; as_=f[4] or us_
    try: src.encode()
    except UnicodeEncodeError: continue
    st=lambda x:set(re.findall(r'[A-Z]\d(?:_\d)?',x))
    rows.append((src,toU,st(us_),toA,st(as_)))
ig=lambda s:{x for x in s if x[0] in 'BC'}
ra=Rep('idna-toASCII',15);ru=Rep('idna-toUnicode',15);skipped=0
oa=run(['asc '+h(r[0]) for r in rows]);ou=run(['uni '+h(r[0]) for r in rows])
for (src,toU,su,toA,sa),a,u_ in zip(rows,oa,ou):
    if len(src)==0: continue
    a=us(a.strip());u2=us(u_.strip())
    # toASCII default: strict
    if ig(sa) : skipped+=1
    if sa-ig(sa)-{'X4_2','A4_2','U1'}: ra.ck(a=='ERR',ascii(src),sa,'got',ascii(a))
    elif not sa: ra.ck(a==toA,ascii(src),'want',ascii(toA),'got',ascii(a))
    if su-ig(su)-{'X4_2','A4_2','U1'}: ru.ck(u2=='ERR',ascii(src),su,'got',ascii(u2))
    elif not su and not sa: ru.ck(u2==toU,ascii(src),'want',ascii(toU),'got',ascii(u2))
ra.done();ru.done();print('bidi/ctxj only rows',skipped)
# punycode
random.seed(3)
def rs(n): 
    return ''.join(random.choice(['a','-','é','ß','中','\U0001F600','\u0301','z','9','\uFFFF']) for _ in range(random.randint(0,n)))
S=[rs(12) for _ in range(5000)]
r=Rep('punycode-enc')
for s,o in zip(S,run(['penc '+h(s) for s in S])): r.ck(us(o.strip())==s.encode('punycode').decode(),ascii(s),o)
r.done()
S=[''.join(random.choice('abz019-AZ') for _ in range(random.randint(0,10))) for _ in range(20000)]
r=Rep('punycode-dec')
for s,o in zip(S,run(['pdec '+h(s) for s in S])):
    try: w=s.encode().decode('punycode');w.encode()
    except Exception: w='ERR'
    r.ck(us(o.strip())==w,s,ascii(us(o.strip())),ascii(w))
r.done()
# grapheme
r=Rep('GraphemeBreakTest');T=[]
for ln in open(D+'GraphemeBreakTest.txt',encoding='utf-8'):
    ln=ln.split('#')[0].strip()
    if not ln: continue
    cl=[''.join(chr(int(x,16)) for x in part.split('×') if x.strip()) for part in ln.replace(' ','').strip('÷').split('÷')]
    T.append(cl)
def grck(r,T):
    for cl,o in zip(T,run(['gr '+h(''.join(c)) for c in T])):
        b=[];n=0
        for c in cl:n+=len(c.encode());b.append(n)
        f=o.split();i=f.index('B');j=f.index('C')
        F=list(map(int,f[1:i]));B=list(map(int,f[i+1:j]))
        r.ck(F==b and B==([0]+b[:-1])[::-1] and int(f[j+1])==len(cl),[ascii(c) for c in cl],o)
def ok(c):
    try:''.join(c).encode();return True
    except UnicodeEncodeError:return False
T=[t for t in T if ok(t)]
grck(r,T);r.done()
# random sequences: own UAX29 implementation from UCD18
def ranges(fn,want=None,col=1):
    out={}
    for ln in open(D+fn,encoding='utf-8'):
        ln=ln.split('#')[0].strip()
        if not ln:continue
        f=[x.strip() for x in ln.split(';')]
        a,_,b=f[0].partition('..');b=b or a
        key='='.join(f[1:])
        if want and key not in want: continue
        for c in range(int(a,16),int(b,16)+1): out.setdefault(key,set()).add(c)
    return out
import urllib.request,os
if not os.path.exists(D+'GraphemeBreakProperty.txt'): open(D+'GraphemeBreakProperty.txt','wb').write(urllib.request.urlopen('https://www.unicode.org/Public/18.0.0/ucd/auxiliary/GraphemeBreakProperty.txt').read())
G=ranges('GraphemeBreakProperty.txt');gb={c:k for k,s in G.items() for c in s}
dc=ranges('DerivedCoreProperties.txt');emo=ranges('emoji-data.txt');pl=ranges('PropList.txt')
incb={c:k[5:] for k in dc if k.startswith('InCB=') for c in dc[k]}
EP=emo['Extended_Pictographic']
def brk(s):
    P=[gb.get(ord(c),'Other') for c in s];b=[]
    for i in range(1,len(s)):
        a,c=P[i-1],P[i]
        if a=='CR' and c=='LF': n=1
        elif a in('CR','LF','Control') or c in('CR','LF','Control'): n=0
        elif a=='L' and c in('L','V','LV','LVT'):n=1
        elif a in('LV','V') and c in('V','T'):n=1
        elif a in('LVT','T') and c=='T':n=1
        elif c in('Extend','ZWJ','SpacingMark') or a=='Prepend':n=1
        else:
            n=0
            if incb.get(ord(s[i]))=='Consonant':
                j=i-1;link=False
                while j>=0 and incb.get(ord(s[j])) in('Extend','Linker'):
                    link|=incb[ord(s[j])]=='Linker';j-=1
                if link:n=1
            if a=='ZWJ' and ord(s[i]) in EP:
                j=i-2
                while j>=0 and P[j]=='Extend':j-=1
                if j>=0 and ord(s[j]) in EP:n=1
            if a==c=='Regional_Indicator':
                j=i-1;k=0
                while j>=0 and P[j]=='Regional_Indicator':k+=1;j-=1
                if k%2==1:n=1
        if not n:b.append(i)
    b=[0]+b+[len(s)];return [s[x:y] for x,y in zip(b,b[1:])]
pools=[sorted(v) for v in G.values()]+[sorted(EP)]+[sorted(c for c in incb if incb[c]==k) for k in('Consonant','Linker','Extend')]+[list(range(32,127))]
r=Rep('selfcheck-GBT');[r.ck(brk(''.join(t))==t,t,brk(''.join(t))) for t in T];r.done()
T=[]
for _ in range(60000):
    s=''.join(chr(random.choice(random.choice(pools))) for _ in range(random.randint(1,9)))
    if random.random()<.3: s=''.join(random.choice(['\U0001F1E6','\u200d','\u0301','\U0001F600','\u094d','\u0915','\u0308','\u0600','a','\r','\n','\u1100','\u1160','\u11a8','\uac00','\uac01']) for _ in range(random.randint(1,40)))
    T.append(brk(s))
r=Rep('grapheme-fuzz');grck(r,T);r.done()
# properties for every scalar
o=''.join(run(['props %d %d'%(a,a+0x1000) for a in range(0,0x110000,0x1000)]))
low={};upp={};gc={}
prev=None
for ln in open(D+'UnicodeData.txt'):
    f=ln.split(';');c=int(f[0],16)
    if f[1].endswith('Last>'):
        for x in range(prev,c+1):gc[x]=f[2]
    gc[c]=f[2];prev=c
    if f[13]:low[c]=int(f[13],16)
    if f[12]:upp[c]=int(f[12],16)
fold={}
for ln in open(D+'CaseFolding.txt',encoding='utf-8'):
    ln=ln.split('#')[0]
    f=[x.strip() for x in ln.split(';')]
    if len(f)>2 and f[1] in 'CS':fold[int(f[0],16)]=int(f[2],16)
ea=ranges('EastAsianWidth.txt')
wide=ea['W']|ea['F'];ws=pl['White_Space'];al=dc['Alphabetic'];ep=emo['Emoji_Presentation']
R={k:Rep(k,8 if k!='width' else 0) for k in('ws','alpha','alnum','lower','upper','fold','width')}
WB={}
prep=G['Prepend']
for x in o.split(';'):
    if not x: continue
    c,w,s,a,an,lo,up,fo=map(int,x.split(','))
    H=hex(c)
    R['ws'].ck(s==(c in ws),H);R['alpha'].ck(a==(c in al),H);R['alnum'].ck(an==(c in al or gc.get(c,'')[:1]=='N'),H)
    R['lower'].ck(lo==low.get(c,c),H,hex(lo));R['upper'].ck(up==upp.get(c,c),H,hex(up));R['fold'].ck(fo==fold.get(c,c),H,hex(fo))
    g=gc.get(c,'Cn')
    if 0x1160<=c<=0x11ff or 0xd7b0<=c<=0xd7ff: e=0
    elif g in('Mn','Me','Cc') : e=0
    elif g=='Cf': e=1 if c==0xad or c in prep else 0
    elif c in wide or c in ep:e=2
    else:e=1
    R['width'].ck(w==e,H,g,'got',w,'model',e)
    if w!=e: WB.setdefault((g,w,e),[]).append(H)
for v in R.values():v.done()
for k,v in WB.items(): print(k,len(v),v[:6],v[-3:])
