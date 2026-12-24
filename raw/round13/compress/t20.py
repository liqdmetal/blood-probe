import sys; sd=sys.argv[1]; n_=int(sys.argv[2]); sys.argv=['x',sd,'0']; exec(open('t5.py').read())
cs=[];ex=[];C=collections.Counter()
eqm=lambda x,y: x[:7]==y[:7] and abs(x[7]-y[7])<2 and x[8:]==y[8:]
for i in range(n_):
    b,fmt=mktar()
    try: e=tl(b)
    except tarfile.ReadError: continue
    if not e: continue
    f=R.randrange(256) if R.random()<.7 else 0; cs.append((12,f,R.choice([0,500000000]) if f&16 else 0,b'',b)); ex.append(e)
    cs.append((13,R.choice([1,100,512,4096,10**6]) if len(b)<20000 else 4096,0,b'',b)); ex.append(e)
out=[]
for i in range(0,len(cs),400): out+=call(cs[i:i+400],'pr_arch')
again=[(10,2,4096,b'',o) if c[0]==12 and s==0 else (10,2,1,b'',b'') for c,(s,o) in zip(cs,out)]; ag=[]
for i in range(0,len(cs),400): ag+=call(again[i:i+400],'pr_arch')
for c,e,(s,o),(s2,o2) in zip(cs,ex,out,ag):
    if s: C[c[0],'rej',o]+=1; C[c[0],'x']+=1; 
    elif c[0]==13:
        f=fields(o); C[13,[(f[i].decode().rstrip('/'),int(f[i+1])) for i in range(0,len(f),2)]==[(x[0],x[3]) for x in e]]+=1
    else:
        g=btl(o2) if s2==0 else []; ok=len(g)==len(e) and all(map(eqm,g,e)); C[12,'self',ok]+=1
        try: p=tl(o); 
        except Exception as x: p=repr(x)[:80]
        ok2=not isinstance(p,str) and len(p)==len(e) and all(map(eqm,p,e)); C[12,'py',ok2,p if isinstance(p,str) else '']+=1
        if not ok or not ok2:
            k=(12,ok,ok2); C[k]+=1
            if C[k]<4: print(c[:3],bin(c[1]),[(x[:10],y[:10]) for x,y in zip(p,e) if not eqm(x,y)][:1] if not isinstance(p,str) else p, s2,o2[:60] if s2 else '')
[print(v,k) for k,v in sorted(C.items(),key=str)][:0]
