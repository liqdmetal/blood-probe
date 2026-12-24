import random,collections
from cm import *
R=random.Random(5);L=[];K=[]
for cap in(30,100,200,400,800,3000):
  for bits in(8,12,16):
    for kind in 'us':
      for _ in range(1500 if cap<900 else 150): L.append(f'C {cap} {cap} {bits} {R.getrandbits(64)} 1 {kind}');K.append((cap,bits,kind))
c=collections.Counter();n=collections.Counter()
for k,o in zip(K,run('pr_sketch',L)):
    t=o.split();n[k]+=1;c[k]+=int(t[2])>0;last=t[4];n['slots',k[0]]=int(last)
print({k:(c[k],n[k]) for k in sorted(c)});print({k:v for k,v in n.items() if k[0]=='slots'})
# reference: ideal random partial-key cuckoo, 500 kicks
def sim(nb,items,bits):
    alt=[R.randrange(nb) for _ in range(1<<bits)];T=[[] for _ in range(nb)]
    for _ in range(items):
        f=R.randrange(1,1<<bits);i=R.randrange(nb);j=i^alt[f]
        for b in(i,j):
            if len(T[b])<4: T[b].append(f);break
        else:
            b=R.choice((i,j))
            for _ in range(500):
                s=R.randrange(4);T[b][s],f=f,T[b][s];b^=alt[f]
                if len(T[b])<4: T[b].append(f);break
            else: return 1
    return 0
for cap,nb in((30,8),(100,32),(200,64),(400,128),(800,256)): print('model',cap,nb,[sum(sim(nb,cap,b) for _ in range(1500)) for b in(8,12,16)])
