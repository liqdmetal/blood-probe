cd /home/a3090/blood-r13; . ./env21.sh; F=$PWD/lanes/finalise; cd $F/t5
echo "== unpatched head: the 4 timeouts of the base run"; bash $F/rerun.sh $F/log/base.pkg-bsqlite.log
patch -p1 -s < $R13/final/julianday-double-rounding.patch
echo "== julianday patch: its green failures"; bash $F/rerun.sh $F/log/julianday-double-rounding.green.pkg-bsqlite.log; echo RRDONE
