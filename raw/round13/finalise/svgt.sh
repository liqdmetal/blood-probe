#!/bin/bash
# svgt.sh slug... : test w/<slug> (GREEN, RED=tests only) in own tree t3; writes final patch
R=/home/a3090/blood-r13; cd $R; . ./env21.sh; F=$R/lanes/finalise; T=$R/c5/src; cd $T
for s in "$@"; do
 rm -rf $T/pkg/svg; cp -a $R/head/pkg/svg $T/pkg/svg
 rm -rf $F/dd; mkdir -p $F/dd; cp -a $R/head/pkg $F/dd/ 2>/dev/null --parents 2>/dev/null; rm -rf $F/dd; mkdir -p $F/dd/a/pkg $F/dd/b/pkg
 cp -a $R/head/pkg/svg $F/dd/a/pkg/; cp -a $F/w/$s/pkg/svg $F/dd/b/pkg/
 (cd $F/dd; diff -ruN a b | grep -v '^diff -ruN' | sed -E 's/^((---|\+\+\+) [^\t]*)\t.*/\1/' > $R/final/svg-$s.patch)
 patch -p1 -s --fuzz=0 < $R/final/svg-$s.patch || echo APPLYFAIL
 bslot blood test pkg/svg > $F/log/svg-$s.green.log 2>&1; echo "$s GREEN $(tail -1 $F/log/svg-$s.green.log)"; grep -v libtinfo $F/log/svg-$s.green.log | head -${N:-12}
 for f in $(cd $R/head; ls pkg/svg/*.blood); do case $f in *_tests.blood) ;; *) cp $R/head/$f $f;; esac; done
 bslot blood test pkg/svg > $F/log/svg-$s.red.log 2>&1; echo "$s RED $(tail -1 $F/log/svg-$s.red.log)"; grep -iE '^(FAIL|  *fail|.*\bFAIL)' $F/log/svg-$s.red.log | head -4
done
rm -rf $T/pkg/svg; cp -a $R/head/pkg/svg $T/pkg/svg
