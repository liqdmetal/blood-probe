T=$1; shift; cd /home/a3090/blood-r13; . ./env21.sh; R=$PWD; L=$R/lanes/verifyb1; cd $R/c8/$T
for it in "$@"; do IFS='|' read -r p pk extra <<< "$it"
 patch -p1 --fuzz=0 -s < $L/patches/$p.patch || { echo "$p APPLY FAIL"; continue; }
 for q in $pk; do if [ -n "$extra" ]; then bslot blood test $q -k "$extra" --timeout 200 > $L/al/$p.log 2>&1; else bslot blood test $q --timeout 200 > $L/al/$p.log 2>&1; fi; echo "$p $q $(grep -a 'picked=' $L/al/$p.log)"; done
 patch -R -p1 --fuzz=0 -s < $L/patches/$p.patch; find . -name '*.orig' -newer $L/al.sh -delete
done; echo "$T DONE $(diff -rq $R/head . | grep -vE 'pr_v|\.blood$|svgpx|yamlev' | head -5)"
