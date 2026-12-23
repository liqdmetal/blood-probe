#!/bin/bash
# Try the bmd list-looseness fix: mark p.separated on blank lines inside non-UntilBlank Raw leaves.
set -e
BD=/home/a3090/blood-build
SRC=$BD/src
export PATH=$BD/blood-0.0.19:$BD/llvm/bin:$PATH
export LD_LIBRARY_PATH=$BD/llvm-libs
export BLOOD_JOBS=8
cd $SRC
/bin/cp pkg/md/scan.blood $BD/scan.blood.orig
python3 - <<'EOF'
p='/home/a3090/blood-build/src/pkg/md/scan.blood'
s=open(p,encoding='utf-8').read()
old='''        .Raw { kind } => {
            if blank && kind is .UntilBlank { return false }
            append_line(mut p, s, pos)
'''
new='''        .Raw { kind } => {
            if blank && kind is .UntilBlank { return false }
            append_line(mut p, s, pos)
            if blank { p.separated = true }
'''
assert s.count(old)==1, s.count(old)
open(p,'w',encoding='utf-8').write(s.replace(old,new))
print("patched")
EOF
blood check pkg/md
cd $SRC/apps/bmd
time blood build bmd.main -o $BD/tools/bmd-patched
cd $SRC
blood test apps/bmd 2>&1 | tail -5
