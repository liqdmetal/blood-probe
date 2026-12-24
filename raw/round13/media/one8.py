import sys
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
import mkit
from mkit import *
import resvg_py,io,numpy as np;from PIL import Image
for d in ("M48 90 Q50 -60 52 90","M10 90 C90 10 10 10 90 90"):
    s='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><path d="%s" fill="none" stroke="black" stroke-width="16"/></svg>'%d
    e=np.array(Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_string=s))).convert('RGBA'))[...,3]
    for b in('pr_media','pr_media_fix'):
        mkit.BIN='/home/a3090/blood-r13/lanes/media/'+b
        a=np.frombuffer(img(run([rec(40,s.encode())])[0][1])[2],np.uint8).reshape(100,100,4)[...,3]
        y,x=np.where(np.abs(a.astype(int)-e)>200);print(b,d,len(y),[(int(p),int(q),'blood',int(a[q,p]),'ref',int(e[q,p])) for p,q in list(zip(x,y))[::max(1,len(y)//5)]])
