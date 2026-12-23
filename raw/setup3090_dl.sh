#!/usr/bin/env bash
# Start background downloads on the 3090 lab box for a Blood dev build.
set -eu
mkdir -p "$HOME/blood-build"
cd "$HOME/blood-build"
rm -f dl.status dl.log
nohup sh -c '
  set -e
  curl -fsSL -o blood-dev-src.tar.gz https://codeload.github.com/anomalyco/blood/tar.gz/refs/heads/dev
  echo src-ok
  curl -fsSL -o blood-0.0.19-linux-x86_64.tar.gz https://github.com/anomalyco/blood/releases/download/v0.0.19/blood-0.0.19-linux-x86_64.tar.gz
  echo blood-ok
  curl -fsSL -o llvm.tar.xz https://github.com/llvm/llvm-project/releases/download/llvmorg-18.1.8/clang+llvm-18.1.8-x86_64-linux-gnu-ubuntu-18.04.tar.xz
  echo llvm-ok
  echo done > dl.status
' > dl.log 2>&1 &
echo "started pid $!"
