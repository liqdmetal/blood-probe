import random,sys,dl
from dl import *
import lupa.luajit21 as lj
R=random.Random(7)
J=lj.LuaRuntime(unpack_returned_tuples=True)
def n():
    return R.choice([lambda:R.randint(-2**31,2**32),lambda:R.randint(-2**51,2**51),lambda:R.randint(-5,40),lambda:R.choice([0,1,-1,2**31,-2**31,2**32,2**32-1,2**33+5])])()
ex=[]
for _ in range(20000):
    f=R.choice(['band','bor','bxor','bnot','lshift','rshift','arshift','rol','ror','bswap','tobit','tohex'])
    if f in('band','bor','bxor'): a=[n() for _ in range(R.randint(1,4))]
    elif f in('bnot','bswap','tobit'): a=[n()]
    elif f=='tohex': a=[n()]+([R.randint(-10,10)] if R.random()<.6 else [])
    else: a=[n(),R.choice([R.randint(0,31),R.randint(-40,70),n()])]
    ex.append('bit.%s(%s)'%(f,','.join(map(str,a))))
B=blood(['print(%s)'%e for e in ex]); bad=0
for e,b in zip(ex,B):
    r=J.eval('tostring(%s)'%e); got=b.split(b'\n')[0].decode()
    if got!=str(r):
        bad+=1
        if bad<8: print(e,got,r)
print('bit cases',len(ex),'diffs',bad)
