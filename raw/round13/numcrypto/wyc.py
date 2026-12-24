import json,struct,subprocess,collections,sys,os
D="wyc/";H=bytes.fromhex
u=lambda v:struct.pack("<Q",v)
c=[];meta=[]
def add(op,a,e,m):c.append((op,a));meta.append((e,m))
def load(f):
    j=json.load(open(D+f));
    for g in j["testGroups"]:
        for t in g["tests"]:yield g,t
sk=collections.Counter()
for f,op in(("aes_gcm_test.json",31),("chacha20_poly1305_test.json",33)):
    for g,t in load(f):
        if op==33 and g["ivSize"]!=96: sk[f]+=1;continue
        ok=t["result"]!="invalid" and g["ivSize"]==96 and g["keySize"]!=192
        add(op,[H(t["key"]),H(t["iv"]),H(t["aad"]),H(t["ct"])+H(t["tag"])],H(t["msg"]) if ok else None,(f,t))
        if ok:add(op-1,[H(t["key"]),H(t["iv"]),H(t["aad"]),H(t["msg"])],H(t["ct"])+H(t["tag"]),(f,t))
for g,t in load("ed25519_test.json"):
    pk=H(g["publicKey"]["pk"]);add(42,[pk,H(t["msg"]),H(t["sig"])],b"" if t["result"]!="invalid" else None,("ed",t))
for g,t in load("x25519_test.json"):
    e=H(t["shared"]);add(45,[H(t["private"]),H(t["public"])],e if any(e) else None,("x",t));add(43,[H(t["private"]),H(t["public"])],e,("x",t))
for i,h in enumerate(("sha256","sha384","sha512")):
    for g,t in load(f"hkdf_{h}_test.json"):
        add(20+i,[H(t["salt"]),H(t["ikm"]),H(t["info"]),u(t["size"])],H(t["okm"]) if t["result"]!="invalid" else None,("hkdf",t))
for f,op in(("hmac_sha1_test.json",15),("hmac_sha256_test.json",16),("hmac_sha384_test.json",17),("hmac_sha512_test.json",18)):
    for g,t in load(f):
        if t["result"]=="invalid":sk[f]+=1;continue
        r=H(t["tag"]);add(op,[H(t["key"]),H(t["msg"])]+([b""] if op>15 else []),r,(f,t))
for f,op in(("pbkdf2_hmacsha1_test.json",23),("pbkdf2_hmacsha256_test.json",24),("pbkdf2_hmacsha512_test.json",25)):
    if not os.path.exists(D+f) or os.path.getsize(D+f)<100: continue
    for g,t in load(f):
        if t["iterationCount"]>100000:sk[f]+=1;continue
        add(op,[H(t["password"]),H(t["salt"]),u(t["iterationCount"]),u(t["dkLen"])],H(t["dk"]) if t["result"]!="invalid" else None,(f,t))
blob=b"".join(bytes([op,len(a)])+b"".join(struct.pack("<I",len(x))+x for x in a) for op,a in c)
p=subprocess.run(["./pr_crypto"],input=blob,capture_output=True);o=p.stdout
print("rc",p.returncode,len(c),p.stderr[-300:]);at=0;cnt=collections.Counter();bad=0
for (op,a),(e,m) in zip(c,meta):
    if at>=len(o):print("died",op,m);break
    st=o[at];l=struct.unpack("<I",o[at+1:at+5])[0];v=o[at+5:at+5+l];at+=5+l;cnt[op]+=1
    ok=(st==1 and (v==e or (op in(15,16,17,18) and v.startswith(e)))) if e is not None else st==0
    if not ok:
        bad+=1
        if bad<25:print("BAD",op,st,v[:32].hex(),json.dumps(m)[:600])
print(dict(cnt),"bad",bad,"skipped",dict(sk))
