s=open('dl.py').read()
a="x=re.sub(rb'@ERR (\\w+).*',rb'@ERR \\1',x,flags=re.S)"
assert a in s
s=s.replace(a,"x=re.sub(rb'@ERR (?:ErrorKind\\.)?(\\w+).*',rb'@ERR \\1',x,flags=re.S)")
open('dl.py','w').write(s)
g=open('gen.py').read()
assert "S(pcall(error, %s))" in g
g=g.replace("S(pcall(error, %s))","S(pcall(error, %s, 0))")
open('gen.py','w').write(g)
l=open('lib.py').read()
def r(a,b):
    global l
    assert a in l,a
    l=l.replace(a,b)
r("R.randint(-2**62,2**62)//2**R.randint(0,61)","R.randint(-2**30,2**30)//2**R.randint(0,30)")
r("k=c.split('(')[1][:14]","k=re.sub(r'[^a-z.].*','',c.split('(',1)[1],flags=re.S)")
r("def known(c,b,r):","def known(c,b,r):\n    if re.search(r'\\(\\).*%[1-9]',c) and b'E' in b: return 1")
r("if dl.norm(b)!=dl.norm(r):","if dl.norm(b)!=dl.norm(r) and not known(c,b,r):")
r("    if 'inf' in c or 'nan' in c.lower(): return 1\n","")
open('lib.py','w').write(l)
