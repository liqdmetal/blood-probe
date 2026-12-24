import sys,random,io,collections,struct,zlib
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
from mkit import *
import numpy as np
from PIL import Image
R=random.Random(int(sys.argv[1]));N=int(sys.argv[2]);G=np.random.default_rng(int(sys.argv[1]))
F=[Image.NEAREST,Image.BOX,Image.BILINEAR,Image.HAMMING,Image.BICUBIC,Image.LANCZOS]
rc=[];ex=[];ds=[]
for _ in range(N):
    w,h=[R.choice([1,2,3,5,8,17,40,R.randint(1,90)]) for _ in 'ab'];W,H=[R.choice([1,2,3,7,16,33,R.randint(1,120)]) for _ in 'ab']
    if R.random()<.2:W=w
    if R.random()<.2:H=h
    a=G.integers(0,256,(h,w,4),dtype=np.uint8);k=R.randrange(3)
    if k==0:a[...,3]=255
    if k==1:a[...,3]=G.choice([0,255],(h,w))
    f=R.randrange(6);rc.append(rec(13,struct.pack('<I',f)+mk(w,h,a.tobytes()),W,H));ex.append(Image.fromarray(a).resize((W,H),F[f]).tobytes());ds.append((w,h,W,H,f,k))
st=collections.Counter()
for r,e,d in zip(run(rc),ex,ds):
    ok=r[0]==0 and r[1][8:]==e;st[ok]+=1
    if not ok and st[ok]<5:print('RS',d,r[0],r[0] or int(np.abs(np.frombuffer(r[1][8:],np.uint8).astype(int)-np.frombuffer(e,np.uint8)).max()))
print('resample',N,dict(st))
# jpeg encode: decode w/ pillow, PSNR vs pillow's own encoder
bad=0;mn=99
rc=[];im=[]
for _ in range(200):
    w,h=R.randint(1,90),R.randint(1,70);y,x=np.mgrid[0:h,0:w];a=np.stack([127+120*np.sin(x/R.uniform(4,30)+y/R.uniform(4,30)) for _ in range(3)]+[0*x+255],-1).astype(np.uint8)
    q=R.choice([1,5,25,49,50,51,75,90,95,100]);o=R.choice([4,5]);rc.append(rec(o,mk(w,h,a.tobytes()),q));im.append((a,q,o))
ps=lambda a,b:99 if (a==b).all() else 10*np.log10(65025/np.mean((a.astype(float)-b)**2))
for r,(a,q,o) in zip(run(rc),im):
    i=Image.open(io.BytesIO(r[1]));e=np.array(i.convert('RGB'));b=io.BytesIO();Image.fromarray(a[...,:3]).save(b,'JPEG',quality=q,subsampling=0 if o==4 else 2)
    p1=ps(a[...,:3],e);p2=ps(a[...,:3],np.array(Image.open(b).convert('RGB')));mn=min(mn,p1-p2)
    if p1<p2-1:bad+=1;print('JPGENC',a.shape,q,o,round(p1,2),round(p2,2))
