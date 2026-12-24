import random,sys,collections,bisect,struct,functools
from cm import *
seed=int(sys.argv[1]);N=int(sys.argv[2]);R=random.Random(seed)
oo=lambda x:'-' if x is None else str(x)
pl=lambda xs:''.join(f'{x},' for x in xs)
kv=lambda p:'-' if p is None else f'{p[0]}:{p[1]}'
L=[];E=[]
def a(l,e): L.append(l);E.append(e)
M=2**64
m={};mo=True;om=collections.OrderedDict();bt={};sm=[];h=[];d=collections.deque();b=[set(),set()]
def total(f):
    # IEEE totalOrder key, or numeric sort: decided from output
    return f
def f64key(u):
    x=u if u<2**63 else None
    return (u+2**63) if u<2**63 else (M-1-u)
hist={}
while len(L)<N:
    mode=R.choice('mobshdxz')
    K=R.choice([4,30,300,3000,M-1])
    st=R.choice([1,1,8,64,4096,2**32,2**57])
    def kk(): return R.randrange(K)*st%M if K<M-1 else R.randrange(M)
    grow=R.choice([.7,.5,.3])
    for _ in range(R.randrange(5,900) if mode!='z' else 6):
        r=R.random();k=kk();v=R.randrange(10**6)
        if mode=='m':
            if r<grow*.5: a(f'mi {k} {v}',oo(m.get(k)));m[k]=v
            elif r<grow: a(f'mp {k} {v}','');m[k]=v
            elif r<grow+.12:
                a(f'mr {k}',oo(m.get(k)))
                m.pop(k,None)
            elif r<grow+.16 and False: pass
            elif r<.985: a(f'mg {k}',oo(m.get(k)))
            elif r<.988: a('mc 0','');m.clear()
            else:
                def ck(o,s=dict(m)):
                    x,y=o.split(' ');x=[int(i) for i in x.split(',')[:-1]];y=[int(i) for i in y.split(',')[:-1]]
                    return True if len(x)==len(s) and dict(zip(x,y))==s else 'map '+str(len(s))
                a('mk 0',ck)
        elif mode=='o':
            k=f'k{k%5000}' if R.random()<.8 else 'k'*(k%40)+str(k%7)
            if r<grow: a(f'oi {k} {v}',oo(om.get(k)));om[k]=v
            elif r<grow+.15: a(f'or {k} 0',oo(om.get(k)));om.pop(k,None)
            elif r<.96: a(f'og {k} 0',oo(om.get(k)))
            elif r<.963: a('oc 0','');om.clear()
            elif r<.98:
                i=R.randrange(len(om)+2);it=list(om.items());a(f'ox {i}',kv(it[i]) if i<len(it) else '-')
            else: a('ok 0',pl(kv(i) for i in om.items()))
        elif mode=='b':
            ks=None
            if r<grow: a(f'bi {k} {v}',oo(bt.get(k)));bt[k]=v
            elif r<grow+.15:
                if bt and R.random()<.6: k=R.choice(list(bt)) if len(bt)<500 else next(iter(bt))
                a(f'br {k}',oo(bt.pop(k,None)))
            elif r<grow+.2 and bt:
                f=R.random()<.5;k=min(bt) if f else max(bt);a('bf 0' if f else 'bl 0',kv((k,bt.pop(k))))
            elif r<.96: a(f'bg {k}',oo(bt.get(k)))
            elif r<.961: a('bc 0','');bt.clear()
            elif r<.975: a('be 0',f'{kv((min(bt),bt[min(bt)])) if bt else "-"} {kv((max(bt),bt[max(bt)])) if bt else "-"} {len(bt)}')
            else:
                p,q=R.choice('ieu'),R.choice('ieu');x,y=kk(),kk()
                if R.random()<.3: y=x
                elif R.random()<.7: x,y=min(x,y),max(x,y)
                a(f'bx {p} {x} {q} {y}',pl(kv((i,bt[i])) for i in sorted(bt) if (p=='u' or i>x or (p=='i' and i==x)) and (q=='u' or i<y or (q=='i' and i==y))))
        elif mode=='s':
            if r<grow or not sm: v=R.randrange(1000);a(f'si {v}','');sm.append(v)
            elif r<grow+.2: i=R.randrange(len(sm));a(f'sr {i}',oo(sm[i]));sm[i]=None
            elif r<.96: i=R.randrange(len(sm));a(f'sg {i}',oo(sm[i]))
            elif r<.965: a('sn 0','');sm=[x if x is not None and x%3 else None for x in sm]
            elif r<.968: a('sc 0','');sm=[None]*len(sm)
            else: a('sv 0',pl(sorted(x for x in sm if x is not None)))
        elif mode=='h':
            if r<grow: a(f'hp {k}','');h.append(k)
            elif r<grow+.2:
                x=max(h) if h else None
                if h: h.remove(x)
                a('ho 0',oo(x))
            elif r<.95:
                x=max(h) if h else None
                if h: h.remove(x);h.append(k)
                a(f'ht {k}',(lambda o,x=x: True if o==oo(x) else oo(x)));
                if x is None: hist['ht-empty']=len(L)-1; h.clear(); a('hv 5','');h=[5]
            elif r<.96: h=[kk() for _ in range(R.randrange(1,60))];a('hv '+' '.join(map(str,h)),'')
            else: a('hk 0',oo(max(h) if h else None)+pl(sorted(h)))
        elif mode=='d':
            if r<grow*.5: a(f'da {k}','');d.append(k)
            elif r<grow: a(f'db {k}','');d.appendleft(k)
            elif r<grow+.15: a('dc 0',oo(d.pop() if d else None))
            elif r<.96: a('dd 0',oo(d.popleft() if d else None))
            elif r<.965: a('dl 0','');d.clear()
            else: a('dg 0',pl(d)+'-,')
        elif mode=='x':
            i=k%R.choice([10,64,65,300,5000])
            if r<grow*.5: a(f'x1 {i}','1');b[0].add(i)
            elif r<grow: a(f'x2 {i}','1');b[1].add(i)
            elif r<grow+.1: a(f'x3 {i}',str(int(i in b[0])));b[0].discard(i)
            elif r<grow+.15:
                b[1]^={i};a(f'x4 {i}',str(int(i in b[1])))
            elif r<.9:
                o=R.randrange(7);A,B=b
                N0=[A|B,A&B,A-B,A^B,A|B,A^B,A][o]
                a(f'x5 {o}',str(int(N0!=A)) if o<3 else '')
                if o==6: b[1]=set(A)
                else: b[0]=N0
            else:
                A,B=b;s=sorted(A);j=bisect.bisect_left(s,i)
                a(f'x6 {i}',f"{pl(s)} {oo(s[j] if j<len(s) else None)} {oo(s[-1] if s else None)} {len(s)}{int(A<=B)}{int(not A&B)}{int(A==B)}")
        else:
            n=R.choice([0,1,2,3,7,8,15,16,17,31,32,33,63,64,65,100,255,256,257,1000,3000])
            t=R.randrange(8)
            xs=[R.randrange(M) if t==0 else R.randrange(10) if t==1 else i if t==2 else n-i if t==3 else i%17 if t==4 else (R.randrange(2**32)<<R.choice([0,32])) if t==5 else 7 if t==6 else (i if R.random()<.95 else R.randrange(n)) for i in range(n)]
            if n==0: continue
            if t==0 and R.random()<.5:
                sp=[0,1<<63,0x7ff<<52,0xfff<<52,0x7ff8<<48,0xfff8<<48,1,(1<<63)+1]
                xs=[R.choice(sp) if R.random()<.3 else x for x in xs]
            i6=[x-M if x>=2**63 else x for x in xs]
            srt=' '.join([pl(sorted(xs)),'111111',pl(sorted(i6))])
            u3=pl(sorted(x&0xffffffff for x in xs))
            def ck(o,xs=xs,srt=srt,u3=u3):
                p=o.split(' ')
                if ' '.join(p[:3])!=srt: return 'int sorts '+srt[:300]
                if p[4]!='1'+u3: return 'u32'
                f=[int(x) for x in p[3].split(',')[:-1]]
                if sorted(f)!=sorted(xs): return 'f64 not a permutation'
                g=[struct.unpack('<d',struct.pack('<Q',x))[0] for x in f]
                nn=[x for x in g if x==x]
                if any(nn[i]>nn[i+1] for i in range(len(nn)-1)): return 'f64 order'
                if any(x!=x for x in g[:len(nn)]): return 'nan not last'
                return True
            a('z '+' '.join(map(str,xs)),ck)
print('seed',seed,'ops',len(L),'bad',cmp('pr_std',L,E),hist)
