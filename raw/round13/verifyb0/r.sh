cd /home/a3090/blood-r13; . ./env21.sh; L=$PWD/lanes/verifyb0; export TMPDIR=$L/tmp; H=$PWD/head; S=$PWD/c7/src; P=$PWD/venv/bin/python
export HOME=$L/home GIT_EXEC_PATH=$PWD/lanes/texttools/ref/git-2.47.1 PATH=$L/gbin:$PATH
LU=lanes/lua; TT=lanes/texttools
reset(){ for p in "$@"; do rm -rf $S/pkg/$p; cp -a $H/pkg/$p $S/pkg/$p; done; }
ap(){ (cd $S && patch -p1 -F0 < $1 | grep -v "^patching" ); }
t(){ (cd $S && bslot blood test "$@" 2>&1 | grep -v libtinfo | tail -${TL:-14}); }
sed -i "s/'commit','-qm'/'commit','--allow-empty','-qm'/" $L/gf.py
b(){ (cd $S; bslot blood build apps/$1 -o $L/$2 2>&1 | grep -v libtinfo); }
bg(){ bslot sh $S/pkg/grammar/build.sh -o $L/$1 2>&1 | grep -v libtinfo; }
TL=6
echo "### lua tests w/o fix"; t pkg/lua -k "multiline string call" -k "validates its replacement"
echo "### R1"; reset lua git grammar; ap $L/lua-multiline-string-call.patch; ap $L/git-topo-order-interleaves.patch; ap $L/grammar-regex-dot-negclass-multibyte.patch
t pkg/lua; t pkg/git; t pkg/grammar; b vb_lua vb_lua_1; b vb_git vb_git_topo; bg libbg_dot.so
echo "### R2"; reset lua git grammar; ap $L/lua-gsub-repl-check.patch; ap $L/git-status-ignored-normal.patch; ap $L/grammar-ebnf-class-repeat-overlap.patch
t pkg/lua; t pkg/git; t pkg/grammar; b vb_lua vb_lua_2; b vb_git vb_git_ign; bg libbg_ov.so
echo "### R3 all"; reset grammar; ap $L/grammar-ebnf-nullable-class-loop-limit.patch
t pkg/grammar; bg libbg_nl.so
ap $L/grammar-ebnf-class-repeat-overlap.patch; ap $L/grammar-regex-dot-negclass-multibyte.patch; ap $L/lua-multiline-string-call.patch; ap $L/git-topo-order-interleaves.patch
t pkg/grammar; t pkg/git; t pkg/lua; b vb_lua vb_lua_all; b vb_git vb_git_all; bg libbg_all.so
(cd $S; blood fmt --help 2>&1 | head -5; blood fmt --check pkg/lua/lexer.blood 2>&1 | tail -3)
echo ALLDONE
