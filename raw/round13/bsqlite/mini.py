"""minimise a statement list with a differing outcome. import and call minimise(stmts, final)"""
import re,os
KIND=os.environ.get('KIND','Q')
from bsqlib import *
def K(s):
    w=s.lstrip('( ').split('(')[0].split()[0].upper()
    return 'Q' if w in('SELECT','WITH','VALUES','PRAGMA') and not s.upper().startswith('PRAGMA J') else ('R' if ' RETURNING ' in s else 'X')
def softnum(r): return (r[0],[tuple(loose(c) if c[0]=='r' else c for c in t) for t in r[1]]) if r[0]=='rows' else r
def differs(st,final):
    qs=[(K(s),s) for s in st]+[(KIND if K(final)=='Q' else K(final),final)]
    try: b=run_blood([(':memory:',qs)],30)[0]
    except Exception: return False
    c=ref_conn(':memory:')
    last=None
    for (k,s),x in zip(qs,b):
        if unsup(x): continue
        last=(ref_exec(c,s),x)
        # only final outcome matters
    a,x=last
    if unsup(b[-1]): return False
    if a[0]=='err' or x[0]=='err': return a[0]!=x[0]
    if x[0]=='ok': return False
    return not same(softnum(a),softnum(x))
def minimise(st,final):
    if not differs(st,final): return None
    st=list(st); n=max(1,len(st)//2)
    while n>=1:
        i=0
        while i<len(st):
            t=st[:i]+st[i+n:]
            if differs(t,final): st=t
            else: i+=n
        n//=2
    # shrink multi-row VALUES
    for i,s in enumerate(st):
        m=re.match(r'(INSERT.*? VALUES )(.*)$',s)
        if not m: continue
        rows=re.split(r'(?<=\)), (?=\()',m.group(2)); j=0
        while len(rows)>1 and j<len(rows):
            t=rows[:j]+rows[j+1:]; x=st[:i]+[m.group(1)+', '.join(t)]+st[i+1:]
            if differs(x,final): rows=t; st=x
            else: j+=1
    return st
