import re,re._parser as sp,re._constants as sc
def ok(items,c):
    neg=False;r=False
    for op,a in items:
        if op is sc.NEGATE:neg=True
        elif op is sc.LITERAL:r|=ord(c)==a
        elif op is sc.RANGE:r|=a[0]<=ord(c)<=a[1]
        elif op is sc.CATEGORY:
            d=c in '0123456789';w=c.isascii() and(c.isalnum() or c=='_');s=c in ' \t\n\r\f\v'
            r|={sc.CATEGORY_DIGIT:d,sc.CATEGORY_WORD:w,sc.CATEGORY_SPACE:s,sc.CATEGORY_NOT_DIGIT:not d,sc.CATEGORY_NOT_WORD:not w,sc.CATEGORY_NOT_SPACE:not s}[a]
    return r!=neg
def seq(t,s,pos,da):
    for n in t:
        pos=one(n,s,pos,da)
        if not pos: break
    return pos
def one(n,s,pos,da):
    op,a=n;L=len(s)
    if op is sc.LITERAL: return {i+1 for i in pos if i<L and ord(s[i])==a}
    if op is sc.NOT_LITERAL: return {i+1 for i in pos if i<L and ord(s[i])!=a}
    if op is sc.ANY: return {i+1 for i in pos if i<L and (da or s[i]!='\n')}
    if op is sc.IN: return {i+1 for i in pos if i<L and ok(a,s[i])}
    if op is sc.BRANCH: return set().union(*[seq(x,s,pos,da) for x in a[1]])
    if op is sc.SUBPATTERN: return seq(a[3],s,pos,da)
    if op is sc.AT: return {i for i in pos if (i==0 if a is sc.AT_BEGINNING else i==L)}
    if op in(sc.MAX_REPEAT,sc.MIN_REPEAT):
        lo,hi,b=a;cur=set(pos)
        for _ in range(lo): cur=seq(b,s,cur,da)
        out=set(cur);k=lo
        while cur and k<hi:
            cur=seq(b,s,cur,da)-out;out|=cur;k+=1
        return out
    raise ValueError(op)
def full(t,s,da): return len(s) in seq(t,s,{0},da)
def search(t,s,da): return bool(seq(t,s,set(range(len(s)+1)),da))
