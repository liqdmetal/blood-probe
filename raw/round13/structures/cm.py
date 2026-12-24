import subprocess,sys
def run(exe,lines):
    p=subprocess.run(['./'+exe],input=('\n'.join(lines)+'\n').encode(),capture_output=True)
    out=p.stdout.decode('utf8','replace').split('\n')
    if out and out[-1]=='': out.pop()
    if p.returncode or len(out)!=len(lines): print('RC',p.returncode,'out',len(out),'in',len(lines),p.stderr[-500:], 'last in:',lines[min(len(out),len(lines)-1)][:300])
    return out
def cmp(exe,lines,exp,ctx=6,maxbad=3):
    out=run(exe,lines);bad=0
    for i,(l,e) in enumerate(zip(lines,exp)):
        o=out[i] if i<len(out) else '<none>'
        if e is not None and (e(o) is not True if callable(e) else o!=e):
            bad+=1
            if bad<=maxbad:
                print('DIFF at',i)
                for j in range(max(0,i-ctx),i): print('   ',lines[j][:300],'=>',out[j][:200] if j<len(out) else '')
                print(' >> ',l[:2000]);print('  got',o[:1500]);print('  exp',(e(o) if callable(e) else e)if not callable(e) else e(o))
    return bad
