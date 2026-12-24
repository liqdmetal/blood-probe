# awkcmp.py BIN SECONDS SEED : missing-field comparisons; busybox as POSIX reference + self-consistency of 4 spellings
import random,subprocess,sys,time
BIN,T,SEED=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]); BB='/home/a3090/blood-build/ref/busybox'
r=random.Random(SEED); t0=time.time(); lines=cases=incons=vsbb=0; shown=0
def run(cmd,inp):
    p=subprocess.run(cmd,input=inp,capture_output=True,text=True,timeout=10); return p.returncode,p.stdout
rels=['==','!=','<','<=','>','>=']
while time.time()-t0<T:
    fs=r.choice([None,None,',','[:,]','\t']); sep={None:' ',',':',','[:,]':':','\t':'\t'}[fs]
    toks=['0','1','-1','5','abc','0.0','1e2','007','+3','x9']+([''] if fs else [])
    # pad lines past 64 bytes sometimes: field-stream fast path
    inp=''.join(sep.join(r.choice(toks) for _ in range(r.randint(0,4)))+((sep+'z'*70) if r.random()<.15 else '')+'\n' for _ in range(r.randint(1,9)))
    k=r.randint(1,6); rel=r.choice(rels); lit=r.choice(['0','1','-1','0.5','5','100','-0.0','1e2'])
    pre=r.choice(['','','NF>1{$1="7"} ','{NF=3} ','{q=$1} '])
    a=['-F',fs] if fs else []
    sp=[f'$%d {rel} {lit}'%k, f'$%d {rel} v'%k, f'$(%d+0) {rel} {lit}'%k, f'$i {rel} v']
    form=r.choice(['P{c++} END{print c+0}','P','P{print $1,$2}','P{s+=$1} END{print s+0}','{if(P)print NR;else print "n"}','P{a[$1]+=$2} END{print a["0"]+0,a["1"]+0,a["abc"]+0}'])
    outs=[run([BIN]+a+['-v','i=%d'%k,'-v','w='+lit,'BEGIN{v=w+0} '+pre+form.replace('P',s,1) if not form.startswith('{') else 'BEGIN{v=w+0} '+pre+form.replace('P',s,1),],inp) for s in sp]
    ref=run([BB,'awk']+a+['-v','i=%d'%k,'-v','w='+lit,'BEGIN{v=w+0} '+pre+form.replace('P',sp[1],1)],inp)
    cases+=1; bad=len(set(outs))>1; incons+=bad; b2=outs[0]!=ref; vsbb+=b2
    if (bad or b2) and shown<6:
        shown+=1; print(repr((a,pre+form.replace('P',sp[0],1),lit,inp)),outs,ref)
print(f'{BIN.split("/")[-1]} seed={SEED} cases={cases} spellings_disagree={incons} differ_from_busybox={vsbb}')
