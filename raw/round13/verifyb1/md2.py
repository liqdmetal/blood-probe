import subprocess,time,re
L='/home/a3090/blood-r13/lanes/verifyb1'; G='/home/a3090/blood-build/ref/cmark-gfm'
def r1(cmd,d): return subprocess.run(cmd,input=d.encode()+b'\n',capture_output=True,timeout=100).stdout.decode()
B=['--gfm','--html','--unsafe-html']
for d in ['\\.\\_@c.de@_','._@c.de@_','x@y.z\\.\\-!ww','x@y.z.-!ww','\\+@c.de_x@y.zm','+@c.de_x@y.zm','\\.@c.de@c.dem','.@c.de@c.dem','a\\_b@c.de','foo\\+@bar.example.com']:
    print(repr(d)); print('  gfm ',r1([G,'--unsafe','-e','autolink'],d).strip()); print('  base',r1([L+'/base/bmd']+B,d).strip()); print('  new ',r1([L+'/new/bmd']+B,d).strip())
n=40000
for nm,d in dict(ww_bs='ww\\'*n, w_bs='w'+'\\'*n+'ww', bs_at='\\'*n+'_@'*n, esc='\\_'*n+'@c.de', many='a\\_b@c.de '*n, esc_at='\\_@'*n,wwesc='\\_ww'*n).items():
    t=[]
    for b in ('base','new'):
        s=time.time(); r1([L+f'/{b}/bmd']+B,d); t.append(round(time.time()-s,3))
    print(nm,len(d),t)
