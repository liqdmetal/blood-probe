cd /home/a3090/blood-r13; . ./env.sh; V=$R13/lanes/verify0; L=$R13/lanes; cd b8/src
files(){ grep -E '^\+\+\+ ' $1 | awk '{print $2}' | sed -E 's#^(b2/src|b)/##'; }
neg(){ # slug patch ns : apply only the tests, run the new/changed tests, expect failure; then with source
  p=$2; n=1; grep -q '^+++ b2/src' $p && n=2
  patch -s -p$n < $p || { echo APPLYFAIL $1; return; }
  names=$(grep '^+test "' $p | sed 's/^+test "//; s/" {$//'); [ -n "$4" ] && names=$4
  for f in $(files $p); do case $f in *_tests.blood) ;; *) cp $f $f.v0; cp $R13/pristine/$f $f;; esac; done
  echo "##### $1 source reverted: $names"
  bslot blood test "$3.$names" --engine native 2>&1 | grep -v tinfo | grep -E 'fail|picked|error' | cut -c1-330
  for f in $(files $p); do [ -f $f.v0 ] && mv $f.v0 $f; done
  echo "--- $1 with source"
  bslot blood test "$3.$names" --engine native 2>&1 | grep -v tinfo | grep -E 'fail|picked|error' | cut -c1-330
  # timeouts seen in the full run, alone, 120 s
  for lg in $5; do grep -a 'rerun:' $V/$lg | grep -- '--timeout' | sed -E "s/^ *rerun: //; s/=60'/=150'/" | sort -u > $V/rr.$1; while read -r c; do echo "RERUN $c" | cut -c1-140; eval "bslot $c" 2>&1 </dev/null | grep -E 'picked' ; done < $V/rr.$1; done
  for f in $(files $p); do cp $R13/pristine/$f $f; rm -f $f.orig; done
}
neg yamlalias $L/serial/yaml-alias-in-anchored-flow-key.patch yaml
neg yamlprop $L/serial/yaml-property-without-space.patch yaml
neg md2760 $L/patches/issue-2760.patch md
neg md2708 $L/patches/issue-2708.patch md
neg auto $L/patches/bgrep-auto-named-boundary.patch regex "$(grep -n '^test "' pkg/regex/regex_pcre_tests.blood | awk -F: '$1<46' | tail -1 | sed 's/^[0-9]*:test "//; s/" {$//')"
neg bg2756 $L/patches/issue-2756.patch bgrep "" test_bg2756-bgrep.log
neg bg2758 $L/patches/issue-2758.patch bgrep
neg bg2759 $L/patches/issue-2759.patch bgrep
neg neg $L/bsqlite/unary-minus-negative-zero.patch bsqlite "" test_neg-bsqlite.log
neg jd $L/bsqlite/julianday-double-rounding.patch bsqlite "" test_jd-bsqlite.log
neg date $L/bsqlite/date-modifier-number-rounding.patch bsqlite "" test_date-bsqlite.log
neg fts $L/bsqlite/fts5-implicit-and-empty-phrase.patch bsqlite "" test_fts-bsqlite.log
echo NEGDONE
