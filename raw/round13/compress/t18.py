import sys; wh=sys.argv[1]; sd=sys.argv[2]; n_=sys.argv[3]
sys.argv=['x',wh,sd,'0']; exec(open('t9.py').read())
C=collections.Counter();ex={}
if wh=='tar': tl_=tl
def note(k,m):
    C[k]+=1
    if k not in ex or len(ex[k])>len(m): ex[k]=m
if wh=='tar':
    exec(open('t5.py').read().split('cs=[];fs=[]')[0].replace('sys.argv[1]','0').replace('sys.argv[2]','0'))
    R.seed(int(sd)); tl_=tl
eqm=lambda x,y: x[:7]==y[:7] and abs(x[7]-y[7])<2 and x[8:]==y[8:]
for r in range(int(n_)):
    ms=[]
    for _ in range(60):
        s=seedf(); ms+=[mut(s) for _ in range(6)]
    if wh=='tar':
        for m,(s,o) in zip(ms,call([(10,2,4096,b'',m) for m in ms],'pr_arch')):
            try: e=tl_(m)
            except Exception as x: e=None; er=type(x).__name__
            if e is None: note(('ref rej',s),m); continue
            if s: note(('blood rej',re.sub(rb'\d+',b'N',o)),m); continue
            try: b=btl(o)
            except Exception as x: note(('parse',str(x)[:50]),m); continue
            if len(b)!=len(e): note(('count',),m)
            else:
                for x,y in zip(b,e):
                    for i,fnm in enumerate('path link kind size mode uid gid mtime uname gname data'.split()):
                        if (abs(x[i]-y[i])>1 if i==7 else x[i]!=y[i]): note(('field',fnm),m)
                note(('both ok',),m)
    elif wh=='zip':
        for m,(s,o) in zip(ms,call([(1,0,0,b'',m) for m in ms],'pr_arch')):
            try: z=zipfile.ZipFile(io.BytesIO(m)); e=[(i.filename,z.read(i)) for i in z.infolist()]
            except Exception as x: e=None
            if s: note(('blood rej',e is None),m); continue
            f=fields(o); b=[(f[i].decode(),f[i+4]) for i in range(0,len(f),5)]
            if e is None: note(('ref rej',any(x[1].startswith(b'Error.') for x in b)),m)
            else: note(('same' if b==e else 'DIFF',),m)
    elif wh=='arrow':
        for m,(s,o) in zip(ms,call([(20,8,0,b'',m) for m in ms],'pr_col')):
            try: e=rd(m,0)
            except Exception as x: e=None
            if s or e is None: note(('rej',s,e is None,o if s else ''),m); continue
            try: note(('same' if same(rd(o,0),e) else 'DIFF',),m)
            except Exception as x: note(('exc',str(x)[:60]),m)
    else:
        q=[]; 
        for m,(s,o) in zip(ms,call([(30,1,0,b'',m) for m in ms],'pr_col')):
            try: e=pq.read_table(io.BytesIO(m)).column('b').to_pylist(); 
            except Exception as x: e=None
            if s or e is None or o.startswith(b'Error'): note(('rej',s,e is None,re.sub(rb'\d+',b'N',o[:50]) if s or e is not None else ''),m); continue
            nn=[x for x in e if x is not None]
            try: note(('same' if o.split(b'\n')[0]==b'%d %d'%(len(nn),len(e)-len(nn)) and int(o.split(b'\n')[1])==sum(nn) else 'DIFF',),m)
            except TypeError: note(('typ',),m)
print(wh,sd,sum(C.values()))
for i,(k,v) in enumerate(sorted(C.items(),key=str)):
    print(v,k,len(ex[k]),i); open(L+f'd18_{wh}_{sd}_{i}','wb').write(ex[k])
