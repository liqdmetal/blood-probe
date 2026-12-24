import random,sys,re,time,os
from bg import *
import xgrammar
from xgrammar.testing import _is_grammar_accept_string as xacc
seed,n=int(sys.argv[1]),int(sys.argv[2]); rnd=random.Random(seed); P=lambda *a:rnd.choice(a); DIA=int(os.environ.get('DIA','0'))
v=V(dialect=DIA,extra=[b'ab',b'ba',b'aaa',b'(a','é'.encode(),b'a)'])
A=['a','b','c','(',')','1',' ','é','漢','"','\\','-',']']
def lit():
    s=''.join(P('a','b','c','(',')','1','é','漢','a','b','"','\\','-') for _ in range(rnd.randrange(0,3) if rnd.random()<.15 else rnd.randrange(1,4)))
    return ('L',s)
def cls():
    neg=rnd.random()<.25;its=[]
    for _ in range(rnd.randrange(1,3)): its.append(P(('a','c'),('a','a'),('0','9'),('é','é'),('一','龥'),('b','b'),(' ',' '),('-','-'),(']',']')))
    return ('C',neg,its)
def ex(d,names):
    k=rnd.random()
    if d<=0:
        return lit() if k<.5 else cls() if k<.75 else ('R',P(*names))
    if k<.35:return ('S',[ex(d-1,names) for _ in range(rnd.randrange(1,4))])
    if k<.6:return ('A',[ex(d-1,names) for _ in range(rnd.randrange(2,4))])
    if k<.85:
        a=rnd.randrange(3);return ('Q',ex(d-1,names),P('*','+','?',(a,a),(a,None),(a,a+rnd.randrange(3))))
    return ex(0,names)
def q(s): return '"'+s.replace('\\','\\\\').replace('"','\\"')+'"'
def pr(e):
    t=e[0]
    if t=='L':return q(e[1])
    if t=='C':
        f=lambda c:'\\'+c if c in ']\\-^' else c
        return '['+('^' if e[1] else '')+''.join(f(a) if a==b else f(a)+'-'+f(b) for a,b in e[2])+']'
    if t=='R':return e[1]
    if t=='S':return '('+' '.join(pr(x) for x in e[1])+')'
    if t=='A':return '('+' | '.join(pr(x) for x in e[1])+')'
    k=e[2]; k=k if isinstance(k,str) else '{%d}'%k[0] if k[0]==k[1] else '{%d,}'%k[0] if k[1] is None else '{%d,%d}'%k
    return (pr(e[1]) if e[1][0]!='Q' else '('+pr(e[1])+')')+k
# reference: fixpoint set matcher over (rule,pos)
def match(g,s):
    L=len(s); memo={}; 
    while True:
        ch=[False]
        def rule(nm,i):
            if (nm,i) not in memo: memo[nm,i]=frozenset(); ch[0]=True
            return memo[nm,i]
        def go(e,pos):
            t=e[0]
            if t=='L':return {i+len(e[1]) for i in pos if s.startswith(e[1],i)}
            if t=='C':return {i+1 for i in pos if i<L and (any(a<=s[i]<=b for a,b in e[2])!=e[1])}
            if t=='R':return set().union(*[rule(e[1],i) for i in pos]) if pos else set()
            if t=='S':
                for x in e[1]:pos=go(x,pos)
                return pos
            if t=='A':return set().union(*[go(x,pos) for x in e[1]])
            lo,hi={'*':(0,None),'+':(1,None),'?':(0,1)}.get(e[2],e[2]) if isinstance(e[2],str) else e[2]
            cur=set(pos)
            for _ in range(lo):cur=go(e[1],cur)
            out=set(cur);k=lo
            while cur and (hi is None or k<hi):cur=go(e[1],cur)-out;out|=cur;k+=1
            return out
        for (nm,i) in list(memo):
            r=frozenset(go(g[nm],{i}))
            if r!=memo[nm,i]:memo[nm,i]=memo[nm,i]|r;ch[0]=True
        res=rule('root',0)
        if not ch[0]:return L in res
