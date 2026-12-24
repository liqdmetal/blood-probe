import subprocess,sys,os
B='/home/a3090/blood-r13/lanes/serial/'
def _run(lines,timeout=60):
    p=subprocess.run([os.environ.get('PRB',B+'pr_serial')],input=('\n'.join(lines)+'\n').encode(),capture_output=True,timeout=timeout)
    return p
def run(cases,crash=None):
    """cases: list of (cmd,n,bytes) -> list of bytes or None on crash"""
    lines=[f"{c} {n} {d.hex()}" if False else f"{c} {n} {d.hex()}" for c,n,d in cases]
    def go(ls,depth=0):
        try: p=_run(ls)
        except subprocess.TimeoutExpired: rc='timeout'
        else:
            rc=p.returncode
            if rc==0:
                o=p.stdout.decode().split('\n')
                assert len(o)-1==len(ls),(len(o),len(ls))
                return [bytes.fromhex(x) for x in o[:-1]]
        if len(ls)==1:
            print('CRASH',rc,ls[0][:300],'' if rc=='timeout' else p.stderr[-300:]); return [None]
        m=len(ls)//2
        return go(ls[:m])+go(ls[m:])
    return go(lines)
