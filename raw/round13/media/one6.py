import sys,io
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
from mkit import *
import numpy as np
from PIL import Image
for q in (100,95,75):
  for op in (4,5):
    er=[];ep=[]
    rng=np.random.default_rng(3)
    cols=[(128,128,128),(255,255,255),(0,0,0),(255,0,0),(100,100,100),(10,20,30)]+[tuple(int(x) for x in rng.integers(0,256,3)) for _ in range(400)]
    rs=run([rec(op,mk(16,16,bytes(c+(255,))*256),q) for c in cols])
    for c,r in zip(cols,rs):
        e=np.array(Image.open(io.BytesIO(r[1])).convert('RGB'))[5,5].astype(int);b=io.BytesIO();Image.new('RGB',(16,16),c).save(b,'JPEG',quality=q,subsampling=0 if op==4 else 2);p=np.array(Image.open(b).convert('RGB'))[5,5].astype(int)
        er.append(e-c);ep.append(p-c)
        if q==100 and len(er)<9:print(op,c,'blood',e.tolist(),'libjpeg',p.tolist())
    er=np.array(er);ep=np.array(ep);print('q',q,'op',op,'blood mean err',er.mean(0).round(3),'max',abs(er).max(),'| libjpeg mean',ep.mean(0).round(3),'max',abs(ep).max())
