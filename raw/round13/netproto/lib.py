import subprocess,random,sys,re,calendar,datetime
L='/home/a3090/blood-r13/lanes/netproto/'
def run(lines,exe='pr_np'):
    p=subprocess.run([L+exe],input=('\n'.join(lines)+'\n').encode(),capture_output=True,timeout=250)
    out=p.stdout.decode().split('\n')[:-1]
    if p.returncode or len(out)!=len(lines):
        if len(lines)==1: return ['CRASH rc=%d %s'%(p.returncode,p.stderr.decode()[:300].replace('\n',' '))]
        m=len(lines)//2
        return run(lines[:m],exe)+run(lines[m:],exe)
    return out
def cuts(r,n,k=None):
    if r.random()<.25 and n<200: c=list(range(1,n+1))
    else: c=sorted({r.randrange(0,n+1) for _ in range(r.randrange(0,6))}|{n})
    return ','.join(map(str,c))
def H(b): return (b.encode() if isinstance(b,str) else bytes(b)).hex()
def check(name,cases,lim=12):
    """cases: list of (line, expected|callable, desc)"""
    out=run([c[0] for c in cases]); bad=0; seen={}
    for (l,e,d),o in zip(cases,out):
        ok=e(o) if callable(e) else o==e
        if ok is not True:
            bad+=1
            k=o[:3]+str(ok)[:3]
            seen[k]=seen.get(k,0)+1
            if seen[k]<=3 and sum(min(v,3) for v in seen.values())<=lim: print('MISMATCH',name,d if d else l[:300],'\n   got ',o[:400],'\n   want',(ok if callable(e) else e)[:400] if not (callable(e) and ok is False) else '')
    print('##',name,'cases',len(cases),'bad',bad,flush=True)
