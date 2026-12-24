import sys,random
import yfuzzgen as G
from h import *
random.seed(int(sys.argv[1]))
def nd(d,fl):
    r=random.random(); a=random.choice(['','','&a ','&b ','&c '])
    if r<.3: return random.choice(['*a','*b','*c'])
    if d<=0 or r<.55: return a+random.choice(['x','"y"','1'])
    if r<.75: return a+'['+', '.join(nd(d-1,1)+(' : '+nd(d-1,1) if random.random()<.3 else '') for _ in range(random.randint(0,3)))+']'
    return a+'{'+', '.join(nd(d-1,1)+' : '+nd(d-1,1) for _ in range(random.randint(0,3)))+'}'
def blk(d,ind):
    r=random.random(); a=random.choice(['','','&a','&b','&c'])
    if d<=0 or r<.35: return ' '+nd(1,1)+'\n'
    p=' '*ind
    if r<.6: return ' '+a+'\n'+''.join(p+'-'+blk(d-1,ind+2) for _ in range(random.randint(1,3)))
    o=' '+a+'\n'
    for i in range(random.randint(1,3)):
        k=random.random()
        if k<.3: o+=p+'?'+blk(d-1,ind+2)+p+':'+blk(d-1,ind+2)
        else: o+=p+nd(1,0)+' :'+blk(d-1,ind+2)
    return o
C=[]
for _ in range(15000):
    C.append(''.join('---'+blk(3,0) for _ in range(random.randint(1,2))) if random.random()<.8 else G.gen())
bad=ok=self_=0
for c,o in sorted(zip(C,run([('qr',0,c.encode()) for c in C])),key=lambda z:len(z[0])):
    o=o.decode()
    if o.startswith('ERR'): continue
    ok+=1; last={}
    for i,l in enumerate(o.split('\n')[:-1]):
        k,a,al,r=l.split(' ')
        if k.endswith('Doc'): last={}
        if a: last[a]=i
        if k.endswith('Alias'):
            w=str(last.get(al,'N'))
            if r!=w: bad+=1; bad<9 and print(repr(c),i,al,'got',r,'want',w,repr(o)); break
print(len(C),ok,bad)
