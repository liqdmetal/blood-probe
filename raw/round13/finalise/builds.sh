R=/home/a3090/blood-r13; cd $R; . ./env21.sh; F=$R/lanes/finalise; T=$F/$1; o=$F/bin_$1; mkdir -p $o
cd $T; cp -a $F/svgpx $F/yamlev apps/
for a in svgpx yamlev bsqlite bgrep bmd; do bslot blood build apps/$a -o $o/$a > $F/log/build-$1-$a.log 2>&1 && echo "$1 $a ok" || { echo "$1 $a FAIL"; grep -v libtinfo $F/log/build-$1-$a.log | head -20; }; done; echo BUILDS DONE
