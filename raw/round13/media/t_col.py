import sys,random,struct,math,collections
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
from mkit import *
from coloraide import Color
import numpy as np
R=random.Random(int(sys.argv[1]));N=int(sys.argv[2])
f3=lambda v:struct.pack('<3f',*v)
def cmpf(name,rs,ex,tol,ins):
    bad=0;mx=0
    for r,e,i in zip(rs,ex,ins):
        g=struct.unpack('<3f',r[1]);d=max(abs(a-b)/max(1e-6,1e-3+abs(b)) for a,b in zip(g,e));mx=max(mx,d)
        if d>tol:
            bad+=1
            if bad<3:print(name,i,g,e)
    print(name,len(rs),'bad',bad,'maxrel %.2e'%mx)
SP={1:'srgb-linear',2:'display-p3-linear',3:'rec2020-linear',4:'aces2065-1',5:'acescg'}
V=[[R.uniform(-.2,1.5) for _ in range(3)] for _ in range(N)]
for a in SP:
    for b in SP:
        if a==b:continue
        try:ex=[Color(SP[a],v).convert(SP[b])[:3] for v in V[:N//10]]
        except Exception as x:print(SP[a],SP[b],repr(x)[:100]);continue
        cmpf(SP[a]+'->'+SP[b],run([rec(54,f3(v),a,b) for v in V[:N//10]]),ex,2e-3,V)
def srgb_e(x):s=math.copysign(1,x);x=abs(x);return s*(12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055)
def r709(x):s=math.copysign(1,x);x=abs(x);b=.018053968510807;a=1.09929682680944;return s*(4.5*x if x<b else a*x**.45-(a-1))
def pq(x):
    m1=2610/16384;m2=2523/32;c1=3424/4096;c2=2413/128;c3=2392/128;s=math.copysign(1,x);y=abs(x)**m1;return s*((c1+c2*y)/(1+c3*y))**m2
def hlg(x):s=math.copysign(1,x);x=abs(x);a=.17883277;b=1-4*a;c=.5-a*math.log(4*a);return s*(math.sqrt(3*x) if x<=1/12 else a*math.log(12*x-b)+c)
fn={1:srgb_e,2:r709,3:lambda x:math.copysign(abs(x)**(1/2.2),x),4:lambda x:math.copysign(abs(x)**(1/2.4),x),5:pq,6:hlg}
for t,f in fn.items():
    e=[[f(struct.unpack('<f',struct.pack('<f',x))[0]) for x in v] for v in V]
    r=run([rec(55,f3(v),t) for v in V]);cmpf('enc%d'%t,r,e,1e-3,V)
    r=run([rec(56,q[1],t) for q in r]);cmpf('dec%d'%t,r,V,1e-3,V)
# css
st=collections.Counter()
def css(o,t,e,tol=0):
    r=run([rec(o,x.encode()) for x in t],2000);b=0
    for x,y,q in zip(t,e,r):
        g=None if q[0] else struct.unpack('<I',q[1])[0]
        if (g is None)!=(y is None) or g is not None and max(abs(((g>>s)&255)-((y>>s)&255)) for s in(0,8,16,24))>tol:
            b+=1
            if b<8:print('CSS',x,g and hex(g),y and hex(y))
    print('css op',o,len(t),'bad',b)
rd=lambda v:int(math.floor(v+.5))
T=[];E=[]
for _ in range(N*3):
    L,C,H=R.choice([R.random(),0,1,R.uniform(0,1)]),R.choice([0,R.uniform(0,.4)]),R.uniform(-400,800)
    ls=R.choice(['%.4f'%L,'%.2f%%'%(L*100)]);cs_=R.choice(['%.4f'%C,'%.2f%%'%(C/.4*100)]);hs=R.choice(['%.2f'%H,'%.2fdeg'%H]);A=R.random();as_=R.choice(['',' / %.3f'%A,'/%d%%'%(A*100)])
    x='oklch(%s %s %s%s)'%(ls,cs_,hs,as_)
    l=float(ls[:-1])/100 if '%' in ls else float(ls);c=float(cs_[:-1])*.004 if '%' in cs_ else float(cs_);h=math.radians(float(hs.replace('deg','')))
    a,b=c*math.cos(h),c*math.sin(h);p=l+.3963377774*a+.2158037573*b;m=l-.1055613458*a-.0638541728*b;s=l-.0894841775*a-1.291485548*b;p,m,s=p**3,m**3,s**3
    rgb=(4.0767416621*p-3.3077115913*m+.2309699292*s,-1.2684380046*p+2.6097574011*m-.3413193965*s,-.0041960863*p-.7034186147*m+1.707614701*s)
    v=[rd(min(1,max(0,srgb_e(q)))*255) for q in rgb];al=1 if not as_ else float(as_.strip(' /%'))/(100 if '%' in as_ else 1)
    v.append(rd(al*255));T.append(x);E.append(v[0]<<24|v[1]<<16|v[2]<<8|v[3])
css(52,T,E,1)
# cube luts
bad=0;cs=[];ex=[];bad2=0
for _ in range(300):
    n=R.choice([2,3,5,9]);d0=[R.choice([0,0,-.5,R.uniform(-1,.2)]) for _ in range(3)];d1=[R.choice([1,1,2.0]) for _ in range(3)]
    L=np.array([[R.random() for _ in range(3)] for _ in range(n**3)]).round(6).reshape(n,n,n,3)
    s='TITLE "a # b"\n# c\nLUT_3D_SIZE %d\nDOMAIN_MIN %s\nDOMAIN_MAX %s\n'%(n,' '.join('%.4f'%x for x in d0),' '.join('%.4f'%x for x in d1))+'\n'.join('%.6f %.6f %.6f'%tuple(L[b,g,r]) for b in range(n) for g in range(n) for r in range(n))+'\n'
    d0=[float('%.4f'%x) for x in d0];v=[R.uniform(-.7,2.2) for _ in range(3)];m=R.randrange(2)
    q=[min(1,max(0,(x-a)/(b-a)))*(n-1) for x,a,b in zip(v,d0,d1)];i=[min(int(x),n-2) for x in q];f=[x-k for x,k in zip(q,i)]
    P=lambda a,b,c:L[i[2]+c,i[1]+b,i[0]+a]
    if m==0:e=sum(P(a,b,c)*((f[0] if a else 1-f[0])*(f[1] if b else 1-f[1])*(f[2] if c else 1-f[2])) for a in(0,1) for b in(0,1) for c in(0,1))
    else:
        o=sorted(range(3),key=lambda k:-f[k]);p=[0,0,0];e=P(0,0,0)*(1-f[o[0]])
        for k in range(3):p[o[k]]=1;e=e+P(*p)*(f[o[k]]-(f[o[k+1]] if k<2 else 0))
    cs.append(rec(57,f3(v)+s.encode(),m));ex.append(list(e))
rs=run(cs);print('cube rej',sum(r[0]!=0 for r in rs));cmpf('cube',[r for r in rs if not r[0]],[e for r,e in zip(rs,ex) if not r[0]],1e-3,[0]*300)
