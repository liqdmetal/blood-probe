#!/bin/bash
# bld.sh app... : build apps from c4/src into lane dir
cd /home/a3090/blood-r13; . ./env21.sh; R=$PWD; cd c4/src
for a in "$@"; do bslot blood build apps/$a -o $R/lanes/texttools/$a.new > $R/lanes/texttools/bld_$a.log 2>&1; echo "exit $?" >> $R/lanes/texttools/bld_$a.log; [ -f $R/lanes/texttools/$a.new ] && mv $R/lanes/texttools/$a.new $R/lanes/texttools/$a; done
