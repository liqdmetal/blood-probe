import sys,random,io,collections,struct
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
from mkit import *
import numpy as np, resvg_py
from PIL import Image
R=random.Random(int(sys.argv[1]));N=int(sys.argv[2])
def num(lo=-10,hi=110):
    v=R.uniform(lo,hi);f=R.randrange(5)
    return [('%.2f'%v),('%d'%v),('%.1f'%v).replace('0.','.') if abs(v)<1 else '%.1f'%v,'%.3e'%v,'%g'%round(v)][f]
def col():
    return R.choice(['#%03x'%R.randrange(4096),'#%06x'%R.randrange(1<<24),'rgb(%d,%d,%d)'%tuple(R.randrange(256) for _ in range(3)),'rgb(%d%%, %d%%, %d%%)'%tuple(R.randrange(101) for _ in range(3)),'red','teal','DarkOliveGreen','currentColor','none' if R.random()<.3 else 'blue','rgba(10,200,30,%.2f)'%R.random()])
def path():
    s='M'+num()+R.choice([' ',','])+num();pts=1
    for _ in range(R.randint(1,6)):
        c=R.choice('LlHhVvCcSsQqTtAaZzLlMm')
        rel=c.islower();n=lambda:num(-40,40) if rel else num()
        k={'l':2,'h':1,'v':1,'c':6,'s':4,'q':4,'t':2,'z':0,'m':2}
        if c in'Aa':
            s+=c
            for _ in range(R.choice([1,1,2])):
                s+=' %s %s %s %d%s%d%s%s %s'%(num(0,60),num(0,60),num(-180,180),R.randint(0,1),R.choice([',',' ','']),R.randint(0,1),R.choice([' ',',']),n(),n())
        else:
            s+=c;q=k[c.lower()]*R.choice([1,1,2])
            s+=R.choice([' ',',']).join(n() for _ in range(q))
            if q and R.random()<.3:s=s.replace(' -','-')
    return s
def tf():
    o=[]
    for _ in range(R.choice([1,1,2])):
        o.append(R.choice(['translate(%s,%s)'%(num(-20,20),num(-20,20)),'translate(%s)'%num(-20,20),'scale(%.2f)'%R.uniform(.3,2),'scale(%.2f %.2f)'%(R.uniform(-1.5,2),R.uniform(.3,2)),'rotate(%s)'%num(-180,180),'rotate(%s %s %s)'%(num(-180,180),num(),num()),'skewX(%s)'%num(-40,40),'skewY(%s)'%num(-40,40),'matrix(%.2f,%.2f,%.2f,%.2f,%s,%s)'%(R.uniform(.5,1.5),R.uniform(-.5,.5),R.uniform(-.5,.5),R.uniform(.5,1.5),num(-20,20),num(-20,20))]))
    return R.choice([' ',',','']).join(o)
ids=[]
def attrs(st=True):
    d={}
    d['fill']='url(#%s)'%R.choice(ids) if ids and R.random()<.35 else col()
    if R.random()<.45:
        d['stroke']='url(#%s)'%R.choice(ids) if ids and R.random()<.2 else col()
        d['stroke-width']=R.choice(['%.1f'%R.uniform(.3,15),'%.1fpx'%R.uniform(1,9),'%d%%'%R.randint(1,9)])
        if R.random()<.5:d['stroke-linecap']=R.choice(['butt','round','square'])
        if R.random()<.5:d['stroke-linejoin']=R.choice(['miter','round','bevel'])
        if R.random()<.3:d['stroke-miterlimit']=R.choice(['1','2','10'])
        if R.random()<.3:d['stroke-opacity']=R.choice(['.5','.4'])
    if R.random()<.3:d['fill-rule']=R.choice(['evenodd','nonzero'])
    if R.random()<.25:d['fill-opacity']=R.choice(['.3','.7'])
    if R.random()<.25:d['opacity']=R.choice(['.3','0.7','.5'])
    if R.random()<.07:d['visibility']=R.choice(['hidden','visible','collapse'])
    if R.random()<.04:d['display']=R.choice(['none','inline'])
    a='';sty=''
    for k,v in d.items():
        if R.random()<.3:sty+=k+R.choice([':',': '])+v+R.choice([';','; '])
        else:a+=' %s="%s"'%(k,v)
    if sty:a+=' style="%s"'%sty
    if R.random()<.35:a+=' transform="%s"'%tf()
    return a
def shape():
    k=R.randrange(8)
    if k<=2:return '<path d="%s"%s/>'%(path(),attrs())
    if k==3:
        e=''
        if R.random()<.5:e+=' rx="%s"'%num(0,30)
        if R.random()<.3:e+=' ry="%s"'%num(0,30)
        w=R.choice([num(5,80),'.4']);return '<rect x="%s" y="%s" width="%s" height="%s"%s%s/>'%(num(),R.choice([num(),'20%']),w,num(5,80),e,attrs())
    if k==4:return '<circle cx="%s" cy="%s" r="%s"%s/>'%(num(),num(),R.choice([num(1,50),'25%']),attrs())
    if k==5:return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s"%s/>'%(num(),num(),num(1,50),num(1,50),attrs())
    if k==6:return '<%s points="%s"%s/>'%(R.choice(['polygon','polyline']),R.choice([' ',', ']).join(num()+','+num() for _ in range(R.randint(2,7))),attrs())
    return '<line x1="%s" y1="%s" x2="%s" y2="%s"%s/>'%(num(),num(),num(),num(),attrs())
