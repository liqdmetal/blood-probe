"""svgcmp.py SEED N OLDBIN NEWBIN [only-category]: random docs vs resvg"""
import sys,random,io,re,collections
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
import mkit,resvg_py,numpy as np
from mkit import *
from PIL import Image
R=random.Random(int(sys.argv[1]));N=int(sys.argv[2]);OLD,NEW=sys.argv[3:5]
ONLY=sys.argv[5] if len(sys.argv)>5 else None
c=lambda:R.choice(['#ff0000','#00ff00','#0000ff','#000000','#ffaa00','#8800ff'])
n=lambda a,b:str(R.randint(a,b))
def shape(paint=None,big=False):
    p=paint or c(); r=R.random(); lo,hi=(-30,90) if big else (5,55)
    if r<.4: return f'<rect x="{n(lo,hi)}" y="{n(lo,hi)}" width="{n(10,60)}" height="{n(10,60)}" fill="{p}"/>'
    if r<.6: return f'<circle cx="{n(lo,hi)}" cy="{n(lo,hi)}" r="{n(8,30)}" fill="{p}"/>'
    if r<.8: return f'<path d="M{n(0,90)} {n(0,90)}Q{n(-40,140)} {n(-40,140)} {n(0,90)} {n(0,90)}T{n(0,90)} {n(0,90)}z" fill="{p}"/>'
    return f'<rect x="10%" y="20%" width="{n(20,80)}%" height="{n(20,80)}%" fill="{p}"/>'
def pos():
    s=''
    if R.random()<.8: s+=f' x="{n(-10,50)}" y="{n(-10,50)}"'
    if R.random()<.8: s+=f' width="{n(10,70)}" height="{n(10,70)}"'
    return s
def vb(): 
    s=''
    if R.random()<.7: s=f' viewBox="{n(-5,5)} {n(-5,5)} {n(10,99)} {n(10,99)}"'
    if R.random()<.4: s+=f' preserveAspectRatio="{R.choice(["none","xMinYMin","xMaxYMid slice","xMidYMax meet"])}"'
    if R.random()<.2: s+=f' overflow="{R.choice(["visible","hidden","auto","scroll"])}"'
    return s
def nested(d=0): 
    b=''.join(nested(d+1) if d<2 and R.random()<.25 else shape(big=True) for _ in range(R.randint(1,3)))
    a=pos(); s=f'<svg{a or " x=\"0\""}{vb()}>{b}</svg>'
    if R.random()<.2: s=f'<g opacity="0.5">{s}</g>'
    if R.random()<.2: s=f'<g transform="translate({n(0,20)} {n(0,20)}) scale({R.choice(["0.5","1","2"])})">{s}</g>'
    return s
def usesym():
    return f'<symbol id="s"{vb()}>{shape(big=True)}{shape(big=True)}</symbol><use href="#s"{pos()}/>'
def usesvg(): return f'<defs><svg id="s"{pos()}{vb()}>{shape(big=True)}{shape(big=True)}</svg></defs><use href="#s"{pos()}/>'
def stops(cc=False):
    k=R.choice([1,2,2,2,3]); o=''
    for i in range(k):
        col='currentColor' if cc and R.random()<.7 else c()
        at=f' color="{c()}"' if cc and R.random()<.3 else ''
        st=f' stop-color="{col}"' if R.random()<.6 else f' style="stop-color:{col}{";color:"+c() if cc and R.random()<.3 else ""}"'
        o+=f'<stop offset="{i/(max(k-1,1))}"{st}{at}/>'
    return o
def coords(user):
    s=''
    for a in('x1','y1','x2','y2'):
        if R.random()<.45: s+=f' {a}="{R.choice([n(0,100),n(0,100)+"%"]) if user else R.choice(["0","1","0.3","60%"])}"'
    return s
def grad(kind):
    user=kind=='x2' or (kind=='gmix' and R.random()<.4)
    s=f'<linearGradient id="g"{" gradientUnits=\"userSpaceOnUse\"" if user else ""}{coords(user)}>{stops()}</linearGradient>'
    if kind=='zero': return s+f'<path d="M{n(5,30)} 30H{n(40,95)}" stroke="url(#g)" stroke-width="{n(5,20)}"/>'
    if kind=='x2' and R.random()<.4: s=s.replace('id="g"','id="h"')+'<linearGradient id="g" href="#h"/>'
    return s+shape('url(#g)',big=True)
def cur():
    s=f'<linearGradient id="g"{f" color=\"{c()}\"" if R.random()<.3 else ""}>{stops(True)}</linearGradient>'
    if R.random()<.6: s=f'<g color="{c()}">{s}</g>'
    if R.random()<.3: s=f'<g style="color:{c()}">{s}</g>'
    return s+shape('url(#g)')
def stroke(): return f'<path d="M{n(10,90)} {n(10,90)}C{n(-20,120)} {n(-20,120)} {n(-20,120)} {n(-20,120)} {n(10,90)} {n(10,90)}'+(f'L{n(10,90)} {n(10,90)}' if R.random()<.5 else '')+R.choice(['','','z'])+f'" fill="none" stroke="{c()}" stroke-width="{n(2,18)}" stroke-linejoin="{R.choice(["miter","round","bevel"])}"/>'
def sty():
    d=[]
    for _ in range(R.randint(1,4)):
        v=R.choice(['fill:'+c(),'stroke:'+c(),'stroke-width:'+n(1,9)])
        k,x=v.split(':'); g=lambda:R.choice(['','','',' ','/* c;: */',' /**/ '])
        d.append(g()+k+g()+':'+g()+x+g()+R.choice(['','','!important',' ! important','!/**/IMPORTANT'])+g())
    return f'<rect x="20" y="20" width="50" height="50" style="{";".join(d)}{R.choice(["",";"])}"/>'
G={'nested':nested,'usesym':usesym,'usesvg':usesvg,'x2':lambda:grad('x2'),'gmix':lambda:grad('gmix'),'zero':lambda:grad('zero'),'current':cur,'stroke':stroke,'style':sty}
docs=[]
for i in range(N):
    k=ONLY or R.choice(list(G)); docs.append((k,'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'+G[k]()+'</svg>'))
def rend(b):
    mkit.BIN=b; return [np.frombuffer(img(r[1])[2],np.uint8).reshape(100,100,4) if r[0]!=255 and len(r[1])>40000 else None for r in run([rec(40,d.encode()) for _,d in docs])]
o,w=rend(OLD),rend(NEW); st=collections.defaultdict(lambda:[0,0,0,0]); ex=[]
def bad(a,e):
    if a is None: return 9999
    pa=a.astype(int).copy(); pe=e.astype(int).copy()
    for q in(pa,pe): q[...,:3]=q[...,:3]*q[...,3:]//255
    return int((np.abs(pa-pe).max(2)>90).sum())
for (k,d),a,b in zip(docs,o,w):
    try: e=np.array(Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_string=d))).convert('RGBA'))
    except Exception: continue
    x,y=bad(a,e),bad(b,e); T=30; s=st[k]; s[0]+=1; s[1]+=x>T; s[2]+=y>T; s[3]+=x<=T<y
    if y>T: ex.append((k,len(d),y,x,d))
print('category docs old_bad new_bad regressions')
for k in sorted(st): print(k,*st[k])
seen=collections.Counter()
for e in sorted(ex): 
    if seen[e[0]]<3: seen[e[0]]+=1; print(e)
