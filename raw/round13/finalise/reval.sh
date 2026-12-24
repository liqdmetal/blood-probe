#!/bin/bash
# reval.sh TREE LOGPREFIX "patch|pkgs" ...
R=/home/a3090/blood-r13; cd $R; . ./env21.sh; F=$R/lanes/finalise
T=$F/$1; shift
[ -e $T/pkg ] || cp -a $R/head/. $T/
cd $T
t(){ bslot blood test $2 > $F/log/$1.log 2>&1; echo "$1 [$2] rc=$? $(grep -E '^(ok|FAIL|fail|error|listed)|picked=' $F/log/$1.log | tail -1)"; }
for spec in "$@"; do p=${spec%%|*}; pk=${spec#*|}; s=$(basename $p .patch)
 if [ "$p" != base ]; then
  files=$(grep -E '^\+\+\+ ' $R/$p | awk '{print $2}' | sed -E 's#^(b2/src|b)/##')
  patch -p1 -s --fuzz=0 < $R/$p > $F/log/$s.apply.log 2>&1; rc=$?
  [ $rc != 0 ] && { sed -E 's#^(---|\+\+\+) (\S*/src|[ab])/#\1 x/#' $R/$p | patch -p1 -s --fuzz=0; rc=$?; }
  echo "$s apply rc=$rc files: $(echo $files)"; find . -name '*.rej' -o -name '*.orig' | head
  for k in $pk; do t $s.green.${k//\//-} $k; done
  for f in $files; do case $f in *_tests.blood) ;; *) cp $R/head/$f $f;; esac; done
  for k in $pk; do t $s.red.${k//\//-} $k; done
  for f in $files; do cp $R/head/$f $f; done
  diff -rq $R/head $T | grep -v 'Only in' | head
 else for k in $pk; do t base.${k//\//-} $k; done; fi
done
echo WORKER DONE
