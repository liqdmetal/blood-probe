import sys; sys.argv=[sys.argv[0],sys.argv[1],'none','0','0']
import time
src=open('/home/a3090/blood-r13/lanes/verifyb0/ref_g.py').read().split("if mode=='min':")[0]; exec(src)
import random
Gs=['root ::= ("c"{0,1} r0+ "c,")?\nr0 ::= ([ab] [^bc]) | ([,bc]{2,4} | [b])+ | ([,a]? | [,b]* | [,ab]+){1,3}',
'root ::= r1?\nr0 ::= [a]+ [b]\nr1 ::= (("a"{0,} | [,bc]{1,} | [,c]{2,})+ ("ca"{2,4} | [^a]? | [,a]?)? r0*)* [,c]',
'root ::= [a-z ]+ "end"','root ::= [a-z]+ "," [a-z]+','root ::= ([a-z]+ " ")* [a-z]+ "."','root ::= line+\nline ::= [a-z ]+ "\\n"','root ::= (w s)+ w "end"\nw ::= [a-z]+\ns ::= " "','root ::= ([a-c]?)*','root ::= [a-z]{1,200} "end"','root ::= ([a-z]{0,50} [a-z]{0,50}){1,5} "z"']
v=vocab(0)
for g in Gs:
    t=time.time(); h,e=comp_e(v,g); tc=time.time()-t
    R=random.Random(1); m=mnew(h); res=[]
    for n,al in((7,'abc,'),(200,'abc'),(2000,'ab c')):
        s=''.join(R.choice(al) for _ in range(n)).encode(); t=time.time(); r=run(m,s); ta=time.time()-t
        mreset(m); acc(m,s[:n//2],n//2); t=time.time(); k=msk(v,m); res.append((n,r,'%.1fms'%(ta*1e3),'mask',k if isinstance(k,int) else 'ok','%.2fms'%((time.time()-t)*1e3)))
    print(repr(g)[:70],'forks',forks(h),'compile %.1fms'%(tc*1e3),res)
