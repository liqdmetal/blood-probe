cd /home/a3090/blood-r13; . ./env.sh; V=$R13/lanes/verify0
until grep -q PUBDONE $V/pub.log; do sleep 2; done; cd b8/src
bslot blood test 'bgrep.regression: unreadable .gitignore/.ignore/.rgignore are skipped without an error exit' --engine native 2>&1 | grep -E 'picked|fail'
bslot blood test 'bgrep.bgrep overhaul P0/P1: --sort=none walk_errors, flush_bytes=0 clamp, 1-subdir -j8, --hidden .git, nested worktree .git & global ignore, 260-deep >PATH_MAX tree, 8/80-way Slim Teddy, and >=2 MiB pread' --engine native 2>&1 | grep -E 'picked|fail'
echo BASEDONE
