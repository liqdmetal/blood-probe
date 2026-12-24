import glob,json,random,sys,struct,re
from h import *
fs=sorted(glob.glob(B+'corpus/JSONTestSuite-master/test_parsing/*.json'))
random.seed(int(sys.argv[1])); N=int(sys.argv[2])
cs=[(f.split('/')[-1],open(f,'rb').read()) for f in fs]
cs=[c for c in cs if len(c[1])<200000]
frag=[b'{',b'}',b'[',b']',b',',b':',b'"',b'""',b'"a"',b'1',b'-',b'0',b'.',b'e',b'E+',b'1.5e-3',b'true',b'null',b'false',b'\\',b'\\u',b'\\ud83d\\ude00',b'\\ud800',b'\\udc00',b'\\u0000',b' ',b'\n',b'\t',b'\r',b'\xc3\xa9',b'\xff',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xc0\x80',b'\x00',b'\x1f',b'\x7f',b'/',b'\\/',b'\\n',b'a',b'abcdefghijklmnopqrstuvwxyz',b'0123456789012345678901234567890123',b'\xef\xbb\xbf','😀'.encode(),b'\x0c',b'\xc2\xa0',b'\\"',b'\\\\']
def rv(d):
    r=random.random()
    if d<=0 or r<.4: return random.choice([lambda:random.choice([True,False,None]),lambda:random.randint(-10**random.randint(0,25),10**random.randint(0,25)),lambda:random.uniform(-1,1)*10.0**random.randint(-300,300),lambda:''.join(random.choice(['a','é','"','\\','\n','\x00','\x1f','😀','/','\x7f','\u2028','\ud800','\ue000',' '*17]) for _ in range(random.randint(0,40)))])()
    if r<.7: return [rv(d-1) for _ in range(random.randint(0,5))]
    return {rv(0) if 0 else random.choice(['a','b','','é','\n','k'*random.randint(1,40)]):rv(d-1) for _ in range(random.randint(0,5))}
def ser(v):
    s=json.dumps(v,ensure_ascii=random.random()<.5,indent=random.choice([None,None,1,'\t']),separators=random.choice([None,(',',':'),(' , ',' : ')]))
    return s.encode('utf-8','surrogatepass').replace(b'\xed\xa0\x80',b'\\ud800')
def mut(b):
    b=bytearray(b)
    for _ in range(random.randint(1,3)):
        i=random.randint(0,len(b)); k=random.random()
        if k<.5: b[i:i]=random.choice(frag)
        elif k<.8: del b[i:i+random.randint(1,3)]
        elif b: b[i%len(b)]=random.randrange(256)
    return bytes(b)
for _ in range(N):
    r=random.random()
    if r<.3: cs.append(('v',ser(rv(4))))
    elif r<.6: cs.append(('m',mut(ser(rv(3)))))
    elif r<.8: cs.append(('m',mut(random.choice(cs)[1][:300])))
    else: cs.append(('f',b''.join(random.choice(frag) for _ in range(random.randint(1,8)))))
class Obj(list): pass
NUM=re.compile(r'-?(0|[1-9]\d*)(\.\d+)?([eE][-+]?\d+)?$')
def ref(b,num=str):
    # returns (tree) or None
    try: s=b.decode('utf-8')
    except UnicodeDecodeError: return None
    if s.startswith('\ufeff'): return None
    def bad(x): raise ValueError
    try: v=json.loads(s,parse_int=lambda x:('N',x),parse_float=lambda x:('N',x),parse_constant=bad,object_pairs_hook=lambda p:Obj(p))
    except (ValueError,RecursionError): return None
    return v
def fix(v):
    if isinstance(v,str): return re.sub('[\ud800-\udfff]','\ufffd',v)
    if isinstance(v,Obj): return ('O',[(fix(k),fix(x)) for k,x in v])
    if isinstance(v,list): return ('L',[fix(x) for x in v])
    return v
def depth(b):
    d=m=0
    for c in re.sub(rb'"(\\.|[^"\\])*"',b'',b): 
        if c in b'[{': d+=1; m=max(m,d)
        elif c in b']}': d-=1
    return m
R=[]
for n,b in cs:
    r=ref(b); R.append(None if r is None and b.strip()!=b'null' else fix(r))
isnull=[b.strip(b' \n\r\t')==b'null' for _,b in cs]
tot={}
for m,n in (('jv',0),('jd',0),('jD',0),('jc',0),('jp',0),('jy',20),('jy',1),('jx',0)):
    out=run([(m,n,b) for _,b in cs]); bad=0
    for (nm,b),r,o,isn in zip(cs,R,out,isnull):
        if o is None: continue
        if depth(b)>120: continue
        ok=r is not None or isn
        acc=not (o.startswith(b'ERR') or b'ERR' in o[-60:])
        if m=='jx': acc=o==b'ok true'
        g=True
        if ok!=acc: g=False
        elif ok and m!='jx':
            x=ref(o)
            if x is None and not isn: g=False
            else: g=(fix(x)==r)
            if m=='jy' and n==1 and not o.isascii(): g=False
        if not g:
            bad+=1
            if bad<12: print(m,nm,'REJ' if not acc else 'ACC' if not ok else 'DIFF',b[:150],o[:150])
    print(m,n,len(cs),'bad',bad)
# framer
import itertools
for n in (1,3,7,1000):
    sub=[(nm,b,r) for (nm,b),r,isn in zip(cs,R,isnull)]
    if n<1000: sub=sub[:8000]
    out=run([('jf',n,b) for _,b,_ in sub]); bad=0
    for (nm,b,r),o in zip(sub,out):
        if o is None or depth(b)>120: continue
        # ref: sequence of values
        try: s=b.decode(); e=False
        except: s=None
        L=o.decode().split('\n'); vs=[bytes.fromhex(x[2:]) for x in L if x.startswith('V ')]; er=L[-1]=='ERR'
        if s is not None and r is not None:
            if er or len(vs)!=1 or fix(ref(vs[0]))!=r: bad+=1; bad<8 and print('jf',n,b[:100],o[:100])
        elif not er and len(vs)==1 and vs[0].strip()!=b'null': bad+=1; bad<8 and print('jf acc',n,b[:100],o[:100])
        if r is None and any(ref(v) is None and v!=b'null' for v in vs): bad+=1; print('jf V',n,b[:100],o[:100])
    print('jf',n,len(sub),'bad',bad)
