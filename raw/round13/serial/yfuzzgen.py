import os,sys,random,re,subprocess,yaml
from h import *
from ruamel.yaml import YAML
import ruamel.yaml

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
def js(cs):
    p=subprocess.run(['/home/a3090/blood-r13/venv/bin/node','ev.mjs'],cwd=B+'js',input='\n'.join(c.hex() for c in cs)+'\n',capture_output=True,text=True)
    r=[bytes.fromhex(x).decode() for x in p.stdout.split('\n')[:-1]]
    assert len(r)==len(cs); return r
