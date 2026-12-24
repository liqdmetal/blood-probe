import random,subprocess,sys,json,base64,hmac,hashlib,re,collections,math
from fractions import Fraction as F
from cryptography.hazmat.primitives.asymmetric import ed25519
R=random.Random(int(sys.argv[1]));N=int(sys.argv[2])
b=lambda x:base64.urlsafe_b64encode(x).rstrip(b"=").decode()
SK=ed25519.Ed25519PrivateKey.from_private_bytes(b"\5"*32)
def sig(a,k,m):
    if a=="EdDSA":return ed25519.Ed25519PrivateKey.from_private_bytes(k).sign(m)
    return hmac.digest(k,m,"sha"+a[2:])
class Bad(Exception):pass
def hook(p):
    d={}
    for k,v in p:
        if k in d:raise Bad("dup")
        d[k]=v
    return d
def sur(o):
    if isinstance(o,str):o.encode("utf-8")
    elif isinstance(o,list):[sur(x) for x in o]
    elif isinstance(o,dict):[(sur(k),sur(v)) for k,v in o.items()]
def inf(x):raise Bad("const")
def nohook_top(t):
    d=json.loads(t,object_pairs_hook=lambda p:p,parse_constant=inf,parse_float=F_)
    return d
class Obj(list):pass
def F_(s):return ("num",s)
def oracle(tok,a,k,now,lee,aud,iss):
    ps=tok.split(".")
    if len(ps)!=3 or not all(ps):raise Bad("fmt")
    def d(s):
        if re.search(r"[^A-Za-z0-9_-]",s) or len(s)%4==1:raise Bad("b64")
        r=base64.urlsafe_b64decode(s+"="*(-len(s)%4))
        if b(r)!=s:raise Bad("b64")
        return r
    def J(x):
        o=json.loads(x.decode("utf-8"),object_pairs_hook=Obj,parse_constant=inf,parse_float=lambda s:("num",s))
        if not isinstance(o,Obj):raise Bad("notobj")
        def chk(v):
            if isinstance(v,str):v.encode("utf-8")
            elif isinstance(v,Obj):
                for q,w in v:chk(q);chk(w)
            elif isinstance(v,list):
                for w in v:chk(w)
        chk(o)
        return hook(o)
    h=J(d(ps[0]))
    if h.get("alg")!=a:raise Bad("alg")
    for q in("crit","b64","zip","enc"):
        if q in h:raise Bad(q)
    for q in("typ","kid","cty"):
        if q in h and not isinstance(h[q],str):raise Bad(q)
    m=(ps[0]+"."+ps[1]).encode();s=d(ps[2])
    if a=="EdDSA":
        try:SK.public_key().verify(s,m)
        except Exception:raise Bad("sig")
    elif s!=sig(a,k,m):raise Bad("sig")
    raw=d(ps[1]);c=J(raw)
    def nd(q,up):
        v=c.get(q)
        if q not in c:return None
        if isinstance(v,tuple):
            f=float(v[1])
            if abs(f)>2**53-1:raise Bad("nd")
            return math.ceil(f) if up else math.floor(f)
        if isinstance(v,bool) or not isinstance(v,int):raise Bad("nd")
        if not -2**63<=v<2**63:raise Bad("nd")
        return v
    e,n,i=nd("exp",0),nd("nbf",1),nd("iat",1)
    for q in("iss","sub","jti"):
        if q in c and not isinstance(c[q],str):raise Bad(q)
    au=c.get("aud")
    if "aud" in c:
        if isinstance(au,str):au=[au]
        elif isinstance(au,Obj) or not isinstance(au,list) or any(not isinstance(z,str) for z in au):raise Bad("aud")
    if e is not None and not now<e+lee:raise Bad("exp")
    if n is not None and not n<=now+lee:raise Bad("nbf")
    if iss and c.get("iss")!=iss:raise Bad("iss")
    if aud and (au is None or aud not in au):raise Bad("audm")
    return raw
