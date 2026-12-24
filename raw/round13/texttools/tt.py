import subprocess
L='/home/a3090/blood-r13/lanes/texttools'
def tt(lines,bin='pr_tt'):
    out=[];i=0
    while i<len(lines):
        r=subprocess.run([L+'/'+bin],input=('\n'.join(lines[i:])+'\n').encode(),capture_output=True)
        o=r.stdout.decode().split('\n')[:-1]
        if r.returncode==0 and len(o)==len(lines)-i: out+=o; break
        # died: bisect to the single input
        lo,hi=i,len(lines)
        while hi-lo>1:
            m=(lo+hi)//2
            q=subprocess.run([L+'/'+bin],input=('\n'.join(lines[lo:m])+'\n').encode(),capture_output=True)
            if q.returncode!=0: hi=m
            else: lo=m
        q=subprocess.run([L+'/'+bin],input=(lines[lo]+'\n').encode(),capture_output=True)
        print('DIED',q.returncode,q.stderr[-300:],lines[lo][:600],flush=True)
        if lo>i:
            r=subprocess.run([L+'/'+bin],input=('\n'.join(lines[i:lo])+'\n').encode(),capture_output=True); out+=r.stdout.decode().split('\n')[:-1]
        out.append('DIED'); i=lo+1
    return out
