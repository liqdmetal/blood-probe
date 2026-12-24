import sys,io
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
sys.argv=['x','1','1']
exec(open('/home/a3090/blood-r13/lanes/media/t_svg.py').read().split("if __name__")[0])
import skia,cairosvg
def cairo(s):
    try:return np.array(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode()))).convert('RGBA'))
    except Exception as e:return repr(e)
def sk(s,w,h):
    d=skia.SVGDOM.MakeFromStream(skia.MemoryStream(s.encode()));d.setContainerSize(skia.Size(w,h));sf=skia.Surface(w,h);d.render(sf.getCanvas());return sf.toarray(colorType=skia.kRGBA_8888_ColorType) if 0 else np.array(Image.open(io.BytesIO(bytes(sf.makeImageSnapshot().encodeToData()))).convert('RGBA'))
def three(s,pts):
    r=run([rec(40,s.encode())])[0];e=ref(s);w,h,p=img(r[1]);b=np.frombuffer(p,np.uint8).reshape(h,w,4)
    c=cairo(s);k=sk(s,w,h)
    print(s[:300]);print('  size',w,h,e.shape,'score vs resvg',score(r,e),'vs skia',score(r,k),'vs cairo',score(r,c) if not isinstance(c,str) else c)
    for x,y in pts:print('  px',(x,y),'blood',b[y,x].tolist(),'resvg',e[y,x].tolist(),'skia',k[y,x].tolist(),'cairo',c[y,x].tolist() if not isinstance(c,str) else c)
