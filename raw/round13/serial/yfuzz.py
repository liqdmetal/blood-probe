import os,sys,random,re,subprocess,yaml
from h import *
from ruamel.yaml import YAML
import ruamel.yaml
seed=int(sys.argv[1]); N=int(sys.argv[2]); random.seed(seed)
root=B+'corpus/yaml-test-suite-data-2022-01-17'
corp=[]
for r,d,f in os.walk(root):
    if 'in.yaml' in f and '/name/' not in r and '/tags/' not in r: corp.append((r,open(r+'/in.yaml','rb').read()))
corp.sort(); corp=[c[1].decode() for c in corp if c[1].isascii() or 1]
corp=[c for c in corp if len(c)<220]
frag=['- ','? ',': ',':','\n','\n ','\n  ',' ','\t','#',' #','"',"'",'[',']','{','}',',','|\n','>\n','|-','>+','&a ','*a ','!t ','!!str ','!','%','---','...','\n---\n','\n...\n','a','b','- a\n','k: v\n','""',"''",'|2','\\','\\n','@','`','~','*','&','!<x> ','\r\n','é','0']
def mut(s):
    for _ in range(random.randint(1,3)):
        i=random.randint(0,len(s)); k=random.random()
        if k<.45: s=s[:i]+random.choice(frag)+s[i:]
        elif k<.7: s=s[:i]+s[i+random.randint(1,4):]
        elif k<.85:
            j=random.randint(i,min(len(s),i+12)); p=random.randint(0,len(s)); s=s[:p]+s[i:j]+s[p:]
        elif k<.93:
            ls=s.split('\n'); a=random.randrange(len(ls)); ls[a]=random.choice(['',' ','  ','- ','\t'])+ls[a]; s='\n'.join(ls)
        else: s=s[:i]+random.choice(corp)[:30]+s[i:]
    return s
def gen():
    if random.random()<.75: return mut(random.choice(corp))
    return ''.join(random.choice(frag) for _ in range(random.randint(2,10)))
cs=sorted({gen() for _ in range(N)}); random.shuffle(cs)
bl=[x.decode() for x in run([('ye',0,c.encode()) for c in cs])]
p=subprocess.run([B[:-15]+'../venv/bin/node' if 0 else '/home/a3090/blood-r13/venv/bin/node','ev.mjs'],cwd=B+'js',input='\n'.join(c.encode().hex() for c in cs)+'\n',capture_output=True,text=True)
js=[bytes.fromhex(x).decode() for x in p.stdout.split('\n')[:-1]]
assert len(js)==len(cs),(len(js),len(cs),p.stderr[-500:])
def esc(v): return v.replace('\\','\\\\').replace('\n','\\n').replace('\t','\\t').replace('\r','\\r').replace('\b','\\b').replace('\0','\\0')
def pyev(f):
    o=[]
    try:
        for e in f():
            n=type(e).__name__
            a=(' &'+e.anchor if getattr(e,'anchor',None) and n!='AliasEvent' else '')
            t=getattr(e,'tag',None); t=str(t) if t else None
            t=' <'+t+'>' if t else ''
            if n=='ScalarEvent': o.append('=VAL'+a+t+' '+(e.style or ':')+esc(e.value))
            elif n=='AliasEvent': o.append('=ALI *'+e.anchor)
            elif n=='MappingStartEvent': o.append('+MAP'+a+t)
            elif n=='SequenceStartEvent': o.append('+SEQ'+a+t)
            elif n=='MappingEndEvent': o.append('-MAP')
            elif n=='SequenceEndEvent': o.append('-SEQ')
            elif n=='DocumentStartEvent': o.append('+DOC')
            elif n=='DocumentEndEvent': o.append('-DOC')
    except Exception as ex: return 'ERR '+str(ex).replace('\n',' ')[:100]
    return '\n'.join(o)
def nrm(s):
    if 'ERR' in s[:3]: return 'ERR'
    s=s.replace('+STR\n','').replace('-STR','').replace('+DOC ---','+DOC').replace('-DOC ...','-DOC')
    return re.sub(r'^(\+(?:MAP|SEQ))( \{\}| \[\])',r'\1',s,flags=re.M).strip()
def ry(c):
    y=YAML(typ='safe',pure=True)
    return pyev(lambda:list(y.parse(c)))
cnt={}
show=int(sys.argv[3]); 
for c,b,j in zip(cs,bl,js):
    nb,nj=nrm(b),nrm(j)
    if nb==nj: cnt['agree']=cnt.get('agree',0)+1; continue
    l=nrm(pyev(lambda:yaml.parse(c,Loader=yaml.CParser and yaml.CSafeLoader))); r=nrm(ry(c))
    k=('E' if nb=='ERR' else 'ok')+' js='+('E' if nj=='ERR' else 'ok')+' ly='+('=' if l==nb else 'E' if l=='ERR' else 'dif')+' ru='+('=' if r==nb else 'E' if r=='ERR' else 'dif')
    cnt[k]=cnt.get(k,0)+1
    if (('=' not in k[k.index('ly'):].replace('ly=','ly').replace('ru=','ru') and k!='ok js=E ly=E ru=E') or k.startswith('E')) and 'more than' not in j and cnt[k]<=show:
        print('##',k,repr(c)); print('  B',repr(b[:260])); print('  J',repr(j[:260])); print('  R',repr(r[:200]))
print(len(cs),cnt)
