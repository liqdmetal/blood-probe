import random,subprocess,sys,os,re
L='/home/a3090/blood-r13/lanes/verifyb1'; R=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
import yaml, ruamel.yaml
CL=getattr(yaml,'CLoader',None); print('CLoader',CL)
def ev(doc,loader):
    out=[]
    try:
        for e in yaml.parse(doc,Loader=loader):
            t=type(e).__name__
            if t=='MappingStartEvent': out.append('+MAP'+(' &'+e.anchor if e.anchor else ''))
            elif t=='SequenceStartEvent': out.append('+SEQ'+(' &'+e.anchor if e.anchor else ''))
            elif t=='MappingEndEvent': out.append('-MAP')
            elif t=='SequenceEndEvent': out.append('-SEQ')
            elif t=='AliasEvent': out.append('=ALI *'+e.anchor)
            elif t=='ScalarEvent': out.append('=VAL'+(' &'+e.anchor if e.anchor else '')+' '+e.value)
        return out
    except yaml.YAMLError: return 'ERR'
def comp(doc):
    try: yaml.compose(doc,Loader=yaml.SafeLoader); return True
    except yaml.YAMLError: return False
def bev(t):
    if 'ERR ' in t: return 'ERR'
    out=[]
    for l in t.split('\n'):
        l=re.sub(r' (\[\]|\{\})','',l,count=1) if l[:4] in('+MAP','+SEQ') else l
        l=re.sub(r' <[^>]*>','',l)
        if l.startswith('=VAL'): l=re.sub(r"^(=VAL(?: &\S+)?) [:'\"|>]",r'\1 ',l)
        if l[:4] in('+MAP','+SEQ','-MAP','-SEQ','=ALI','=VAL'): out.append(l.rstrip())
    return out
def blood(b,docs):
    p=subprocess.run([f'{L}/{b}/pr_vyaml'],input='\x01'.join(docs).encode(),capture_output=True,timeout=60)
    return p.stdout.decode().split('====\n')[:-1]
tok=['&a','&b','!t','!!str','!<x>','*a','*b','[',']','{','}',',',':','a','b c','"q"',"'s'",'\n','\n  ','- ','? ',' ',' ',' ','\n- ','# c',': ',' : ']
def rnd():
    k=R.randrange(3)
    if k==0: return ''.join(R.choice(tok) for _ in range(R.randrange(1,9)))+'\n'
    def node(d):
        p=R.choice(['','','&a ','&b ','!t ','&a !t ','!t &b ','&a','!t','&a\n ','!!str '])
        c=R.randrange(5) if d else 4
        if c==0: return p+'['+', '.join(node(d-1) for _ in range(R.randrange(3)))+']'
        if c==1: return p+'{'+', '.join(node(d-1)+R.choice([': ',' : '])+node(d-1) for _ in range(R.randrange(3)))+'}'
        return R.choice([p+'x',p+'"q"','*a','*b',p+"'s'",'y'])
    o=R.choice(['','&a\n','&b\n','&a !t\n','!t\n','- &a z\n- &a\n  ','k: &a 1\nm: &b\n  '])
    n=node(2)
    return o+n+R.choice(['\n',' : v\n',': v\n',' : *a\n',' : &b [*a, *b]\n'])
docs=[rnd() for _ in range(N)]
B=blood('base',docs); C=blood('new',docs)
assert len(B)==len(C)==N
st={}; ex={}
for d,b,c in zip(docs,B,C):
    if b==c: st['same']=st.get('same',0)+1; continue
    pe=ev(d,yaml.SafeLoader); ce=ev(d,CL) if CL else None; co=comp(d); bb,cc=bev(b),bev(c)
    # alias validity: compose
    exp='ERR' if not co else pe
    k=('ok->err' if bb!='ERR' and cc=='ERR' else 'err->ok' if bb=='ERR' and cc!='ERR' else 'err->err' if bb=='ERR' else 'ok->ok', 'py='+('ERR' if exp=='ERR' else 'ok'), 'libyaml='+('ERR' if ce=='ERR' else 'ok'), 'new==py' if exp==cc else 'new!=py')
    st[k]=st.get(k,0)+1; ex.setdefault(k,[]).append(d)
print('yaml',N)
for k,v in sorted(st.items(),key=str): print('  ',k,v,sorted(ex.get(k,[]),key=len)[:5] if k!='same' else '')
# md
G='/home/a3090/blood-build/ref/cmark-gfm'
mt=['a','b.c','a_b','@','@c.de','\\_','\\-','\\.','\\\\','\\','\\+','\\@','\\*','_','*','.',' ',' ','ww','mailto:','xmpp:','/x','https://','www.a.b','`x`','[','](u)','<','>','!','-','+','é','&amp;','\n','x@y.z','\\w','~~']
st=dict(n=0,basebad=0,newbad=0,regress=0); ex=[]
def nm(x): return x
mds=[''.join(R.choice(mt) for _ in range(R.randrange(2,9))) for _ in range(int(sys.argv[3]))]
def r1(cmd,d): return subprocess.run(cmd,input=d.encode()+b'\n',capture_output=True,timeout=20).stdout.decode()
for d in mds:
    a=r1([G,'--unsafe','-e','autolink','-e','strikethrough'],d); b=r1([L+'/base/bmd','--gfm','--html','--unsafe-html'],d); c=r1([L+'/new/bmd','--gfm','--html','--unsafe-html'],d)
    st['n']+=1; st['basebad']+=a!=b
    if a!=c: st['newbad']+=1; st['regress']+=a==b; ex.append((a!=b,b==c,len(d),d,a,b,c))
print('md',st)
ex.sort(); print(' regress/changed:')
for e in ex[:6]: print('   ',e)
