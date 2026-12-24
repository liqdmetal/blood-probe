import sys,random,json,subprocess,tomli,copy,collections
from tgen import *
L='/home/a3090/blood-r13/lanes/structures/'
rnd=random.Random(int(sys.argv[1])); N=int(sys.argv[2]); SHOW=int(sys.argv[3])
def comments(d):
    # crude tokenizer for comments
    out=[];i=0;n=len(d)
    while i<n:
        if d.startswith('"""',i):
            i+=3
            while not d.startswith('"""',i): i+=2 if d[i]=='\\' else 1
            i+=3
            while i<n and d[i]=='"': i+=1
        elif d.startswith("'''",i):
            i=d.index("'''",i+3)+3
            while i<n and d[i]=="'": i+=1
        elif d[i]=='"':
            i+=1
            while d[i]!='"': i+=2 if d[i]=='\\' else 1
            i+=1
        elif d[i]=="'": i=d.index("'",i+1)+1
        elif d[i]=='#':
            j=d.find('\n',i); j=n if j<0 else j
            out.append(d[i:j].rstrip()); i=j
        else: i+=1
    return collections.Counter(out)
def paths(t,p=()):
    if isinstance(t,dict):
        for k,v in t.items(): yield p+(k,); yield from paths(v,p+(k,))
    elif isinstance(t,list):
        for i,v in enumerate(t): yield p+(i,); yield from paths(v,p+(i,))
def get(t,p):
    for k in p: t=t[k]
    return t
def pstr(p,g,t):
    s=''
    for i,k in enumerate(p):
        if isinstance(k,int):
            r=rnd.random()
            if r<.3 and i: s+='.%d'%k
            elif r<.5: s+='[%d]'%(k-len(get(t,p[:i])))
            else: s+='[%d]'%k
        else: s+=('.' if i else '')+(k if bare(k) and not k.isdigit() else g.st(k,True) if not k.isdigit() else k)
    return s
def prune(v):
    if isinstance(v,dict):
        return {k:q for k,x in v.items() for q in [prune(x)] if q not in({},[])}
    if isinstance(v,list): return [prune(x) for x in v]
    return v
cs=[]
for i in range(N):
    v11=rnd.randrange(2); g=G(rnd,v11); _,d=g.doc(); t=tomli.loads(d); b=d.encode().hex()
    r=rnd.random()
    if r<.35: cs.append(('f',v11,d,t,f'f {v11} {b} {rnd.randrange(2)}',None)); continue
    old=None; m=copy.deepcopy(t); ops='';desc=[];kind='e'
    for _ in range(rnd.choice([1,1,1,2,3])):
        ps=list(paths(m)); 
        if rnd.random()<.35 and ps:
            p=rnd.choice(ps); s=pstr(p,g,m); q=get(m,p[:-1]); del q[p[-1]]; ops+=' d '+(s.encode().hex()); desc.append(('del',s))
        else:
            if ps and rnd.random()<.55: p=rnd.choice(ps); 
            else:
                tb=[()]+[x for x in ps if isinstance(get(m,x),dict)]; p=rnd.choice(tb)+tuple(rnd.choice(['new','n2','a','b','z z','7']) for _ in range(rnd.choice([1,1,2])))
            s=pstr(p,g,m) if all(isinstance(k,str) or True for k in p) else ''
            while True:
                v,x=g.val(2)
                if '\n' not in x or v11: break
            try: xv=tomli.loads('a='+x)['a']
            except Exception: continue
            q=m;ok=True
            for k in p[:-1]:
                if isinstance(q,dict): q=q.setdefault(k,{})
                elif isinstance(q,list) and isinstance(k,int): q=q[k]
                else: ok=False;break
            if not ok or not isinstance(q,(dict,list)) or isinstance(q,list) and not isinstance(p[-1],int): ops+=' s %s %s'%(s.encode().hex(),x.encode().hex());desc.append(('BADset',s,x)); kind='x'; break
            old=q[p[-1]] if (isinstance(q,list) or p[-1] in q) else None; q[p[-1]]=xv; ops+=' s %s %s'%(s.encode().hex(),x.encode().hex()); desc.append(('set',s,x,type(old).__name__))
    if not ops: continue
    if '  ' in ops: ops=ops.replace('  ',' ')
    cs.append((kind,v11,d,m,f'e {v11} {b}{ops}',desc))
cs=[c for c in cs if c[4].split(' ').count('')==0]
p=subprocess.run([L+'pr_toml'],input=''.join(c[4]+'\n' for c in cs).encode(),capture_output=True)
got=p.stdout.decode().split('\n')[:-1]
if p.returncode or len(got)!=len(cs): print('rc',p.returncode,p.stderr[-300:],len(got),len(cs)); 
errs=collections.Counter(); bad=collections.Counter(); ex={}
def B(k,*a):
    bad[k]+=1
    if bad[k]<=SHOW: print('BAD',k,*[repr(x)[:700] if not isinstance(x,str) else x for x in a],sep='\n   ')
for (k,v,d,m,ln,desc),g in zip(cs,got):
    if k=='f':
        a=g.split(' ')
        if a[0]!='OK': B('fmt-err',g,d);continue
        o=bytes.fromhex(a[1]).decode()
        if a[2]!='same': B('fmt-idem',repr(d),repr(o))
        try: w=(tomli if v else __import__('tomllib')).loads(o)
        except Exception as e: B('fmt-invalid',repr(e),repr(d),repr(o));continue
        if norm(w)!=norm(m): B('fmt-value',repr(d),repr(o))
        if comments(d)!=comments(o): B('fmt-comments',repr(d),repr(o),comments(d)-comments(o),comments(o)-comments(d))
    else:
        if g.startswith('ERR'): 
            z=re.sub(r"'.*'|\d+",'*',g); errs[(k,desc[-1][0] if len(desc)==1 else 'multi',z)]+=1; ex.setdefault((k,z),(d,desc)); continue
        if k=='x': B('should-fail',repr(d),desc,repr(bytes.fromhex(g[3:]).decode())); continue
        o=bytes.fromhex(g[3:]).decode()
        w=(tomli if v else __import__('tomllib')).loads(o)
        if norm(w)!=norm(m):
            if norm(prune(w))==norm(prune(m)): errs['prune-only-'+desc[-1][0]]+=1; ex.setdefault('prune'+(desc[0][0] if len(desc)==1 else 'multi'),(d,desc,o))
            else: B('edit-value',repr(d),desc,repr(o))
        elif len(desc)==1 and desc[0][0]=='set' and desc[0][3] not in('list','dict'):
            lost=comments(d)-comments(o)
            if lost: errs['set-lost-comment']+=1; ex.setdefault('lost',(d,desc,o))
print('seed',sys.argv[1],'cases',len(cs),'bad',dict(bad))
if SHOW>1:
    for a,b in errs.most_common(): print(' ',b,a)
    for a,b in ex.items(): print('EX',a,*[repr(x)[:500] for x in b],sep='\n     ')
