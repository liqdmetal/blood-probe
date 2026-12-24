import yaml
from h import *
from ruamel.yaml import YAML
cs=['|+\na\n  ','|\na\n  ','|\na','|\na\n','|+\n\n ','a: |+\n b\n   ','a: |\n b\n   ','a: |-\n b\n   ','a: |+\n b\n ','a: |+\n b\n\n ','a: |+\n b\n\n','- |+\n\n ','- |+\n ','- |+\n','- >+\n ','a: >\n b\n   ','a: >\n b\n   c','a: |\n b\n\t','a: |\n  b\n \t', 'a: |\n  b\n  \t']
r=run([('ye',0,c.encode()) for c in cs])
import re
for c,b in zip(cs,r):
    def f(L):
        try: return repr([e.value for e in L if type(e).__name__=='ScalarEvent'][-1])
        except Exception as e: return 'ERR'+str(e)[:40]
    def g(k):
        try: return f(list(k()))
        except Exception as e: return 'ERR '+str(e)[:50].replace('\n',' ')
    v=[l for l in b.decode().split('\n') if '=VAL' in l][-1:]
    print(repr(c),' B',v,' ly',g(lambda:yaml.parse(c,Loader=yaml.CSafeLoader)),' py',g(lambda:yaml.parse(c)),' ru',g(lambda:YAML(typ='safe',pure=True).parse(c)))
