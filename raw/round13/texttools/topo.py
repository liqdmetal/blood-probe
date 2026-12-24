import sys,random; sys.argv=['x','999','0']
from gitfuzz import *
import os
tot=0;t=d=0;ex=None
for r in sorted(os.listdir(L+'/repos')):
    p=L+'/repos/'+r
    hs=git(p,'rev-list','--all','--date-order').decode().split()
    ls=[f'walk\t{p}\ttopo\t-\t0\t{h}' for h in hs]
    for h,g in zip(hs,blood(ls)):
        tot+=1; a=git(p,'rev-list','--topo-order',h); b=git(p,'rev-list','--date-order',h); t+=g==a; d+=g==b
        if g!=a and (ex is None or len(g)<len(ex[2])): ex=(p,h,g,a,b)
print('commits',tot,'== --topo-order',t,'== --date-order',d)
p,h,g,a,b=ex; print(p,h); print('graph',git(p,'log','--graph','--oneline','--format=%h %ct %p',h).decode()); print('blood',[x[:7] for x in g.decode().split()]); print('topo ',[x[:7] for x in a.decode().split()]); print('date ',[x[:7] for x in b.decode().split()])
