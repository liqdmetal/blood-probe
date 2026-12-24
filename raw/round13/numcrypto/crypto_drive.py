import random,struct,subprocess,sys,hashlib,hmac,collections
from Crypto.Hash import keccak
from cryptography.hazmat.primitives.ciphers.aead import AESGCM,ChaCha20Poly1305
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms
from cryptography.hazmat.primitives.poly1305 import Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id,Argon2i,Argon2d
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ed25519,x25519
seed=int(sys.argv[1]);N=int(sys.argv[2]);R=random.Random(seed)
u=lambda v:struct.pack("<Q",v)
def rb(n):return R.randbytes(n)
EDGE=[0,1,15,16,17,31,32,33,47,48,55,56,57,63,64,65,71,72,73,103,104,111,112,113,119,120,127,128,129,135,136,137,143,144,145,167,168,169,191,192,255,256,257,271,272,319,320,511,512,513,1023,1024,1025,2047,2048,4095,4096,4097]
def ln(mx=5000):
    r=R.random()
    if r<.5:return R.choice(EDGE)
    if r<.8:return R.randrange(300)
    return R.randrange(mx)
def data(mx=5000):
    n=ln(mx);return rb(n) if R.random()<.9 else bytes([R.choice([0,255])])*n
def splits(n):
    k=R.randrange(8);return b"".join(struct.pack("<I",R.choice([R.choice(EDGE),R.randrange(max(1,n+1)),R.randrange(70)])) for _ in range(k))
cases=[];exp=[]
def add(op,args,e): cases.append((op,args));exp.append(e)
def sip(c,d,k,m):
    M=2**64-1;k0,k1=struct.unpack("<QQ",k);v=[k0^0x736f6d6570736575,k1^0x646f72616e646f6d,k0^0x6c7967656e657261,k1^0x7465646279746573]
    rot=lambda x,b:((x<<b)|(x>>(64-b)))&M
    def rd():
        v[0]=(v[0]+v[1])&M;v[1]=rot(v[1],13)^v[0];v[0]=rot(v[0],32);v[2]=(v[2]+v[3])&M;v[3]=rot(v[3],16)^v[2]
        v[0]=(v[0]+v[3])&M;v[3]=rot(v[3],21)^v[0];v[2]=(v[2]+v[1])&M;v[1]=rot(v[1],17)^v[2];v[2]=rot(v[2],32)
    p=m+b"\0"*(7-len(m)%8)+bytes([len(m)&255])
    for i in range(0,len(p),8):
        w=struct.unpack("<Q",p[i:i+8])[0];v[3]^=w
        for _ in range(c):rd()
        v[0]^=w
    v[2]^=255
    for _ in range(d):rd()
    return struct.pack("<Q",v[0]^v[1]^v[2]^v[3])
