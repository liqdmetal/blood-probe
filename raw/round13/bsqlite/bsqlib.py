import apsw, struct, subprocess, random, os, collections
R='/home/a3090/blood-r13/lanes/bsqlite'
def f2i(f): return struct.unpack('<Q',struct.pack('<d',f))[0]
def canon(v):
    if v is None: return 'n'
    if isinstance(v,int): return 'i%d'%v
    if isinstance(v,float): return 'r%d'%f2i(v)
    if isinstance(v,str): return 't'+v.encode('utf-8','surrogateescape').hex()
    return 'b'+bytes(v).hex()
def show(c):
    if c=='n': return 'NULL'
    if c[0]=='i': return c[1:]
    if c[0]=='r': return repr(struct.unpack('<d',struct.pack('<Q',int(c[1:])))[0])
    if c[0]=='t': return repr(bytes.fromhex(c[1:]).decode('utf-8','replace'))
    return "x'"+c[1:]+"'"
def showrows(rs): return [tuple(show(c) for c in r) for r in rs]
def run_blood(cases, timeout=250, exe=R+'/'+os.environ.get('EXE','pr_bsq')):
    """cases: list of (path, [(kind, sql)]). -> list of list of results, or 'CRASH'"""
    inp=[]
    for p,st in cases:
        inp.append('O '+p)
        for k,s in st: inp.append(k+' '+s.encode().hex())
    pr=subprocess.run([exe],input=('\n'.join(inp)+'\n').encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    out=pr.stdout.decode().split('\n')
    if pr.returncode!=0 or len(out)!=len(inp)+1:
        raise RuntimeError('blood died rc=%s lines=%d/%d %s'%(pr.returncode,len(out)-1,len(inp),pr.stderr[-500:]))
    res=[];i=0
    for p,st in cases:
        i+=1; r=[]
        for _ in st: r.append(parse(out[i])); i+=1
        res.append(r)
    return res
def parse(l):
    if l.startswith('OK'):
        rest=l[2:]
        if rest.startswith(' c'): return ('ok',rest.strip())
        parts=rest.split(' |')[1:]
        return ('rows',[tuple(p.split()) for p in parts])
    return ('err',l)
class Txt(bytes): pass
def ref_conn(path):
    import sqlite3
    assert sqlite3.sqlite_version=='3.55.0', 'set LD_LIBRARY_PATH=reflib'
    c=sqlite3.connect(path,isolation_level=None,cached_statements=0)
    c.text_factory=Txt
    return c
def ref_exec(c,sql):
    import sqlite3
    try:
        rows=[tuple(('t'+v.hex()) if isinstance(v,Txt) else canon(v) for v in r) for r in c.execute(sql).fetchall()]
        return ('rows',rows)
    except sqlite3.Error as e: return ('err',type(e).__name__+': '+str(e))
def loose(c):
    if c[0]=='r':
        f=struct.unpack('<d',struct.pack('<Q',int(c[1:])))[0]
        if f==int(f) if abs(f)<1e300 else False: return 'i%d'%int(f)
        return 'r%.12g'%f
    if c[0]=='t':
        return 't'+bytes.fromhex(c[1:]).decode('utf-8','replace').lower().rstrip(' ')
    return c
NZ='r9223372036854775808'
def nz(r): return (r[0],[tuple('r0' if c==NZ else c for c in t) for t in r[1]]) if r[0]=='rows' else r
def rowdiff(a,b):
    A=collections.Counter(a[1]);B=collections.Counter(b[1])
    return 'only ref:',showrows(list((A-B).elements()))[:6],'only bl:',showrows(list((B-A).elements()))[:6]
def same(a,b,ordered=False,lo=False):
    if a[0]=='err' or b[0]=='err': return a[0]==b[0]
    x,y=a[1],b[1]
    if lo: x=[tuple(map(loose,r)) for r in x]; y=[tuple(map(loose,r)) for r in y]
    if not ordered: x=sorted(x);y=sorted(y)
    return x==y
def unsup(r): return r[0]=='err' and ('unsupported' in r[1].lower() or 'resource' in r[1].lower())
