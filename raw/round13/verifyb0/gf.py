import os,subprocess,random,sys,shutil
L='/home/a3090/blood-r13/lanes/verifyb0'; X='/home/a3090/blood-r13/lanes/texttools/ref/git-2.47.1'
binp,seed,n,what=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
W=f'{L}/w_{os.path.basename(binp)}_{what}_{seed}'; shutil.rmtree(W,ignore_errors=True); os.makedirs(W)
E=dict(os.environ,HOME=L+'/home',GIT_EXEC_PATH=X,GIT_TEMPLATE_DIR=X+'/templates/blt',PATH=L+'/gbin:'+os.environ['PATH'])
def g(d,*a,t=0,inp=None):
    e=dict(E,GIT_AUTHOR_DATE=f'{1000000000+t} +0000',GIT_COMMITTER_DATE=f'{1000000000+t} +0000')
    r=subprocess.run(['git','-C',d,*a],env=e,capture_output=True,input=inp)
    if r.returncode: raise SystemExit(f'git {a}: {r.stderr.decode()}')
    return r.stdout.decode()
def bl(lines):
    o=subprocess.run([binp],input=('\n'.join(lines)+'\n').encode(),capture_output=True,env=E).stdout.decode()
    r=[];c=[]
    for y in o.split('\n'):
        if y=='.': r.append(c); c=[]
        elif y: c.append(y)
    return r
R=random.Random(seed); SHOW=os.environ.get('SHOW','t').split(',')
def topo(name,commits,qs):
    d=f'{W}/{name}'; os.makedirs(d); g(d,'init','-q'); tr=g(d,'mktree',inp=b'').strip(); ids=[]
    for i,(t,ps) in enumerate(commits):
        a=['commit-tree',tr,'-m',f'c{i}']
        for p in ps:a+=['-p',ids[p]]
        ids.append(g(d,*a,t=t).strip())
    nm={h:f'c{i}' for i,h in enumerate(ids)}
    ls=[];ref=[]
    for f,push,hide in qs:
        ls.append('\t'.join(['W',d,f]+[ids[i] for i in push]+['^'+ids[i] for i in hide]))
        o=(['--topo-order'] if 't' in f else [])+(['--first-parent'] if '1' in f else [])+(['-n3'] if '3' in f else [])
        ref.append([nm[x] for x in g(d,'rev-list',*o,*[ids[i] for i in push],*['^'+ids[i] for i in hide]).split()])
    got=[[nm.get(x,x) for x in b] for b in bl(ls)]
    assert len(got)==len(ref),(len(got),len(ref)); return got,ref
def wr(d,p,c='1\n'):
    f=os.path.join(d,p); os.makedirs(os.path.dirname(f),exist_ok=True); open(f,'w').write(c)
MODES={'i':['--ignored','-unormal'],'ia':['--ignored','-uall'],'':['-unormal'],'a':['-uall'],'U':['-uno'],'Ui':['-uno','--ignored']}
def status(d):
    got=bl([f'S\t{d}\t{m}' for m in MODES]); ref=[[y for y in g(d,'status','--porcelain','--no-renames',*o).split('\n') if y] for o in MODES.values()]
    return dict(zip(MODES,got)),dict(zip(MODES,ref))
if what=='min':
    q=[('t',[5],[]),('',[5],[]),('t',[3,4],[]),('t',[4,3],[]),('t3',[5],[]),('t1',[5],[]),('t',[5],[1])]
    a,b=topo('m',[(10,[]),(20,[0]),(30,[0]),(40,[1]),(50,[2]),(60,[3,4])],q)
    for x,y,z in zip(q,a,b): print(x,'blood',x and y,'git',z,'OK' if y==z else 'DIFF')
    d=W+'/s'; os.makedirs(d); g(d,'init','-q'); wr(d,'.gitignore','*.o\nbuild/\n'); g(d,'add','.'); g(d,'commit','--allow-empty','-qm','i')
    os.makedirs(d+'/build/empty'); wr(d,'new/f'); wr(d,'new/x.o'); wr(d,'objs/y.o')
    a,b=status(d)
    for m in MODES: print(repr(m),a[m],'GIT',b[m],'OK' if a[m]==b[m] else 'DIFF')
