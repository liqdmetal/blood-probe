import os,random,subprocess,sys,shutil
L='/home/a3090/blood-r13/lanes/texttools'
GD=L+'/ref/git-2.47.1'
ENV=dict(os.environ,GIT_EXEC_PATH=GD,HOME=L+'/ghome',GIT_CONFIG_NOSYSTEM='1',GIT_AUTHOR_NAME='A U',GIT_AUTHOR_EMAIL='a@x',GIT_COMMITTER_NAME='C O',GIT_COMMITTER_EMAIL='c@x',GIT_TEMPLATE_DIR='',LC_ALL='C')
os.makedirs(L+'/ghome',exist_ok=True)
def git(repo,*a,inp=None,env=None,ok=False):
    e=dict(ENV); e.update(env or {})
    r=subprocess.run([GD+'/git','-C',repo,*a],input=inp,capture_output=True,env=e)
    if r.returncode and not ok: raise RuntimeError((a,r.stderr))
    return r.stdout if r.returncode==0 else None
def blood(lines):
    r=subprocess.run([L+'/pr_git'],input='\n'.join(lines).encode()+b'\n',capture_output=True)
    bl=r.stdout.split(b'\x01\n')
    if r.returncode or len(bl)-1!=len(lines): print('DIED',r.returncode,len(bl)-1,len(lines),lines[min(len(bl)-1,len(lines)-1)],r.stderr[-300:])
    return bl[:-1]
