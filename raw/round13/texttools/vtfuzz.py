import random,sys,subprocess,re
from tt import tt,L
seed=int(sys.argv[1]);n=int(sys.argv[2]); feats=set(sys.argv[3].split(',')) if len(sys.argv)>3 else set('text c0 cur erase ins sgr margin wrap'.split())
rnd=random.Random(seed)
E=b'\x1b'
def P(*a): return rnd.choice(a)
def num(m): return P(b'',b'0',b'1',b'2',b'3',b'%d'%rnd.randrange(m+3),b'%d'%rnd.randrange(m+3),b'%d'%rnd.randrange(m+3))
def MR(R):
    if R<2: return b'r'
    a=rnd.randrange(1,R);return b'%d;%dr'%(a,rnd.randrange(a+1,R+1))
def tok(R,C):
    k=rnd.choice(K)
    if k=='text':
        s=b''.join(P(b'a',b'b',b'c',b'D',b' ',b'x') for _ in range(rnd.randrange(1,2*C if rnd.random()<.3 else 6)))
        return s
    if k=='utf': return P('é','漢','字','ｱ','한','😀','e\u0301','─','\u200b').encode()
    if k=='bad8': return bytes([P(0x80,0xc0,0xe6,0xff,0xf0,0xc3)])
    if k=='c0': return P(b'\r',b'\n',b'\b',b'\t',b'\r\n',b'\r\n',b'\x0b',b'\x0c',b'\x00',b'\x7f')
    if k=='cur': return E+b'['+P(num(R)+b';'+num(C)+b'H',num(R)+b';'+num(C)+b'f',num(R)+b'A',num(R)+b'B',num(C)+b'C',num(C)+b'D',num(R)+b'E',num(R)+b'F',num(C)+b'G',num(R)+b'd',num(C)+b'`',num(C)+b'a',num(R)+b'e',b'H')
    if k=='esc': return E+P(b'D',b'E',b'M',b'7',b'8',b'H')
    if k=='erase': return E+b'['+P(b'J',b'0J',b'1J',b'2J',b'K',b'0K',b'1K',b'2K',num(C)+b'X')
    if k=='ins': return E+b'['+num(P(R,C))+P(b'@',b'P',b'L\r',b'M\r',b'S',b'T')
    if k=='sgr':
        ps=[]
        for _ in range(rnd.randrange(0,4)):
            ps.append(P(b'0',b'1',b'3',b'4',b'5',b'7',b'9',b'22',b'23',b'24',b'25',b'27',b'29',b'31',b'39',b'42',b'49',b'94',b'103',b'38;5;%d'%rnd.randrange(256),b'48;5;%d'%rnd.randrange(256),b'38;2;1;2;3',b'48;2;200;100;0',b'38:5:9',b'8',b'28')) 
        return E+b'['+b';'.join(ps)+b'm'
    if k=='margin': return E+b'['+P(MR(R),b'r',b'?6h',b'?6l')
    if k=='lr':
        if C<3: return b'a'
        a=rnd.randrange(1,C-1);return E+b'[?69h'+E+b'[%d;%ds'%(a,rnd.randrange(a+1,C+1)) if rnd.random()<.8 else E+b'[?69l'
    if k=='lrc': return E+b'['+num(5)+P(b"'}",b"'~")
    if k=='wrap': return E+b'['+P(b'?7l',b'?7h',b'?7h',b'4h',b'4l',b'4l',b'20h',b'20l')
    if k=='tabs': return P(b'\t',b'\t',E+b'H',E+b'[g',E+b'[0g',E+b'[3g',E+b'['+num(3)+b'I',E+b'['+num(3)+b'Z')
    if k=='alt': return E+b'[?'+P(b'1049',b'1047',b'47',b'1048')+P(b'h',b'l')
    if k=='rep': return P(b'a',b'b',b'Q')+E+b'['+num(C)+b'b'
    if k=='sosr': return E+P(b'[s',b'[u',b'7',b'8')
    if k=='chs': return P(E+b'(0',E+b'(B',b'\x0e',b'\x0f',E+b')0',E+b')B',b'qxlmk',b'`a~_')
    if k=='query': return E+b'['+P(b'6n',b'5n')
    if k=='decrqm': return E+b'[?'+P(b'6',b'7',b'25',b'69',b'1049',b'1',b'9999')+b'$p'
    if k=='junk': return P(E+b'['+P(b'1;',b'?',b'>',b'',b'!',b' ',b'$')+P(b'q',b'z',b'y',b'\x18',b'\x1a',b'\x1b[m',b'\x07',b'~',b'x'),E+b']0;t\x07',E+b']2;hi'+E+b'\\',E+b'P1$r'+E+b'\\',E+b'_x'+E+b'\\',E+b'[1\n2A',E+b'[\r5C',E+b'#8',E+b'^zz'+E+b'\\',E+b'Xzz'+E+b'\\')
    if k=='sel': return E+b'['+P(b'1"q',b'0"q',b'2"q',b'?J',b'?K',b'?1J',b'?2J',b'?1K',b'?2K')
    if k=='c1': return P('\x9b2A','\x84','\x85','\x8d','\x88','\x9b1;1H','\x9d0;x\x07').encode()
