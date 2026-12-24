import random,subprocess,sys,math,re,collections
R=random.Random(3);C=[];D="0123456789abcdefghijklmnopqrstuvwxyz"
def v():return R.choice([0,1,2,3,7,8,255,254,128,127,2**15,2**16-1,2**31,2**32-1,2**63,2**64-1,2**63-1,R.getrandbits(64),R.getrandbits(32),R.getrandbits(R.randrange(1,65))])
def rad(x,r):
    s=""
    while 1:
        x,d=divmod(x,r);s=D[d]+s
        if not x:return s
for _ in range(20000):
    a,b,c=v(),v(),v();w=[]
    if R.random()<.3:c=(a*b>>64)+R.choice([0,1,2])&(2**64-1)
    for W in(8,16,32,64):
        M=2**W-1;x=a&M;y=b&M;S=lambda t:(t&M)-(2**W if (t&M)>>(W-1) else 0);i,j=S(x),S(y);H=2**(W-1);n=y%W
        rl=lambda n:((x<<n)|(x>>(W-n)))&M
        rv=int(bin(x)[2:].zfill(W)[::-1],2);cl=lambda t:max(-H,min(H-1,t));ck=lambda t:t if -H<=t<H else "O"
        w+=[(x&-x).bit_length()-1 if x else W,W-x.bit_length(),bin(x).count("1"),int.from_bytes(x.to_bytes(W//8,"little"),"big"),rv,rl(n),rl(-n%W),S(rl(n)),S(rl(-n%W)),S(rv),x*y>>W,(x+y)&M,S(i*j),min(M,x*y),min(M,x+y),cl(i*j),cl(i+j),math.isqrt(x),ck(i*j),x*y if x*y<=M else "O",ck(i-j)]
        if j==0:w+=["Z"]
        elif i==-H and j==-1:w+=["O"]
        else:q=abs(i)//abs(j)*(1 if (i<0)==(j<0) else -1);w+=[q,i-q*j]
    p=a*b;w+=["Z"] if c==0 else ["O"] if p//c>=2**64 else [p//c,p%c]
    cm=0
    for k in range(64):
        if b>>k&1:cm^=a<<k
    px=a
    for k in(1,2,4,8,16,32):px^=px<<k&(2**64-1)
    w+=[cm&(2**64-1),px,a&(a-1) if a else 0];C.append((f"b\t{a}\t{b}\t{c}"," ".join(map(str,w))))
    r=R.randrange(2,37);t=R.choice(["","x","-","+","1 "])+R.choice(["","-","+"])+R.choice([rad(R.choice([2**64-1,2**64,2**63,2**63-1,2**63+1,v()]),r),"0"*R.randrange(30)+rad(v(),r),""])+R.choice([""," ","z","_1","x"]);t=t.upper() if R.random()<.2 else t
    at=R.randrange(min(len(t),3)+1);ds=set(D[:r])
    def un(k):
        e=k
        while e<len(t) and t[e].lower() in ds:e+=1
        if e==k:return f"M{k}",None,k
        n=int(t[k:e],r);return (n,n,e) if n<2**64 else ("O",None,k)
    g,_n,e=un(at)
    if at==len(t):h,e2=f"M{at}",at
    else:
        neg=t[at]=="-";k=at+(t[at] in"+-");h,n,e2=un(k)
        if n is None:e2=at
        else:
            n=-n if neg else n
            if -2**63<=n<2**63:h=n
            else:h,e2="O",at
    C.append((f"p\t{t}\t{r}\t{at}",f"{g} {e} {h} {e2}"))
    if _%4==0:
        d=R.randbytes(R.choice([0,1,7,8,9,15,16,17,31,32,33,63,64,65,R.randrange(70)]));
        if R.random()<.3:d=b"\0"*R.randrange(len(d)+1)+d;d=d[:70]
        s=""
        for n in(16,32,64):
            if len(d)>n:s+="O O "
            else:
                x=int.from_bytes(d,"big");y=int.from_bytes(d,"little");s+=f"{x} {y} {y:x} {y:X} {y:0{2*n}x} {y.to_bytes(n,'big').hex()} {y.to_bytes(n,'little').hex()} "
        C.append((f"h\t{d.hex()}",s))
p=subprocess.run([sys.argv[1]],input="\n".join(c for c,_ in C)+"\n",capture_output=True,text=True);o=p.stdout.split("\n");print(sys.argv[1],p.returncode,len(C),len(o)-1,p.stderr[-300:]);bad=collections.Counter()
for (c,e),g in zip(C,o):
    if g!=e:
        bad[c[0]]+=1
        if bad[c[0]]<4:
            x,y=e.split(" "),g.split(" ");print("BAD",c[:200],[(i,q,z) for i,(q,z) in enumerate(zip(x,y)) if q!=z][:6],len(x),len(y),g[:100])
print(dict(bad),dict(collections.Counter(c[0] for c,_ in C)))
