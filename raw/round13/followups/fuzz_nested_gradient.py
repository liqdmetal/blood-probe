import random,subprocess,io,sys
import numpy as np
from PIL import Image
import resvg_py,cairosvg
def ref(b):
    a=np.asarray(Image.open(io.BytesIO(b)).convert('RGBA')).astype(int);return a[...,:3]*a[...,3:]//255
AT=[(15,15),(21,40),(40,40),(58,40),(50,50)]
def bl(b,s):
    o=subprocess.run(['./'+b],input=s.encode(),capture_output=True).stdout.decode().split();r=[]
    for t in o:
        v=list(map(int,t.split('=')[1].split(',')));r.append([c*v[3]//255 for c in v[:3]])
    return r
def gen(R):
    c=lambda:random.choice(['red','blue','lime','black','white','orange'])
    def co(n):
        v=R.choice([None,'0%','25%','50%','100%','0','3','10','40']);return '' if v is None else f' {n}="{v}"'
    u=lambda:R.choice([' gradientUnits="userSpaceOnUse"']*3+['',' gradientUnits="objectBoundingBox"'])
    st=f'<stop stop-color="{R.choice(["red","blue","black"])}"/><stop offset="1" stop-color="{R.choice(["white","lime","orange"])}"/>'
    g=lambda i,h,s:f'<linearGradient id="{i}"{u()}{co("x1")}{co("y1")}{co("x2")}{co("y2")}{h}>{s}</linearGradient>'
    defs=g('g','',st) if R.random()<.5 else g('t','',st)+g('g',' href="#t"','')
    vb=R.choice(['',' viewBox="0 0 10 10"',' viewBox="0 0 80 40"',' viewBox="0 0 10 20" preserveAspectRatio="none"'])
    body='<rect width="100%" height="100%" fill="url(#g)"/>'
    k=R.random()
    if len(sys.argv)>3: k=.1 if k<.6 else .9
    if k<.5: b=f'<svg x="10" y="10" width="60" height="60"{vb}>{body}</svg>'
    elif k<.8: b=f'<symbol id="s"{vb}>{body}</symbol><use href="#s" x="10" y="10" width="60" height="60"/>'
    else: b=f'<svg x="5" y="5" width="80" height="80"{vb}><svg width="70%" height="70%">{body}</svg></svg>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'+(defs+b)+'</svg>'
R=random.Random(int(sys.argv[1]));N=int(sys.argv[2]);bins=['sXN','sFix'];cnt={b:0 for b in bins};worse=worse2=0;ex=[];cf=0
for i in range(N):
    s=gen(R);r=ref(bytes(resvg_py.svg_to_bytes(svg_string=s)));c=ref(cairosvg.svg2png(bytestring=s.encode()));d={}
    for b in bins:
        o=bl(b,s);d[b]=[max(max(abs(o[k][q]-A[y][x][q]) for q in range(3)) for k,(x,y) in enumerate(AT)) for A in (r,c)]
        cnt[b]+=d[b][0]>6
    if d['sFix'][0]>6:
        cf+= d['sFix'][1]<=6; ex.append((d,s))
    if d['sFix'][0]>6 and d['sXN'][0]<=6: worse+=1
    if d['sFix'][0]>6 and d['sFix'][1]>6 and min(d['sXN'])<=6: worse2+=1; print('WORSE',d,s[70:])
print('seed',sys.argv[1],'n',N,'differ from resvg',cnt,'worse',worse,'worse vs both',worse2,'leftover where cairo agrees',cf)
for d,s in sorted(ex,key=lambda e:len(e[1]))[:4]: print(d,s[70:])
