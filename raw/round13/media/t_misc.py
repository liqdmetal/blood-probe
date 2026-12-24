import sys,random,io,collections,struct
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
from mkit import *
import numpy as np
from PIL import Image
R=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
from fractions import Fraction
def bmp():
    w=R.randint(1,40);h=R.randint(1,20);hs=R.choice([12,40,40,52,56,108,124,64])
    bits=R.choice([1,4,8,24] if hs==12 else [1,4,8,16,24,32]); comp=0
    if hs>=40 and hs!=64 and bits in(16,32) and R.random()<.7: comp=3
    if hs>=40 and bits in(4,8) and R.random()<.5: comp={8:1,4:2}[bits]
    td=hs!=12 and comp in(0,3) and R.random()<.4
    pal=None;un=0
    if bits<=8:
        n=1<<bits
        if hs!=12 and R.random()<.4: n=un=R.randint(1,n)
        pal=[tuple(R.randrange(256) for _ in range(3)) for _ in range(n)]
    masks=None
    truth=np.zeros((h,w,4),np.uint8);idx=None
    st=((w*bits+31)//32)*4
    raw=b''
    desc=(hs,bits,comp,w,h,td,un)
    if pal:
        ix=np.array([[R.randrange(len(pal)) if R.random()<.5 else 0 for _ in range(w)] for _ in range(h)])
        if R.random()<.5: ix=np.sort(ix,1)
        if comp:
            o=bytearray()
            for r in range(h-1,-1,-1):
                x=0
                while x<w:
                    m=R.random();rem=w-x
                    if m<.35 and rem>=3:
                        k=R.randint(3,min(rem,255));v=ix[r][x:x+k].tolist();o+=bytes([0,k])
                        if bits==8:b=bytes(v)
                        else:
                            vv=v+[0]*(k&1);b=bytes(vv[i]<<4|vv[i+1] for i in range(0,len(vv),2))
                        o+=b+b'\0'*(len(b)&1);x+=k
                    else:
                        k=R.randint(1,min(rem,255));a=ix[r][x]
                        if bits==8: ix[r][x:x+k]=a;o+=bytes([k,a])
                        else:
                            b=ix[r][x+1] if k>1 else 0
                            ix[r][x:x+k]=[a,b]*(k//2)+[a]*(k&1);o+=bytes([k,a<<4|b])
                        x+=k
                if r or R.random()<.5:o+=b'\0\0'
            if R.random()<.8:o+=b'\0\1'
            else: o+=b'\0\1'
            raw=bytes(o)
        else:
            for r in range(h):
                a=0;row=bytearray()
                v=0
                for x in range(w): v=(v<<bits)|int(ix[r][x])
                tot=w*bits;pad=(-tot)%8;v<<=pad;row=v.to_bytes((tot+pad)//8,'big');raw_r=row+b'\0'*(st-len(row))
                truth_r=None
                raw+=b'' ;idx=idx or [];idx.append(raw_r)
            raw=b''.join(idx if td else idx[::-1])
        truth[...,:3]=np.array(pal)[ix];truth[...,3]=255
    elif bits==24:
        t=[[tuple(R.randrange(256) for _ in range(3)) for _ in range(w)] for _ in range(h)];truth[...,:3]=t;truth[...,3]=255
        rows=[(b''.join(bytes(p[::-1]) for p in r)).ljust(st,b'\0') for r in t];raw=b''.join(rows if td else rows[::-1])
    else:
        if comp==0: masks=(0x7c00,0x3e0,0x1f,0) if bits==16 else (0xff0000,0xff00,0xff,0)
        else:
            c=R.choice(['565','555','4444','std','stda','rnd'])
            if bits==16: masks={'565':(0xf800,0x7e0,0x1f,0),'555':(0x7c00,0x3e0,0x1f,0),'4444':(0xf00,0xf0,0xf,0xf000)}.get(c)
            else: masks={'std':(0xff0000,0xff00,0xff,0),'stda':(0xff,0xff00,0xff0000,0xff000000)}.get(c)
            if masks is None:
                cuts=sorted(R.sample(range(1,bits),3));ed=[0]+cuts+[bits];m=[((1<<(ed[i+1]-ed[i]))-1)<<ed[i] for i in range(4)];R.shuffle(m)
                if R.random()<.5:m[3]=0
                masks=tuple(m)
            if hs<56: masks=masks[:3]+(0,)
        v=[[R.randrange(1<<bits) for _ in range(w)] for _ in range(h)]
        for y in range(h):
            for x in range(w):
                q=[]
                for m in masks:
                    if not m:q.append(255);continue
                    s=(m&-m).bit_length()-1;q.append(round(Fraction(((v[y][x]&m)>>s)*255,m>>s)))
                truth[y,x]=q
        rows=[b''.join(z.to_bytes(bits//8,'little') for z in r).ljust(st,b'\0') for r in v];raw=b''.join(rows if td else rows[::-1])
        desc+=(tuple(map(hex,masks)),)
    if hs==12: H=struct.pack('<IHHHH',12,w,h,1,bits)
    else: H=(struct.pack('<IiiHHIIiiII',hs if not(hs==40) else 40,w,-h if td else h,1,bits,comp,R.choice([0,len(raw)]) if comp in(0,3) else len(raw),0,0,un,0))
    if hs>=52 and hs!=64: H+=struct.pack('<III',*(masks[:3] if comp==3 else (0,0,0)))
    if hs>=56 and hs!=64: H+=struct.pack('<I',masks[3] if comp==3 else 0)
    H=H.ljust(hs,b'\0')
    if hs==40 and comp==3:H+=struct.pack('<III',*masks[:3])
    if pal:H+=b''.join(bytes(p[::-1])+(b'' if hs==12 else b'\0') for p in pal)
    gap=b'\x55'*R.choice([0,0,4,7])
    off=14+len(H)+len(gap)
    return b'BM'+struct.pack('<IHHI',off+len(raw),0,0,off)+H+gap+raw,w,h,truth,desc
cs=[bmp() for _ in range(N)];rs=run([rec(1,c[0]) for c in cs]);S=collections.Counter()
for c,r in zip(cs,rs):
    if r[0]:S[('rej',c[4][0],c[4][1],c[4][2])]+=1;
    else:
        w,h,p=img(r[1]);d=np.abs(np.frombuffer(p,np.uint8).reshape(h,w,4).astype(int)-c[3]).max()
        if d>1:S[('diff',c[4][:3])]+=1
        else:S['ok%d'%d]+=1
        if d<=1:continue
        d=int(d)
    if S['s']<14:
        S['s']+=1
        try:pe=(np.array(Image.open(io.BytesIO(c[0])).convert('RGBA'))==c[3]).all()
        except Exception as x:pe=repr(x)
        print('BMP',c[4],r[1][:60] if r[0] else d,'pillow==truth',pe)
print('bmp',N,dict(S))
# PPM
def ppm():
    w=R.randint(1,20);h=R.randint(1,10);m=R.choice([1,2,3,15,100,254,255,256,1000,65534,65535,R.randint(1,65535)])
    v=[R.randint(0,m) for _ in range(w*h*3)]
    ws=lambda:R.choice([b' ',b'\n',b'\t',b'\r\n',b' # c 1 2\n',b'\n#x\n#y\n  '])
    asc=R.random()<.5
    b=(b'P3' if asc else b'P6')+ws()+b'%d'%w+ws()+b'%d'%h+ws()+b'%d'%m+(ws() if asc else R.choice([b'\n',b' ',b'\t']))
    b+=b''.join(b'%d'%x+R.choice([b' ',b'\n']) for x in v) if asc else (bytes(v) if m<256 else struct.pack('>%dH'%len(v),*v))
    t=bytearray()
    for i in range(0,len(v),3):t+=bytes([round(Fraction(x*255,m)) for x in v[i:i+3]])+b'\xff'
    return b,w,h,bytes(t),m
cs=[ppm() for _ in range(N)];rs=run([rec(1,c[0]) for c in cs]);bad=0
for c,r in zip(cs,rs):
    if r[0] or img(r[1])!=(c[1],c[2],c[3]):
        bad+=1
        if bad<5:print('PPM',c[0][:60],r[1][:40],c[4])
print('ppm',N,'bad',bad)
# QOI random op streams
def qoi():
    w=R.randint(1,40);h=R.randint(1,20);n=w*h;ch=R.choice([3,4]);o=bytearray();px=(0,0,0,255);tb=[(0,0,0,0)]*64;out=bytearray();k=0
    while k<n:
        c=R.randrange(6)
        run=1
        if c==0 :px=(*[R.randrange(256) for _ in range(3)],px[3]);o+=bytes([254,*px[:3]])
        elif c==1:px=tuple(R.randrange(256) for _ in range(4));o+=bytes([255,*px])
        elif c==2:i=R.randrange(64);o.append(i);px=tb[i]
        elif c==3:
            d=[R.randrange(4) for _ in range(3)];o.append(64|d[0]<<4|d[1]<<2|d[2]);px=(*[(px[i]+d[i]-2)&255 for i in range(3)],px[3])
        elif c==4:
            g=R.randrange(64);a=R.randrange(16);b=R.randrange(16);o+=bytes([128|g,a<<4|b]);g-=32
            px=((px[0]+g+a-8)&255,(px[1]+g)&255,(px[2]+g+b-8)&255,px[3])
        else: run=R.randint(1,min(62,n-k));o.append(192|run-1)
        tb[(px[0]*3+px[1]*5+px[2]*7+px[3]*11)%64]=px
        out+=bytes(px)*run;k+=run
    return b'qoif'+struct.pack('>IIBB',w,h,ch,R.randrange(2))+bytes(o)+b'\0'*7+b'\1',w,h,bytes(out),ch
cs=[qoi() for _ in range(N)];rs=run([rec(1,c[0]) for c in cs]);bad=0;S=collections.Counter()
for c,r in zip(cs,rs):
    if r[0] or img(r[1])!=(c[1],c[2],c[3]):
        bad+=1
        e=c[3]
        if not r[0]:
            g=np.frombuffer(img(r[1])[2],np.uint8).reshape(-1,4);q=np.frombuffer(e,np.uint8).reshape(-1,4)
            S[(c[4],'rgbsame' if (g[:,:3]==q[:,:3]).all() else 'rgbdiff')]+=1
        else:S[(c[4],r[1])]+=1
print('qoi',N,'bad',bad,dict(S))
