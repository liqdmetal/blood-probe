import random,sys
from tt import tt
rnd=random.Random(int(sys.argv[1]));N=int(sys.argv[2]);P=lambda *a:rnd.choice(a)
def g(R,C):
    o=''
    for _ in range(rnd.randrange(1,14)):
        r=rnd.random()
        if r<.45:o+=P('ab','x','漢','é','hello wor','e\u0301','👩\u200d💻','  ',' ')
        elif r<.7:o+='\x1b[%sm'%P('0','1','3','4','7','9','31','42','4:3','38;5;200','48;2;1;2;3','58;5;9','22','24','27','39','49','2','5','8','53')
        elif r<.85:o+='\x1b[%d;%dH'%(rnd.randrange(1,R+1),rnd.randrange(1,C+1))
        elif r<.92:o+=P('\r\n','\n','\r')
        else:o+=P('\x1b[K','\x1b[2X','\x1b[1K','\x1b[J','\x1b[@','\x1b[P','\x1b[L')
    return o
cs=[]
for _ in range(N):
    R,C=rnd.randrange(2,6),rnd.randrange(3,12);cs.append((g(R,C).encode(),R,C))
A=tt(['v %s %d %d 0 d'%(b.hex(),r,c) for b,r,c in cs]);F=tt(['v %s %d %d 0 f'%(b.hex(),r,c) for b,r,c in cs])
B=tt(['v %s %d %d 0 d'%(f or '20',r,c) for f,(b,r,c) in zip(F,cs)])
bad=[]
for (b,r,c),a,f,d in zip(cs,A,F,B):
    if a.split('|')[0].split(',')[5]!='0':continue
    na,nd=[ [[tuple(('' if q=='20' else q) if i==0 else q for i,q in enumerate(x.split(','))) for x in row.split(';')[:-1]] for row in z.split('|')[1].split('/')] for z in(a,d)]
    if na!=nd:bad.append((b,r,c,bytes.fromhex(f),[(i,j,x,y) for i,(p,q) in enumerate(zip(na,nd)) for j,(x,y) in enumerate(zip(p,q)) if x!=y][:2]))
bad.sort(key=lambda x:len(x[0]));print(N,'bad',len(bad))
for x in bad[:10]:print(*x)