K=[f for f in feats]
cases=[]
for i in range(n):
    R,C=rnd.randrange(1,7),rnd.randrange(1,14) if rnd.random()<.8 else rnd.randrange(14,40)
    if '+min2' in sys.argv: R=max(2,R);C=max(2,C)
    cases.append((R,C,[E+b'7']+[tok(R,C) for _ in range(rnd.randrange(1,16))]))
def pc(x): 
    x=int(x); 
    if x==0: return '-'
    t=x>>24
    return 'r%06x'%(x&0xffffff) if t==3 or t not in (1,2) else 'i%d'%(x&255)
def parse_b(o):
    f=o.split('|'); hd=f[0].split(','); rows=[]
    for r in f[1].split('/')[:-1]:
        cs=r.split(';')[:-1]; row=[]
        for c in cs:
            g,w,fg,bg,uc,at,ul=c.split(','); g=bytes.fromhex(g).decode('utf8','replace'); row.append((g,int(w),pc(fg),pc(bg),int(at),int(ul)))
        rows.append(row)
    return hd,rows,f
def parse_v(o):
    h,b,rep=o.split('|'); r,c,a=h.split(','); rows=[]
    for x in b.split('/')[:-1]:
        row=[]
        for cc in x.split(';')[:-1]:
            ch,w,fg,bg,at=cc.split(','); wide=ch.startswith('ffffffff')
            row.append(('' if (not ch or wide) else ''.join(chr(int(z,16)) for z in ch.split('+')),int(w),fg,bg,at))
        rows.append(row)
    return (int(r),int(c),a),rows,rep
B=dict(bold=1,dim=2,italic=4)
def cmpc(R,C,toks,ob,ov):
    if ov=="SKIP" or ob=="DIED": return []
    hd,rb,fb=parse_b(ob); (r,c,a),rv,rep=parse_v(ov)
    d=[]
    if (int(hd[0]),int(hd[1]))!=(r,c): d.append(f'cursor blood {hd[0]},{hd[1]},{hd[2]} ref {r},{c}')
    if (hd[4]=='true')!=(a=='1'): d.append('alt')
    for y in range(R):
        tb=[x[0] if x[0] else ' ' for x in rb[y]]; tv=[x[0] if x[0] else ' ' for x in rv[y]]
        if tb!=tv: d.append(f'text row{y} blood {"".join(tb)!r} ref {"".join(tv)!r}')
        for x in range(C):
            if tb[x]!=tv[x]: continue
            b,v=rb[y][x],rv[y][x]
            if b[3]!=v[3]: d.append(f'bg {y},{x} blood {b[3]} ref {v[3]}'); break
            if v[0] and v[0]!=' ' and b[2]!=v[2]: d.append(f'fg {y},{x} blood {b[2]} ref {v[2]}'); break
            if v[0] and v[0]!=' ':
                m=b[4]; bits=''.join('1' if m&z else '0' for z in ATT)+str(b[5]); 
                if bits!=v[4]: d.append(f'attr {y},{x} blood {bits} ref {v[4]}'); break
    if '+rep' in sys.argv:
        rr=''.join(z for z in fb[4].split('/') if re.fullmatch('[0-9a-f]*',z) and z)
        if rr!=rep: d.append(f'reply blood {bytes.fromhex(rr)} ref {bytes.fromhex(rep)}')
    return d
