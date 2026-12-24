import random,subprocess,sys,os,tempfile,json
L='/home/a3090/blood-r13/lanes/verifyb1'; RG='/home/a3090/blood-build/ref/rg'
r=random.Random(int(sys.argv[1])); N=int(sys.argv[2]); d=tempfile.mkdtemp(dir=L); os.chdir(d)
def run(b,a):
    p=subprocess.run([b,'--no-config','--color=never']+a,capture_output=True,timeout=20)
    return p.returncode,p.stdout
def js(o):
    out=[]
    for l in o[1].splitlines():
        try: j=json.loads(l)
        except Exception: out.append(l); continue
        if j['type'] in('match','context'): out.append(j)
        elif j['type']=='end': out.append((j['data']['stats']['matched_lines'],j['data']['stats']['matches']))
    return o[0],out
def go(name,gen,norm=lambda x:x):
    st=dict(n=0,basebad=0,newbad=0,regress=0); ex=[]
    for _ in range(N):
        txt,args=gen(); open('f','wb').write(txt)
        a,b,c=[norm(run(x,args+['f'])) for x in (RG,L+'/base/bgrep',L+'/new/bgrep')]
        if a[0]==2: continue
        st['n']+=1
        if b!=a: st['basebad']+=1
        if c!=a: st['newbad']+=1; ex.append((b==a,txt,args,a,b,c)); st['regress']+= b==a
    print(name,st); ex.sort(key=lambda e:-e[0])
    for e in ex[:5]: print('   ','REGRESSION' if e[0] else 'same-bad',str(e[1:])[:1100])
def text():
    return ''.join(r.choice(['a','b','c',' ','\n','\n','B','é','X']) for _ in range(r.randrange(0,14))).encode()
atoms=[r'\W*',r'\s*',r'x*',r'b\n|',r'\n',r'a|\n',r'b\nc|',r'\w+\n|x*',r'(a)\n(b)|c*',r'^',r'$',r'\n*',r'[^a]*',r'(?s:.)*?',r'\s+',r'b?\n?',r'\n\n|a*',r'(?m)^\s*$',r'\z',r'\n|$']
def g_json(): 
    a=['-U','--json',r.choice(atoms)]
    if r.random()<.2: a[1:1]=['-C1']
    if r.random()<.1: a[1:1]=['--multiline-dotall']
    if r.random()<.1: a[1:1]=['-m','1']
    return text(),a
go('json',g_json,js)
go('json-r',lambda:(lambda t,a:(t,a[:2]+['-r','<$0$1>']+a[2:]))(*g_json()),js)
go('vimgrep',lambda:(text(),['-U','--vimgrep']+r.choice([[],[],['-C1'],['-v'],['-o'],['-b']])+[r.choice(atoms)]))
sc=['foo','F','é','É',r'\p{Lu}',r'\p{Ll}',r'\pL',r'\w',r'\d',r'\.',r'\n',r'\x41',r'\x61',r'\u{41}','[a-z]','[A-Z]','[[:upper:]]','[[:lower:]]',r'[\w&&[^\d]]','[^x]','[]a]','[-a]','(?i:B)','(?i)','(?x) ','# q\n','(?P<Nm>a)',r'\b{start}',r'\<',r'(?:\w)','.','^','$','a{2}','[é-ü]',r'[\p{Lu}a]','|','*','+',r'\bA',r'\-',r'\u0041',r'\t','[[a]--[b]]','[a--b]']
def g_sc():
    t=''.join(r.choice(['fooA','FOO','foo','a','A','é','É','1',' ','\n','b','B','x','X','.']) for _ in range(12)).encode()
    pats=[''.join(r.choice(sc) for _ in range(r.randrange(1,4))) for _ in range(r.choice([1,1,1,2]))]
    a=['-S']+r.choice([[],[],[],['-w'],['-F'],['-x']])
    for p in pats: a+=['-e',p]
    return t,a
go('smart',g_sc)
def g_nb():
    p=''.join(r.choice([r'\b{start}',r'\b{end}',r'\b{start-half}',r'\b{end-half}','a','foo',r'\b',r'\B',r'\w',r'a{2}','(?=a)',r'(a)\1',r'\b{2}','.','|']) for _ in range(r.randrange(1,4)))
    return text()+b'\nfoo afoo aa\n',['--engine','auto','-o',p]
go('auto',g_nb)
