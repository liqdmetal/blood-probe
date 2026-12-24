cd /home/a3090/blood-r13; . ./env21.sh; L=$PWD/lanes/texttools; export TMPDIR=$L/tmp GIT_EXEC_PATH=$L/ref/git-2.47.1 HOME=$L/ghome PATH=$L/gitbin:$PATH; T=$L/basetree
restore(){ rm -rf $T/pkg/git $T/pkg/grammar $T/pkg/vt; cp -r head/pkg/git head/pkg/grammar head/pkg/vt $T/pkg/; }
for s in grammar-regex-dot-negclass-multibyte grammar-ebnf-class-repeat-overlap grammar-ebnf-nullable-class-loop-limit git-topo-order-interleaves git-status-ignored-normal; do
 restore; cd $T; patch -p1 --dry-run -F0 < $L/$s.patch >/dev/null && patch -p1 < $L/$s.patch; bslot blood test pkg/${s%%-*} 2>&1 | grep -E "picked|refused |fail|^(git|grammar)\."; cd /home/a3090/blood-r13; done
restore; cd $T; for s in grammar-regex-dot-negclass-multibyte grammar-ebnf-class-repeat-overlap grammar-ebnf-nullable-class-loop-limit git-topo-order-interleaves git-status-ignored-normal; do patch -p1 < $L/$s.patch; done
blood fmt --check pkg/git pkg/grammar 2>&1 | tail -5
for p in git grammar; do bslot blood test pkg/$p 2>&1 | grep -E "picked|refused|fail"; done; echo ALLDONE
