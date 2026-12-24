import random,subprocess,sys
sys.set_int_max_str_digits(0);R=random.Random(5);C=[]
def v(n):
    k=R.randrange(4)
    if k==0:return (1<<n)-1
    if k==1:return (1<<n)
    if k==2:return sum(R.choice([0,2**64-1,2**63,R.getrandbits(64)])<<(64*i) for i in range(n//64+1))
    return R.getrandbits(n)|1
for i in range(150):
    n,m=R.randrange(1000,150000),R.randrange(100,150000)
    a,b=v(n),v(m);C.append((f"big\tmul\t{a}\t{b}",str(a*b)))
    c=a*b+R.choice([0,-1,1,b-1]);q,r=divmod(c,b);C.append((f"big\tdr\t{c}\t{b}",f"{q} {r} {q} {r}"));q,r=divmod(a,b);C.append((f"big\tdr\t{a}\t{b}",f"{q} {r} {q} {r}"))
p=subprocess.run(["./pr_num"],input="\n".join(c for c,_ in C)+"\n",capture_output=True,text=True);o=p.stdout.split("\n");print("bigbig",p.returncode,len(C),sum(g!=e for (c,e),g in zip(C,o)))
