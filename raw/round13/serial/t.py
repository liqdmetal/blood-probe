import sys
from h import *
import ast
mode=sys.argv[1]; 
for l in sys.stdin.read().split('\n'):
    if l:
        x=ast.literal_eval(l); x=x.encode() if isinstance(x,str) else x
        print(repr(x)); 
        for m in mode.split(','):
            print('   ',m,run([(m[:2],int(m[2:] or 0),x)])[0])
