#!/bin/bash
R=/home/a3090/blood-r13; F=$R/lanes/finalise
while pgrep -f "finalise/svgt.sh|./svgt.sh" >/dev/null; do sleep 2; done
for d in pkg apps std; do rsync -a --delete --exclude .blood $R/head/$d/ $F/t2/$d/ 2>/dev/null || { rm -rf $F/t2/$d; cp -a $R/head/$d $F/t2/$d; }; done
diff -rq $R/head $F/t2
$F/reval.sh t2 "lanes/patches/bgrep-auto-named-boundary.patch|pkg/regex apps/bgrep" "lanes/patches/issue-2756.patch|apps/bgrep" "lanes/patches/issue-2758.patch|apps/bgrep" "lanes/patches/issue-2759.patch|apps/bgrep"
