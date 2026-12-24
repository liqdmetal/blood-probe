import random,sys,re2,re,collections
from tl import *
seed=int(sys.argv[1]);random.seed(seed);NP=int(sys.argv[2]) if len(sys.argv)>2 else 6000
MODE=sys.argv[3] if len(sys.argv)>3 else 'str'  # str|bytes
# AST generator with nullable tracking -> (text, nullable)
CH=list('aaabbbc')+['A','1','_',' ','-','\\.','\\n','é','中'] 
def cls():
    k=random.random()
    if k<.5:return random.choice(['[ab]','[^a]','[a-c]','[^b\\n]','[a-cA-C1]','[é中a]','[^é]','[[:alpha:]]','[[:digit:]_]','[-a]','[a\\-c]','[^[:space:]]','[0-9]','[\\x61-\\x62]'])
    return random.choice(['.','(?-u:\\d)','(?-u:\\w)','\\pL','\\p{Lu}','\\PL','\\x{e9}','(?s:.)','\\p{Han}'])
class G: n=0
def alt(d):
    k=random.choice([1,1,1,2,2,3])
    xs=[seq(d) for _ in range(k)]
    if random.random()<.06:xs.insert(random.randint(0,k),('',True))
    return '|'.join(x[0] for x in xs),any(x[1] for x in xs)
def seq(d):
    xs=[rep(d) for _ in range(random.choice([1,1,2,2,3,4]))]
    return ''.join(x[0] for x in xs),all(x[1] for x in xs)
def rep(d):
    k=random.random()
    if k<.12:return random.choice(['^','$','(?-u:\\b)','(?-u:\\B)','\\A','\\z','(?m:^)','(?m:$)','(?-u:\\b)']),True
    if k<.42 and d>0:
        t,n=alt(d-1);o=random.choice(['(','(','(?:','(?:','(?i:','(?P<g%d>'%random.randint(0,10**6)])
        a,nn=o+t+')',n
    elif k<.6:a,nn=cls(),False
    else:a,nn=random.choice(CH),False
    if random.random()<.38 and not nn:
        q=random.choice(['*','+','?','*?','+?','??','{2}','{1,2}','{0,2}','{2,}','{1,3}?','{0}','{0,1}','{3,5}','*','+'])
        return a+q,q[0] in '*?' or q[:2]=='{0'
    if nn and random.random()<.15:return a+'?',True
    return a,nn
def hay():
    k=random.random()
    A='aaabbbcAB1_ -.\n' + 'é中É' 
    n=random.choice([0,1,2,3,5,8,12,20,40,80])
    return ''.join(random.choice(A) for _ in range(n)) if k<.8 else ''.join(random.choice(['ab','a','b','abab','c'*17,'é']) for _ in range(n//2))
def topy(p):
    # RE2 knows \d \w \b as ASCII; strip my wrappers
    return re.sub(r'\(\?-u:(\\[dwWbB])\)',r'\1',p)
def spans(m):
    return ','.join('N' if m.start(i)<0 else '%d-%d'%(m.start(i),m.end(i)) for i in range(m.re.groups+1))
def findall(rx,b):
    out=[];pos=0;last=-1;n=len(b)
    while pos<=n:
        m=rx.search(b,pos)
        if not m:break
        s,e=m.span()
        if s==e:
            if e==last:
                pos=e+1
                while pos<n and b[pos]&0xc0==0x80:pos+=1
                # must not find same empty again
                last=-1
                continue
            pos=e
            out.append(m);last=e
            pos=e+1
            while pos<n and b[pos]&0xc0==0x80:pos+=1
            last=-1 if False else last
        else:out.append(m);pos=e;last=e
    return out
P=[];
oL=re2.Options();oL.longest_match=True;oL.log_errors=False;oF=re2.Options();oF.log_errors=False
skip=0
while len(P)<NP:
    p,_=alt(random.choice([0,1,2,2,3]))
    if random.random()<.08:p='(?i)'+p
    if random.random()<.05:p='(?m)'+p
    if random.random()<.05:p='(?s)'+p
    if len(p)>120:continue
    try:rf=re2.compile(topy(p).encode(),oF);rl=re2.compile(topy(p).encode(),oL)
    except re2.error as e:skip+=1;continue
    hs=[hay() for _ in range(8)]
    if 'B)' in p: hs=[x.encode('ascii','ignore').decode() for x in hs]
    fl=random.choice([0,0,4,4,8,12])
    P.append((p,fl,rf,rl,hs))
T='<$0|${1}|$2>'
res=run(['re %d %s %s %s'%(fl,h(p),h(T),' '.join(h(x) for x in hs)) for p,fl,_,_,hs in P],exe='pr_tp')
ref=collections.Counter();pk=collections.Counter()
R={k:Rep(k,int(sys.argv[4]) if len(sys.argv)>4 else 8) for k in('find_all','find','is_match','matches','caps','caps_at','tpl','compile')}
for (p,fl,rf,rl,hs),x in zip(P,res):
    if x[:3]=='REF':ref[x.split(' ',2)[2][:70]]+=1;R['compile'].ck(False,repr(p),fl,x) if 0 else None;continue
    if x[:2]!='OK':R['compile'].ck(False,repr(p),fl,x,hs);continue
    pk[x[2]]+=1
    parts=x.split('|')[1:]
    for i,hh in enumerate(hs):
        b=hh.encode();sec=parts[i*6:i*6+6]
        first=findall(rf,b);fs=[spans(m) for m in first]
        sec=[s.split(' ') for s in sec]
        A=sec[0][1:];F=sec[1][1:];C=sec[2][1:];S=sec[4][1:];TT=sec[5][1:]
        lon=bool(fl&8)
        fw=['%d-%d'%m.span() for m in findall(rl,b)];ff=['%d-%d'%m.span() for m in first]
        want=[fw] if lon else [ff,fw]
        R['find_all'].ck(A in want,repr(p),fl,x[2],repr(hh),'got',A,'first',ff,'longest',fw)
        w0=[l[0] if l else 'N' for l in want];R['find'].ck(F[0] in w0,repr(p),fl,x[2],repr(hh),F[0],w0)
        R['is_match'].ck((F[2]=='true')==bool(first),repr(p),fl,x[2],repr(hh),F[2],ff)
        R['matches'].ck((F[3]=='true')==bool(rf.fullmatch(b)),repr(p),fl,x[2],repr(hh),F[3])
        if lon and rf.groups==0: continue
        R['caps'].ck(C==fs==S,repr(p),fl,x[2],repr(hh),'bytes',C,'str',S,'re2',fs)
        k=len(b)//2
        while 0<k<len(b) and b[k]&0xc0==0x80:k+=1
        m=rf.search(b,k);R['caps_at'].ck(TT==[spans(m) if m else 'N'],repr(p),fl,repr(hh),k,TT,m and spans(m))
        g=lambda m,i:(m.group(i) or b'') if i<=rf.groups else b''
        R['tpl'].ck(C!=fs or u(sec[3][1])==b''.join(b'<'+g(m,0)+b'|'+g(m,1)+b'|'+g(m,2)+b'>;' for m in first),repr(p),repr(hh),sec[3])
print('patterns',len(P),'refused',sum(ref.values()),ref.most_common(8),'engines',dict(pk),'re2-skip',skip)
for v in R.values():v.done()
