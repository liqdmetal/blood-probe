s=open('dl.py').read()
s=s.replace("REF='/home/a3090/blood-r13/reflua/lua-5.1.5/src/lua'","REF=L+'reflua/src/lua'")
s+='''
def ddmin(src,pred):
    ls=src.split('\\n'); ch=True
    while ch:
        ch=False
        for sz in (8,4,2,1):
            i=0
            while i<len(ls):
                t=ls[:i]+ls[i+sz:]
                if pred('\\n'.join(t)): ls=t; ch=True
                else: i+=sz
    return '\\n'.join(ls)
def differs(src):
    b,r=norm(blood([src])[0]),norm(ref([src])[0])
    return b!=r and b'Syntax' not in b+r
'''
open('dl.py','w').write(s)
g=open('gen.py').read()
g=g.replace("%s:sub(%s,%s)'%(s.p2(s.e('str',d+1)),s.e('num',4),s.e('num',4))","%s:sub(%d,%d)'%(s.p2(s.e('str',d+1)),R.randint(-4,4),R.randint(-4,6))")
i=g.index("                open('/home"); j=g.index("print('programs'")
g=g[:i]+'''                pre=dl.PRE+PRE.split('\\n%')[0]
                full=dl.PRE+c; m=dl.ddmin(c,lambda t: dl.differs(dl.PRE+t))
                print('=== fail',bad); print(m[-900:]); print(' B',blood([dl.PRE+m])[0][-300:]); print(' R',ref([dl.PRE+m])[0][-300:])
'''+g[j:]
open('gen.py','w').write(g)
l=open('lib.py').read()
l=l.replace("return q(subj().replace('\\r',''))","return q(subj().replace('\\r','').replace('\\0',''))")
l=l.replace("'e','.','\\0'","'e'")
open('lib.py','w').write(l)
