import os,re
os.chdir('/home/a3090/blood-r13/lanes/media')
s=open('p_svg.py').read()
i=s.index('''    ("""                sc.pts.clear()\n''');j=s.index("if w=='vp'")
s=s[:i]+'''    ("sc.pts.clear()\\n","sc.pts.clear(); sc.smooth.clear()\\n",3))\n'''+s[j:]
open('p_svg.py','w').write(s)
f=open('t_flac.py').read()
f=f.replace("m=R.randint(0,1);b.p(m,2)","m=1 if max([abs(x) for x in res],default=0)>1<<20 else R.randint(0,1);b.p(m,2)")
f=f.replace("(1<<pb)-2)\n","(1<<pb)-2);k=min(max(k,(2*mx).bit_length()-7),(1<<pb)-2)\n")
open('t_flac.py','w').write(f)
