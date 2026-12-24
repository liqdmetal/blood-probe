import random,sys,re,regex
from bg import *
seed,n=int(sys.argv[1]),int(sys.argv[2]); rnd=random.Random(seed); P=lambda *a:rnd.choice(a)
import time,os
DIA=int(os.environ.get("DIA","0"))
v=V(dialect=DIA,extra=[b'ab',b'abc',b'ba',b'a1',b'\xc3',b'aa',b'aaaa','é'.encode(),'漢字'.encode(),b'c c',b'\n'])
A=['a','b','c','1','_',' ','é','漢','😀','-','\n','Z']
def cls():
    its=[]
    for _ in range(rnd.randrange(1,4)): its.append(P('a','b','1','é','漢','a-c','0-9','à-ü','一-龥','😀-🙏','\\d','\\w','\\s','\\-','\\]','\\n','\\\\','.','*','A-Z','\\D','\\W','\\S','\\t','^'))
    s=P('','','^')+''.join(its)
    return '['+s+']'
def gen(d):
    k=rnd.random()
    if d<=0 or k<.35: return P('a','b','c','1','é','漢','😀','.','\\d','\\w','\\s','\\.','\\D','\\W','\\S','\\n','-','_',' ','\\x61','\\u00e9') if rnd.random()<.7 else cls()
    if k<.6: return gen(d-1)+gen(d-1)
    if k<.72: return P('(','(?:')+gen(d-1)+'|'+gen(d-1)+P('','|'+gen(d-1),'|')+')'
    if k<.95:
        x=gen(d-1); x=x if (len(x)==1 or x[0]=='[' and x.count('[')==1 and x.endswith(']') or (len(x)==2 and x[0]=='\\')) else '(?:'+x+')'
        a=rnd.randrange(4);b=a+rnd.randrange(4)
        return x+P('*','+','?','{%d}'%a,'{%d,}'%a,'{%d,%d}'%(a,b),'*?','+?','{%d,%d}?'%(a,b))
    return '('+gen(d-1)+')'
# generate matching strings through regex parse tree
from setre import *
def inst(t):
    o=''
    for op,a in t:
        if op is sc.LITERAL:o+=chr(a)
        elif op is sc.ANY:o+=P('a','b','é','😀',' ')
        elif op is sc.IN:
            for _ in range(30):
                c=P(*A,'z','ü','\t','5','龥','🙏','.','*',']','\\','^',chr(rnd.randrange(32,127)))
                if ok(a,c): o+=c;break
        elif op is sc.NOT_LITERAL:o+=P('a','b')
        elif op is sc.BRANCH:o+=inst(P(*a[1]))
        elif op is sc.SUBPATTERN:o+=inst(a[3])
        elif op in(sc.MAX_REPEAT,sc.MIN_REPEAT):
            lo,hi,s=a; k=rnd.randrange(lo,min(hi,lo+4)+1); o+=''.join(inst(s) for _ in range(k))
    return o
def ok(items,c):
    neg=False;r=False
    for op,a in items:
        if op is sc.NEGATE:neg=True
        elif op is sc.LITERAL:r|=ord(c)==a
        elif op is sc.RANGE:r|=a[0]<=ord(c)<=a[1]
        elif op is sc.CATEGORY:
            m={sc.CATEGORY_DIGIT:c in '0123456789',sc.CATEGORY_WORD:c.isascii() and(c.isalnum() or c=='_'),sc.CATEGORY_SPACE:c in ' \t\n\r\f\v'}
            m.update({sc.CATEGORY_NOT_DIGIT:not m[sc.CATEGORY_DIGIT],sc.CATEGORY_NOT_WORD:not m[sc.CATEGORY_WORD],sc.CATEGORY_NOT_SPACE:not m[sc.CATEGORY_SPACE]}); r|=m[a]
    return r!=neg
cnt=dict(rx=0,uns=0,str=0,acc=0,maskchk=0); F={}
def fail(k,*a):
    F[k]=F.get(k,0)+1
    if F[k]<=6: print('FAIL',k,*map(repr,a),flush=True)
errs={};TS=[]
T0=time.time()
for it in range(n):
    if time.time()-T0>70: print("stopped at",it); break
    p=gen(rnd.randrange(1,5)); 
    try: sp.parse(p)
    except Exception: continue
    if rnd.random()<.3: p='^'+p+'$' if '|' not in re.sub(r'\([^()]*\)|\[[^]]*\]','',p) else '^(?:'+p+')$'
    open(L+"/last%d.txt"%seed,"w").write(p); T=time.time(); h,e=v.rx(p); T=time.time()-T; TS.append((T,p)); T>1 and print("SLOW",T,p,flush=True); cnt['rx']+=1
    if not h: cnt['uns']+=1; errs.setdefault(e,[]).append(p); continue
    m=lib.bg_matcher_new(h)
    t=sp.parse(p); ss={''}
    for _ in range(8):
        s=inst(t); ss.add(s); l=list(s)
        for _ in range(2):
            l2=list(l); j=rnd.randrange(len(l2)+1); q=rnd.random()
            if q<.4 and l2: del l2[min(j,len(l2)-1)]
            elif q<.7: l2.insert(j,P(*A))
            elif l2: l2[min(j,len(l2)-1)]=P(*A)
            ss.add(''.join(l2))
    for s in ss:
        exp=1 if full(t,s,DIA==0) else 0; g=accepts(m,s.encode()); cnt['str']+=1; cnt['acc']+=exp
        if g!=exp: fail('accept',p,s,'exp',exp,'got',g)
        g2=steps(v,m,s.encode())
        if g2!=g: fail('stepwise',p,s,g,g2)
    # mask vs probe along a string
    s=P(*sorted(ss)).encode(); lib.bg_matcher_reset(m)
    for x in list(s)[:12]:
        mk=mask(v,m); cnt['maskchk']+=1
        pr={i for i in range(len(v.toks)) if lib.bg_matcher_probe_token(m,i)==1}
        if mk!=pr: fail('mask',p,s,x,(sorted(mk-pr)[:5] if mk.__class__ is set else mk),sorted(pr-mk)[:5] if mk.__class__ is set else 0); break
        if lib.bg_matcher_accept_token(m,x)!=1: break
    lib.bg_matcher_free(m); lib.bg_grammar_free(h)
print(cnt,F); print('unsupported',{k:(len(x),x[:12]) for k,x in errs.items()})
print('slow',sorted(TS)[-4:],sum(t for t,_ in TS))
