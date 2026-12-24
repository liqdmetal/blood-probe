import random,sys,struct,io,collections,tempfile,os
import numpy as np, gguf
from gguf.constants import GGML_QUANT_SIZES
from cm import *
seed=int(sys.argv[1]);N=int(sys.argv[2]);R=random.Random(seed);st=collections.Counter()
BL={int(k):v for k,v in GGML_QUANT_SIZES.items()}
BL[9]=(32,36) # current ggml-common.h
M=2**64
SZ={0:1,1:1,2:2,3:2,4:4,5:4,6:4,7:1,10:8,11:8,12:8};FM={0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',10:'Q',11:'q'}
class Bad(Exception): pass
def parse(b,strict,fs):
    """independent parser written from the GGUF spec + the package docs; returns (ok, dict)"""
    p=0
    def take(n):
        nonlocal p
        if p+n>len(b): raise Bad('NeedMoreBytes')
        x=b[p:p+n];p+=n;return x
    u32=lambda:struct.unpack('<I',take(4))[0]
    u64=lambda:struct.unpack('<Q',take(8))[0]
    def s(mx,st_='LimitExceeded'):
        n=u64()
        if n>mx: raise Bad(st_)
        return take(n)
    def val(t,d):
        if t==7:
            if take(1)[0]>1: raise Bad('BadType')
        elif t in SZ: take(SZ[t])
        elif t==8: s(16777216)
        elif t==9:
            if d>=4: raise Bad('LimitExceeded')
            e=u32();n=u64()
            if n>16777216: raise Bad('LimitExceeded')
            if e>12: raise Bad('BadType')
            if strict and e==9: raise Bad('LimitExceeded')
            for _ in range(n): val(e,d+1)
        else: raise Bad('BadType')
    if take(4)!=b'GGUF': raise Bad('BadMagic')
    v=u32()
    if v not in(2,3): raise Bad('BadVersion')
    nt=u64();nk=u64()
    if nt>262144 or nk>262144: raise Bad('LimitExceeded')
    al=32;kv=[];seen=set();keys=set()
    for _ in range(nk):
        k=s(65536)
        if strict and (not k or b'\0' in k): raise Bad('BadType')
        t=u32()
        if t>12: raise Bad('BadType')
        vo=p
        sp={b'general.architecture':(8,256),b'general.name':(8,1024),b'general.alignment':(4,0),b'general.file_type':(4,0)}
        if k in sp:
            if k in seen: raise Bad('BadType')
            if t!=sp[k][0]: raise Bad('BadAlignment' if k.endswith(b'alignment') else 'BadType')
            seen.add(k)
            if t==8: s(sp[k][1])
            else:
                x=u32()
                if k.endswith(b'alignment'):
                    if x==0 or x&(x-1) or x>65536: raise Bad('BadAlignment')
                    al=x
        else: val(t,0)
        if strict and k in keys: raise Bad('BadType')
        keys.add(k);q=p
        if t in FM: o=str(struct.unpack('<'+FM[t],b[vo:q])[0])
        elif t==6: o=str(struct.unpack('<I',b[vo:q])[0])
        elif t==12: o=str(struct.unpack('<Q',b[vo:q])[0])
        elif t==7: o=str(b[vo])
        elif t==8: o=b[vo+8:q].hex()
        else: o='%d/%d/%d'%(struct.unpack('<I',b[vo:vo+4])[0],struct.unpack('<Q',b[vo+4:vo+12])[0],vo+12)
        kv.append(f'{k.hex()}:{t}:{o},')
    ts=[];mxe=0;exp=0;nm=set()
    for _ in range(nt):
        n=s(512)
        if not n: raise Bad('BadTensor')
        nd=u32()
        if nd==0 or nd>4: raise Bad('BadTensor')
        D=[u64() for _ in range(nd)];t=u32();off=u64();pr=1
        for x in D: pr*=x
        if pr==0 or pr>=2**48 or t not in BL: raise Bad('BadTensor')
        be,bb=BL[t]
        if D[0]%be or off%al: raise Bad('BadTensor')
        ln=pr//be*bb;end=off+ln
        if end>=M: raise Bad('TruncatedFile')
        if strict:
            if len(n)>63 or b'\0' in n or n in nm or off!=exp: raise Bad('BadTensor')
            nm.add(n);exp=(end+al-1)//al*al
        mxe=max(mxe,end);ts.append((n,nd,t,D+[1]*(4-nd),off,ln))
    do=(p+al-1)//al*al
    if strict: mxe=exp
    if mxe+do>=M or (fs and do+mxe>fs): raise Bad('TruncatedFile')
    return f'Ok {v} {nt} {nk} {al} {do} {"".join(kv)} '+''.join(f'{n.hex()}:{nd}:{t}:{"/".join(map(str,D))}:{off}:{ln}:{do+off},' for n,nd,t,D,off,ln in ts)
def build():
    fn=tempfile.mktemp(dir='.');w=gguf.GGUFWriter(fn,R.choice(['llama','x','bert']))
    if R.random()<.4: w.add_custom_alignment(R.choice([8,16,64,4096] if R.random()<.5 else [32]))
    if R.random()<.5: w.add_name(R.choice(['','Näme','m'*50]))
    if R.random()<.5: w.add_file_type(R.randrange(40))
    for i in range(R.randrange(8)):
        k=f'k{i}.'+R.choice(['a','é','zz'*9]);r=R.randrange(14)
        [lambda:w.add_uint8(k,R.randrange(256)),lambda:w.add_int8(k,R.randrange(-128,128)),lambda:w.add_uint16(k,R.randrange(65536)),lambda:w.add_int16(k,R.randrange(-32768,32768)),
         lambda:w.add_uint32(k,R.randrange(2**32)),lambda:w.add_int32(k,R.randrange(-2**31,2**31)),lambda:w.add_uint64(k,R.randrange(2**64)),lambda:w.add_int64(k,R.randrange(-2**63,2**63)),
         lambda:w.add_float32(k,R.choice([0.,-1.5,1e30,float('nan'),float('inf')])),lambda:w.add_float64(k,R.random()*1e300),lambda:w.add_bool(k,R.random()<.5),lambda:w.add_string(k,R.choice(['','a','日本'])),
         lambda:w.add_array(k,[R.choice(['','ab','c']) for _ in range(R.randrange(1,6))]),lambda:w.add_array(k,[R.randrange(100) for _ in range(R.randrange(1,6))])][r]()
    for i in range(R.randrange(6)):
        if R.random()<.6:
            sh=[R.randrange(1,5) for _ in range(R.randrange(1,5))];w.add_tensor(f't{i}.w',np.zeros(sh,dtype=R.choice([np.float32,np.float16,np.int8,np.int16,np.int32,np.int64,np.float64])))
        else:
            t=R.choice([k for k,v in GGML_QUANT_SIZES.items() if v[0]>1 and int(k)!=9]);be,bb=GGML_QUANT_SIZES[t]
            w.add_tensor(f't{i}.q',np.zeros([R.randrange(1,4),bb*R.randrange(1,3)],dtype=np.uint8),raw_dtype=t)
    w.write_header_to_file();w.write_kv_data_to_file();w.write_tensors_to_file();w.close()
    b=open(fn,'rb').read();os.unlink(fn);return b
miss=[k for k in BL if k>43];L=[];E=[]
def case(b,strict,fs,want=None):
    try: e=parse(b,strict,fs)
    except Bad as x: e=str(x)+' '
    st[('strict ' if strict else '')+e.split(' ')[0]]+=1
    if want and not e.startswith(want): print('MODEL?',e[:200])
    L.append(f'g {int(strict)} {fs} {b.hex() or "-"}');E.append(e if e.startswith('Ok') else (lambda o,e=e: True if o.startswith(e) else e))
while len(L)<N:
    b=build();case(b,False,len(b),'Ok ' if b[8:16]!=bytes(8) else None);case(b,True,len(b),'Ok ' if b[8:16]!=bytes(8) else None)
    hdr=min(len(b),900)
    for _ in range(10):
        c=bytearray(b);r=R.random();fs=R.choice([0,len(b)])
        if r<.3: c=c[:R.randrange(hdr)];fs=R.choice([0,0,len(b)])
        elif r<.7:
            for _ in range(R.choice([1,1,2])): c[R.randrange(hdr)]=R.choice([0,1,2,4,7,8,9,12,13,32,255,R.randrange(256)])
        elif r<.8: i=R.randrange(hdr);c[i]^=1<<R.randrange(8)
        elif r<.9:
            i=R.randrange(24,hdr) if hdr>25 else 0;c[i:i+8]=struct.pack('<Q',R.choice([0,1,2**32,2**63,2**64-1,2**64-32,2**48-1]))
        else: fs=max(1,len(b)-R.randrange(1,60))
        case(bytes(c),R.random()<.5,fs)
print('seed',seed,'files',len(L),'bad',cmp('pr_misc',L,E,ctx=0),dict(st),'quant types >43:',miss)
