#!/usr/bin/env bash
# Build dev bjq on the 3090 lab box with the v0.0.19 compiler and LLVM 18 clang.
set -eu
cd "$HOME/blood-build/src"
export PATH="$HOME/blood-build/llvm/bin:$HOME/blood-build/blood-0.0.19:$PATH"
export LD_LIBRARY_PATH="$HOME/blood-build/llvm-libs${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export BLOOD_JOBS=8
unset BLOOD_CC || true
echo "== blood version =="; blood --version
echo "== git rev of src? =="; ls -la | head -20
echo "== blood load --stage-only . =="
time blood load --stage-only . 2>&1 | tail -20
echo "== blood build bjq.main =="
time blood build bjq.main -o "$HOME/blood-build/bjq-dev" 2>&1 | tail -30
ls -la "$HOME/blood-build/bjq-dev" || true
"$HOME/blood-build/bjq-dev" --version || true
