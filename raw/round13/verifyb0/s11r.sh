cd /home/a3090/blood-r13; . ./env21.sh; L=$PWD/lanes/verifyb0; export TMPDIR=$L/tmp; H=$PWD/head; S=$PWD/c7/src; P=$PWD/venv/bin/python
export HOME=$L/home GIT_EXEC_PATH=$PWD/lanes/texttools/ref/git-2.47.1 PATH=$L/gbin:$PATH
LU=lanes/lua; TT=lanes/texttools
reset(){ for p in "$@"; do rm -rf $S/pkg/$p; cp -a $H/pkg/$p $S/pkg/$p; done; }
ap(){ (cd $S && patch -p1 -F0 < $1 | grep -v "^patching" ); }
t(){ (cd $S && bslot blood test "$@" 2>&1 | grep -v libtinfo | tail -${TL:-14}); }
cat $L/r.log | tail -14
$P - <<'Q'
p='/home/a3090/blood-r13/lanes/verifyb0/ref_g.py'; s=open(p).read()
s=s.replace("if len(t)==1 and t.decode('latin1') not in A+'x': continue","if any(c not in b'abc,x' for c in t): continue")
s=s.replace("def msk(v,m):\n","import time\nSLOW=[0,None];CUR=[None]\ndef msk(v,m):\n    t0=time.time(); r=msk0(v,m); dt=time.time()-t0\n    if dt>SLOW[0]: SLOW[:]=[dt,(CUR[0],r if isinstance(r,int) else 'ok')]\n    return r\ndef msk0(v,m):\n")
s=s.replace("h,er=comp_e(v,src)","CUR[0]=src; h,er=comp_e(v,src)")
s=s.replace("'limit',lim)","'limit',lim,'slowest mask %.3fs'%SLOW[0],SLOW[1])")
open(p,'w').write(s)
Q
for v in old nl; do (time timeout 280 $P $L/ref_g.py $L/libbg_$v.so eb 21 300) > $L/fz_$v.log 2>&1 & done
wait; cut -c1-330 $L/fz_old.log; cut -c1-330 $L/fz_nl.log
