import re
from h import B
L=[]
for l in open(B+'perf.log'):
    m=re.search(r'\[(\d[\d.]*), ([\d.]+), ([\d.]+)\] b',l)
    if m: a,b,c=map(float,m.groups()); L.append((c,c/max(b,.001),l[:110],l.strip()[-110:]))
    else: print('??',l[:200])
L.sort(reverse=True)
for x in L[:22]: print(x)
