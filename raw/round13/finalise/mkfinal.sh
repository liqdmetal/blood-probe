R=/home/a3090/blood-r13; W=$R/lanes/finalise/mk; 
one(){ p=$1; s=$(basename $p .patch); rm -rf $W; mkdir -p $W/a $W/b
 for f in $(grep -hE '^(---|\+\+\+) ' $p | awk '{print $2}' | grep -v /dev/null | sed -E 's#^(b2/src|pristine|a|b)/##' | sort -u); do
  mkdir -p $W/a/$(dirname $f) $W/b/$(dirname $f); [ -e $R/head/$f ] && cp $R/head/$f $W/a/$f && cp $R/head/$f $W/b/$f; done
 (cd $W/b; sed -E 's#^(---|\+\+\+) (b2/src|pristine|a|b)/#\1 x/#' $p | patch -p1 -s --fuzz=0) || echo "FAIL $s"
 find $W -name '*.orig' -delete
 (cd $W; diff -ruN a b | grep -v '^diff -ru' | sed -E 's/^((---|\+\+\+) [^\t]*)\t.*/\1/') > $R/final/$s.patch
 rm -rf $W/c; cp -a $W/a $W/c; (cd $W/c; patch -p1 -s --fuzz=0 < $R/final/$s.patch); diff -r $W/b $W/c >/dev/null && echo "$s ok $(grep -c '^+++' $R/final/$s.patch) files"
}
L=$R/lanes
for p in $L/serial/yaml-{alias-in-anchored-flow-key,property-without-space}.patch $L/bsqlite/{unary-minus-negative-zero,fts5-implicit-and-empty-phrase,date-modifier-number-rounding,julianday-double-rounding}.patch $L/patches/{issue-2756,issue-2758,issue-2759,issue-2708,issue-2760,bgrep-auto-named-boundary}.patch; do one $p; done
