import re
TC=set(b"!#$%&'*+-.^_`|~0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
tok=rb"[!#$%&'*+\-.^_`|~0-9A-Za-z]+"
extre=re.compile(rb'(?:[ \t]*;[ \t]*'+tok+rb'(?:[ \t]*=[ \t]*(?:'+tok+rb'|"(?:[^"\\\x00-\x08\x0a-\x1f\x7f]|\\[^\x00-\x08\x0a-\x1f\x7f])*"))?)*[ \t]*\Z')
trre=re.compile(tok+rb':[^\x00-\x08\x0a-\x1f\x7f]*\Z')
def chunked(b):
    """(state, consumed, body)"""
    p=0;out=b''
    while 1:
        e=b.find(b'\r\n',p)
        if e<0: return 'MORE',out,p
        ln=b[p:e]; m=re.match(rb'[0-9A-Fa-f]+',ln)
        if not m or len(m[0])>32: return 'ERR',out,p
        if not extre.match(ln[m.end():]): return 'ERR',out,p
        n=int(m[0],16); p=e+2
        if n>=2**64: return 'ERR',out,p
        if len(out)+n>100000: return 'BIG',out,p
        if n==0: break
        if len(b)-p<n+2:
            if len(b)-p==n+1 and b[p+n]!=13: return 'ERR',out,p
            return 'MORE',out+b[p:p+n],p
        if b[p+n:p+n+2]!=b'\r\n': return 'ERR',out,p
        out+=b[p:p+n]; p+=n+2
    while 1:
        e=b.find(b'\r\n',p)
        if e<0: return 'MORE',out,p
        if e==p: return 'DONE',out,p+2
        if not trre.match(b[p:e]): return 'ERR',out,p
        p=e+2
