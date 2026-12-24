import random,subprocess,sys,io,time
import numpy as np, resvg_py, cairosvg
from PIL import Image
L='/home/a3090/blood-r13/lanes/verifyb1'; R=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
def bl(b,d):
    p=subprocess.run([f'{L}/{b}/pr_vsvg'],input=d.encode(),capture_output=True,timeout=30).stdout
    h,_,px=p.partition(b'\n')
    if h==b'ERR' or p==b'': return None
    w,hh=map(int,h.split()); return prem(np.frombuffer(px,np.uint8).reshape(hh,w,4).copy())
def prem(a):
    a=a.astype(int); a[...,:3]=(a[...,:3]*a[...,3:]+127)//255; return a
def png(x): return prem(np.array(Image.open(io.BytesIO(x)).convert('RGBA')))
def rs(d):
    try: return png(bytes(resvg_py.svg_to_bytes(svg_string=d)))
    except Exception: return None
def ca(d):
    try: return png(cairosvg.svg2png(bytestring=d.encode()))
    except Exception: return None
def diff(a,b):
    if a is None or b is None or a.shape!=b.shape: return 9999
    return int((np.abs(a-b).max(axis=2)>48).sum())
H='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
c=lambda:R.choice(['red','blue','lime','#808','orange'])
n=lambda a,b:R.randrange(a,b)
def shape(p):
    k=n(0,4)
    if k==0: return f'<rect x="{n(-20,60)}" y="{n(-20,60)}" width="{n(5,90)}" height="{n(5,90)}" {p}/>'
    if k==1: return f'<circle cx="{n(0,100)}" cy="{n(0,100)}" r="{n(5,60)}" {p}/>'
    if k==2: return f'<path d="M{n(0,100)} {n(0,100)}C{n(-50,150)} {n(-50,150)} {n(-50,150)} {n(-50,150)} {n(0,100)} {n(0,100)}Q{n(-50,150)} {n(-50,150)} {n(0,100)} {n(0,100)}z" {p}/>'
    return f'<rect width="{n(10,101)}%" height="{n(10,101)}%" {p}/>'
def stops(): return ''.join(f'<stop offset="{o}" stop-color="{c()}"/>' for o in sorted(R.random().__round__(2) for _ in range(n(2,4))))
def nested():
    a=f'x="{n(0,50)}" y="{n(0,50)}" width="{n(10,60)}" height="{n(10,60)}"'
    vb=R.choice(['',f' viewBox="{n(-5,10)} {n(-5,10)} {n(10,120)} {n(10,120)}"'])
    if vb and R.random()<.5: vb+=f' preserveAspectRatio="{R.choice(["none","xMinYMin meet","xMaxYMid slice","xMidYMax meet"])}"'
    if R.random()<.2: vb+=' overflow="visible"'
    t=R.choice(['','','transform="scale(.7)"','transform="translate(9 5)"','opacity=".5"'])
    body=''.join(shape(f'fill="{c()}"') for _ in range(2))
    k=n(0,3)
    if k==0: return f'<g {t}><svg {a}{vb}>{body}</svg></g>'
    if k==1: return f'<defs><svg id="s"{vb}>{body}</svg></defs><use href="#s" {a} {t}/>'
    return f'<symbol id="s"{vb}>{body}</symbol><use href="#s" {a} {t}/>'
def uso(): return f'<linearGradient id="g" gradientUnits="userSpaceOnUse" {R.choice(["","y2=%d"%0 and "", "x1=\"10\"", "y1=\"5\" y2=\"60\"","x1=\"20%\"","spreadMethod=\"reflect\"","gradientTransform=\"rotate(20)\""])}>{stops()}</linearGradient>{shape("fill=\"url(#g)\"")}'
def obb(): return f'<linearGradient id="g" x2="{R.random():.2f}" y2="{R.random():.2f}">{stops()}</linearGradient>{shape("fill=\"url(#g)\" stroke=\"url(#g)\" stroke-width=\"4\"")}'
def zb(): return f'<linearGradient id="g">{stops()}</linearGradient><path d="M5 {n(5,95)}H{n(20,95)}" stroke="url(#g)" stroke-width="{n(1,30)}"/><path d="M{n(5,95)} 5V{n(20,95)}" stroke="url(#g)" stroke-width="{n(1,30)}"/>'
def stk(): return f'<path d="M{n(10,90)} {n(10,90)}C{n(-20,120)} {n(-20,120)} {n(-20,120)} {n(-20,120)} {n(10,90)} {n(10,90)}{R.choice(["","z","L50 50","S10 10 80 30","Q20 90 60 60z"])}" fill="none" stroke="{c()}" stroke-width="{n(1,34)}" stroke-linejoin="{R.choice(["miter","bevel","round"])}" stroke-linecap="{R.choice(["butt","round","square"])}"/>'
def sty():
    d=[f'fill:{c()}','fill:red !important','/* x */fill:blue',f'stroke:{c()}/*;*/','stroke-width:6','stroke-width: 9 !important ','fill/**/:lime','opacity:.5','/*a:b*/',';']
    return shape('style="'+';'.join(R.choice(d) for _ in range(n(1,5)))+'"')
def ccol():
    w=lambda:R.choice(['',f'color="{c()}"',f'style="color:{c()}"'])
    return f'<g {w()}><linearGradient id="g" {w()}><stop stop-color="currentColor" {w()}/><stop offset="1" style="stop-color:currentColor" {w()}/></linearGradient></g><g {w()}>{shape("fill=\"url(#g)\"")}</g>'
G=dict(nested=nested,uso=uso,obb=obb,zerobox=zb,stroke=stk,style=sty,ccol=ccol)
if len(sys.argv)>3: G={k:G[k] for k in sys.argv[3].split(',')}
for name,g in G.items():
    st=dict(n=0,base=0,new=0,worse=0,worse_both=0); ex=[]
    for _ in range(N):
        d=H+g()+'</svg>'
        r=rs(d); b=bl('base',d); w=bl('new',d)
        if r is None: continue
        st['n']+=1; db,dn=diff(b,r),diff(w,r)
        st['base']+=db>30; st['new']+=dn>30
        if dn>30:
            x=ca(d); cb,cn=diff(b,x),diff(w,x)
            if db<=30: st['worse']+=1; st['worse_both']+=cb<=30 and cn>30
            ex.append((db>30, len(d), dn, db, 'cairo new/base',cn,cb, d[len(H):-6]))
    print(name,st); ex.sort()
    for e in ex[:5]: print('   ',e)
