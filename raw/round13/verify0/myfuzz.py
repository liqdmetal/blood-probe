import random,subprocess,sys,json,re,os
R='/home/a3090/blood-r13/';REF='/home/a3090/blood-build/ref/'
mode,seed,n,pat=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
r=random.Random(seed*7919+13)
def run(cmd,inp):
    try:
        p=subprocess.run(cmd,input=inp,capture_output=True,timeout=10); return p.returncode,p.stdout
    except subprocess.TimeoutExpired: return 'TO',b''
def bg(args,inp):
    def norm(x,j):
        rc,o=x
        if j: o=b'\n'.join(l for l in o.split(b'\n') if b'"type":"match"' in l or b'"type":"context"' in l)
        return rc,o
    j='--json' in args
    return [norm(run([b,'--no-config']+args,inp),j) for b in (REF+'rg',R+'tools/bgrep',pat)]
AT=['a','b','c','\\n','\\W','\\w','\\s','x','[^a]','d','.']
def rx(d=0):
    k=r.random()
    if d>2 or k<.4: return r.choice(AT)
    if k<.6: return rx(d+1)+rx(d+1)
    if k<.75: return '(?:'+rx(d+1)+'|'+r.choice(['',rx(d+1)])+')'
    return ('(?:'+rx(d+1)+')')+r.choice(['*','+','?','{1,2}','*?'])
def text(): return ''.join(r.choice('abcd x\n\n') for _ in range(r.randint(1,14))).encode()+r.choice([b'\n',b''])
def smartp():
    P=['a','B','foo','É','é','\\p{Lu}','\\p{Ll}','\\PL','[[:upper:]]','[[:lower:]]','[a-z]','[A-Z]','[\\p{Lu}]','\\W','\\w','\\x41','\\x{61}','\\D','.','(?P<Name>a)','[^A]','(?i:q)','\\bfo','[a&&[^B]]','\\n','\\t','\\.','(?s).','1']
    return ''.join(r.choice(P) for _ in range(r.randint(1,3)))
def autop():
    P=['\\b{start}','\\b{end}','\\b{start-half}','\\b{end-half}','\\<','\\>','foo','a','\\w+','(o)\\1','(?=f)','x','\\b','.']
    return ''.join(r.choice(P) for _ in range(r.randint(1,4)))
def mdlist():
    L=[]
    for _ in range(r.randint(2,7)):
        L.append(r.choice(['1. ','- ','   ','  ','','','1. ','- '])+r.choice(['<style>','<pre>','<!-- c','-->','?>','<?php','</style>','bar','x','','','','<div>',']]>','<![CDATA[','> q','```']))
    return ('\n'.join(L)+'\n').encode()
def mdmail():
    P=['a','b','\\_','\\-','\\+','\\.','.','@','@','c','de','-','+','\\@',' ','\\*','*','\\\\','1','\\!','(',')','`','\\`','www.','http://','ww']
    return (''.join(r.choice(P) for _ in range(r.randint(3,11)))+r.choice(['','@c.de','\\@c.de','@c\\.de'])+r.choice([' x','','.'])+'\n').encode()
st=dict(n=0,pre=0,post=0,reg=0,both_wrong_same=0);ex=[];left=[]
for i in range(n):
    if mode in('json','vimgrep'):
        inp=text();a=['-U','--'+mode]+(['-P'] if r.random()<.2 else [])+['-e',rx()]; t=bg(a,inp);
        if t[0][0]==2: continue
        c=(a,inp)
    elif mode=='smart':
        inp='fooA\nFOOA\naB\nab\nAB\nBa1\né\nÉ\n11\n--\nq\nQ\nname\n'.encode();a=['-S']+r.choice([[],[],['-F'],['-w'],['-P']])
        for _ in range(r.choice([1,1,1,2])): a+=['-e',smartp()]
        t=bg(a,inp);c=(a,)
        if t[0][0]==2: continue
    elif mode=='auto':
        inp=b'foo\nxfoo\nfoox a\nfoo foo\n a\n\n';a=['--engine','auto','-o','-n','-e',autop()];t=bg(a,inp);c=(a,)
        if t[0][0]==2: continue
    elif mode=='mdlist':
        inp=mdlist();t=[run([REF+'cmark-0.31.2','--unsafe'],inp)]+[run([b,'--commonmark','--html','--unsafe-html'],inp) for b in(R+'tools/bmd',pat)];c=(inp,)
    elif mode=='mdmail':
        inp=mdmail();t=[run([REF+'cmark-gfm','-e','autolink'],inp)]+[run([b,'--gfm','--html'],inp) for b in(R+'tools/bmd',pat)];c=(inp,)
    st['n']+=1
    p=t[1]!=t[0];q=t[2]!=t[0];st['pre']+=p;st['post']+=q
    if q and not p: st['reg']+=1;ex.append((c,t))
    elif q: left.append((c,t))
print(mode,st)
ex.sort(key=lambda e:len(repr(e[0])));left.sort(key=lambda e:len(repr(e[0])))
for tag,l in(('REG',ex[:6]),('LEFT',left[:3])):
    for c,t in l: print(tag,c,'\n   ref',t[0],'\n   pre',t[1],'\n   new',t[2])
