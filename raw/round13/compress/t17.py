import sys; sys.argv=['x','1','0']; exec(open('t2.py').read().split("cases=[];meta=[]")[0])
R=random.Random(99)
def spec(b,cap):
    o=bytearray();i=0
    if not b: return b''
    while 1:
        t=b[i]; i+=1; l=t>>4
        if l==15:
            while 1:
                x=b[i]; i+=1; l+=x
                if x!=255: break
        if i+l>len(b): raise ValueError('lit')
        o+=b[i:i+l]; i+=l
        if i==len(b): break
        if i+2>len(b): raise ValueError('off')
        f=b[i]|b[i+1]<<8; i+=2
        if f==0: raise ValueError('off0')
        if f>len(o): raise ValueError('offrange')
        m=t&15
        if m==15:
            while 1:
                x=b[i]; i+=1; m+=x
                if x!=255: break
        if len(o)+m+4>cap: raise ValueError('cap')
        for _ in range(m+4): o.append(o[-f])
        if i==len(b): raise ValueError('ends with match')
    if len(o)>cap: raise ValueError('cap')
    return bytes(o)
cs=[];ex=[]
for i in range(20000):
    d=gen(R,R.choice([20,200,3000])); b=lz4.block.compress(d,store_size=False)
    if R.random()<.85: b=mut(b)
    try: r=(0,spec(b,20000))
    except (ValueError,IndexError) as e: r=(1,str(e))
    cs.append((9,20000,0,b'',b)); ex.append(r)
C=collections.Counter()
for i in range(0,len(cs),2000):
    for c,r,(s,o) in zip(cs[i:],ex[i:],call(cs[i:i+2000])):
        ok=s==r[0] and (s or o==r[1]); C[ok,s,'' if ok else (r[1] if r[0] else 'ok',o[:30] if s else '')]+=1
        if not ok and C[ok,s,(r[1] if r[0] else 'ok',o[:30] if s else '')]==1: print(c[4].hex()[:100],r[0],r[1][:30],s,o[:30])
print(C)
# ultra: zip -fz stream, tar globals, zlib trailing
import subprocess,tempfile,shutil
T=tempfile.mkdtemp(dir=L); open(T+'/f1','wb').write(TXT); open(T+'/f2','wb').write(b'')
for a in(['zip','-q','-fz','-'],['zip','-q','-fz','-0','-'],['zip','-q','-fz','-ll','-'],['zip','-q','-fd','-fz','-']):
    p=subprocess.run(a+['f1','f2'],cwd=T,capture_output=True); b=p.stdout; open(T+'/z.zip','wb').write(b); u=subprocess.run(['unzip','-t','z.zip'],cwd=T,capture_output=True)
    s,o=call([(1,0,0,b'',b)],'pr_arch')[0]; print(a,len(b),'unzip rc',u.returncode,'blood',s,o[:60] if s else (TXT in o)); 
    if s: open(L+'zip_fz_'+str(len(a))+'.zip','wb').write(b); print(b[:80].hex(),b[-200:].hex())
shutil.rmtree(T)
