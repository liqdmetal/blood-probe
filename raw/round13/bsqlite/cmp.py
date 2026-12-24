# stdin: one statement per line; prints both engines' results when they differ (or all with -v)
import sys
from bsqlib import *
v='-v' in sys.argv
st=[l.strip() for l in sys.stdin if l.strip() and not l.startswith('#')]
kind=lambda s:'Q' if s.split('(')[0].split()[0].upper() in('SELECT','WITH','VALUES','PRAGMA') else ('R' if 'RETURNING' in s else 'X')
qs=[(kind(s),s) for s in st]
try: r=run_blood([(':memory:',qs)])[0]
except Exception as e: print('BLOOD',e); r=[('err','?')]*len(st)
c=ref_conn(':memory:')
for (k,s),b in zip(qs,r):
    a=ref_exec(c,s)
    f=lambda x:x[1] if x[0]!='rows' else showrows(x[1])
    eq=(a[0]==b[0]=='err') or (b[0]=='ok' and a[0]!='err') or a==b
    if v or not eq: print('SAME' if eq else 'DIFF',s,'\n    ref',f(a),'\n    bl ',f(b))
