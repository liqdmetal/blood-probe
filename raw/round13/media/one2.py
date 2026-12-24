exec(open('/home/a3090/blood-r13/lanes/media/one.py').read())
import mkit
S='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><path d="%s" fill="none" stroke="black" stroke-width="%s"%s/></svg>'
for d,w,a in [("M10 90 C 90 10 10 10 90 90",16,''),("M10 90 C 100 0 0 0 90 90",16,''),("M10 90 C 130 0 -30 0 90 90",16,''),("M45 90 Q 50 -60 55 90",16,''),("M45 90 Q 50 -60 55 90",16,' stroke-linejoin="round"'),("M48 90 Q 50 -60 52 90",16,''),("M50 50 m-2 0 a2 2 0 1 0 4 0 a2 2 0 1 0 -4 0",40,' stroke-linejoin="bevel"'),("M50 50 m-.5 0 a.5 .5 0 1 0 1 0 a.5 .5 0 1 0 -1 0",40,''),("M50 50 m-.5 0 a.5 .5 0 1 0 1 0 a.5 .5 0 1 0 -1 0",40,' stroke-linejoin="round"')]:
    s=S%(d,w,a);three(s,[])
