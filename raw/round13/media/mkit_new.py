import subprocess, struct, os
BIN='/home/a3090/blood-r13/lanes/media/pr_media_fix'
def rec(op,p,a=0,b=0): return struct.pack('<BIII',op,a,b,len(p))+p
def parse(o):
    r=[];i=0
    while i+5<=len(o):
        s,n=struct.unpack_from('<BI',o,i)
        r.append((s,o[i+5:i+5+n])); i+=5+n
    return r
def raw(recs,timeout=120):
    try: p=subprocess.run([BIN],input=b''.join(recs),capture_output=True,timeout=timeout)
    except subprocess.TimeoutExpired: return None,'TIMEOUT'
    if p.returncode: return None,f'rc={p.returncode} {p.stderr[-300:]!r}'
    r=parse(p.stdout)
    if len(r)!=len(recs): return None,f'short {len(r)}/{len(recs)}'
    return r,None
def run(recs,chunk=200,timeout=120):
    """results; dead inputs become (255, msg)"""
    out=[]
    for i in range(0,len(recs),chunk):
        c=recs[i:i+chunk]
        r,e=raw(c,timeout)
        if r is None:
            if len(c)==1: r=[(255,e.encode())]
            else:
                h=len(c)//2; r=run(c[:h],h,min(timeout,30))+run(c[h:],len(c)-h,min(timeout,30))
        out+=r
    return out
def img(b): w,h=struct.unpack_from('<II',b); return w,h,b[8:]
def mk(w,h,px): return struct.pack('<II',w,h)+px