def inst(g,e,d):
    t=e[0]
    if d<=0 and t in 'RQ':return ''
    if t=='L':return e[1]
    if t=='C':
        if e[1]:
            for _ in range(20):
                c=P(*A)
                if not any(a<=c<=b for a,b in e[2]):return c
            return ''
        a,b=P(*e[2]);return chr(rnd.randrange(ord(a),ord(b)+1))
    if t=='R':return inst(g,g[e[1]],d-1)
    if t=='S':return ''.join(inst(g,x,d) for x in e[1])
    if t=='A':return inst(g,P(*e[1]),d)
    lo,hi={'*':(0,3),'+':(1,3),'?':(0,1)}.get(e[2],e[2]) if isinstance(e[2],str) else e[2]
    return ''.join(inst(g,e[1],d-1) for _ in range(rnd.randrange(lo,(hi if hi is not None else lo+2)+1)))
cnt=dict(g=0,uns=0,s=0,acc=0,mask=0);F={};errs={};T0=time.time();BAD=[]
for it in range(n):
    if time.time()-T0>float(os.environ.get('MAXT','70')):break
    names=['root']+['r%d'%i for i in range(rnd.randrange(0,3))]
    g={x:ex(rnd.randrange(0,4),names) for x in names}
    src='\n'.join(f'{k} ::= {pr(e)}' for k,e in g.items())
    if os.environ.get('LAST'):open(L+'/lasteb%d.txt'%seed,'w').write(src)
    h,er=v.eb(src);cnt['g']+=1
    if not h:cnt['uns']+=1;errs.setdefault(er,[]).append(src);continue
    m=lib.bg_matcher_new(h)
    if not m:
        errs.setdefault('nomatcher',[]).append(src); continue
    ss={''}
    for _ in range(6):
        s=inst(g,g['root'],4)[:24];ss.add(s);l=list(s);j=rnd.randrange(len(l)+1);u=rnd.random()
        if u<.4 and l:del l[min(j,len(l)-1)]
        elif u<.7:l.insert(j,P(*A))
        elif l:l[min(j,len(l)-1)]=P(*A)
        ss.add(''.join(l))
    for s in ss:
        e=1 if match(g,s) else 0;r=accepts(m,s.encode());cnt['s']+=1;cnt['acc']+=e
        if r!=e:BAD.append((src,s,e,r))
        r2=steps(v,m,s.encode())
        if r2!=r and not str(r).startswith('E'):F['step']=F.get('step',0)+1;print('STEP',repr(src),repr(s),r,r2) if F['step']<4 else 0
    if rnd.random()<.3:
        lib.bg_matcher_reset(m)
        for x in P(*sorted(ss)).encode()[:12]:
            mk=mask(v,m);pb={i for i in range(len(v.toks)) if lib.bg_matcher_probe_token(m,i)==1};cnt['mask']+=1
            if mk!=pb:
                F['mask']=F.get('mask',0)+1
                if F['mask']<5:print('MASK',repr(src),x,(sorted(mk-pb)[:4],sorted(pb-mk)[:4]) if type(mk) is set else mk)
                break
            if lib.bg_matcher_accept_token(m,x)!=1:break
    lib.bg_matcher_free(m);lib.bg_grammar_free(h)
E5=[b for b in BAD if not isinstance(b[3],int) or b[3]<0];BAD=[b for b in BAD if b not in E5]; print('limit cases',len(E5))
BAD.sort(key=lambda b:len(b[0])+len(b[1]))
for b in BAD[:12]:
    try:x=xacc(xgrammar.Grammar.from_ebnf(b[0]),b[1])
    except Exception as e:x='xg err '+str(e)[-80:].replace('\n',' ')
    print('FAIL',repr(b[0]),repr(b[1]),'ref',b[2],'blood',b[3],'xgrammar',x)
print(cnt,'bad',len(BAD),F)
for k,x in errs.items():x.sort(key=len);print('compile err',k,len(x),x[:14])
