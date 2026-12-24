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
D={
'nest_pos_only':'<svg x="25" y="25"><rect x="-10" y="-10" width="200" height="200" fill="#ff0000"/></svg>',
'nest_inner_small':'<svg x="25" y="25"><svg x="4" y="30" width="10" height="65" viewBox="0 -2 55 83"><rect x="-99" y="-99" width="400" height="400" fill="#0000ff"/></svg></svg>',
'nest_inner_small_op':'<svg x="25" y="25"><g opacity="0.5"><svg x="4" y="30" width="10" height="65" viewBox="0 -2 55 83"><rect x="-99" y="-99" width="400" height="400" fill="#0000ff"/></svg></g></svg>',
'nest_inner_nowh':'<svg x="48" y="35" width="66" height="56" viewBox="5 5 17 88"><svg x="1" y="1" viewBox="3 3 55 80"><rect x="-99" y="-99" width="400" height="400" fill="#0000ff"/></svg></svg>',
'nest_pct':'<svg x="10" y="10" width="50" height="50" viewBox="0 0 20 20"><rect x="10%" y="20%" width="50%" height="50%" fill="#0000ff"/></svg>',
'sym_pct':'<symbol id="s" viewBox="0 0 20 20"><rect x="10%" y="20%" width="50%" height="50%" fill="#0000ff"/></symbol><use href="#s" xlink:href="#s" x="10" y="10" width="50" height="50"/>',
'sym_noattr':'<symbol id="s" viewBox="0 0 20 20"><rect width="99" height="99" fill="#0000ff"/></symbol><use href="#s" xlink:href="#s" x="10" y="10"/>',
'usesvg_nowh':'<defs><svg id="s" x="28" y="36" viewBox="0 0 20 20"><rect width="99" height="99" fill="#0000ff"/></svg></defs><use href="#s" xlink:href="#s" x="4" y="10"/>',
'auto':'<svg x="25" y="25" width="20" height="20" overflow="auto"><rect x="-10" y="-10" width="200" height="200" fill="#ff0000"/></svg>',
'st1':'<rect x="20" y="20" width="50" height="50" style="stroke-width /**/ :3;fill/* c;: */:#ffaa00!important"/>',
'st2':'<rect x="20" y="20" width="50" height="50" style="fill/* c */:#ffaa00"/>',
'st3':'<rect x="20" y="20" width="50" height="50" style="fill:#ffaa00!important;fill:#00ff00"/>',
'st4':'<rect x="20" y="20" width="50" height="50" style="fill:#ffaa00!/**/IMPORTANT"/>',
'st5':'<rect x="20" y="20" width="50" height="50" style="fill:/* a;b:c */#ffaa00"/>',
}
for k,b in D.items():
    d=H+b+'</svg>'; print('##',k)
    for nme,f in (('old',lambda:bl('../media/pr_media',d)),('new',lambda:bl('./pr_media_new',d)),('resvg',lambda:np.array(Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_string=d))).convert('RGBA'))),('cairo',lambda:np.array(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=d.encode()))).convert('RGBA'))),('skia',lambda:sk(d))):
        try: print('  ',nme,summ(f())[:200])
        except Exception as e: print('  ',nme,'ERR',str(e)[:100])
