# newline-insertion syntax+semantics fuzz
import random,sys,re,dl
from dl import *
exec(open('syn.py').read().split('POOL=')[0].split('SEED=')[0].replace('int(sys.argv[1])','int(sys.argv[1])'))
SEED=['local a,b=F(1),F(2) S(a,b)','S(F(1)(2))','S(F[[a\nb]](2))',"S(F'x\\\ny'(3),1)",'local t={F(1),x=F(2)} S(t.x(1))','O:m(1):m(2)','S(O:m"q".v)','O.v=F{1}(3) S(type(O.v))','local x=F(1) ; (F(2))(3)','S((F(1))(2))','do local x=F [==[z\n]==] (4) S(x) end','if F(1)(true) then S(1) else S(2) end','S(-F(1)(2)^2)','return F(1)(2)','O.m(O,F"a\\\nb"(1))','S(F[[\n]]{1})','x=F[[q\n\n]](1)(2)' if 0 else 'x=F[[q\n\n]](1) S(x)']
TK=re.compile(r'\[=*\[.*?\]=*\]|"(?:\\.|[^"])*"|\'(?:\\.|[^\'])*\'|[A-Za-z_]\w*|\d+|==|\S',re.S)
H='''F=function(s) S("F",type(s)=="string" and #s or 0) return function(x) S("call",type(x)=="table" and "t" or x) return x end end
O={v=0} O.m=function(self,x) S("m",x) return self end
'''
cases=[]
for _ in range(N):
    t=TK.findall('\n'.join(R.choice(SEED[:-1] if 0 else SEED) if 1 else '' for _ in range(R.randint(1,3))).replace('return F(1)(2)\n','do return F(1)(2) end\n'))
    cases.append(''.join(x+R.choice([' ',' ',' ','\n' if R.random()<.5 else ' ','\r\n' if R.random()<.1 else ' ']) for x in t))
bad=0;cat={}
full=[dl.PRE+H+c for c in cases]
for c,b,r in zip(cases,blood(full),ref(full)):
    if norm(b)!=norm(r):
        if b'ambiguous' in r: cat['ambig']=cat.get('ambig',0)+1; continue
        bad+=1
        if bad<=6: print(repr(c),'\n B',b[-200:],'\n R',r[-200:])
print('newline cases',N,'diffs',bad,cat)
