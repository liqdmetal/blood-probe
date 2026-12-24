cd /home/a3090/blood-r13; . ./env21.sh; L=$PWD/lanes/verifyb0; export TMPDIR=$L/tmp; H=$PWD/head; S=$PWD/c7/src; P=$PWD/venv/bin/python
export HOME=$L/home GIT_EXEC_PATH=$PWD/lanes/texttools/ref/git-2.47.1 PATH=$L/gbin:$PATH
LU=lanes/lua; TT=lanes/texttools
reset(){ for p in "$@"; do rm -rf $S/pkg/$p; cp -a $H/pkg/$p $S/pkg/$p; done; }
ap(){ (cd $S && patch -p1 -F0 < $1 | grep -v "^patching" ); }
t(){ (cd $S && bslot blood test "$@" 2>&1 | grep -v libtinfo | tail -${TL:-14}); }
$P - <<'Q'
p='/home/a3090/blood-r13/lanes/verifyb0/ref_g.py'; s=open(p).read()
s=s.replace("    seed,n=int","    T0=time.time(); PG=[0,None]\n    seed,n=int",1)
s=s.replace("        mfree(m); gfree(h)\n","        mfree(m); gfree(h)\n        dt=time.time()-tg\n        if dt>PG[0]: PG=[dt,src]\n",1).replace("CUR[0]=src;","tg=time.time(); CUR[0]=src;")
s=s.replace("SLOW[1])","SLOW[1],'slowest grammar',PG)")
open(p,'w').write(s)
Q
for i in $(seq 40); do grep -q "libbg_all.so" $L/r.log && break; sleep 2; done
ls $L/libbg_all.so && { for sd in 31 32; do timeout 80 $P -X faulthandler $L/ref_g.py $L/libbg_all.so eb $sd 1500 > $L/fa_$sd.log 2>&1 & done; wait; cut -c1-600 $L/fa_31.log; cut -c1-600 $L/fa_32.log; }
tail -8 $L/r.log
