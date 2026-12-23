#!/bin/bash
# Build all Blood dev (860c00a5) CLI apps with the v0.0.20 compiler into ~/blood-build/tools.
BD=/home/a3090/blood-build
SRC=$BD/src
export PATH=$BD/blood-0.0.20:$BD/llvm/bin:$PATH
export LD_LIBRARY_PATH=$BD/llvm-libs
export BLOOD_JOBS=8
cd "$SRC"
{
  echo "compiler: $(blood --version | head -1)"
  echo "src: $(ls | wc -l) entries, $(date -u +%T)"
  for spec in bawk2: bbat: bbench: bcsv: bdiff: bdu: bfd: bfzf: bgrep: bhash: bjq: blood-loc: blood-sd: bmd: bpm: bproto: bsed: bsort: bsqlite:bsqlitecli btoml: bwc:; do
    app=${spec%%:*}
    outname=${spec##*:}
    [ -z "$outname" ] && outname=$app
    out=$BD/tools/$outname
    t0=$(date +%s)
    timeout 900 blood build apps/$app -o "$out" > "$BD/tools/$outname.build.log" 2>&1
    rc=$?
    t1=$(date +%s)
    echo "$outname rc=$rc secs=$((t1 - t0)) size=$(stat -c %s "$out" 2>/dev/null || echo 0)" >> "$BD/build-all.log"
  done
  echo "ALLDONE $(date -u +%T)" >> "$BD/build-all.log"
} 2>&1