elif what=='topo':
    bad={};tot=0
    for k in range(n):
        N=R.randint(3,25); style=R.choice(['inc','eq','skew','inc']); cs=[]
        for i in range(N):
            t=i*10 if style=='inc' else R.randint(0,3) if style=='eq' else R.randint(0,300)
            ps=[] if i==0 or R.random()<.05 else R.sample(range(max(0,i-6),i),min(i,R.choice([1,1,1,2,2,3]),6))
            cs.append((t,ps))
        qs=[]
        for f in ['t','t1','t3','']*3:
            qs.append((f,[N-1] if R.random()<.4 else R.sample(range(N),R.randint(1,min(3,N))),R.sample(range(N),R.randint(0,2) if R.random()<.5 else 0)))
        a,b=topo(f'r{k}',cs,qs)
        for x,y,z in zip(qs,a,b):
            key=(style,x[0]); c=bad.setdefault(key,[0,0]); c[1]+=1
            if y!=z:
                c[0]+=1
                if x[0] in SHOW and c[0]<=2: print('DIFF',style,x,cs,'\n  b',y,'\n  g',z)
        shutil.rmtree(f'{W}/r{k}')
    for k in sorted(bad): print(k,'diff %d of %d'%tuple(bad[k]))
else:
    cnt={m:[0,0] for m in MODES}; shown=0
    for k in range(n):
        d=f'{W}/s{k}'; os.makedirs(d); g(d,'init','-q'); D=['','a','b','a/c','a/d','b/e','ign','b/ign','a/c/f','g','g/h']; F=['x.o','y.txt','z.o','k.log','w']
        wr(d,'root.txt'); wr(d,'.gitignore',R.choice(['*.o\nign/\n','*.o\n!z.o\n','ign\n*.log\n','/a/c/\n*.o\n','g/*\n!g/h\n','a/*\n!a/d/\n*.o\n','*\n!*/\n!y.txt\n']))
        for _ in range(R.randint(0,5)): wr(d,os.path.join(R.choice(D),R.choice(F)))
        g(d,'add','-A','.'); 
        if R.random()<.3:
            wr(d,'a/x.o'); g(d,'add','-f','a/x.o')
        g(d,'commit','--allow-empty','-qm','i')
        for _ in range(R.randint(1,9)): wr(d,os.path.join(R.choice(D),R.choice(F)))
        for _ in range(R.randint(0,3)): os.makedirs(os.path.join(d,R.choice(D),R.choice(['e1','ign','e2/e3'])),exist_ok=True)
        if R.random()<.35: wr(d,R.choice(['a','b','g','b/e'])+'/.gitignore',R.choice(['*.txt\n','!x.o\n','w\n','*\n']))
        if R.random()<.25:
            s=os.path.join(d,R.choice(D[1:]),'sub'); os.makedirs(s,exist_ok=True); g(s,'init','-q'); R.random()<.5 and wr(s,'inner.txt')
        if R.random()<.25:
            p=os.path.join(d,R.choice(D)); os.makedirs(p,exist_ok=True); os.symlink('nowhere',p+'/lnk'+R.choice(['','.o']))
        a,b=status(d); keep=0
        for m in MODES:
            cnt[m][1]+=1
            if a[m]!=b[m]:
                cnt[m][0]+=1
                if shown<int(sys.argv[5]) and (m in('i',) or R.random()<.1) and not keep:
                    shown+=1; keep=1; print('DIFF',repr(m),d,'\n  b-g',sorted(set(a[m])-set(b[m])),'\n  g-b',sorted(set(b[m])-set(a[m])),'order-only' if sorted(a[m])==sorted(b[m]) else '')
        if not keep: shutil.rmtree(d)
    print({m:'%d/%d'%tuple(c) for m,c in cnt.items()})
