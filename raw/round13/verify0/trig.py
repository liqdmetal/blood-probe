import subprocess,numpy as np,sys
import importlib.util
ok=importlib.util.find_spec('mpmath')
def run(bits):
    p=subprocess.run(['/home/a3090/blood-r13/lanes/verify0/pr_v0trig'],input=b''.join(b'%08x\n'%b for b in bits.tolist()),capture_output=True)
    a=np.array(p.stdout.split(),dtype=np.uint32).reshape(-1,2)
    return a.view(np.float32)
def ulp(got,ex):
    m,e=np.frexp(np.abs(ex)); return np.abs(got.astype(np.float64)-ex)/np.ldexp(1.0,e-24)
def rng(lo,hi,n=None):
    a=int(np.float32(lo).view(np.uint32));b=int(np.float32(hi).view(np.uint32))
    return np.arange(a,b,dtype=np.uint32) if n is None else np.random.default_rng(5).integers(a,b,n,dtype=np.uint32)
if ok:
    import mpmath; mpmath.mp.prec=600
    for h in (0x401739c6,0x5b0807a8,0x47699f50):
        x=float(np.uint32(h).view(np.float32)); r=run(np.array([h],dtype=np.uint32))[0]
        for n,f,g in(('sin',mpmath.sin,r[0]),('cos',mpmath.cos,r[1])):
            e=f(mpmath.mpf(x)); print(hex(h),x,n,g,mpmath.nstr(e,14),'ulp',float(abs(mpmath.mpf(float(g))-e)/mpmath.mpf(2)**(mpmath.frexp(abs(e))[1]-24)))
for lo,hi,n in((2.0,3.1415927,None),(1e4,1e6,4000000),(1e6,3e38,6000000),(0.5,2.0,3000000)):
    b=rng(lo,hi,n); r=run(b); x=b.view(np.float32).astype(np.float64)
    for k,f in((0,np.sin),(1,np.cos)):
        u=ulp(r[:,k],f(x)); i=int(np.argmax(u)); print(lo,hi,len(b),('sin','cos')[k],'max',u[i],hex(int(b[i])),'n>1.4',int((u>1.4).sum()),'n>1.5',int((u>1.5).sum()))
