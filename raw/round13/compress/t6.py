import sys; sys.argv=['x','9','0']; exec(open('t5.py').read())
import subprocess,tempfile,shutil
# ustar->ustar must be accepted; gnu->gnu must be accepted
C=collections.Counter();ex={}
cs=[];meta=[]
for i in range(3000):
    b,fmt=mktar()
    try: e=tl(b)
    except tarfile.ReadError: continue
    if fmt==2 and R.random()<.7: continue
    if fmt<2: f=[1,2][fmt==1]; cs.append((11,f,0,b'',b)); meta.append(('same',fmt,e))
    f=2; ns=any(x[7]%1000 for x in e); cs.append((11,f,0,b'',b)); meta.append(('gnu',ns,e))
for c,m,(st,o) in zip(cs,meta,call(cs,'pr_arch')):
    k=(m[0],m[1],st,o if st else ''); C[k]+=1; 
    if k not in ex or len(ex[k])>len(m[2]): ex[k]=m[2]
for k,v in C.items(): print(k,v,[tuple(y[:40] if isinstance(y,(str,bytes)) else y for y in x) for x in ex[k]][:1] if k[2] else '')
# CLI archives
T=tempfile.mkdtemp(dir=L); os.makedirs(T+'/a/'+'d'*120+'/'+'e'*120); 
for i,n in enumerate(['a/x','a/é','a/'+'d'*120+'/'+'e'*120+'/f','a/'+'n'*200,'a/empty']): open(T+'/'+n,'wb').write(gen(R,50000) if n!='a/empty' else b'')
os.symlink('x','a/sl') if 0 else os.symlink('x',T+'/a/sl'); os.symlink('y'*180,T+'/a/sl2'); os.link(T+'/a/x',T+'/a/hl')
open(T+'/a/sp','wb').truncate(100000); os.utime(T+'/a/x',ns=(5,1234567890123456789)); os.utime(T+'/a/hl',ns=(5,-1500000000))
for f in ['v7','oldgnu','gnu','ustar','pax','posix']:
  for extra in [[],['--numeric-owner'],['-S'],['-b','1'],['-g','/dev/null'],['--xattrs'],['-V','lab']]:
    p=subprocess.run(['tar','--format='+f,*extra,'-cf','-','a'],cwd=T,capture_output=True); b=p.stdout
    for mode in (0,1,2):
        st,o=call([(10,mode,4096,b'',b)],'pr_arch')[0]
        try: e=tl(b)
        except Exception as x: e=repr(x)
        if st and b'Unsupp' in o and ('-S' in extra or '-V' in extra or 'gnu' in f or f=='gnu') or not b: continue
        eqm=lambda x,y: x[:7]==y[:7] and abs(x[7]-y[7])<2 and x[8:]==y[8:]
        if st or isinstance(e,str) or len(btl(o))!=len(e) or not all(map(eqm,btl(o),e)): print('CLI',f,extra,mode,st,o[:90],[(x[0][-9:],x[1:10],y[0][-9:],y[1:10]) for x,y in zip(btl(o) if not st else [],e) if not eqm(x,y)][:2])
for a in [['-r'],['-r','-0'],['-ry'],['-rfd'],['-rfz'],['-rfz-'],['-rX'],['-r','-9','-l'],['-rz']]:
    p=subprocess.run(['zip','-q',*a,'-','a'],cwd=T,capture_output=True,input=b'c\n'*30); b=p.stdout
    if os.path.exists(T+'/q.zip'): os.remove(T+'/q.zip')
    subprocess.run(['zip','-q',*a,'q.zip','a'],cwd=T,capture_output=True,input=b'c\n'*30)
    for src,bb in(('pipe',b),('file',open(T+'/q.zip','rb').read())):
        if bb[:4]!=b"PK\x03\x04": continue
        try: z=zipfile.ZipFile(io.BytesIO(bb))
        except Exception: print("skip",a,src); continue
        e=[z.read(i) for i in z.infolist()]
        st,o=call([(1,0,0,b'',bb)],'pr_arch')[0]; print('ZIP',src,a,st,o[:80] if st else fields(o)[4::5]==e)
shutil.rmtree(T)
