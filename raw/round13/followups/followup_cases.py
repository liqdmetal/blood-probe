import subprocess,io
from PIL import Image
import resvg_py,cairosvg
W='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
AT=[(15,15),(21,40),(40,40),(58,40),(50,50)]
def png(b,pts):
    im=Image.open(io.BytesIO(b)).convert('RGBA');return {p:','.join(map(str,im.getpixel(p))) for p in pts}
def bl(b,s,pts):
    o=subprocess.run(['./'+b],input=s.encode(),capture_output=True).stdout.decode().split();d={}
    for t in o:
        k,v=t.split('=');d[eval(k)]=v
    return {p:d[p] for p in pts}
def show(n,s,bins,pts):
    print('##',n)
    for b in bins: print('  %-6s'%b,bl(b,s,pts))
    print('  resvg ',png(bytes(resvg_py.svg_to_bytes(svg_string=s)),pts)); print('  cairo ',png(cairosvg.svg2png(bytestring=s.encode()),pts))
for loc in ('inside','outside'):
  for x in ('',' x2="100%"',' x2="10"'):
    g=f'<linearGradient id="g" gradientUnits="userSpaceOnUse"{x}><stop stop-color="black"/><stop offset="1" stop-color="white"/></linearGradient>'
    r='<rect width="10" height="10" fill="url(#g)"/>'
    n='<svg x="20" y="20" width="40" height="40" viewBox="0 0 10 10">'
    s=W+(n+g+r if loc=='inside' else g+n+r)+'</svg></svg>'
    show(f'gradient {loc} nested svg, x2 attr:[{x.strip()}]',s,['s0','sX','sN','sXN'],[(21,40),(40,40),(58,40)])
for st in ('color:lime!important; color:blue','color:lime; color:blue','color:lime'):
    s=W+f'<linearGradient id="g" color="red"><stop stop-color="currentColor" style="{st}"/></linearGradient><rect width="30" height="30" fill="url(#g)"/></svg>'
    show(st,s,['s0','sC','sS','sCS'],[(15,15)])
def run(b,d,pat,fl): p=subprocess.run([b,'--no-config',*fl,pat],input=d,capture_output=True);return p.returncode,p.stdout
RG='/home/a3090/blood-build/ref/rg'
for d in (b'foo bar\r\n',b'foo bar\n'):
  for pat in (r'foo\b{end}.',r'\b{start}foo',r'\b{start}foo.bar'):
    for fl in ([],['--engine','auto'],['--crlf'],['--engine','auto','--crlf']):
      print(d,pat,' '.join(fl) or '(none)','| rg',run(RG,d,pat,fl),'| old',run('./g0',d,pat,fl),'| patched',run('./gP',d,pat,fl))
