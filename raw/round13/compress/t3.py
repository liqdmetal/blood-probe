import sys; sys.argv=['x','1','0']; exec(open('t2.py').read().split("cases=[];meta=[]")[0])
R=random.Random(78)
for nm in ['zstd']:
    e,dref,ops=fam[nm]; cs=[];rs=[]
    for i in range(40000):
        o=R.randrange(len(TXT)); d=TXT[o:o+R.choice([100,250,600,3000])]; d=bytes(R.choices(range(R.randrange(4,30)),k=len(d))) if R.random()<.4 else d
        m=mut(e(d))
        if not m: continue
        try: r=(0,dref(m))
        except Exception as x: r=(1,str(x))
        cs.append((ops[0],200000,0,b'',m)); rs.append((*r,d))
    out=[]
    for i in range(0,len(cs),2000): out+=call(cs[i:i+2000])
    b=[(len(c[4]),c[4].hex(),r[0],r[1][:20],o[0],o[1][:20],r[1]==r[2]) for c,r,o in zip(cs,rs,out) if (r[0]==0)!=(o[0]==0) or (r[0]==0 and r[1]!=o[1])]
    print(collections.Counter((x[2],x[4],x[5] if x[4] else "",x[6]) for x in b)); print(*[x for x in b if x[6]or x[2]or not x[4]][:5])
