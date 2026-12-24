cd /home/a3090/blood-r13; . ./env.sh; V=$R13/lanes/verify0; cd b8/src
bslot blood test pkg/bsqlite > $V/test_neg2.log 2>&1
grep -a 'rerun:' $V/test_neg2.log | grep -- '--timeout' | sed -E "s/^ *rerun: //; s/=60'/=150'/" | sort -u > $V/rr.neg2
while read -r c; do echo "RERUN $c" | cut -c1-120; eval "bslot $c" 2>&1 </dev/null | grep picked; done < $V/rr.neg2
echo N2DONE
