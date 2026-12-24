cd /home/a3090/blood-r13; . ./env21.sh; R=$PWD; L=$R/lanes/verifyb1
cd $R/c8/tst
for p in pkg/svg pkg/yaml pkg/sketch pkg/graph pkg/md pkg/regex apps/bgrep; do bslot blood test $p --timeout 200 > $L/tl/tst_$(echo $p|tr / _).log 2>&1; echo "tst $p $?"; done
bslot blood test pkg/http -k "smaller stream window" --timeout 200 > $L/tl/tst_pkg_http.log 2>&1; echo "tst http $?"
bslot blood test pkg/bsqlite --timeout 300 -k "negating a stored zero" -k "an empty phrase inside" -k "decimal modifier is parsed" -k "julianday divides" > $L/tl/tst_pkg_bsqlite.log 2>&1; echo "tst bsqlite $?"
cd $R/c8/all
bslot blood test pkg/bsqlite --timeout 300 > $L/tl/all_pkg_bsqlite.log 2>&1; echo "all bsqlite $?"
echo QB DONE
