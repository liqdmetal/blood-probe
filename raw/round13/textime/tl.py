import subprocess
L='/home/a3090/blood-r13/lanes/textime/'
def run(lines,exe='pr_tt',timeout=120):
    """returns list of outputs; dead inputs -> 'CRASH ...'"""
    res=[];pend=list(lines)
    while pend:
        try:
            p=subprocess.run([L+exe],input=('\n'.join(pend)+'\n').encode(),capture_output=True,timeout=timeout)
        except subprocess.TimeoutExpired:
            p=None
        if p is not None and p.returncode==0:
            o=p.stdout.decode().split('\n')[:-1]
            assert len(o)==len(pend),(len(o),len(pend))
            return res+o
        why='TIMEOUT' if p is None else 'CRASH rc=%d %s'%(p.returncode,p.stderr.decode(errors='replace')[-300:])
        if len(pend)==1: return res+[why]
        # bisect prefix
        lo,hi=0,len(pend) # pend[:lo] ok, pend[:hi] bad
        good=[]
        while hi-lo>1:
            m=(lo+hi)//2
            try:
                q=subprocess.run([L+exe],input=('\n'.join(pend[lo:m])+'\n').encode(),capture_output=True,timeout=timeout)
                ok=q.returncode==0
            except subprocess.TimeoutExpired: ok=False
            if ok: good+=q.stdout.decode().split('\n')[:-1]; lo=m
            else: hi=m
        res+=good; q=None
        try:
            q=subprocess.run([L+exe],input=(pend[lo]+'\n').encode(),capture_output=True,timeout=timeout)
            res.append('CRASH rc=%d %s'%(q.returncode,q.stderr.decode(errors='replace')[-300:]))
        except subprocess.TimeoutExpired: res.append('TIMEOUT')
        pend=pend[lo+1:]
    return res
def h(s):
    if isinstance(s,str): s=s.encode('utf-8','surrogatepass')
    return s.hex() or '-'
def u(x):
    return b'' if x=='-' else bytes.fromhex(x)
def us(x): return u(x).decode()
class Rep:
    def __init__(s,name,maxn=12): s.name=name;s.n=0;s.bad=0;s.maxn=maxn
    def ck(s,ok,*info):
        s.n+=1
        if not ok:
            s.bad+=1
            if s.bad<=s.maxn: print('  BAD',s.name,*[str(i)[:400] for i in info],flush=True)
    def done(s): print('%s: cases=%d bad=%d'%(s.name,s.n,s.bad),flush=True)
