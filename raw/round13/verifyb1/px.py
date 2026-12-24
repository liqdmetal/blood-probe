import subprocess
L='/home/a3090/blood-r13/lanes/verifyb1'; H='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
import sys; sys.argv=['x','1','0']; exec(open(L+'/fz_svg.py').read().split('H=')[0])
H='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
S='<stop stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient>'
C=[('nest1',[(50,2),(15,15),(50,50),(40,40)],'<svg x="20" y="20" width="40" height="40" viewBox="0 0 10 10"><rect width="10" height="10" fill="red"/></svg>'),
('nest2',[(50,50),(40,40)],'<symbol id="s" viewBox="0 0 10 10"><rect width="10" height="10" fill="red"/></symbol><use href="#s" x="10" y="10" width="50" height="50"/>'),
('nest3',[(50,2),(15,15),(50,50),(40,40)],'<svg x="35" y="35" width="10" height="10"><rect x="-99" y="-99" width="300" height="300" fill="red"/></svg>'),
('x2',[(50,50)],'<linearGradient id="g" gradientUnits="userSpaceOnUse">'+S+'<rect width="100" height="100" fill="url(#g)"/>'),
('bbox',[(50,50),(50,10)],'<linearGradient id="g" x2="0" y2="1">'+S+'<path d="M10 80 Q50 -90 90 80 z" fill="url(#g)"/>'),
('join',[(50,2),(50,9)],'<path d="M48 90 Q50 -60 52 90" fill="none" stroke="black" stroke-width="16"/>'),
('zero',[(15,15)],'<linearGradient id="g">'+S+'<path d="M5 15H55" stroke="url(#g)" stroke-width="20"/>'),
('sty1',[(15,15)],'<rect width="30" height="30" style="/* c */fill:red"/>'),
('sty2',[(15,15)],'<rect width="30" height="30" style="fill:red !important;fill:blue"/>'),
('cc',[(15,15)],'<g color="lime"><linearGradient id="g"><stop stop-color="currentColor"/></linearGradient></g><rect width="30" height="30" fill="url(#g)"/>')]
import skia
def sk(d):
    try:
        s=skia.SVGDOM.MakeFromStream(skia.MemoryStream(d.encode())); sf=skia.Surface(100,100); s.setContainerSize(skia.Size(100,100)); s.render(sf.getCanvas()); return prem(sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).copy())
    except Exception as e: return None
for n,pts,b in C:
    d=H+b+'</svg>'; I=dict(base=bl('base',d),new=bl('new',d),resvg=rs(d),cairo=ca(d),skia=sk(d))
    for x,y in pts: print(n,(x,y),{k:(None if v is None else ','.join(map(str,v[y,x]))) for k,v in I.items()})
