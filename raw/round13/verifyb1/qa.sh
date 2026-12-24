cd /home/a3090/blood-r13; . ./env21.sh; R=$PWD; L=$R/lanes/verifyb1
cd $R/c8/all
for a in pr_vsvg pr_vyaml pr_vds pr_vnet bsqlite bgrep bmd; do bslot blood build apps/$a -o $L/new/$a > $L/new/$a.log 2>&1; echo "build $a $?"; done
for p in pkg/svg pkg/yaml pkg/sketch pkg/graph pkg/md apps/bmd pkg/regex apps/bgrep pkg/http; do bslot blood test $p --timeout 200 > $L/tl/all_$(echo $p|tr / _).log 2>&1; echo "all $p $?"; done
echo QA DONE
