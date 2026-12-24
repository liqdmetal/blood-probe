import sys,io
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
import mkit,resvg_py,numpy as np
from mkit import *
from PIL import Image
try: import cairosvg
except Exception as e: cairosvg=None; print('no cairosvg',e)
try: import skia
except Exception as e: skia=None; print('no skia')
H='<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="100" height="100">'
def summ(a):
    o=[]
    q=a.reshape(-1,4)
    for col,c in zip(*np.unique(q,axis=0,return_counts=True)):
        if c<40 or col[3]==0: continue
        y,x=np.where((a==col).all(2)); o.append(f'{tuple(int(v) for v in col)}:x{x.min()}-{x.max()},y{y.min()}-{y.max()} n{c}')
    return ' '.join(o) or 'EMPTY'
def bl(b,d): mkit.BIN=b; return np.frombuffer(img(run([rec(40,d.encode())])[0][1])[2],np.uint8).reshape(100,100,4)
def sk(d):
    dom=skia.SVGDOM.MakeFromStream(skia.MemoryStream(d.encode())); s=skia.Surface(100,100); c=s.getCanvas(); c.clear(0); dom.setContainerSize(skia.Size(100,100)); dom.render(c); return s.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
D={'fill/* c;: */:#ff0000 /**/ !/**/IMPORTANT;stroke/* c;: */:#0000ff!important ;': '<rect x="20" y="20" width="50" height="50" style="fill/* c;: */:#ff0000 /**/ !/**/IMPORTANT;stroke/* c;: */:#0000ff!important ;"/>', 'fill:#ff0000 /**/ !/**/IMPORTANT': '<rect x="20" y="20" width="50" height="50" style="fill:#ff0000 /**/ !/**/IMPORTANT"/>', 'fill/**/:#ff0000 !important;stroke:#0000ff': '<rect x="20" y="20" width="50" height="50" style="fill/**/:#ff0000 !important;stroke:#0000ff"/>', '/* c;: */stroke:#ff0000!/**/IMPORTANT; /**/ stroke-width /**/ : /**/ 6 /**/ ;': '<rect x="20" y="20" width="50" height="50" style="/* c;: */stroke:#ff0000!/**/IMPORTANT; /**/ stroke-width /**/ : /**/ 6 /**/ ;"/>', 'stroke:#ff0000; /**/ stroke-width:6': '<rect x="20" y="20" width="50" height="50" style="stroke:#ff0000; /**/ stroke-width:6"/>', 'stroke:#ff0000;stroke-width:6 /**/ ;': '<rect x="20" y="20" width="50" height="50" style="stroke:#ff0000;stroke-width:6 /**/ ;"/>', 'stroke:#ff0000;/**/stroke-width:6': '<rect x="20" y="20" width="50" height="50" style="stroke:#ff0000;/**/stroke-width:6"/>'}
for k,b in D.items():
    d=H+b+'</svg>'; print('##',k)
    for nme,f in (('old',lambda:bl('../media/pr_media',d)),('new',lambda:bl('./pr_media_new',d)),('resvg',lambda:np.array(Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_string=d))).convert('RGBA'))),('cairo',lambda:np.array(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=d.encode()))).convert('RGBA'))),('skia',lambda:sk(d))):
        try: print('  ',nme,summ(f())[:200])
        except Exception as e: print('  ',nme,'ERR',str(e)[:100])