L=[];E=[]
KEYS={"HS256":b"\1"*32,"HS384":b"\2"*50,"HS512":b"\3"*140,"EdDSA":b"\5"*32}
for _ in range(N):
    a=R.choice(list(KEYS));k=KEYS[a];now=1700000000;lee=R.choice([0,0,30,2**64-1])
    hdr=R.choice([f'{{"alg":"{a}","typ":"JWT"}}',f'{{"typ":"JWT","alg":"{a}"}}',f'{{"alg":"{a}"}}',f'{{ "kid" : "k\\u00e9", "alg":"{a}","x":[1,{{"a":1,"a":2}}]}}',f'{{"\\u0061lg":"{a}"}}',f'{{"alg":"{a}","\\u0061lg":"{a}"}}',f'{{"alg":"{a}","crit":["exp"]}}',f'{{"alg":"none"}}',f'{{"alg":"{a}","typ":null}}',f'{{"alg":"{a}"}} ',f'{{"alg":"{a}","q":"\\ud800"}}',f'\ufeff{{"alg":"{a}"}}'][:R.choice([3,5,12])])
    parts=[]
    dt=lambda:R.choice([str(now+R.randrange(-40,40)),str(now),f"{now}.5",f"{now-1}.999",f"{now+1}.0",f"1.7e9","1.7E+9",'"5"',"null",str(2**63-1),str(2**63),str(-2**63),"1e400","9007199254740993.0","-0","-1","01","true","1700000030","1700000030.5"][:R.choice([5,8,20])])
    if R.random()<.8:parts.append(("exp",dt()))
    if R.random()<.4:parts.append(("nbf",dt()))
    if R.random()<.3:parts.append(("iat",dt()))
    if R.random()<.5:parts.append(("iss",R.choice(['"me"','"m\\u0065"','"you"',"5",'"me "'])))
    if R.random()<.5:parts.append((R.choice(["aud"]*5+["\\u0061ud"]),R.choice(['"api"','["x","api"]','["x","\\u0061pi"]','[]','["api",3]','{"api":1}','"apix"'])))
    for _k in range(R.choice([0,0,1,2,20])):parts.append((R.choice(["a","b","exp","c\\n","\\u0061","z%d"%R.randrange(40),"nest"]),R.choice(["1",'{"exp":1,"exp":2}','"\\ud83d\\ude00"','"\\udc00"','[1,2,]','1.','nul','"\x01"','"é"',"1e999","-","0.5e-3","[[]]"][:R.choice([3,3,13])])))
    R.shuffle(parts)
    pl="{"+",".join(f'"{q}":{v}' for q,v in parts)+"}"
    r=R.random();plb=pl.encode()
    if r<.02:plb=R.choice([b"[]",b"5",b"",b"{} x",b"{} ",b'"a"',b"{,}",b'{"a":1,}'])
    elif r<.06 and len(plb)>3:
        i=R.randrange(len(plb));plb=plb[:i]+R.choice([b"\xff",b"\xc0\xaf",b"\xed\xa0\x80",b'"',b"\\",b"\0"])+plb[i+R.randrange(2):]
    m=b(hdr.encode())+"."+b(plb);t=m+"."+b(sig(a,k,m.encode()))
    r=R.random()
    if r<.15:
        i=R.randrange(len(t));t=t[:i]+R.choice("AQgw_-=+/. .")+t[i+R.randrange(2):]
    elif r<.2:t=t+R.choice([".","=","A","\n".strip()])
    aud=R.choice(["","api"]);iss=R.choice(["","","me"])
    kk=SK.public_key().public_bytes_raw() if a=="EdDSA" else k
    L.append("\t".join(["v",a,kk.hex(),str(now),str(lee),aud,iss,t]))
    try:E.append(("ok",oracle(t,a,k,now,lee,aud,iss),pl))
    except (Bad,ValueError,RecursionError) as x:E.append(("no",repr(x),plb))
for _ in range(N//5):
    a=R.choice(list(KEYS));s=lambda:"".join(R.choice(['a','"','\\','é','\u2028','😀','/','\x7f','\x01','<']) for _ in range(R.randrange(6)))
    pj=json.dumps({"x":s(),"n":R.randrange(99)});q=[s() for _ in range(3)];ex=R.choice([0,-5,2**63-1,-2**63,R.randrange(2**40)])
    L.append("\t".join(["s",a,KEYS[a].hex(),*q,str(ex),pj]));E.append(("s",a,q,ex,pj))
p=subprocess.run(["./pr_jwt"],input="\n".join(L)+"\n",capture_output=True,text=True);o=p.stdout.split("\n");print("rc",p.returncode,len(L),len(o)-1,p.stderr[-300:])
bad=collections.Counter();c=collections.Counter()
for l,e,g in zip(L,E,o):
    c[e[0]]+=1
    if e[0]=="s":
        _,a,q,ex,pj=e;ts=g.split(" ");ok=len(ts)==2
        if ok:
            for t,israw in zip(ts,(0,1)):
                h,pp,s=t.split(".");dd=lambda s:base64.urlsafe_b64decode(s+"="*(-len(s)%4))
                H=json.loads(dd(h));P=json.loads(dd(pp));ok&=H=={"alg":a,"typ":"JWT","kid":q[0]} and dd(s)==sig(a,KEYS[a],(h+"."+pp).encode()) and (P==json.loads(pj) if israw else P=={"iss":q[1],"sub":q[2],"aud":[q[1],q[2]],"exp":ex})
        if not ok:
            bad["s"]+=1
            if bad["s"]<4:print("SBAD",l,g)
        continue
    x=g.split("\t")
    acc=[y.startswith("OK") for y in x]
    want=e[0]=="ok";ok=len(x)==3 and acc[0]==want and acc[1]==want
    if ok and want and x[0][3:].encode()!=e[1]:ok=False
    if ok and acc[2]!=want and not(want and "InvalidJson" in x[2]):ok=False
    if not ok:
        kk=(e[0],e[1] if e[0]=="no" else "",tuple(acc));bad[kk]+=1
        if bad[kk]<3:print("BAD",e,"\n  got",x,"\n  ",l[-300:])
print(dict(c),dict(bad))
