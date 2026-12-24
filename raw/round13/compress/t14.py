import sys; seed=int(sys.argv[1]);NN=int(sys.argv[2]); sys.argv=['x',str(seed),'0']
exec(open('t5.py').read())
import tempfile,shutil,os.path as P
SEG=['a','b','A','c']*3+['.','..','','é','a:','C:','aaaaaaaaaaaaaaaaaaaaaaaaa']
def pth(up=.1): 
    s=[R.choice(SEG[:12]) if R.random()>up else R.choice(SEG) for _ in range(R.choice([1,1,2,2,3]))]; return '/'.join(s)+('/' if R.random()<.1 else '')
def lnk():
    return '/'.join(['..']*R.choice([0,0,0,1,1,2,3])+[R.choice(['a','b','c','.','..' if R.random()<.2 else 'a']) for _ in range(R.randrange(0,3))]) or '.'
C=collections.Counter()
root=tempfile.mkdtemp(dir=L)
def extract(ents,mode):
    base=root+'/o'; shutil.rmtree(base,ignore_errors=True); os.makedirs(base+'/x/r'); r=base+'/x/r'; open(base+'/x/sent','w').write('S'); rr=P.realpath(r)
    def inside(p): q=P.realpath(p); return q==rr or q.startswith(rr+'/')
    for p,l,k,d in ents:
        f=r+'/'+p.rstrip('/'); par=P.dirname(f)
        try:
            if P.lexists(par) and not inside(par): return 'ESCAPE parent '+p
            # any ancestor symlink?
            q=r
            for s in p.rstrip('/').split('/')[:-1]:
                q+='/'+s
                if P.islink(q): return 'THROUGH-LINK '+p
            os.makedirs(par,exist_ok=True)
            if k=='Directory':
                if P.islink(f): return 'dir over link '+p
                os.makedirs(f,exist_ok=True); continue
            if P.lexists(f) and not P.isdir(f) or P.islink(f):
                if mode==1: return 'dup in extract '+p
                os.remove(f)
            if k=='Regular': open(f,'wb').write(d)
            elif k=='Symlink':
                os.symlink(l,f)
                t=P.normpath(P.join(P.dirname(f),l))
                if not(t==r or t.startswith(r+'/')): return 'LEXICAL-ESCAPE '+p+'->'+l
                if not inside(f): return 'REAL-ESCAPE '+p+'->'+l
            else:
                t=r+'/'+l
                if mode==1 and (not P.isfile(t) or P.islink(t)): return 'hardlink bad target '+l
                if P.lexists(t):
                    if not inside(P.dirname(t)): return 'HL ESCAPE'
                    if P.isdir(t) and not P.islink(t): return 'hl to dir'
                    os.link(t,f,follow_symlinks=False)
        except OSError as e: 
            return 'OSERR %s'%type(e).__name__
    # final escape check of all links
    for dp,dn,fn in os.walk(r):
        for n in dn+fn:
            q=dp+'/'+n
            if P.islink(q) and not inside(q): return 'FINAL REAL-ESCAPE '+q[len(r):]+' -> '+os.readlink(q)
    return None
for rd_ in range(NN):
    cs=[];ms=[]
    for _ in range(300):
        f=io.BytesIO(); t=tarfile.open(fileobj=f,mode='w',format=R.choice([1,2])); m=[]
        for _ in range(R.randrange(1,6)):
            ti=tarfile.TarInfo(); ti.name=pth(.03) ; k=R.randrange(8); ti.type=b'0' if k<3 else b'5' if k<5 else b'2' if k<7 else b'1'
            if ti.type in b'12': ti.linkname=lnk() if ti.type==b'2' else pth(.03)
            d=b'zz' if ti.type==b'0' else b''; ti.size=len(d); t.addfile(ti,io.BytesIO(d)); m.append((ti.name,ti.type,ti.linkname))
        t.close(); b=f.getvalue()
        for mode in(0,1): cs.append((10,mode,R.choice([100,10**5]),b'',b)); ms.append(m)
    for c,m,(st,o) in zip(cs,ms,call(cs,'pr_arch')):
        if st: C[c[1],'rej',re.sub(rb'\d+',b'N',o).split(b'fault: ')[-1][:40]]+=1; continue
        fl=fields(o); e=[(fl[i].decode(),fl[i+1].decode(),fl[i+2].decode().split('.')[-1],fl[i+11]) for i in range(0,len(fl),12)]
        r=extract(e,c[1]); k=(c[1],'acc',(r or 'fine').split(' ')[0] if not r or 'REAL' not in r else r.split(' ')[0]+(' REAL' if 'FINAL' in r else '')); C[k]+=1
        if r and C[k]<=3: print(k,r,m)
shutil.rmtree(root)
[print(v,k) for k,v in sorted(C.items(),key=str)]
