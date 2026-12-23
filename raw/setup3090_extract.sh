#!/usr/bin/env bash
# Extract the Blood toolchain, dev source and LLVM/clang on the 3090 lab box.
set -eu
cd "$HOME/blood-build"
echo "1ed9c1a22f26a5de04901a0cd2ac4e5dc86fc74dc1151231d30cc01f88a1b9c8  blood-0.0.19-linux-x86_64.tar.gz" | sha256sum -c -
mkdir -p blood-0.0.19 src llvm
tar xzf blood-0.0.19-linux-x86_64.tar.gz -C blood-0.0.19
tar xzf blood-dev-src.tar.gz -C src --strip-components=1
echo "src files: $(ls src | wc -l)"
tar xJf llvm.tar.xz -C llvm --strip-components=1
echo "llvm dirs: $(ls llvm | head -5 | tr '\n' ' ')"
ls llvm/bin | grep -E '^(clang|ld\.lld|lld)$' || true
./llvm/bin/clang --version | head -2 || true
./llvm/bin/ld.lld --version | head -1 || true
./blood-0.0.19/blood --version | head -2 || true
df -h "$HOME" | tail -1
