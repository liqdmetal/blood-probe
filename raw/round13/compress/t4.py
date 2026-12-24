# mutate 2: checksum'd, dict'd streams, valid container but altered; and xz/gz trailers
import sys; sys.argv=['x','1','0']; exec(open('t2.py').read().split("cases=[];meta=[]")[0])
R=random.Random(5)
# gzip headers: FHCRC, FEXTRA, FNAME, FCOMMENT, reserved flags
cs=[];rf=[]
def refgz(b):
    try: return (0,gz(b))
    except Exception as e: return (1,str(e))
for i in range(3000):
    fl=R.randrange(32) if R.random()<.9 else R.randrange(256)
    d=gen(R,300); h=b'\x1f\x8b\x08'+bytes([fl])+R.randbytes(4)+bytes([R.choice([0,2,4]),R.randrange(256)])
    if fl&4: x=R.randbytes(R.choice([0,1,5,300])); h+=struct.pack('<H',len(x))+x
    if fl&8: h+=R.choice([b'',b'name',b'\xff\xfe'])+b'\0'
    if fl&16: h+=R.choice([b'',b'comment'*50])+b'\0'
    if fl&2: h+=struct.pack('<H',(zlib.crc32(h)&0xffff)^R.choice([0,0,0,1]))
    c=zlib.compressobj(6,8,-15); b=h+c.compress(d)+c.flush()+struct.pack('<II',zlib.crc32(d)^R.choice([0]*9+[1]),(len(d)+R.choice([0]*9+[1]))&0xffffffff)
    if R.random()<.2: b+=R.choice([b'\0',b'\0'*600,b'x',b'\x1f',b'\x1f\x8b',b'\0\x1f\x8b',b])
    for op in (4,21): cs.append((op,MX,R.choice([1,2,9,10000]),b'',b)); rf.append(refgz(b))
# zlib headers all 65536
base=zlib.compressobj(6,8,-15); body=base.compress(b'hello hello hello')+base.flush()+struct.pack('>I',zlib.adler32(b'hello hello hello'))
for a in range(65536):
    b=struct.pack('>H',a)+body
    if a%31 and R.random()<.98: continue
    try: r=(0,zraw(b,15))
    except Exception as e: r=(1,str(e))
    cs.append((2,MX,0,b'',b)); rf.append(r)
out=call(cs); bad=collections.Counter(); ex={}
for c,r,o in zip(cs,rf,out):
    if (r[0],r[1] if r[0]==0 else 0)!=(o[0],o[1] if o[0]==0 else 0):
        k=(c[0],r[0],r[1] if r[0] else '',o[0],o[1] if o[0] else ''); bad[k]+=1
        if k not in ex or len(ex[k])<len(c[4]): ex[k]=c[4]
print(len(cs),sum(x[0]==0 for x in rf)); [print(k,v,len(ex[k]),ex[k][:60].hex(),ex[k][-12:].hex()) for k,v in bad.items()]
