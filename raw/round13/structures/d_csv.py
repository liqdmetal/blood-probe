import random,subprocess,sys,csv,io
L='/home/a3090/blood-r13/lanes/structures/'
rnd=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
class Err(Exception): pass
# independent model of README semantics. records -> list of (list fields)
def parse(d,dl,q,strict,mf,mn):
    out=[];i=0;n=len(d);line=1
    def L_(p): # physical line at offset p
        s=d[:p]; return 1+s.count(b'\n')+sum(1 for k in range(len(s)) if s[k]==13 and not (k+1<n and d[k+1]==10))
    err=None
    while i<n:
        if d[i] in(10,13):
            i+=2 if d[i]==13 and i+1<n and d[i+1]==10 else 1
            out.append([]);continue
        rec=[]
        while True:
            # field at i
            st=i
            if i<n and d[i]==q:
                j=i+1;buf=bytearray();closed=False
                while j<n:
                    if d[j]==q:
                        if j+1<n and d[j+1]==q: buf.append(q);j+=2
                        else: closed=True;break
                    else: buf.append(d[j]);j+=1
                if not closed: return out,('unclosed',L_(st),st+1)
                k=j+1
                if k<n and d[k] not in(dl,10,13):
                    if strict: return out,('trail',L_(k),k+1)
                    e=k
                    while e<n and d[e] not in(dl,10,13): e+=1
                    f=d[st:e];i=e
                else: f=bytes(buf);i=k
            else:
                e=i
                while e<n and d[e] not in(dl,10,13): e+=1
                f=d[i:e]
                if strict and q in f: return out,('bare',L_(i+f.index(q)),i+f.index(q)+1)
                i=e
            rec.append(f)
            if i<n and d[i]==dl: i+=1;continue
            break
        out.append(rec)
        if i<n: i+=2 if d[i]==13 and i+1<n and d[i+1]==10 else 1
    return out,None
cases=[]
for c in range(N):
    dl,q=rnd.choice([(44,34)]*4+[(9,34),(59,39),(0,255),(200,34),(44,92),(32,34)])
    n=rnd.choice([rnd.randrange(8),rnd.randrange(40),rnd.randrange(200),rnd.randrange(700)])
    st=rnd.random()
    if st<.35:
        al=[dl,q,10,13,97,98]; d=bytes(rnd.choice(al) for _ in range(n))
    elif st<.5:
        w=[rnd.random()**3 for _ in range(6)]; d=bytes(rnd.choices([dl,q,10,13,97,34],w,k=n))
    else:
        parts=[]
        while sum(map(len,parts))<n:
            fs=[]
            for _ in range(rnd.choice([1,2,3,8])):
                f=bytes(rnd.choice([97,98,0x80,0xc3,32,48]) for _ in range(rnd.choice([0,1,3,10,31,32,33,64,70])))
                if rnd.random()<.35:
                    f=bytearray(f)
                    for _ in range(rnd.randrange(4)): f[rnd.randrange(len(f)+1):0]=bytes([rnd.choice([dl,q,10,13,97])])
                    f=bytes([q])+bytes(f).replace(bytes([q]),bytes([q,q]))+bytes([q])
                fs.append(f)
            parts.append(bytes([dl]).join(fs)+rnd.choice([b'\n',b'\n',b'\r\n',b'\r']))
        d=b''.join(parts)
        if rnd.random()<.4:
            d=bytearray(d)
            for _ in range(rnd.randrange(1,4)):
                p=rnd.randrange(len(d)+1); r=rnd.random()
                if r<.4: d[p:p]=bytes([rnd.choice([dl,q,10,13,97])])
                elif r<.8: del d[p:p+rnd.randrange(1,4)]
                else: d=d[:p]
            d=bytes(d)
    strict=rnd.randrange(2)
    ch=[rnd.choice([1,2,3,7,16,31,32,33,64,65,128,1000]) for _ in range(rnd.randrange(1,5))]
    cases.append((d,dl,q,strict,rnd.randrange(2),ch))
inp=''.join(f'{dl} {q} {s} 16777216 65536 {t} {d.hex()} {" ".join(map(str,ch))}\n' for d,dl,q,s,t,ch in cases)
p=subprocess.run([L+'pr_csv'],input=inp.encode(),capture_output=True)
got=p.stdout.decode().split('\n')[:-1]
if p.returncode or len(got)!=N: print('rc',p.returncode,p.stderr[-300:],len(got),N, cases[len(got)] if len(got)<N else '')
bad=0
for (d,dl,q,s,t,ch),g in zip(cases,got):
    recs,err=parse(d,dl,q,s,0,0)
    body=''.join(''.join(f.hex()+',' for f in r)+';' for r in recs)
    es='' if not err else 'E:%s:%d:%d'%err
    G=g.split(' ')
    def nl(x): # strip line
        return x
    pr=[]
    if G[0]!=body+es: pr.append(('rec',G[0],body+es))
    if G[2]!=body+es: pr.append(('row',G[2],body+es))
    if G[4]!=body+es: pr.append(('stream',G[4],body+es))
    # sinks may deliver partial
    if err:
        if not G[5].endswith(es): pr.append(('sink',G[5],body+es))
        if not G[6].endswith(es): pr.append(('scan',G[6],body+es))
        if G[7]!=es: pr.append(('count',G[7],es))
        if G[8]!=es: pr.append(('fcount',G[8],es))
    else:
        if G[5]!=body: pr.append(('sink',G[5],body))
        if G[6].split('#')[0]!=body or G[6].split('#')[1].split(':')[:2]!=[str(len(recs)),str(sum(map(len,recs)))]: pr.append(('scan',G[6],body))
        if G[7]!=str(len(recs)): pr.append(('count',G[7],len(recs)))
        if G[8]!=str(len(recs)): pr.append(('fcount',G[8],len(recs)))
        # writers roundtrip under strict
    for nm,w in(('w1',G[1]),('w2',G[3])):
        r2,e2=parse(bytes.fromhex(w),dl,q,1,0,0)
        if e2 or r2!=recs: pr.append((nm,w,body))
    if pr:
        bad+=1
        if bad<=4:
            print('BAD',d.hex()[:200],repr(d[:80]),dl,q,'strict',s,'track',t,ch)
            for x in pr[:4]: print('  ',x[0],'\n    got',x[1][-160:],'\n    exp',str(x[2])[-160:])
print('seed',sys.argv[1],'n',N,'bad',bad)
