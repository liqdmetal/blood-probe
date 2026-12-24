exec(open('/home/a3090/blood-r13/lanes/media/one.py').read())
def show(s):
    r=run([rec(40,s.encode())])[0];w,h,p=img(r[1]);b=np.frombuffer(p,np.uint8).reshape(h,w,4)[...,3];e=ref(s)[...,3]
    for y in range(0,h,4):print(''.join(' .:*#'[b[y,x]//52] for x in range(0,w,2)),'|',''.join(' .:*#'[e[y,x]//52] for x in range(0,w,2)))
S='<svg xmlns="http://www.w3.org/2000/svg" width="80" height="80">%s</svg>'
show(S%'<circle cx="40" cy="40" r="2" fill="none" stroke="black" stroke-width="40"/>')
for r,w in [(20,20),(20,38),(20,42),(10,30),(5,20),(5,12),(30,64),(10,21)]:
    s=S%f'<circle cx="40" cy="40" r="{r}" fill="none" stroke="black" stroke-width="{w}"/>';three(s,[(40,40)])
three(S%'<ellipse cx="40" cy="40" rx="30" ry="6" fill="none" stroke="black" stroke-width="20"/>',[])
three(S%'<rect x="35" y="35" width="10" height="10" fill="none" stroke="black" stroke-width="30"/>',[(40,40)])
three(S%'<rect x="35" y="35" width="10" height="10" rx="3" fill="none" stroke="black" stroke-width="30"/>',[(40,40)])