def grad(i):
    a=''
    if R.random()<.5:a+=' gradientUnits="%s"'%R.choice(['userSpaceOnUse','objectBoundingBox'])
    us='userSpace' in a
    for k in('x1','y1','x2','y2'):
        if R.random()<.7:a+=' %s="%s"'%(k,num(0,100) if us else R.choice(['%d%%'%R.randint(0,100),'%.2f'%R.random()]))
    if R.random()<.4:a+=' spreadMethod="%s"'%R.choice(['pad','reflect','repeat'])
    if R.random()<.2:a+=' gradientTransform="rotate(%d)"'%R.randint(-90,90)
    if ids and R.random()<.25:a+=' %s="#%s"'%(R.choice(['href','xlink:href']),R.choice(ids))
    s='';o=0
    for _ in range(R.randint(1 if 'href' not in a else 0,4)):
        o=R.uniform(o,1) if R.random()<.9 else R.random()
        s+='<stop offset="%s" stop-color="%s"%s/>'%(R.choice(['%.2f'%o,'%d%%'%(o*100)]),R.choice(['red','#0f0','rgb(0,0,255)','white','#123456']),R.choice(['',' stop-opacity=".4"']))
    return '<linearGradient id="%s"%s>%s</linearGradient>'%(i,a,s)
def gen(simple=None):
    ids.clear()
    W=R.randint(20,120);H=R.randint(20,120);a=''
    r=R.random()
    if r<.5:a=' width="%d" height="%d"'%(W,H)
    if r>.3:
        a+=' viewBox="%s %s %d %d"'%(R.choice(['0','-10','5.5']),R.choice(['0','10']),R.randint(20,150),R.randint(20,150))
        if R.random()<.4:a+=' preserveAspectRatio="%s"'%R.choice(['none','xMinYMin','xMaxYMid slice','xMidYMax meet','xMidYMid slice'])
    d=''
    for i in range(R.choice([0,1,2])):
        d+=grad('g%d'%i);ids.append('g%d'%i)
    b='';ul=[]
    for i in range(R.randint(1,3) if simple is None else simple):
        m=R.random()
        if m<.65:b+=shape()
        elif m<.85:b+='<g%s>%s%s</g>'%(attrs(),shape(),shape() if R.random()<.5 else '')
        elif m<1:
            u='u%d'%i;d+=shape().replace('/>',' id="%s"/>'%u);b+='<use %s="#%s" x="%s" y="%s"%s/>'%(R.choice(['href','xlink:href']),u,num(-20,20),num(-20,20),attrs())
        else:
            u='s%d'%i;d+='<symbol id="%s" viewBox="0 0 100 100">%s</symbol>'%(u,shape());b+='<use href="#%s" x="%s" y="%s" width="%d" height="%d"/>'%(u,num(0,20),num(0,20),R.randint(20,80),R.randint(20,80))
    return '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"%s>%s%s</svg>'%(a,'<defs>%s</defs>'%d if d else '',b)
def ref(s):return np.array(Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_string=s,skip_system_fonts=True))).convert('RGBA'))
def pm(a):
    a=a.astype(float);a[...,:3]*=a[...,3:]/255;return a
def score(r,e):
    if r[0]:return 1e9,'err '+r[1].decode(errors='replace')
    w,h,p=img(r[1])
    if (h,w)!=e.shape[:2]:return 1e8,f'size {w}x{h} vs {e.shape[1]}x{e.shape[0]}'
    d=np.abs(pm(np.frombuffer(p,np.uint8).reshape(h,w,4))-pm(e)).max(-1)
    # tolerate AA: erode: count px whose 2x2 block all differ
    b=d>40
    k=b[:-1,:-1]&b[1:,:-1]&b[:-1,1:]&b[1:,1:] if min(b.shape)>1 else b
    return int(k.sum()),f'n40={int(b.sum())} max={d.max():.0f}'
if __name__=='__main__':
    cs=[];
    while len(cs)<N:
        s=gen(int(sys.argv[3]) if len(sys.argv)>3 else None)
        try:cs.append((s,ref(s)))
        except Exception as x:pass
    rs=run([rec(40,s.encode()) for s,e in cs],50);bad=[]
    for (s,e),r in zip(cs,rs):
        k,m=score(r,e)
        if k>3 or r[0]:bad.append((k,m,s))
    bad.sort(key=lambda t:len(t[2]))
    print('svg',N,'bad',len(bad))
    for k,m,s in bad[:int(sys.argv[4]) if len(sys.argv)>4 else 25]:print(k,m,s)