HN=["sha1","sha256","sha384","sha512","sha3_224","sha3_256","sha3_384","sha3_512"]
for _ in range(N):
    d=data(20000 if R.random()<.05 else 5000);sp=splits(len(d))
    for i,h in enumerate(HN): add(i+1,[d,sp],hashlib.new(h,d).digest())
    add(9,[d,sp],keccak.new(digest_bits=256,data=d).digest());add(10,[d],hashlib.md5(d).digest())
    ol=ln(3000);add(11,[d,sp,u(ol),splits(ol)],hashlib.shake_128(d).digest(ol));add(12,[d,sp,u(ol),splits(ol)],hashlib.shake_256(d).digest(ol))
    k=rb(R.choice([0,1,32,63,64,R.randrange(65)]));o=R.randrange(1,65);add(13,[k,d,sp,u(o)],hashlib.blake2b(d,key=k,digest_size=o).digest())
    k=rb(R.choice([0,1,31,32,R.randrange(33)]));o=R.randrange(1,33);add(14,[k,d,sp,u(o)],hashlib.blake2s(d,key=k,digest_size=o).digest())
    k=data(300)
    add(15,[k,d],hmac.digest(k,d,"sha1"))
    for i,h in enumerate(["sha256","sha384","sha512"]):add(16+i,[k,d,sp],hmac.digest(k,d,h))
    salt=data(300);ikm=data(300);info=data(300)
    for i,(h,H) in enumerate([("sha256",hashes.SHA256()),("sha384",hashes.SHA384()),("sha512",hashes.SHA512())]):
        L=R.choice([1,H.digest_size,H.digest_size+1,255*H.digest_size,255*H.digest_size+1,R.randrange(1,1000)]);
        add(20+i,[salt,ikm,info,u(L)],HKDF(H,L,salt,info).derive(ikm) if L<=255*H.digest_size else None)
    c=R.choice([1,2,3,R.randrange(1,50)]);L=R.choice([1,20,32,64,65,R.randrange(1,200)])
    for i,h in enumerate(["sha1","sha256","sha512"]):add(23+i,[ikm,salt,u(c),u(L)],hashlib.pbkdf2_hmac(h,ikm,salt,c,L))
    if _%4==0:
        ln2=R.randrange(1,8);r=R.randrange(1,10);p=R.randrange(1,5);add(26,[ikm,salt,u(ln2),u(r),u(p),u(L)],hashlib.scrypt(ikm,salt=salt,n=1<<ln2,r=r,p=p,dklen=L))
        s=rb(R.choice([8,16,R.randrange(8,100)]));sec=rb(R.choice([0,0,8,R.randrange(100)]));ad=rb(R.choice([0,0,12,R.randrange(200)]));v=R.randrange(3);par=R.choice([1,1,2,3,4,R.randrange(1,9)]);mem=8*par+R.randrange(0,200);it=R.randrange(1,5);tl=R.choice([4,32,64,65,96,128,129,R.randrange(4,300)])
        C=[Argon2d,Argon2i,Argon2id][v];pw=rb(R.choice([0,8,R.randrange(200)]))
        add(27,[pw,s,sec,ad,u(v)+u(mem)+u(it)+u(par)+u(tl)],C(salt=s,length=tl,iterations=it,lanes=par,memory_cost=mem,ad=ad or None,secret=sec or None).derive(pw))
    aad=data(700);key=rb(R.choice([16,32]));nn=rb(12);pt=data(6000)
    if R.random()<.1:key=R.choice([b"\0"*16,b"\xff"*32])
    ct=AESGCM(key).encrypt(nn,pt,aad)
    add(30,[key,nn,aad,pt],ct);add(31,[key,nn,aad,ct],pt)
    def mut(c,aad):
        c=bytearray(c);m=R.randrange(5)
        if m==0:c[R.randrange(len(c))]^=1<<R.randrange(8);return bytes(c),aad
        if m==1:return bytes(c[:R.randrange(len(c))]),aad
        if m==2:return bytes(c)+b"\0",aad
        if m==3:return bytes(c),aad+b"\0"
        c[-1-R.randrange(16)]^=1<<R.randrange(8);return bytes(c),aad
    c2,a2=mut(ct,aad);add(31,[key,nn,a2,c2],None)
    k3=rb(32) if R.random()<.9 else b"\xff"*32
    ct=ChaCha20Poly1305(k3).encrypt(nn,pt,aad);add(32,[k3,nn,aad,pt],ct);add(33,[k3,nn,aad,ct],pt);c2,a2=mut(ct,aad);add(33,[k3,nn,a2,c2],None)
    ctr=R.choice([0,1,R.getrandbits(32),2**32-1-R.randrange(80)]);nb=(len(pt)+63)//64
    add(34,[k3,u(ctr),nn,pt],Cipher(algorithms.ChaCha20(k3,struct.pack("<I",ctr)+nn),None).encryptor().update(pt) if ctr+nb<=2**32 else None)
    pk=R.choice([rb(32),b"\2"+b"\0"*15+b"\xff"*16,b"\xff"*32,b"\0"*16+rb(16)]);pm=R.choice([pt,b"\xff"*len(pt),b"\xfb"+b"\xfe"*15+b"\1"*16]);add(35,[pk,pm],Poly1305.generate_tag(pk,pm))
    sk=ed25519.Ed25519PrivateKey.from_private_bytes(k3);pub=sk.public_key().public_bytes_raw();sg=sk.sign(d)
    add(40,[k3],pub);add(41,[k3,d],sg);add(42,[pub,d,sg],b"")
    s2=bytearray(sg);s2[R.randrange(64)]^=1<<R.randrange(8);add(42,[pub,d,bytes(s2)],None)
    s3=int.from_bytes(sg[32:],"little")+2**252+27742317777372353535851937790883648493;add(42,[pub,d,sg[:32]+s3.to_bytes(32,"little")],None)
    xs=rb(32);xk=x25519.X25519PrivateKey.from_private_bytes(xs);pr=R.choice([rb(32),b"\0"*32,b"\1"+b"\0"*31,(2**255-19+R.randrange(20)).to_bytes(32,"little"),(2**255+R.randrange(20)).to_bytes(32,"little")])
    try:e=xk.exchange(x25519.X25519PublicKey.from_public_bytes(pr))
    except ValueError:e=None
    add(45,[xs,pr],e);add(44,[xs],xk.public_key().public_bytes_raw())
    sd=d[:R.randrange(80)];add(50,[k3[:16],sd],sip(1,3,k3[:16],sd)+sip(2,4,k3[:16],sd))
blob=b"".join(bytes([op,len(a)])+b"".join(struct.pack("<I",len(x))+x for x in a) for op,a in cases)
p=subprocess.run(["./pr_crypto"],input=blob,capture_output=True);o=p.stdout
print("rc",p.returncode,"cases",len(cases),"out",len(o),p.stderr[-300:])
at=0;cnt=collections.Counter();bad=collections.Counter()
for (op,a),e in zip(cases,exp):
    if at>=len(o):print("died at op",op,[len(x) for x in a]);break
    st=o[at];l=struct.unpack("<I",o[at+1:at+5])[0];v=o[at+5:at+5+l];at+=5+l
    cnt[op]+=1
    ok=(st==1 and v==e) if e is not None else st==0
    if not ok:
        bad[op]+=1
        if bad[op]<=2:print("BAD op",op,"status",st,v[:40].hex(),"want",None if e is None else e[:40].hex(),"lens",[len(x) for x in a],[x[:80].hex() for x in a])
print("counts",dict(cnt));print("bad",dict(bad))
