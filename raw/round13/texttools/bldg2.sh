#!/bin/bash
cd /home/a3090/blood-r13; . ./env21.sh; export TMPDIR=$PWD/lanes/texttools/tmp; mkdir -p $TMPDIR
bslot c4/src/pkg/grammar/build.sh -o $PWD/lanes/texttools/libbg_new.so > lanes/texttools/bld_grammar.log 2>&1; echo "exit $?" >> lanes/texttools/bld_grammar.log
