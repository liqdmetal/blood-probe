import time
from h import *
from h import _run
def T(m,n,mk):
    r=[]
    for k in(20000,40000,80000):
        b=mk(k); l=[f'{m} {n} {b.hex()}']; t=time.time()
        try: p=_run(l,40); rc=p.returncode; tail=bytes.fromhex(p.stdout.decode().strip())[-40:]
        except subprocess.TimeoutExpired: rc='TO'; tail=b''
        r.append(round(time.time()-t,3))
        if rc: r.append(rc); break
    fl='  <<<<' if (len(r)>=3 and r[-1]>0.3 and r[-1]>2.6*r[-2]) or rc else ''
    print(m,n,mk.__doc__ or repr(mk(3))[:60],r,tail,fl)
Y=[lambda k:b'['*k,lambda k:b'- '*k,lambda k:b'? '*k,lambda k:b'a: '*k,lambda k:b'"a'*k,lambda k:b'a\n'*k,lambda k:b'\n'*k+b'a',lambda k:b'|\n'+b'\n'*k,lambda k:b'|+\n a\n'+b' \n'*k,lambda k:b'"'+b' \n'*k+b'"',lambda k:b'&a a: *a\n'*k,lambda k:b''.join(b'&a%d a%d: *a%d\n'%(i,i,i) for i in range(k)),lambda k:b'[a, '*1+b'a,'*k+b']',lambda k:b'[a: '+b'b, a: '*k+b'c]',lambda k:b'#'*k+b'\n#'*k,lambda k:b'---\n'*k,lambda k:b'%TAG !a! b\n'*100+b'---\n'+b'!a!b x\n'*k,lambda k:b'\t'*k+b'a',lambda k:b'"'+b'\\x41'*k+b'"',lambda k:b'"'+b'a \t'*k+b'\n"',lambda k:b'a '+b' '*k+b'b\n'*3,lambda k:b"'"+b"''"*k+b"'",lambda k:b'- - - - a\n'*k,lambda k:b'{'+b'a'*k+b'}',lambda k:b'!'*k,lambda k:b'&'+b'a'*k+b' x',lambda k:b'{? a, '*30+b'b,'*k,lambda k:b'"a" '*k, lambda k:b'[\n'+b'"a\n b",\n'*k+b']',lambda k:b'{'+b'"a"\n:b,'*k+b'}',lambda k:b'{'+b'a\n,'*k+b'}',lambda k:b'x: >\n'+b' a\n\n  b\n'*k,lambda k:b'- a\n b\n c\n'*k]
for y in Y:
    for m in('ye','ym','yd'): T(m,0,y)
D=[lambda k:b'{'+b','.join(b'k%d: 1'%i for i in range(k))+b'}',lambda k:b'{'+b','.join(b'[k%d]: 1'%i for i in range(k))+b'}',lambda k:b''.join(b'%d: 1\n'%i for i in range(k)),lambda k:b''.join(b'%d.5: 1\n'%i for i in range(k)),lambda k:b'k: &a [x]\n'+b'? {a: *a, b: 1}\n'*3,lambda k:b'{'+b','.join(b'{a: %d,b: %d}: 1'%(i,i) for i in range(k))+b'}']
for y in D: T('yd',0,y)
Xm=[lambda k:b'<a'+b''.join(b' a%d="1"'%i for i in range(min(k,65000)))+b'>',lambda k:b'<a b="'+b'x'*k*5+b'"/>',lambda k:b'<!--'+b'- '*k+b'-->',lambda k:b'<!DOCTYPE '+b'['*k+b']'*k+b'>',lambda k:b'&'*k*4,lambda k:b'&#'+b'0'*k*3+b'65;',lambda k:b'&#0'*k,lambda k:b']'*k*3+b'>',lambda k:b'<a/>'*k,lambda k:b'<![CDATA['+b']'*k+b']]>',lambda k:b'<!DOCTYPE "'+b"'\">"*k,lambda k:b'x'*k*5]
for y in Xm:
    for n in(1,1000000): T('xs',n,y)
Cm=[lambda k:b'\x9f'*k,lambda k:b'\xc1'*k,lambda k:b'\x7f'+b'\x61a'*k+b'\xff',lambda k:b'\xbf'+b''.join(b'\x1a'+(i*7919%999983).to_bytes(4,'big')+b'\x00' for i in range(k))+b'\xff',lambda k:b'\xbf'+b''.join(b'\x1a'+(i).to_bytes(4,'big')+b'\x00' for i in range(k))+b'\xff',lambda k:b'\xbf'+b''.join(b'\x1a'+(k-i).to_bytes(4,'big')+b'\x00' for i in range(k))+b'\xff',lambda k:b'\x9f'+b'\x00'*k*4+b'\xff',lambda k:(b'\xa1\x82\x01'*20)+b'\x7a'+(k*4).to_bytes(4,'big')+b'a'*k*4]
for y in Cm:
    for m,n in(('ck',0),('ck',8),('cV',0),('cD',0),('cs',100),('cs',108),('cs',100000000)): T(m,n,y)
Mm=[lambda k:b'\x91'*k,lambda k:b'\xdd'+k.to_bytes(4,'big')+b'\xa1a'*k,lambda k:b'\xdb'+(k*4).to_bytes(4,'big')+b'a'*k*4,lambda k:b'\xa1a'*k]
for y in Mm:
    for m,n in(('mv',0),('md',0),('mf',1),('mf',1000000)): T(m,n,y)
Jm=[lambda k:b'['*k,lambda k:b'{"a":'*k,lambda k:b'['+b'1,'*k+b'1]',lambda k:b'"'+b'\\u0041'*k+b'"',lambda k:b'{'+b','.join(b'"k%d":1'%i for i in range(k))+b'}',lambda k:b'['+b','.join(b'{"a%d":1,"b":2}'%i for i in range(k))+b']',lambda k:b'1'*k*4,lambda k:b'0.'+b'0'*k*4+b'1e%d'%(k*4),lambda k:b' '*k*4+b'1',lambda k:b'"'+b'a'*k*4,lambda k:b'1 '*k,lambda k:b'['+b'[1,'*60+b'2'+b']'*60+b',"x"'*k+b']']
for y in Jm:
    for m,n in(('jv',0),('jd',0),('jc',0),('jp',0),('jy',20),('jf',1),('jf',1000000),('jn',0)): T(m,n,y)
