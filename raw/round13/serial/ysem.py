import re,struct
NULL=re.compile(r'(null|Null|NULL|~|)$'); BOOL=re.compile(r'(true|True|TRUE|false|False|FALSE)$')
INT=re.compile(r'([-+]?[0-9]+|0o[0-7]+|0x[0-9a-fA-F]+)$'); FLT=re.compile(r'[-+]?(\.[0-9]+|[0-9]+(\.[0-9]*)?)([eE][-+]?[0-9]+)?$')
INF=re.compile(r'([-+]?)\.(inf|Inf|INF)$'); NAN=re.compile(r'\.(nan|NaN|NAN)$')
def ival(s):
    if s.startswith('0o'): return int(s[2:],8)
    if s.startswith('0x'): return int(s[2:],16)
    return int(s)
def res(s):
    if NULL.match(s): return ('null',)
    if BOOL.match(s): return ('b',s.lower()=='true')
    if INT.match(s): return ('i',ival(s))
    if FLT.match(s): return ('f',float(s))
    if INF.match(s): return ('f',float('-inf' if s[0]=='-' else 'inf'))
    if NAN.match(s): return ('f','nan')
    return ('s',s)
def unesc(s): return re.sub(r'\\(u[0-9a-f]{4}|x[0-9a-f]{2}|.)',lambda m:chr(int(m[1][1:],16)) if len(m[1])>1 else {'n':'\n','t':'\t','r':'\r','b':'\b','0':'\0','a':'\a','v':'\v','f':'\f','e':'\x1b'}.get(m[1],m[1]),s)
def sem(ev):
    if ev[:3]=='ERR': return None
    o=[]
    for l in ev.strip('\n').split('\n'):
        if l.startswith('=VAL'):
            m=re.match(r'=VAL(?: (&\S+))?(?: <([^>]*)>)?(?: (&\S+))? ([:\'"|>])(.*)$',l,re.S); assert m,l
            v=unesc(m[5])
            if m[2] is None: val=res(v) if m[4]==':' else ('s',v)
            else:
                k=m[2].replace('tag:yaml.org,2002:',''); rr=res(v)
                val=rr if rr[0]=={'null':'null','bool':'b','int':'i','float':'f'}.get(k) else ('f',float(rr[1])) if k=='float' and rr[0]=='i' else ('s',v) if k=='str' else ('T',m[2],v)
            o.append(('V',m[1] or m[3],val))
        else: o.append(re.sub(r' (\{\}|\[\]|---|\.\.\.)','',l).replace(' <!>','').replace(' <tag:yaml.org,2002:map>','').replace(' <tag:yaml.org,2002:seq>',''))
    return o