print('jpegenc 200 bad',bad,'min psnr delta',mn)
# oddities
ch=lambda t,d,c=None:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d) if c is None else c)
SG=b'\x89PNG\r\n\x1a\n';H=lambda w=2,h=2,b=8,c=2,i=0:ch(b'IHDR',struct.pack('>IIBBBBB',w,h,b,c,0,0,i));Z=zlib.compress(b'\0'+b'\1\2\3\4\5\6'+b'\0'+b'\7\x08\x09\x0a\x0b\x0c');E=ch(b'IEND',b'')
P={'plain':SG+H()+ch(b'IDAT',Z)+E,'noiend':SG+H()+ch(b'IDAT',Z),'trailing':SG+H()+ch(b'IDAT',Z)+E+b'junk','badcrc_anc':SG+H()+ch(b'tEXt',b'a\0b',5)+ch(b'IDAT',Z)+E,'badcrc_idat':SG+H()+ch(b'IDAT',Z,5)+E,'unknown_anc':SG+H()+ch(b'abCd',b'x')+ch(b'IDAT',Z)+E,'unknown_crit':SG+H()+ch(b'ABCD',b'x')+ch(b'IDAT',Z)+E,
'plte_rgb':SG+H()+ch(b'PLTE',b'\1\2\3')+ch(b'IDAT',Z)+E,'text_after':SG+H()+ch(b'IDAT',Z)+ch(b'tEXt',b'a\0b')+E,'idat_split_anc':SG+H()+ch(b'IDAT',Z[:5])+ch(b'tEXt',b'a\0b')+ch(b'IDAT',Z[5:])+E,'trns_rgb_long':SG+H()+ch(b'tRNS',b'\0\1\0\2\0\3\0\0')+ch(b'IDAT',Z)+E,'extra_raw':SG+H()+ch(b'IDAT',zlib.compress(zlib.decompress(Z)+b'zz'))+E,'short_raw':SG+H()+ch(b'IDAT',zlib.compress(zlib.decompress(Z)[:-3]))+E,'badadler':SG+H()+ch(b'IDAT',Z[:-1]+b'\0')+E,
'pal_trns_long':SG+H(2,2,8,3)+ch(b'PLTE',b'\1\2\3\4\5\6')+ch(b'tRNS',b'\1\2\3\4')+ch(b'IDAT',zlib.compress(b'\0\0\1\0\1\0'))+E,'pal_empty_trns':SG+H(2,2,8,3)+ch(b'PLTE',b'\1\2\3\4\5\6')+ch(b'tRNS',b'')+ch(b'IDAT',zlib.compress(b'\0\0\1\0\1\0'))+E,'filter5':SG+H()+ch(b'IDAT',zlib.compress(b'\5'+bytes(6)+b'\0'+bytes(6)))+E,'acTL':SG+H()+ch(b'acTL',struct.pack('>II',1,0))+ch(b'IDAT',Z)+E,'trns_ga':SG+H(1,1,8,4)+ch(b'tRNS',b'\0\1')+ch(b'IDAT',zlib.compress(b'\0\1\2'))+E}
def P_(b):
    try:return Image.open(io.BytesIO(b)).convert('RGBA').tobytes()
    except Exception as x:return repr(x)[:50]
for k,b in P.items():
    r=run([rec(1,b)])[0];e=P_(b);g=r[1][8:] if not r[0] else r[1].decode()
    if g!=e:print('PNGODD',k,'blood',g if isinstance(g,str) else g.hex(),'pil',e if isinstance(e,str) else e.hex())
b=io.BytesIO();Image.fromarray(G.integers(0,256,(20,20,3),dtype=np.uint8)).save(b,'JPEG',subsampling=2,restart_marker_blocks=1);J=b.getvalue();sos=J.index(b'\xff\xda');sof=J.index(b'\xff\xc0')
Q={'fill':J[:sof]+b'\xff\xff\xff'+J[sof:],'com':J[:sof]+b'\xff\xfe\0\5abc'+J[sof:],'trail':J+b'junk','noeoi':J[:-2],'app_after':J[:2]+b'\xff\xe5\0\2'+J[2:],'junk_seg':J[:sof]+b'zz'+J[sof:],'fill_eoi':J[:-2]+b'\xff\xff\xd9','junk_before_eoi':J[:-2]+b'\0\0\xff\xd9','rst_fill':J.replace(b'\xff\xd0',b'\xff\xff\xd0'),'trunc':J[:-60],'wrongrst':J.replace(b'\xff\xd1',b'\xff\xd2',1),'exif':J[:2]+b'\xff\xe1\0\x08Exif\0\0'+J[2:]}
for k,b in Q.items():
    r=run([rec(1,b)])[0];e=P_(b);g=r[1][8:] if not r[0] else r[1].decode()
    if g!=e:print('JPGODD',k,'blood',g if isinstance(g,str) else 'pixels','pil',e if isinstance(e,str) else 'pixels')
