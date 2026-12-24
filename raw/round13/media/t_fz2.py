import sys,random,pickle,collections,io
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
from mkit import *
R=random.Random(int(sys.argv[1]));N=int(sys.argv[2])
a=sys.argv;sys.argv=['x',a[1],'1','2']
g={};exec(open('/home/a3090/blood-r13/lanes/media/t_svg.py').read().split("if __name__")[0],g)
gf={};exec(open('/home/a3090/blood-r13/lanes/media/t_flac.py').read().split("cs=[flac()")[0],gf)
pc=[c[0] for c in pickle.load(open('/home/a3090/blood-r13/lanes/media/pdf.pkl','rb'))[0]]
fl=[gf['flac']()[0] for _ in range(60)]
def mut(b):
    b=bytearray(b)
    for _ in range(R.randint(1,5)):
        L=len(b)
        if L<8:break
        p=R.randrange(L);m=R.randrange(8)
        if m<2:b[p]=R.randrange(256)
        elif m==2:b[p]^=1<<R.randrange(8)
        elif m==3:b[p]=R.choice(b'0123456789-.e<>/"#()[] ')
        elif m==4:q=R.randrange(L);n=R.randrange(1,60);b[p:p]=b[q:q+n]
        elif m==5:del b[p:p+R.randrange(1,20)]
        elif m==6:b[p:p+1]=R.choice([b'99999999999',b'1e308',b'-1',b'4294967296',b'0 0 R',b'NaN',b'1e-300',b'18446744073709551615'])
        elif R.random()<.2:b=b[:p]
    return bytes(b)
c=[]
for _ in range(N):
    k=R.randrange(3)
    if k==0:c.append(('svg',40,mut(g['gen']().encode()),R.choice([0,0,50])))
    elif k==1:c.append(('pdf',R.choice([30,31,32,33]),mut(R.choice(pc)),0));
    else:
        b=mut(R.choice(fl));c.append(('flac',R.choice([20,20,22]),b,0))
    if c[-1][1]==32:c[-1]=('pdf',32,b'\x03all' if 0 else b'\x011'+c[-1][2],0)
rs=run([rec(o,m,a) for k,o,m,a in c],100,30);st=collections.Counter()
for (k,o,m,a),r in zip(c,rs):
    st[k,'CRASH' if r[0]==255 else r[0]]+=1
    if r[0]==255:
        fn='/home/a3090/blood-r13/lanes/media/crash_%s_%s_%d.bin'%(k,sys.argv[1],st[k,'CRASH']);open(fn,'wb').write(m);print('CRASH',k,o,a,fn,len(m),r[1][:300])
print('fuzz2',N,sorted(st.items(),key=str))
