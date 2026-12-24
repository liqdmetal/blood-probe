from h import *; from ysem import *
cs=[]
for n in(1000,1020,1021,1022,1023,1024,1025,2000):
    for k in('a'*n,'"'+'a '*(n//2)+':"','é'*n,'"'+'\\x01'*(n//4)+'"','[%s]'%('a'*n),'&x '+'a'*n,'[a, '*1+'b,'*(n//2)+'c]'):
        cs+=[f'? {k}\n: v\n',f'- ? {k}\n  : v\n',f'{{? {k} : v}}',f'- [? {k} : v]\n']
e=run([('ye',0,c.encode()) for c in cs])
for m in('ym','yc'):
    t=run([(m,0,c.encode()) for c in cs]); r=run([('ye',0,x) for x in t]); b=0
    for c,a,x,y in zip(cs,e,t,r):
        if a.startswith(b'ERR'): print('E',c[:50],a[:80]); continue
        if sem(a.decode())!=sem(y.decode()): b+=1; b<8 and print(m,len(c),c[:40],x[:40],y[:100])
    print(m,len(cs),b)
