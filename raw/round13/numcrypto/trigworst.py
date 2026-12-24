import struct,subprocess,math
from mpmath import mp,mpf,sin,cos,tan,pi,floor,nint
mp.prec=1400
P=pi/2;X=set()
fb=lambda x:struct.unpack("<Q",struct.pack("<d",x))[0];bf=lambda u:struct.unpack("<d",struct.pack("<Q",u))[0]
for e in range(-60,971):
    # convergents of (2^e)/(pi/2): m*a - k ~ 0
    a=mpf(2)**e/P;x=a;h0,h1=0,1;k0,k1=1,0;c=[]
    for _ in range(120):
        q=int(floor(x));h0,h1=h1,q*h1+h0;k0,k1=k1,q*k1+k0
        if k1>=2**53:break
        c.append(k1);f=x-q
        if f==0:break
        x=1/f
    for m in c[-6:]:
        for t in(1,2,3,5):
            if 0<m*t<2**53:X.add(m*t*2.0**e if e>=0 else math.ldexp(m*t,e))
X=[x for x in X if 1e-3<x<1.7e308];X+=[-x for x in X[:500]]
print(len(X))
for op,nm,f,lim in((0,"sin",sin,2),(1,"cos",cos,2),(2,"tan",tan,1)):
    b=struct.pack("<QQ",op,64)+b"".join(struct.pack("<ddd",x,0,0) for x in X)
    o=subprocess.run(["./pr_math"],input=b,capture_output=True).stdout;w=(0,);ov=0
    for i,x in enumerate(X):
        g=struct.unpack("<d",o[i*8:i*8+8])[0];r=f(mpf(x));u=math.ulp(float(r));er=float(abs(mpf(g)-r)/u);w=max(w,(er,x.hex(),g,float(r)));ov+=er>lim
    print(nm,w,ov)
# doc-bound inputs f32
import numpy as np
for op,nm,f,h in((1,"cos",cos,0x401739c6),(1,"cos",cos,0x5b0807a8),(1,"cos",cos,0x4c518dfa),(0,"sin",sin,0x47699f50),(0,"sin",sin,0x6b837bef),(0,"sin",sin,0x4028cfd7)):
    o=subprocess.run(["./pr_math"],input=struct.pack("<QQQQQ",op,32,h,0,0),capture_output=True).stdout
    g=np.uint32(struct.unpack("<Q",o)[0]).view(np.float32);x=float(np.uint32(h).view(np.float32));r=f(mpf(x));print(nm,hex(h),x,"got",g,hex(int(g.view(np.uint32))),"exact",mp.nstr(r,12),"err ulp",float(abs(mpf(float(g))-r)/float(np.spacing(np.abs(np.float32(float(r)))))))
