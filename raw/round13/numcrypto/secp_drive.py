import json,hashlib,random,subprocess,collections
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature,encode_dss_signature
from ecdsa import VerifyingKey,SECP256k1,ellipticcurve
R=random.Random(4);n=SECP256k1.order;L=[];E=[]
for f,k in(("ecdsa_secp256k1_sha256_test","d"),("ecdsa_secp256k1_sha256_bitcoin_test","d"),("ecdsa_secp256k1_sha256_p1363_test","c")):
    for g in json.load(open(f"wyc/{f}.json"))["testGroups"]:
        for t in g["tests"]:
            L.append(f'{k} {t["sig"]} {g["publicKey"]["uncompressed"]} {hashlib.sha256(bytes.fromhex(t["msg"])).hexdigest()}');E.append((f,t))
W=len(L)
for i in range(1500):
    d=R.randrange(1,n);P=SECP256k1.generator*d;k=R.randrange(1,n);Q=SECP256k1.generator*k;r=Q.x()%n;z=R.choice([R.getrandbits(256),2**256-1,0,int(n),R.getrandbits(256)]);s=pow(k,-1,n)*(z+r*d)%n
    r,s=int(r),int(s)
    if s==0 or r==0:continue
    pu=b"\4"+P.x().to_bytes(32,"big")+P.y().to_bytes(32,"big");pc=bytes([2+P.y()%2])+P.x().to_bytes(32,"big");rs=r.to_bytes(32,"big")+s.to_bytes(32,"big");zh="%064x"%z;hi=s>n//2
    low=min(s,n-s);D=encode_dss_signature(r,s).hex()
    L.append(f"c {rs.hex()} {R.choice([pu,pc]).hex()} {zh}");E.append(("V",f"OK {'false' if hi else 'true'} true {'true' if hi else 'false'} {D} {rs.hex()}"))
    L.append(f"d {D} {pc.hex()} {zh}");E.append(("V",E[-1][1]))
    L.append(f"r {bytes([Q.y()%2+2*(Q.x()>=n)]).hex()}{rs.hex()} 00 {zh}");E.append(("V",f"OK {pu.hex()} {pc.hex()} {'true' if hi else 'false'}"))
    L.append(f"c {rs.hex()} {pu.hex()} {(z^1<<R.randrange(256)):064x}");E.append(("V",f"OK false false {'true' if hi else 'false'} {D} {rs.hex()}"))
p=subprocess.run(["./pr_secp"],input="\n".join(L)+"\n",capture_output=True,text=True);o=p.stdout.split("\n");print(p.returncode,len(L),W,len(o)-1,p.stderr[-300:]);bad=collections.Counter()
for l,e,g in zip(L,E,o):
    if e[0]=="V":ok=g==e[1]
    else:
        v=g.split(" ");strict=v[0]=="OK" and v[1]=="true";norm=v[0]=="OK" and v[2]=="true"
        ok= strict==(e[1]["result"]=="valid") if "bitcoin" in e[0] else norm==(e[1]["result"]=="valid")
    if not ok:
        bad[e[0]]+=1
        if bad[e[0]]<6:print("BAD",l[:300],g[:300],str(e)[:300])
print(dict(bad))