import os
ATT=eval(open(L+'/att.txt').read()) if os.path.exists(L+'/att.txt') else [1,4,16,32,64,128]
r_=[0]
def run(cs):
    H=[(b''.join(t).hex() or '-') for _,_,t in cs]
    ob=tt([f'v {h if h!="-" else "00"} {R} {C} 0 d' for (R,C,_),h in zip(cs,H)])
    ov=[];ls=[f"{h} {R} {C}" for (R,C,_),h in zip(cs,H)]
    while len(ov)<len(cs):
        r=subprocess.run([L+"/vtref"],input="\n".join(ls[len(ov):]).encode()+b"\n",capture_output=True); o=r.stdout.decode().split("\n")[:-1]; ov+=o
        if len(ov)<len(cs): ov.append("SKIP")
    ov.append("")
    return ob,ov
ob,ov=run(cases)
# chunk invariance
for ch in (1,2,5):
    oc=tt([f'v {b"".join(t).hex() or "00"} {R} {C} {ch} d' for R,C,t in cases]); bad=[i for i in range(n) if oc[i]!=ob[i]]
    print('chunk',ch,'cases',n,'diff',len(bad)); 
    for i in bad[:2]: print('  CHUNK',cases[i],'\n   ',ob[i][:300],'\n   ',oc[i][:300])
if len(ov)!=n+1: print("REF",r_[0],len(ov),cases[len(ov)-1])
bad=[i for i in range(min(n,len(ov)-1)) if ob[i]!='DIED' and cmpc(*cases[i],ob[i],ov[i])]
print('vs ref cases',n,'diff',len(bad))
def mini(i):
    R,C,t=cases[i]; t=list(t); ch=True
    while ch and time.time()-T<float(os.environ.get('MT','40')):
        ch=False
        cand=[t[:j]+t[j+1:] for j in range(1,len(t))]+[t[:j]+[t[j][:len(t[j])//2]]+t[j+1:] for j in range(len(t)) if t[j].isalpha() and len(t[j])>1]+[t[:j]+[t[j][:-1]]+t[j+1:] for j in range(len(t)) if t[j].isalpha() and len(t[j])>1]
        cand=[(R,C,x) for x in cand]+([(R-1,C,t)] if R>1 else [])+([(R,C-1,t)] if C>1 else [])
        if not cand: break
        b,v=run(cand)
        for k,x in enumerate(cand):
            if b[k]!='DIED' and cmpc(*x,b[k],v[k]): R,C,t=x; ch=True; break
    b,v=run([(R,C,t)]); return R,C,t,cmpc(R,C,t,b[0],v[0])
seen={}
import time; T=time.time()
for i in bad:
    if time.time()-T>float(os.environ.get('MT','40')): break
    R,C,t,d=mini(i); key=re.sub(rb'\d+',b'N',b''.join(t)); key=re.sub(rb'[a-zD ]+$',b'x',key)
    seen.setdefault(key,[]).append((R,C,t,d))
for k,v in sorted(seen.items(),key=lambda z:-len(z[1]))[:40]:
    R,C,t,d=v[0]; print(len(v),R,C,b''.join(t),d[:3])
