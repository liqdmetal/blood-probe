import random,sys,re
from tt import tt
from lxml import etree
rnd=random.Random(int(sys.argv[1]));N=int(sys.argv[2]);P=lambda *a:rnd.choice(a)
SH=[('[',']'),('(',')'),('([','])'),('[[',']]'),('[(',')]'),('((','))'),('>',']'),('{','}'),('{{','}}'),('[/','/]'),('[\\','\\]'),('[/','\\]'),('[\\','/]'),('(((',')))')]
ED=['-->','---','-.->','-.-','==>','===','~~~','--o','--x','<-->','o--o','x--x','---->','-..->','====>','<-.->','<==>']
def lab(i):
    t='L%d'%i+P('','x','é漢',' two words',' &amp; b',' <b>',' #quot;z',' "'  if 0 else ' q')
    return P(t.replace('<b>','lt') if 1 else t,'"%s"'%t.replace(' "',''))
def one():
    n=rnd.randrange(1,9);ids=[P('n%d','N_%d','a%db','end%d')%i for i in range(n)];labs={};o=[P('flowchart ','graph ')+P('TD','TB','BT','LR','RL')]
    def ref(i):
        if ids[i] in labs or rnd.random()<.3:return ids[i]
        a,b=P(*SH);l=lab(i);labs[ids[i]]=l;return ids[i]+a+l+b
    depth=0;ne=0
    for _ in range(rnd.randrange(1,14)):
        r=rnd.random();ind=P('',' ','    ')
        if r<.6:
            ch=ref(rnd.randrange(n))
            for _ in range(P(1,1,2)):
                e=P(*ED);u=rnd.random();ne+=1
                if u<.2:e+='|t%d|'%ne
                elif u<.3:e='-- t%d -->'%ne
                elif u<.35:e='-. t%d .->'%ne
                elif u<.4:e='== t%d ==>'%ne
                sp=P(' ',' ','') if not e.startswith(('o','x')) and not e.endswith(('o','x')) else ' '
                ch+=sp+e+sp+ref(rnd.randrange(n))
                if rnd.random()<.15:ch+=' & '+ref(rnd.randrange(n))
            o.append(ind+ch+P('','',';'))
        elif r<.7 and depth<3:o.append(ind+'subgraph S%d'%len(o)+P('',' [title %d]'%len(o)));depth+=1
        elif r<.8 and depth:o.append(ind+'end');depth-=1
        elif r<.85:o.append(ind+'%% comment --> ')
        elif r<.9:o.append(ind+'classDef c%d fill:#f9f,stroke:#333,stroke-width:4px'%len(o))
        elif r<.94:o.append(ind+'style '+P(*ids)+' fill:#bbf')
        elif r<.97 and depth:o.append('direction '+P('LR','TB'))
        else:o.append(ind+ref(rnd.randrange(n)))
    o+=['end']*depth
    return '\n'.join(o),labs,ne
C=[one() for _ in range(N)];R=tt(['m '+c[0].encode().hex() for c in C]);errs={};bad=0
for (s,labs,ne),r in zip(C,R):
    if r.startswith('ERR') or r=='DIED':errs.setdefault(r,[]).append(s);continue
    x=bytes.fromhex(r)
    try:t=etree.fromstring(x)
    except Exception as e:bad+=1;print('XML',e,repr(s)[:200]);continue
    txt=''.join(''.join(z.itertext()) for z in t.iter('{http://www.w3.org/2000/svg}text'))
    for a in t.iter():
        for k,v in a.attrib.items():
            if re.search(r'nan|inf',v,re.I) and k not in('font-family','class'):bad+=1;print('NUM',k,v,repr(s)[:200])
    miss=[l for l in labs.values() if ('L'+re.match(r'"?L(\d+)',l)[1]) not in txt]
    me=[i for i in range(1,ne+1) if re.search(r'\bt%d\b'%i,s) and 't%d'%i not in txt]
    if miss or me:
        bad+=1
        if bad<8:print('MISS',miss,me,repr(s)[:500],repr(txt[:200]))
print(N,'bad',bad,'errs',sum(map(len,errs.values())))
for k,v in errs.items():v.sort(key=len);print(k,len(v),[z for z in v[:2]])
