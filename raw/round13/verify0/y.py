import subprocess,sys,yaml
from ruamel.yaml import YAML
import io
C=["&a\n&b [*a] : v\n","- &a old\n- &a\n  &b [*a] : v\n","&a\n[*a] : v\n","&a\n? &b [*a]\n: v\n","&a\n&b {x: *a} : v\n","&a\n&b\n[*a] : v\n","&a\n&b x : *a\n","&a\n&b [x]\n","&a\n&b [x,\n y] : v\n","&a\n!t [*a] : v\n","k:\n  &a\n  &b [*a] : v\n","&a\n&b \"x\" : *a\n",
"!t[a]","&a[a]","[&a{b: c}]","{!t{} : a}","!<x>[a]","!<x>\"a\"","!t\"a\"","&a\"b\"","!t [a]","[!t, &a]","{!t, &a : !t}","&a\n[a]","!t{a: b}","[!t[a]]","[&a[a]]","!!seq[a]","- &a[a]","k: !t[a]","{a: !t}","[!t]","[&a \"x\",*a]","&a","!","! a","![a]","!<x>","[!<x>,a]","&a # c\n[a]"]
p=subprocess.run([sys.argv[1]],input=''.join(c.encode().hex()+'\n' for c in C),capture_output=True,text=True).stdout.splitlines()
def t(f):
    try: return f()
    except Exception as e: return 'ERR '+type(e).__name__
def pc(L):
    def g(s):
        for e in yaml.parse(s,Loader=L): pass
        return 'ok'
    return g
def comp(s):
    n=yaml.compose(s)
    ids={}
    def w(n,o):
        if id(n) in ids: o.append('@%d'%ids[id(n)]);return
        ids[id(n)]=len(ids); o.append(n.id)
        if n.id=='sequence': [w(c,o) for c in n.value]
        if n.id=='mapping': [w(c,o) for kv in n.value for c in kv]
    o=[];w(n,o);return ' '.join(o)
for c,l in zip(C,p):
    print(repr(c),'\n   blood:',l,'\n   libyaml:',t(lambda:pc(yaml.CParser if 0 else yaml.CSafeLoader)(c)),' pyyaml:',t(lambda:pc(yaml.SafeLoader)(c)),' compose:',t(lambda:comp(c)))
