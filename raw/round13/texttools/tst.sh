#!/bin/bash
# tst.sh pkg... : package tests with reference git on PATH
cd /home/a3090/blood-r13; . ./env21.sh; L=$PWD/lanes/texttools; export GIT_EXEC_PATH=$L/ref/git-2.47.1 HOME=$L/ghome PATH=$L/gitbin:$PATH TMPDIR=$L/tmp
mkdir -p $L/gitbin; ln -sf $L/ref/git-2.47.1/git $L/gitbin/git; cd ${TREE:-c4/src}
for p in "$@"; do bslot blood test pkg/$p > $L/tst_$p$TAG.log 2>&1; echo "exit $?" >> $L/tst_$p$TAG.log; done
