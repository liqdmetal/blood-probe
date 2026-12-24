import random,sys,collections,pcre2
from tl import *
random.seed(int(sys.argv[1]));NP=int(sys.argv[2]);UNI=len(sys.argv)>3
CH=['a','a','a','b','b','c','A','1','_',' ','\\n','-']+(['é','中','É'] if UNI else [])
CL=['[ab]','[^a]','[a-c]','.','\\d','\\w','\\W','\\s','\\S','\\D','[[:alpha:]]','[^\\d]','[\\w-]','\\h','\\v','\\R','[[:^digit:]]','[a\\-1]','\\x61','[]a]','[^]a]','\\Qa.\\E','\\141','\\V','\\H']+(['\\p{Lu}','[é-ü]','\\pL','\\X'] if UNI else [])
class St:n=0
def alt(d,s,look=False):
    k=random.choice([1,1,1,2,2,3])
    return '|'.join(seq(d,s,look) for _ in range(k))+('|' if random.random()<.06 else '')
def seq(d,s,look):return ''.join(rep(d,s,look) for _ in range(random.choice([1,1,2,2,3])))
def rep(d,s,look):
    k=random.random()
    if k<.1:return random.choice(['^','$','\\b','\\B','\\A','\\z','\\Z','\\G','(?m)^','(?m)$','\\K'] if random.random()<.97 or look else ['\\K'])if not look else random.choice(['^','$','\\b'])
    if k<.45 and d>0:
        o=random.choice(['(','(','(','(?:','(?>','(?|','(?i:','(?=','(?!','(?<=','(?<!','(?<n%d>'%random.randint(0,10**6),'(?s:','(?x: '])
        if o in('(','(?|') or o[:4]=='(?<n':s.n+=1
        if o in('(?<=','(?<!'):return o+random.choice(['a','ab','[ab]','b|a','a|bc','^','\\b','.{2}','\\w','(?:ab|cd)','a{2}'])+')'
        a=o+alt(d-1,s,look)+')'
        if o[:3] in('(?=','(?!'):return a
    elif k<.52 and s.n:return random.choice(['\\%d','\\g{%d}','(?i:\\%d)'])%random.randint(1,s.n)
    elif k<.7:a=random.choice(CL)
    else:a=random.choice(CH)
    if random.random()<.35:a+=random.choice(['*','+','?','*?','+?','??','{2}','{1,2}','{0,2}','{2,}','{1,3}?','*+','++','?+','{1,2}+','{0}'])
    return a
def hay():return ''.join(random.choice('aaabbbcA1_ -\n'+('éÉ中' if UNI else '')) for _ in range(random.choice([0,1,2,3,5,8,12,20]))).rstrip('\n')
P=[];rj=collections.Counter()
while len(P)<NP:
    s=St();s.n=0;p=alt(random.choice([0,1,2,2,3]),s)
    fl=random.choice([0,0,0,1,2,4,7])
    F=(pcre2.I if fl&1 else 0)|(pcre2.M if fl&2 else 0)|(pcre2.S if fl&4 else 0)
    if len(p)>100:continue
    try:
        r=pcre2.compile(p,F) if UNI else pcre2.compile(p.encode(),F)
    except pcre2.PatternError as e:rj[str(e)[:50]]+=1;continue
    P.append((p,fl,r,[hay() for _ in range(8)]))
def off(hh,i):return len(hh[:i].encode()) if UNI else i
ref=collections.Counter();R=Rep('pcre',int(sys.argv[4]) if len(sys.argv)>4 else 25);lim=0;exs={}
for (p,fl,r,hs),x in zip(P,run(['pcre %d %s %s'%(fl,h(p),' '.join(map(h,hs))) for p,fl,_,hs in P],exe='pr_tp')):
    if x[:3]=='REF':k=x.split(' ',2)[2][:70];ref[k]+=1;exs.setdefault(k,p);continue
    if x[:2]!='OK':print('DIED',repr(p),fl,x,hs);continue
    for hh,g in zip(hs,x.split('|')[1:]):
        if g=='LIM':lim+=1;continue
        try:m=r.search(hh if UNI else hh.encode())
        except Exception as e:lim+=1;continue
        w='N'
        if m:
            w=' '+' '.join('N' if m.start(i)<0 else '%d-%d'%(off(hh,m.start(i)),off(hh,m.end(i))) for i in range(r.groups+1))
        R.ck(g==w,repr(p),fl,repr(hh),'got',g,'pcre2',w)
R.done();print('patterns',NP,'pcre2 rejects',sum(rj.values()),'blood refuses',sum(ref.values()),'lim',lim)
for k,v in ref.most_common(14):print('  ',v,k,repr(exs[k]))
