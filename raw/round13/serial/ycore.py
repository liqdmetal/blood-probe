import random,sys
from h import *; from ysem import *
random.seed(5)
A=['0','1','9','7','00','.','-','+','e','E','x','o','0x','0o','_','inf','.inf','.Inf','.nan','NaN','.NAN','true','True','TRUE','tRue','null','Null','NULL','~','nULL','yes','y','n','no','Off','a','F','f','18446744073709551615','18446744073709551616','9223372036854775807','9223372036854775808','123456789012345678901234567890','e10','e400','e-400','1e23','.5','5.','8','0b1']
S={x for x in A}
while len(S)<40000: S.add(''.join(random.choice(A) for _ in range(random.randint(1,5))))
S=sorted(s for s in S if not s.startswith('- ') and s not in('-','---'))
for t in ('','!!float ','!!int ','!!str ','!!bool ','!!null ','"'):
    sub=S if t=='' else random.sample(S,3000)
    out=run([('ys',0,('- '+(t+s+'"' if t=='"' else t+s)).encode()) for s in sub]); bad=0
    for s,o in zip(sub,out):
        o=o.decode()
        if o.startswith('ERR'): print('E',s,o); continue
        p=o.split('\n')[0].split(' ',2); got=p[2] if len(p)>2 else ''
        r=res(s) if t in('',) else None
        if t=='':
            w=[]
            if r[0]=='null': w.append('null')
            if r[0]=='b': w.append('b='+str(r[1]).lower())
            if r[0]=='i':
                if -2**63<=r[1]<2**63: w.append(f'i={r[1]}')
                if 0<=r[1]<2**64: w.append(f'u={r[1]}')
            if r[0] in 'if':
                try: v=float('nan') if r[1]=='nan' else float(r[1]) if r[0]=='f' else float(r[1])
                except OverflowError: v=float('inf')
                if r[0]=='i' and s.startswith('-') and r[1]==0: v=-0.0
                w.append('f=%d'%struct.unpack('<Q',struct.pack('<d',v))[0])
            w=' '.join(w)
            if w!=got and not(r[1:]==('nan',) and 'f=' in got):
                bad+=1
                if bad<25: print(repr(s),'want',w,'got',got)
        elif len(s)<4 and got: bad+=1; bad<12 and print(t,repr(s),got)
    print(repr(t),len(sub),bad)
