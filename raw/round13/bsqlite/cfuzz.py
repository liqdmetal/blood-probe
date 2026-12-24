"""corrupt-file fuzz: mutate db files; look for crash / hang"""
import sys,random,os,glob,shutil,time,collections,struct
from bsqlib import *
seed=int(sys.argv[1]);N=int(sys.argv[2]);r=random.Random(seed)
D=R+'/db/c%d'%seed; shutil.rmtree(D,ignore_errors=True); os.makedirs(D)
def mkseed(i,ps):
    p=D+'/seed%d.db'%i; c=ref_conn(p)
    for s in ['PRAGMA page_size=%d'%ps,'PRAGMA journal_mode=%s'%('WAL' if i%3==2 else 'DELETE'),"CREATE TABLE t(id INTEGER PRIMARY KEY, a, b TEXT, c REAL)","CREATE INDEX ia ON t(a)","CREATE UNIQUE INDEX ib ON t(b COLLATE NOCASE, id)","CREATE TABLE w(k TEXT, n INT, v BLOB, PRIMARY KEY(k,n)) WITHOUT ROWID","CREATE VIRTUAL TABLE f USING fts5(x)","CREATE TRIGGER tr AFTER INSERT ON t BEGIN INSERT OR IGNORE INTO w VALUES(new.b,new.id,new.a); END","CREATE VIEW v AS SELECT a,count(*) n FROM t GROUP BY a"]: c.execute(s)
    rr=random.Random(i)
    for j in range(rr.choice([5,60,200])):
        c.execute('INSERT INTO t(a,b,c) VALUES(?,?,?)',(rr.choice([None,j,j*1.5,'x'*rr.choice([1,20,ps]),b'z'*rr.choice([3,ps*3])]),'k%d'%j+'y'*rr.choice([0,5,100]),j/7))
        c.execute('INSERT INTO f VALUES(?)',(' '.join(rr.choice(['foo','bar','baz','qux','a%d'%j]) for _ in range(8)),))
    if i%2: c.execute('DELETE FROM t WHERE id%3=0')
    if i%3==2:  # keep WAL: copy while open
        shutil.copy(p,p+'.k'); shutil.copy(p+'-wal',p+'.k-wal'); c.close(); os.rename(p+'.k',p); shutil.copy(p+'.k-wal',p+'-wal')
        if os.path.exists(p+'-shm'): os.unlink(p+'-shm')
    else: c.close()
    return p,ps
seeds=[mkseed(i,ps) for i,ps in enumerate([512,512,1024,4096,512,1024])]
Q=['SELECT count(*),sum(length(a)),max(b) FROM t','SELECT * FROM t WHERE a=7','SELECT * FROM t ORDER BY b DESC LIMIT 3',"SELECT * FROM t WHERE b>='k5' AND b<'k9'",'SELECT * FROM w','SELECT * FROM v',"SELECT rowid,* FROM f WHERE f MATCH 'foo ba*'",'SELECT * FROM sqlite_schema','PRAGMA integrity_check']
WR=["INSERT INTO t(a,b,c) VALUES(1,'nn',2),(zeroblob(5000),'mm',3)","UPDATE t SET a=a||'x' WHERE id>3","INSERT INTO f VALUES('foo new')","DELETE FROM t WHERE id<20","DELETE FROM w WHERE n>4",'CREATE INDEX nn ON t(c)','VACUUM','DROP TABLE t','SELECT count(*) FROM w','PRAGMA integrity_check']
def mutate(b,ps):
    b=bytearray(b)
    if r.random()<.02: return bytes(b[:r.randrange(1,len(b))])
    for _ in range(r.choice([1,1,2,3,8])):
        x=r.random(); pg=r.randrange(max(1,len(b)//ps))*ps
        if x<.35:
            o=pg+(100 if pg==0 else 0)+r.randrange(0,24); v=r.choice([0,1,2,5,10,13,255,127,128,r.randrange(256)])
            if o<len(b): b[o]=v
        elif x<.55: b[r.randrange(len(b))]=r.randrange(256)
        elif x<.7:
            o=min(pg+r.randrange(0,ps-4),len(b)-4); b[o:o+4]=struct.pack('>I',r.choice([0,1,2,3,len(b)//ps,len(b)//ps+1,0x7fffffff,0xffffffff,r.randrange(1,20)]))
        elif x<.8 and len(b)>100: b[r.randrange(16,100)]=r.choice([0,1,2,4,255,r.randrange(256)])
        elif x<.9 and len(b)>=2*ps: q=r.randrange(len(b)//ps)*ps; b[pg:pg+ps]=b[q:q+ps]
        elif x<.95: b=b[:max(600,r.randrange(len(b)))]
        else:
            o=r.randrange(len(b)); n=r.randrange(1,9); b[o:o+n]=bytes([r.choice([0,255,0x80,0x81])])*n
    return bytes(b[:])
cases=[]
for i in range(N):
    p,ps=r.choice(seeds); q=D+'/m%d.db'%i; b=open(p,'rb').read(); w=p+'-wal'
    hasw=os.path.exists(w); 
    if hasw and r.random()<.7:
        shutil.copy(p,q); open(q+'-wal','wb').write(mutate(open(w,'rb').read(),ps+24))
    else:
        open(q,'wb').write(mutate(b,ps)); 
        if hasw: shutil.copy(w,q+'-wal')
    for e in ('','-wal'):
        if os.path.exists(q+e): shutil.copy(q+e,q+e+'.orig')
    cases.append((q,[('X','PRAGMA synchronous=OFF')]+[('Q',s) for s in Q]+[('X' if not s.startswith(('SEL','PRAGMA i')) else 'Q',s) for s in r.sample(WR,5)]))
cnt=collections.Counter(); print('generated')
def restore(cs):
    for q,_ in cs:
        for e in ('-shm','-journal'):
            if os.path.exists(q+e): os.unlink(q+e)
        for e in ('','-wal'):
            if os.path.exists(q+e+'.orig'): shutil.copy(q+e+'.orig',q+e)
            elif os.path.exists(q+e): os.unlink(q+e)
def go(cs):
    t=time.time()
    try:
        x=run_blood(cs,10+len(cs)*.1); 
        if len(cs)==1 and time.time()-t>4: print('SLOW',cs[0][0],time.time()-t)
        return x
    except (RuntimeError,subprocess.TimeoutExpired) as e:
        restore(cs); print('fail batch',len(cs),cs[0][0],type(e).__name__)
        if len(cs)==1:
            print('CRASH/HANG',cs[0][0],type(e).__name__,str(e)[-300:]); cnt['crash']+=1; return [None]
        m=len(cs)//2; return go(cs[:m])+go(cs[m:])
t0=time.time(); res=[]
for i in range(0,N,50): res+=go(cases[i:i+50])
for (q,st),x in zip(cases,res):
    if x is None: continue
    for (k,s),b in zip(st,x): cnt[b[0]]+=1
    if any('OPENFAIL' in b[1] for b in x if b[0]=='err'): cnt['openfail']+=1
print(dict(cnt),'%.1fs'%(time.time()-t0))
