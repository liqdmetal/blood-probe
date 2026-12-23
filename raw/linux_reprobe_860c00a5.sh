#!/bin/bash
# Re-run the round 9/10/11 differential probes on dev 860c00a5 (tools/) and log outputs under ~/blood-build/reprobe-860c.
BD=/home/a3090/blood-build
R=$BD/ref
L=$BD/reprobe-860c
mkdir -p "$L"
: > "$L/_index"
run() {
  name=$1; shift
  timeout 900 python3 "$@" > "$L/$name.log" 2>&1
  rc=$?
  echo "$name rc=$rc lines=$(wc -l < "$L/$name.log")" >> "$L/_index"
}
run bgrep-fuzz        "$R/linux_fuzz_bgrep_regex.py" 7 600
run bsed-fuzz         "$R/linux_fuzz_bsed.py" 5 500
run bsort-fuzz        "$R/linux_fuzz_bsort.py" 11 500
run bcsv-fuzz         "$R/linux_fuzz_bcsv.py" 1 300
run btoml-fuzz        "$R/linux_fuzz_btoml.py" 2 400
run bmd-fuzz          "$R/linux_fuzz_bmd.py" 3 500
run bawk2-fuzz        "$R/linux_fuzz_bawk2.py" 1 300
run bcsv-probe        "$R/linux_bcsv_probe.py"
run bsqlite-probe     "$R/linux_bsqlite_probe.py"
run bhash-probe       "$R/linux_bhash_probe.py"
run bfzf-probe        "$R/linux_bfzf_probe.py"
run bbat-probe        "$R/linux_bbat_probe.py"
run bpm-bbench-probe  "$R/linux_bpm_bbench_probe.py"
run bproto-probe      "$R/linux_bproto_probe.py"
run btoml-probe       "$R/linux_btoml_probe.py"
run bmd-cm-probe      "$R/linux_bmd_cm_probe.py"
run bmd-gfm-probe     "$R/linux_bmd_gfm_probe.py"
# (removed two entries for linux_tools_probe*.py: no such probe exists)
echo REPROBE_DONE >> "$L/_index"
