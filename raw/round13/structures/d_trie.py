import random,subprocess,sys,ipaddress as I
L='/home/a3090/blood-r13/lanes/structures/'
rnd=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
ops=[];exp=[]
def E(o,e): ops.append(o);exp.append(e)
opt=lambda x:'-' if x is None else str(x)
def key():
    st=rnd.random()
    al=rnd.choice([b'ab',b'a',bytes(range(256)),b'abcdefghijklmnopqrst'])
    if st<.7: return bytes(rnd.choice(al) for _ in range(rnd.choice([0,1,2,3,5,8,9,16,17,18,40])))
    if st<.9 or not m: return base[:rnd.randrange(300)]+bytes(rnd.choice(al) for _ in range(rnd.randrange(4)))
    k=rnd.choice(list(m)); return k[:rnd.randrange(len(k)+1)]+rnd.choice([b'',b'a',b'\0',b'\xff',b'zz'])
def net():
    if ns and rnd.random()<.4:
        n=rnd.choice(list(ns)); w=n.max_prefixlen
        p=min(w,max(0,n.prefixlen+rnd.randrange(-9,10)))
        a=int(n.network_address)^(rnd.getrandbits(w)>>rnd.randrange(w+1))
        return (I.IPv4Network if w==32 else I.IPv6Network)((a,p),strict=False)
    if rnd.random()<.5: return I.IPv4Network((rnd.getrandbits(32)&rnd.choice([0xffffffff,0x0f0f0f0f,0x03000301]),rnd.randrange(33)),strict=False)
    return I.IPv6Network((rnd.getrandbits(128)&rnd.choice([2**128-1,0x3<<120|0x1010101<<60|3,7]),rnd.choice([rnd.randrange(129),128,64,8*rnd.randrange(17)])),strict=False)
srt=lambda xs:sorted(xs,key=lambda n:(n.version,int(n.network_address),n.prefixlen))
J=lambda xs:''.join(str(x)+',' for x in xs)
for g in range(N):
    m={};ns={};base=bytes(rnd.choice(b'ab') for _ in range(300))
    E(rnd.choice(['new','new2']),'')
    dens=rnd.choice([20,80,400])
    for i in range(dens*2):
        r=rnd.random();v=rnd.randrange(10**6)
        if r<.3:
            k=key(); E(f'i {k.hex()} {v}',opt(m.get(k))); m[k]=v
        elif r<.42:
            k=rnd.choice(list(m)) if m and rnd.random()<.8 else key(); E(f'r {k.hex()}',opt(m.pop(k,None)))
        elif r<.5:
            k=key(); lp=[x for x in range(len(k)+1) if k[:x] in m]
            sub=sorted(x for x in m if x.startswith(k))
            E('g '+k.hex(),' '.join([opt(m.get(k)),f'{lp[-1]}:{m[k[:lp[-1]]]}' if lp else '-',str(int(bool(sub))),str(len(sub)),''.join(f'{x}:{m[k[:x]]},' for x in lp),''.join(f'{x.hex()}:{m[x]},' for x in sub)]))
        elif r<.51:
            k=key(); d=[x for x in m if x.startswith(k)]
            if len(d)<len(m)/2+1:
                E('rp '+k.hex(),str(len(d)))
                for x in d: del m[x]
        elif r<.515: E('compact','')
        elif r<.53:
            ks=sorted(m); E('all',' '.join([str(len(m)),''.join(f'{x.hex()}:{m[x]},' for x in ks),ks[0].hex() if ks else '',ks[-1].hex() if ks else '']))
        elif r<.7:
            n=net(); E(f'ni {n} {v}',opt(ns.get(n))); ns[n]=v
        elif r<.8:
            n=rnd.choice(list(ns)) if ns and rnd.random()<.8 else net(); x=opt(ns.pop(n,None)); E(f'nr {n}',x+' '+x)
        elif r<.88:
            n=net(); same=[x for x in ns if x.version==n.version]
            E(f'ng {n}',' '.join([str(int(n in ns)),str(int(any(x.overlaps(n) for x in same))),J(srt(x for x in same if n.subnet_of(x))),J(srt(x for x in same if x.subnet_of(n)))]))
        elif r<.97:
            n=net(); a=n[rnd.randrange(n.num_addresses)]
            mt=srt(x for x in ns if x.version==a.version and a in x)
            E(f'na {a}',(f'{mt[-1]}={ns[mt[-1]]}' if mt else '-')+' '+J(mt))
        elif r<.975: E('nall',''.join(f'{x}={ns[x]},' for x in srt(ns)))
        elif r<.99:
            a,b=net(),net(); 
            if a.version==b.version: E(f'nn {a} {b}',f'{int(b.subnet_of(a))}{int(a.overlaps(b))}')
        else:
            n=net(); s=list(str(n[rnd.randrange(n.num_addresses)])+'/'+str(n.prefixlen))
            for _ in range(rnd.randrange(3)):
                j=rnd.randrange(len(s)+1); c=rnd.choice('0123456789abcdef:./%+-')
                if rnd.random()<.5: s.insert(j,c)
                elif j<len(s): s[j]=c
            s=''.join(s)
            def ps(st):
                if '/' not in s or '%' in s: return 'ERR'
                pl=s.split('/',1)[1]
                if not pl.isdigit() or (len(pl)>1 and pl[0]=='0'): return 'ERR'
                try: return str(I.ip_network(s,strict=st))
                except ValueError: return 'ERR'
            E('p '+s,ps(False)+' '+ps(True))
p=subprocess.run([L+'pr_trie'],input='\n'.join(ops).encode()+b'\n',capture_output=True)
got=p.stdout.decode().split('\n')[:-1]
bad=0
if p.returncode or len(got)!=len(exp): print('rc',p.returncode,p.stderr[-300:],len(got),len(exp))
for o,g,e in zip(ops,got,exp):
    if g!=e:
        bad+=1
        if bad<6: print('BAD',o[:200],'\n got',g[:300],'\n exp',e[:300])
print('seed',sys.argv[1],'ops',len(ops),'bad',bad)
