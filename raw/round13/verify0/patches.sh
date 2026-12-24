cd /home/a3090/blood-r13; . ./env.sh; V=$R13/lanes/verify0; L=$R13/lanes
cd $R13/b8/src
run() { # slug patch testpkgs builds
  slug=$1; p=$2; tests=$3; app=$4; [ -f $V/done.$slug ] && return
  echo "##### $slug"
  files=$(grep -E '^\+\+\+ ' $p | awk '{print $2}' | sed -E 's#^(b2/src|b)/##')
  if grep -q '^+++ b2/src' $p; then n=2; else n=1; fi
  if ! patch --dry-run -p$n < $p >/dev/null; then echo "APPLY FAIL"; return; fi
  patch -p$n < $p
  if [ -n "$app" ]; then bslot blood build $app -o $V/bin_$slug 2>&1 | grep -v tinfo | tail -3; fi
  for t in $tests; do echo "test $t"; bslot blood test $t > $V/test_$slug-$(basename $t).log 2>&1; grep -aE 'picked=|FAIL|failed' $V/test_$slug-$(basename $t).log | cut -c1-250 | tail -6; done
  for f in $files; do cp $R13/pristine/$f $f; done; find $files -name '*.orig' -delete 2>/dev/null; for f in $files; do rm -f $f.orig; done
  touch $V/done.$slug
}
run yamlalias $L/serial/yaml-alias-in-anchored-flow-key.patch pkg/yaml apps/pr_v0yaml
run yamlprop $L/serial/yaml-property-without-space.patch pkg/yaml apps/pr_v0yaml
run md2760 $L/patches/issue-2760.patch "pkg/md apps/bmd" apps/bmd
run md2708 $L/patches/issue-2708.patch "pkg/md apps/bmd" apps/bmd
run neg $L/bsqlite/unary-minus-negative-zero.patch pkg/bsqlite apps/bsqlite
run jd $L/bsqlite/julianday-double-rounding.patch pkg/bsqlite apps/bsqlite
run date $L/bsqlite/date-modifier-number-rounding.patch pkg/bsqlite apps/bsqlite
run fts $L/bsqlite/fts5-implicit-and-empty-phrase.patch pkg/bsqlite apps/bsqlite
run auto $L/patches/bgrep-auto-named-boundary.patch "pkg/regex apps/bgrep" apps/bgrep
run bg2756 $L/patches/issue-2756.patch apps/bgrep apps/bgrep
run bg2758 $L/patches/issue-2758.patch apps/bgrep apps/bgrep
run bg2759 $L/patches/issue-2759.patch apps/bgrep apps/bgrep
run awk3017 $L/patches/up3017.diff apps/bawk2 apps/bawk2
run trig $L/numcrypto/f32-trig-ulp-doc.patch std/math_tests.blood ""
echo ALLDONE
