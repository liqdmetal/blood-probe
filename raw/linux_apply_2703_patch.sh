#!/bin/bash
# Restore scan.blood, apply the #2703 fork patch (cz-aldabra 0f59f43e) to apps/bgrep/output/multiline.blood, build bgrep-p2703.
set -e
BD=/home/a3090/blood-build
SRC=$BD/src
export PATH=$BD/blood-0.0.19:$BD/llvm/bin:$PATH
export LD_LIBRARY_PATH=$BD/llvm-libs
export BLOOD_JOBS=8
cd $SRC
if [ -f $BD/scan.blood.orig ]; then /bin/cp $BD/scan.blood.orig pkg/md/scan.blood; fi
curl -sL https://github.com/cz-aldabra/blood/commit/0f59f43e70eb72f1f490f4ec791ad6397a706c04.patch -o /tmp/p2703.patch
/bin/cp apps/bgrep/output/multiline.blood $BD/output-multiline.blood.orig
/bin/cp apps/bgrep/output_tests.blood $BD/output_tests.blood.orig
patch -p1 --dry-run < /tmp/p2703.patch && patch -p1 < /tmp/p2703.patch
blood check apps/bgrep
cd $SRC/apps/bgrep
time blood build bgrep.main -o $BD/tools/bgrep-p2703