import re
PH=re.compile(rb'(---|[+]{3}) [ab]/.*\n')
def main(seed,n,base):
    rnd=random.Random(seed); fails={}; cnt={}
    def rep(kind,info,exp,got):
        fails[kind]=fails.get(kind,0)+1
        if fails[kind]<=4:
            es,gs=exp.split(b'\n'),got.split(b'\n')
            print('FAIL',kind,info); print('  only git  ',[x for x in es if x not in gs][:6]); print('  only blood',[x for x in gs if x not in es][:6]); 
            if sorted(es)==sorted(gs): print('  ORDER only')
    names=['a','b','a.b','a-b','ab','foo','foo.txt','x y','foo.o','B','é','.hid','a+','#h','!n','tail ','build','a0','[z]','q?']
    for it in range(n):
        repo=f'{base}/r{seed}_{it}'; shutil.rmtree(repo,ignore_errors=True); os.makedirs(repo)
        fmt=rnd.choice(['sha1','sha1','sha256'])
        git(repo,'init','-q','-b','main','--object-format='+fmt); 
        git(repo,'config','core.quotepath','false'); git(repo,'config','gc.auto','0'); 
        iv=rnd.choice(['2','3','4']); git(repo,'config','index.version',iv)
        def rp(d=0):
            p=rnd.choice(names)
            while d<4 and rnd.random()<.45: p+='/'+rnd.choice(names); d+=1
            return p
        def mut(k):
            for _ in range(k):
                op=rnd.random(); p=repo+'/'+rp()
                try:
                    if op<.6:
                        os.makedirs(os.path.dirname(p),exist_ok=True)
                        if os.path.islink(p): os.unlink(p)
                        body=b'\n'.join(rnd.choice([b'x',b'y',b'zz',b'foo %d'%rnd.randrange(9)]) for _ in range(rnd.randrange(12)))
                        with open(p,'wb') as f: f.write(body)
                        if rnd.random()<.2: os.chmod(p,0o755)
                    elif op<.68:
                        os.makedirs(os.path.dirname(p),exist_ok=True); os.symlink(rnd.choice(names),p)
                    elif op<.85:
                        if os.path.isdir(p) and not os.path.islink(p): shutil.rmtree(p)
                        else: os.unlink(p)
                    elif op<.92: os.makedirs(p,exist_ok=True)
                    else: os.chmod(p,rnd.choice([0o755,0o644]))
                except OSError: pass
        def ign():
            pats=['*.o','foo','/foo','foo/','a/b','**/b','a/**','!foo.o','!a','build/','x y','tail\\ ','tail ','\\#h','\\!n','#c','[a-c]','a?b','*.txt','!/foo','*','!*/','!*.txt','a/*/b','**/foo/*','/a*','[!a]','[^a]','\\[z\\]','[[]z]','q\\?','.*','foo/**/b','a/','[[:alpha:]]','é','?','!a/','a**','b/**/','**','!**/b','[a','a\\','a/b/','foo//','[]a]','[a-]','[--0]','[z-a]','\t','','  ','foo\r']
            d=rnd.choice(['']*2+[x for x in ('a','foo','b','build') if os.path.isdir(repo+'/'+x) and not os.path.islink(repo+'/'+x)])
            t='\n'.join(rnd.choice(pats) for _ in range(rnd.randrange(1,6)))
            if rnd.random()<.7:t+='\n'
            f=(repo+'/'+d+'/.gitignore') if rnd.random()<.8 else repo+'/.git/info/exclude'
            os.makedirs(os.path.dirname(f),exist_ok=True)
            try: open(f,'w').write(t)
            except OSError: pass
        t=1700000000; heads=[]
        nc=rnd.randrange(1,16)
        for c in range(nc):
            mut(rnd.randrange(1,6)); git(repo,'add','-A','-f')
            tree=git(repo,'write-tree').strip().decode()
            t+=rnd.choice([0,1,1,5,-3,100,-50])
            np=0 if not heads else rnd.choice([1,1,1,1,2,2,3,0] if c>1 else [1])
            ps=[]
            for _ in range(np):
                x=rnd.choice(heads[-5:]); 
                if x not in ps: ps.append(x)
            d=f'{t} {rnd.choice(["+0000","-0730","+0545"])}'
            co=git(repo,'commit-tree',tree,*sum([['-p',x] for x in ps],[]),'-m',f'c{c}',env={'GIT_AUTHOR_DATE':d,'GIT_COMMITTER_DATE':d}).strip().decode()
            heads.append(co)
            if rnd.random()<.3: git(repo,'update-ref','refs/heads/'+rnd.choice(['x','dev','fe/a','fe/b','v.1','tags/t','a@b','x-1-gabc']),co,ok=True)
            if rnd.random()<.2: git(repo,'tag','-f','-a','-m','m',rnd.choice(['t1','t2','x','rel/1']),co,ok=True)
            if rnd.random()<.1: git(repo,'tag','-f',rnd.choice(['lt','dev','x']),co,ok=True)
            if rnd.random()<.1: git(repo,'update-ref','refs/remotes/o/main',co); git(repo,'symbolic-ref','refs/remotes/o/HEAD','refs/remotes/o/main')
            if rnd.random()<.15: git(repo,'pack-refs','--all')
            if rnd.random()<.12: git(repo,'repack','-q','-a','-d','--depth=%d'%rnd.choice([1,5,40]),'--window=20')
            if rnd.random()<.05: git(repo,'repack','-q','-d')
            # clean the index vs worktree conflict D/F
            git(repo,'update-ref','refs/heads/main',co)
        if rnd.random()<.3: git(repo,'-c','repack.usedeltabaseoffset=%s'%rnd.choice(['true','false']),'repack','-q','-a','-d','-f')
        # dirty
        for _ in range(rnd.choice([0,0,1,2,3])): ign()
        mut(rnd.randrange(0,8))
        if rnd.random()<.6: git(repo,'add','-A',ok=True)
        mut(rnd.randrange(0,8))
        if rnd.random()<.3: git(repo,'add','-N',rnd.choice(names),ok=True)
        if rnd.random()<.2: 
            fs=git(repo,'ls-files','-z').split(b'\0')[:-1]
            if fs: git(repo,'rm','-q','--cached','-f','--',rnd.choice(fs).decode(),ok=True)
        if rnd.random()<.2:
            fs=git(repo,'ls-files','-s','-z').split(b'\0')[:-1]
            if fs:
                m,p=rnd.choice(fs).split(b'\t'); mo,o,_=m.split()
                st=rnd.sample([1,2,3],rnd.randrange(1,4))
                git(repo,'update-index','-z','--index-info',inp=b'0 '+b'0'*len(o)+b'\t'+p+b'\0'+b''.join(b'%s %s %d\t%s\0'%(mo,o,s,p) for s in sorted(st)),ok=True)
        if rnd.random()<.15:
            d=repo+'/'+rnd.choice(['a','sub','foo/n']); 
            try:
                if not os.path.exists(d): os.makedirs(d); git(d,'init','-q'); open(d+'/f','w').write('1')
            except OSError: pass
        if rnd.random()<.2: git(repo,'checkout','-q','--detach',ok=True)
        if rnd.random()<.2:
            fs=git(repo,'ls-files','-z').split(b'\0')[:-1]
            if fs: git(repo,'update-index','--skip-worktree','--',rnd.choice(fs).decode(),ok=True)
        cmds=[];exp=[]
        def add(c,e): cmds.append('\t'.join(c)); exp.append(e)
        for m,a in (('normal',['-unormal']),('all',['-uall']),('no',['-uno']),('ign',['-unormal','--ignored']),('ignall',['-uall','--ignored'])):
            o=git(repo,'--no-optional-locks','status','--porcelain','-z','--no-renames','--ignore-submodules=none',*a)
            add(['status',repo,m],b''.join(x+b'\n' for x in o.split(b'\0')[:-1]))
        add(['refs',repo,''],b''.join((b'ref:'+x.split(b'|')[2] if x.split(b'|')[2] else x.split(b'|')[0])+b' '+x.split(b'|')[1]+b'\n' for x in git(repo,'for-each-ref','--format=%(objectname)|%(refname)|%(symref)').split(b'\n') if x))
        o=git(repo,'ls-files','-s','-z').split(b'\0')[:-1]
        add(['ls',repo],b''.join(x.replace(b'\t',b' ',1)+b'\n' for x in o))
        # objects
        al=[x.split() for x in git(repo,'cat-file','--batch-all-objects','--batch-check').decode().split('\n') if x]
        add(['cat',repo]+[x[0] for x in al],b''.join(f'{x[0]} {x[1].capitalize()} {x[2]} {x[1].capitalize()} {x[2]}\n'.encode() for x in al))
        bases=['HEAD','@','main','x','dev','fe/a','t1','t2','lt','o','v.1','heads/x','tags/x','refs/heads/x','rel/1','tags/t','o/main','nope','a@b']+[h[:k] for h in heads[-3:] for k in (4,7,len(h))]+[rnd.choice(al)[0][:rnd.choice([3,4,5,8])] for _ in range(4)]+['','HEAD~','x-1-gabc']
        sfx=['','~','^','~2','^2','^0','~0','^{}','^{commit}','^{tree}','^{tag}','^{blob}','^^','~1^2','^2~1','^3','^{object}',':a',':foo',':a/b','^{tree}:a','~1:foo.txt',':a/',':',':/a',':./a','^{commit}^{tree}','^{tree}^{commit}','~1~1','^{commit}~1',':nope','^-','^@','@{0}','^{/c1}']
        for _ in range(40):
            s=rnd.choice(bases)+rnd.choice(sfx)
            o=git(repo,'-c','core.warnambiguousrefs=false','rev-parse','--verify','-q',s,ok=True)
            add(['rev',repo,s],o if o else b'ERR\n')
        revs=[h for h in heads]
        for _ in range(12):
            k=rnd.choice(['one','two','range','sym','neg'])
            a,b=rnd.choice(revs),rnd.choice(revs)
            sp={'one':[a],'two':[a,b],'range':[a+'..'+b],'sym':[a+'...'+b],'neg':[a,'^'+b]}[k]
            topo=rnd.random()<.4; fp=rnd.random()<.25; mx=rnd.choice([0,0,0,1,3])
            g=['rev-list']+(['--topo-order'] if topo else [])+(['--first-parent'] if fp else [])+(['--max-count=%d'%mx] if mx else [])+sp
            add(['walk',repo,'topo' if topo else 'date','fp' if fp else '-',str(mx)]+sp,git(repo,*g))
            add(['mb',repo,a,b],git(repo,'merge-base','--all',a,b,ok=True) or b'')
            pf=rnd.choice(['','','a','foo','a/b','foo/'])
            z='0'*len(a)
            o=git(repo,'diff-tree','-r','--no-renames','-z',a+'^{tree}',b+'^{tree}',*(['--',pf] if pf else [])).split(b'\0')[:-1]
            rows=[]
            for m,p in zip(o[::2],o[1::2]):
                m=m[1:].split(); rows.append((p,b' '.join(m[:2]+[b'-' if x==z.encode() else x for x in m[2:4]]+[p])+b'\n',m))
            out=[]
            for p,r,m in rows:out.append(r)
            add(['tdiff',repo,a,b,pf],b''.join(out))
        bl=[x[0] for x in al if x[1]=='blob']
        for _ in range(6):
            a,b=rnd.choice(bl),rnd.choice(bl)
            if a==b: continue
            o=git(repo,'diff','--no-ext-diff',a,b,ok=True).split(b'\n',2)
            add(['patch',repo,a,b],(o[2] if len(o)>2 else b''))
        got=blood(cmds)
        for c,e,g in zip(cmds,exp,got):
            k=c.split('\t')[0]
            if k=='status': k+=c.split('\t')[2]
            cnt[k]=cnt.get(k,0)+1
            if k=='patch': g=g.split(b'\n',2)[2] if g.count(b'\n')>1 else g; 
            if k=='tdiff' : e=b''.join(sorted(e.splitlines(True)));g=b''.join(sorted(g.splitlines(True)))
            if k.startswith('status'): e=b''.join(sorted(e.splitlines(True)));g=b''.join(sorted(g.splitlines(True)))
            if k=='cat': g=g.replace(b'ObjectKind.',b'')
            if k=='patch': e=PH.sub(b'',e);g=PH.sub(b'',g)
            if k=='rev' and (c.endswith(':') or ':./' in c or '^{/' in c or c.endswith('/')): continue
            if e!=g: rep(k,c[:400],e,g)
        if not any(1 for c,e,g in zip(cmds,exp,got) if 0): 
            if '--keep' not in sys.argv: pass
    print('counts',cnt); print('fails',fails)
main(int(sys.argv[1]),int(sys.argv[2]),L+'/repos')
