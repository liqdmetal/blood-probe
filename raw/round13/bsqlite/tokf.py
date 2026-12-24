import random,os
from bsqlib import *
r=random.Random(3)
D=R+'/db/tok'; os.makedirs(D,exist_ok=True)
def run(name,tok,docs):
    p=D+'/%s.db'%name
    for x in ('','-journal','-wal','-shm'):
        if os.path.exists(p+x): os.unlink(p+x)
    st=[('X','PRAGMA synchronous=OFF'),('X','BEGIN')]
    for i,_ in enumerate(docs): st.append(('X',"CREATE VIRTUAL TABLE f%d USING fts5(a, tokenize='%s')"%(i,tok)))
    for i,d in enumerate(docs):
        st.append(('X',"INSERT INTO f%d(rowid,a) VALUES (1,'%s')"%(i,d.replace("'","''"))))
    st.append(('X','COMMIT'))
    b=run_blood([(p,st)])[0]
    bad=[x for x in b if x[0]=='err']; 
    if bad: print(name,'errs',len(bad),bad[0])
    c=ref_conn(p); f=[]
    for i,_ in enumerate(docs):
        a=ref_exec(c,"INSERT INTO f%d(f%d) VALUES('integrity-check')"%(i,i))
        if a[0]=='err': f.append(i)
    print(name,tok,'docs',len(docs),'bad',len(f)); return f
cps=[c for c in range(0x80,0x30000) if not 0xd800<=c<0xe000]
B=512
bl=[cps[i:i+B] for i in range(0,len(cps),B)]
mk=lambda b:' '.join('a'+chr(c)+'b '+chr(c) for c in b)
for k,tok in enumerate(['unicode61','unicode61 remove_diacritics 0','unicode61 remove_diacritics 2']):
    bad=run('u%d'%k,tok,[mk(b) for b in bl])
    if bad:
        sub=[bl[i][j:j+16] for i in bad for j in range(0,B,16) if bl[i][j:j+16]][:300]
        b2=run('v%d'%k,tok,[mk(b) for b in sub]); s3=[[c] for i in b2 for c in sub[i]][:300]
        b3=run('w%d'%k,tok,[mk(b) for b in s3]); print([hex(s3[i][0]) for i in b3][:60])
suf="ational tional enci anci izer bli alli entli eli ousli ization ation ator alism iveness fulness ousness aliti iviti biliti logi icate ative alize iciti ical ful ness al ance ence er ic able ible ant ement ment ent ion ou ism ate iti ous ive ize e ll s es ies ss ed ing eed y at bl iz sses".split()
def word():
    w=''.join(r.choice('abcdefghiklmnoprstuvwxyzaeiouy') for _ in range(r.randint(0,6)))
    for _ in range(r.randint(0,2)): w+=r.choice(suf)
    return w or 'a'
docs=[' '.join(word() for _ in range(400)) for _ in range(250)]
bad=run('p','porter',docs)
if bad:
    ws=sum((docs[i].split() for i in bad),[])[:3000]; ch=[ws[i:i+10] for i in range(0,len(ws),10)]
    b=run('p2','porter',[' '.join(x) for x in ch]); w2=[w for i in b for w in ch[i]][:300]; b=run('p3','porter',w2); print([w2[i] for i in b][:60])
