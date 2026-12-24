import subprocess,struct,time
from fractions import Fraction as F
def run(l):
    t=time.time();p=subprocess.run(["./pr_num"],input=l+"\n",capture_output=True,text=True,timeout=60);return p.returncode,p.stdout[:70].strip(),len(p.stdout),p.stderr[:200],round(time.time()-t,2)
ex=["1e99999999999999999999","0e99999999999999999999","1e-99999999999999999999","1e2147483648","1e-2147483649","1e4294967296","1e4294967297","1e18446744073709551616","1e18446744073709551617","1e-18446744073709551617","0.000e-4294967297","1"+"0"*100000,"0."+"0"*100000+"1","0."+"0"*100000+"1e100001","1"+"0"*100000+"e-100000","9"*100000+"."+"9"*100000,"1e9223372036854775807","1e9223372036854775808","1e-9223372036854775808","10e9223372036854775807","0.1e-9223372036854775808","1e","1e+","-","+","."," ","٣","1e000000000000000000000000000000000005","0."+"0"*30+"e28","79228162514264337593543950335","79228162514264337593543950335.5","79228162514264337593543950335.4999","-79228162514264337593543950336","7922816251426433759354395033.55","0.00000000000000000000000000005","0.000000000000000000000000000050001","1/0","1/00","-0/5","1/"+"0"*50000+"1","1e1000000","1e1000001","1e-1000000","1.5e1000001","1.0e1000000","123e-1000001"]
for s in ex:
    print(repr(s[:50]),len(s),"DEC",run(f"dec\tparse\t{s}\t0"),"\n     RAT",run(f"rat\tparse\t{s}"),"\n     F64",run(f"num\tf64\t{s}")[:2],"F32",run(f"num\tf32\t{s}")[:2])
for n in(100000,1000000,3000000):
    print(n,"bigparse",run("big\tparse\t"+"7"*n+"\t10\t10"),run("big\tparse\t"+"7"*n+"\t3\t10") if n<3e6 else "")
u=lambda v:struct.pack("<Q",v)
def cr(op,*a):
    b=bytes([op,len(a)])+b"".join(struct.pack("<I",len(x))+x for x in a);t=time.time();p=subprocess.run(["./pr_crypto"],input=b,capture_output=True,timeout=60);return p.returncode,p.stdout[:20].hex(),p.stderr[:200],round(time.time()-t,2)
pw=b"pw";st=b"saltsalt"
for a in((0,8,1,32),(23,8,1,32),(1,0,1,32),(1,8,0,32),(16,1,1,32),(15,1,1,32),(4,2**30,1,32),(4,1,2**30,32),(4,2**31,2,32),(4,8,1,0),(22,8,1,32),(4,2**32-1,2**32-1,32),(17,8,1,32),(1,2**20,1,32)):print("scrypt",a,cr(26,pw,st,*map(u,a)))
for v,m,t,p,o in((2,7,1,1,32),(2,8,0,1,32),(2,8,1,0,32),(2,8,1,1,3),(2,8,1,1,4),(2,2**32-1,1,2**24,32),(2,15,1,2,32),(2,31,1,4,32),(3,8,1,1,2000),(0,8,1,1,65)):print("argon2",(v,m,t,p,o),cr(27,pw,st,b"",b"",u(v)+u(m)+u(t)+u(p)+u(o)))
print("argon2 short salt",cr(27,pw,b"1234567",b"",b"",u(2)+u(8)+u(1)+u(1)+u(32)))
for a in((0,32),(1,0)):print("pbkdf2",a,cr(24,pw,st,*map(u,a)))
print("hkdf0",cr(20,st,pw,b"",u(0)))
for op,k in((13,65),(14,33)):print("blake key",cr(op,b"a"*k,b"",b"",u(32)))
for op,o in((13,0),(13,65),(14,0),(14,33)):print("blake out",o,cr(op,b"",b"",b"",u(o)))
for kl,nl in((24,12),(0,12),(16,0),(16,8),(16,13),(32,16)):print("gcm",kl,nl,cr(31,b"a"*kl,b"n"*nl,b"",b"c"*20))
for n in(0,1,15,16):print("open short",n,cr(31,b"a"*16,b"n"*12,b"",b"c"*n),cr(33,b"a"*32,b"n"*12,b"",b"c"*n))
