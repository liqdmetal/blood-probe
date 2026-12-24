import random,sys,io
from tt import tt
import dotenv
rnd=random.Random(int(sys.argv[1]));N=int(sys.argv[2]);P=lambda *a:rnd.choice(a)
def line():
    k=P('A','B_1','key','_Z')
    e=P('','','','export ','  ','export\t')
    v=P('','1','a b','a#b','a #b','  pad  ','"q"','"a\\nb"',"'a\\nb'",'"a\\"b"',"'a'",'"a" # c',"'a' #c",'"mul\nti"',"'mul\nti'",'a=b','$X','${X}','é漢','"a\\\\"','"a\\tb"','a\\nb','#x','# x','"#x"','a"b',"it's",'"a\\$b"')
    return e+k+P('=','=','=',' = ','= ',' =')+v
def one():
    return P('','\ufeff')+P('\n','\n','\r\n').join(P(line(),line(),line(),'','# c','  # c') for _ in range(rnd.randrange(1,4)))+P('','\n')
L=[one() for _ in range(N)]
R=tt(['e '+s.encode().hex() for s in L if s]);L=[s for s in L if s]
seen={};n=0
for s,r in zip(L,R):
    py=[(b.key,b.value) for b in dotenv.parser.parse_stream(io.StringIO(s.lstrip('\ufeff'),newline='')) if b.key is not None or b.error] 
    if r.endswith('OK'):
        got=[tuple(bytes.fromhex(z).decode() for z in t.split('@')[0].split('=')) for t in r.split()[:-1]]
    else: got=r
    if got!=py: 
        n+=1
        # single-line cases only for display
        if s.count('\n')<=1: seen.setdefault(s.strip(),(got,py))
print(len(L),'diff',n)
for s in sorted(seen,key=len)[:70]:print(repr(s),'BLOOD',str(seen[s][0])[:150],'PY',seen[s][1])
