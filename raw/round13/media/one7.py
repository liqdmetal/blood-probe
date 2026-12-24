import sys
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
import mkit
from mkit import *
H='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
G='<linearGradient id="g"><stop stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient>'
C={'symbol':(H+'<symbol id="s" viewBox="0 0 10 10"><rect width="10" height="10" fill="red"/></symbol><use href="#s" x="10" y="10" width="50" height="50"/></svg>',(40,40)),
'nested':(H+'<svg x="20" y="20" width="40" height="40" viewBox="0 0 10 10"><rect width="10" height="10" fill="red"/></svg></svg>',(40,40)),
'x2':(H+'<linearGradient id="g" gradientUnits="userSpaceOnUse"><stop stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient><rect width="100" height="100" fill="url(#g)"/></svg>',(50,50)),
'bbox':(H+'<linearGradient id="g" x2="0" y2="1"><stop stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient><path d="M10 80 Q50 -90 90 80 z" fill="url(#g)"/></svg>',(50,10)),
'zero':(H+G+'<path d="M5 15H55" stroke="url(#g)" stroke-width="20"/></svg>',(15,15)),
'join':(H+'<path d="M48 90 Q50 -60 52 90" fill="none" stroke="black" stroke-width="16"/></svg>',(50,10)),
'imp':(H+'<rect width="30" height="30" style="fill:red !important"/></svg>',(15,15)),'com':(H+'<rect width="30" height="30" style="/* c */fill:red"/></svg>',(15,15)),
'stop':(H+'<g color="lime"><linearGradient id="g"><stop stop-color="currentColor"/></linearGradient></g><rect width="30" height="30" fill="url(#g)"/></svg>',(15,15))}
import resvg_py,io;from PIL import Image
for b in('pr_media','pr_media_fix'):
    mkit.BIN='/home/a3090/blood-r13/lanes/media/'+b
    for k,(s,(x,y)) in C.items():
        w,h,p=img(run([rec(40,s.encode())])[0][1]);print(b,k,(x,y),list(p[(y*w+x)*4:][:4]),'resvg',Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_string=s))).convert('RGBA').getpixel((x,y)))
