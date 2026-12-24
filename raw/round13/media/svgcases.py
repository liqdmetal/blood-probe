import subprocess,io,sys
H='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
C={
'nested':'<svg x="20" y="20" width="40" height="40" viewBox="0 0 10 10"><rect width="10" height="10" fill="red"/></svg>',
'symbol':'<symbol id="s" viewBox="0 0 10 10"><rect width="10" height="10" fill="red"/></symbol><use href="#s" x="10" y="10" width="50" height="50"/>',
'clip':'<svg x="35" y="35" width="10" height="10"><rect x="-99" y="-99" width="300" height="300" fill="red"/></svg>',
'x2':'<linearGradient id="g" gradientUnits="userSpaceOnUse"><stop stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient><rect width="100" height="100" fill="url(#g)"/>',
'bbox':'<linearGradient id="g" x2="0" y2="1"><stop stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient><path d="M10 80 Q50 -90 90 80 z" fill="url(#g)"/>',
'zero':'<linearGradient id="g"><stop stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient><path d="M5 15H55" stroke="url(#g)" stroke-width="20"/>',
'stroke':'<path d="M48 90 Q50 -60 52 90" fill="none" stroke="black" stroke-width="16"/>',
'comment':'<rect width="30" height="30" style="/* c */fill:red"/>',
'important':'<rect width="30" height="30" style="fill:red !important;fill:blue"/>',
'current':'<g color="lime"><linearGradient id="g"><stop stop-color="currentColor"/></linearGradient></g><rect width="30" height="30" fill="url(#g)"/>'}
from PIL import Image
AT=[(50,2),(15,15),(40,40),(50,50),(50,10),(90,50)]
def png(b):
    im=Image.open(io.BytesIO(b)).convert('RGBA'); return ' '.join('(%d,%d)=%d,%d,%d,%d'%((x,y)+im.getpixel((x,y))) for x,y in AT)
def resvg(s):
    import resvg_py; r=resvg_py.svg_to_bytes(svg_string=s); return png(bytes(r))
def cairo(s):
    import cairosvg; return png(cairosvg.svg2png(bytestring=s.encode()))
for n,b in C.items():
    s=H+b+'</svg>'; print('##',n)
    for t in ('svgpx','svgpx_new'): print('  %-9s'%t, subprocess.run(['../'+t],input=s.encode(),capture_output=True).stdout.decode().strip())
    for nm,f in (('resvg',resvg),('cairo',cairo)):
        try: print('  %-9s'%nm,f(s))
        except Exception as e: print('  %-9s'%nm,'EXC',repr(e)[:100])
