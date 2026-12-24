import random
from tl import *
from urllib.parse import quote,urlencode
random.seed(5)
S=["a","Z","9","-","_",".","!","~","*","'","(",")"," ","+","%","&","=","/","?","#","é","中","😀","\n","\0","|","^","`","{","@",":",";",",","$","[","\\",'"','<']
T=[''.join(random.choice(S) for _ in range(random.randint(0,12))) for _ in range(20000)]
r=Rep('encode_component (JS) / form (WHATWG)',5)
f=lambda t:''.join('+' if b==32 else chr(b) if chr(b).isascii() and (chr(b).isalnum() or b in b'*-._') else '%%%02X'%b for b in t.encode())
for t,x in zip(T,run(['uenc '+h(t) for t in T],exe='pr_tt')):r.ck(x.split()[-2:]==[h(quote(t,safe="")),h(f(t))],repr(t),x)
r.done()
r=Rep('decode_component of encoded',5)
for t,x in zip(T,run(['udec '+h(quote(t,safe="")) for t in T],exe='pr_tt')):r.ck(x.split()[-2:-1]==[h(t)],repr(t),x)
r.done()
E=['%C0%80','%FF','%E4%B8','%','%4','%zz','%ED%A0%80']
for e,x in zip(E,run(['udec '+h(e) for e in E],exe='pr_tt')):print(e,x)
U=['a','é','👨','\u200d','👩','🏽','🇺','🇸','\r','\n','क','\u094d','ष','ᄀ','ᅡ','\u0301']
T=[''.join(random.choice(U) for _ in range(random.randint(0,14))) for _ in range(20000)]
r=Rep('grapheme bytes api == str api',5)
for t,x,y in zip(T,run(['grb '+h(t) for t in T],exe='pr_tt'),run(['gr '+h(t) for t in T],exe='pr_tt')):
    r.ck(x.split('F')[-1].split()==y.split('F')[-1].split()[:len(x.split('F')[-1].split())],repr(t),x,y)
r.done();print(x,'//',y)
