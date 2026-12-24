import sys; sys.argv=['x','1','0']; exec(open('t5.py').read())
def hd(m):
    for o in range(0,min(len(m),6144),512):
        b=m[o:o+512]
        if b[257:262]==b'ustar' or b[148:154].strip(b'0 ').isdigit(): print('  ',o,b[:20],'mode',b[100:108],'size',b[124:136],'mt',b[136:148],'ck',b[148:156],'t',b[156:157],b[257:265],b[345:365])
for i in (15,16,17):
    m=open(f'd18_tar_1_{i}','rb').read(); print(i,len(m)); s,o=call([(10,2,4096,b'',m)],'pr_arch')[0]
    f=lambda L_:[(x[0][-30:],x[1][-20:],x[2],x[3],x[4:8]) for x in L_]
    print('B',f(btl(o))); print('P',f(tl(m))); hd(m)
    open('/tmp/q.tar','wb').write(m); import subprocess; print(subprocess.run(['tar','tvf','/tmp/q.tar'],capture_output=True))
for i in (10,): m=open(f'd18_tar_1_{i}','rb').read(); print(m[:20],m[512:700]); hd(m)
