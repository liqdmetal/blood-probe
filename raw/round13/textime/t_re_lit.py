# literal/repeat-heavy patterns: prefilter, teddy, aho-corasick, counted runs, periodic literals
import random,sys,re2,collections
from tl import *
from t_re_h import *
random.seed(int(sys.argv[1]));NP=int(sys.argv[2]);BYTE=len(sys.argv)>3 and sys.argv[3]=='bytes'
oF=re2.Options();oF.log_errors=False;oF.max_mem=1<<28
oL=re2.Options();oL.log_errors=False;oL.longest_match=True;oL.max_mem=1<<28
if BYTE:oF.encoding=re2.Options.Encoding.LATIN1;oL.encoding=re2.Options.Encoding.LATIN1
AL=random.choice(['ab','abc','abcdefghij','aAbB1'])
def w(n,al):return ''.join(random.choice(al) for _ in range(n))
HI=['\\xff','\\x80','\\xc3','[^a]','.','(?s:.)','[\\x80-\\xff]','\\x00'] if BYTE else ['é','中','[é中]','.','[^a]']
def pat():
    al=random.choice(['ab','abc','abcdefghij','aAbB1','ab_ 1'])
    k=random.random()
    if k<.2:p='|'.join(w(random.randint(1,9),al) for _ in range(random.randint(2,80)))
    elif k<.3:p='('+'|'.join(w(random.randint(1,6),al) for _ in range(random.randint(2,12)))+')'+random.choice(['','+','{2}',w(3,al),'\\d*'])
    elif k<.45:p=random.choice(['a','[ab]','[a-c]','[^b]','(ab)','(?:ab)','(a|b)','.','[a-z]','\\d','(?:aba)','é' if not BYTE else '\\xff'])+random.choice(['{%d}'%random.randint(2,60),'{%d,}'%random.randint(2,40),'{%d,%d}'%(random.randint(1,10),random.randint(10,40)),'{%d}+'%random.randint(2,5) if 0 else '+'])
    elif k<.6:
        c=random.choice(['a','[ab]','[a-c]','[a-z]'])
        p=''.join(random.choice(['(%s)','%s','(?:%s)'])%(c+random.choice(['*','+','{%d}'%random.randint(1,20),'{%d,}'%random.randint(1,20),'?','{1,%d}'%random.randint(1,20)])) for _ in range(random.randint(1,4)))
    elif k<.7:p=w(random.randint(1,3),al)*random.randint(2,20)
    elif k<.85:p=w(random.randint(1,8),al)+random.choice(['.*','.*?','[^b]*','.{0,20}','\\s+','[ab]+?'])+w(random.randint(1,8),al)
    else:p=random.choice(HI)+random.choice(['','+','*','{3}'])+w(random.randint(1,5),al)+random.choice(HI)+random.choice(['','+','*'])
    if random.random()<.15:p=random.choice(['^','\\A','(?m)^',''])+'(?:'+p+')'+random.choice(['$','\\z','','']) 
    if random.random()<.15 and '\\x' not in p:p='(?i)'+p
    if random.random()<.1:p='(?-u:\\b)(?:'+p+')(?-u:\\b)'
    return p,al
def hay(p,al):
    import re as _re
    lits=[x for x in _re.split(r'[^A-Za-z0-9_é中 ]+',p) if x] or ['a']
    o=[]
    for _ in range(random.choice([1,3,10,40])):
        k=random.random()
        if k<.35:
            l=random.choice(lits);i=random.randint(0,len(l));o.append(l[:i] if random.random()<.4 else l)
        elif k<.6:o.append(random.choice(al)*random.choice([1,2,17,33,64,100]))
        elif k<.7:o.append(w(random.randint(1,3),al)*random.randint(1,30))
        elif k<.9:o.append(w(random.randint(1,40),al+al.upper()))
        else:o.append(random.choice(['\n',' ','é','中','.','1','\r']))
    b=''.join(o).encode()
    if BYTE or random.random()<.12:
        b=bytearray(b)
        for _ in range(random.randint(0,6)):b.insert(random.randint(0,len(b)),random.choice([0xff,0x80,0xc3,0,0xe4]))
        b=bytes(b)
    return b
P=[];skip=0
while len(P)<NP:
    p,al=pat()
    try:rf=re2.compile(p.replace('(?-u:\\b)','\\b').encode(),oF);rl=re2.compile(p.replace('(?-u:\\b)','\\b').encode(),oL)
    except re2.error:skip+=1;continue
    import os
    fz=os.environ.get('FL');fv=int(fz) if fz else (1 if BYTE else 0)+random.choice([0,4,4,4,12,8])
    if os.environ.get('NODOT') and ('.' in p or '[^' in p or '(?s' in p):continue
    P.append((p,fv,rf,rl,[hay(p,al) for _ in range(6)]))
check(P,NP,skip,BYTE)
