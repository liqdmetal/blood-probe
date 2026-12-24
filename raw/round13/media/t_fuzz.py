import sys,random,io,struct,zlib,importlib.util,collections
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
seed=int(sys.argv[1]);N=int(sys.argv[2])
from mkit import *
import contextlib
def load(n,cnt):
    sys.argv=[n,str(seed),str(cnt)]
    s=open(f'/home/a3090/blood-r13/lanes/media/{n}.py').read()
    g={'__name__':n}
    with contextlib.redirect_stdout(io.StringIO()): exec(compile(s,n,'exec'),g)
    return g
R=random.Random(seed)
gj=load('t_jpg',30);gg=load('t_gif',30);gp=load('t_png',30);gw=load('t_webp',30);gm=load('t_misc',30)
corp=[]
for _ in range(60):
    corp+=[('jpg',gj['pilg']()[0]),('jpg',gj['mini']()[0]),('gif',gg['gen']()[0]),('png',gp['gen']()[0]),('webp',gw['gen']()[0]),('webp',gw['gen']()[0]),('bmp',gm['bmp']()[0]),('qoi',gm['qoi']()[0]),('ppm',gm['ppm']()[0])]
def fixpng(b):
    o=bytearray(b[:8]);i=8
    while i+12<=len(b):
        n=struct.unpack_from('>I',b,i)[0]
        if i+12+n>len(b):break
        c=b[i+4:i+8+n];o+=b[i:i+4]+c+struct.pack('>I',zlib.crc32(c));i+=12+n
    return bytes(o)+b[i:]
def mut(k,b):
    b=bytearray(b)
    if k=='png' and R.random()<.5:
        # mutate inside zlib
        i=8
        while i+12<=len(b):
            n=struct.unpack_from('>I',b,i)[0]
            if b[i+4:i+8]==b'IDAT':
                try:
                    r=bytearray(zlib.decompress(bytes(b[i+8:i+8+n])))
                    for _ in range(R.randint(1,3)):
                        if r and R.random()<.7:r[R.randrange(len(r))]=R.randrange(256)
                        else:r=r[:R.randrange(len(r)+1)]
                    z=zlib.compress(bytes(r));b[i:i+12+n]=struct.pack('>I',len(z))+b'IDAT'+z+b'\0'*4
                except Exception:pass
                break
            i+=12+n
        return fixpng(bytes(b))
    for _ in range(R.randint(1,4)):
        m=R.randrange(7);L=len(b)
        if L<8:break
        p=R.randrange(min(L,64)) if R.random()<.5 else R.randrange(L)
        if m<=1:b[p]=R.randrange(256)
        elif m==2:b[p]^=1<<R.randrange(8)
        elif m==3:b[p]=R.choice([0,255,127,128,1])
        elif m==4:b=b[:R.randrange(L)]
        elif m==5:q=R.randrange(L);n=R.randrange(1,20);b[p:p]=b[q:q+n]
        else:del b[p:p+R.randrange(1,20)]
    b=bytes(b)
    return fixpng(b) if k=='png' else b
c=[]
for _ in range(N):
    k,b=R.choice(corp);m=mut(k,b);op,a=1,0
    if k=='jpg':op,a=R.choice([(1,0),(1,0),(12,4),(12,2),(12,1)])
    if k=='gif' and R.random()<.7:op=2
    if k=='png' and R.random()<.3:op=16
    c.append((k,op,a,m))
rs=run([rec(op,m,a) for k,op,a,m in c],100,30)
st=collections.Counter()
for (k,op,a,m),r in zip(c,rs):
    st[k,'CRASH' if r[0]==255 else 'ok' if r[0]==0 else 'err']+=1
    if r[0]==255:
        fn=f'/home/a3090/blood-r13/lanes/media/crash_{k}_{seed}_{st[k,"CRASH"]}.bin';open(fn,'wb').write(m);print('CRASH',k,op,a,fn,len(m),r[1][:300])
print('fuzz',N,sorted(st.items()))
