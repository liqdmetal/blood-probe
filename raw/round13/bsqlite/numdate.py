import random,os
from bsqlib import *
r=random.Random(5); q=[]
for _ in range(30000):
    x=r.random()
    if x<.4: q.append("SELECT strftime('%%f','2024-01-01','%s%d.%03d5 seconds')"%(r.choice('+-'),r.randint(0,59),r.randint(0,999)))
    elif x<.6: q.append("SELECT unixepoch('2024-01-01','%+.*f %s','subsec')"%(r.randint(1,12),r.uniform(-300,300),r.choice(['days','hours','minutes','seconds','months','years'])))
    elif x<.75: q.append("SELECT unixepoch('%r','subsec')"%r.uniform(1e6,5e6))
    elif x<.85: q.append("SELECT unixepoch('%r','unixepoch','subsec')"%r.uniform(-1e9,5e9))
    elif x<.95: q.append("SELECT time('2024-01-01 10:11:%02d.%s','subsec')"%(r.randint(0,59),''.join(r.choice('0123456789') for _ in range(r.randint(1,12)))))
    else: q.append("SELECT julianday('2024-01-01','%se%d %s')"%(repr(round(r.uniform(-9,9),4)),r.randint(-5,4),r.choice(['days','seconds'])))
b=run_blood([(':memory:',[('Q',s) for s in q])])[0]; c=ref_conn(':memory:'); n=collections.Counter(); ex=collections.defaultdict(list)
for s,y in zip(q,b):
    a=ref_exec(c,s); k=s[:20]+s[-14:-9]
    n['ok' if a==y else 'DIFF']+=1
    if a!=y: ex[s[7:18]].append((s,showrows(a[1]),y[1] if y[0]=='err' else showrows(y[1])))
print(n)
for k,l in ex.items():
    print(k,len(l)); [print('  ',*z) for z in l[:4]]
