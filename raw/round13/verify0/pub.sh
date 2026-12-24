cd /home/a3090/blood-r13; . ./env.sh; V=$R13/lanes/verify0
until grep -q NEGDONE $V/neg.log; do sleep 2; done
cd b8/src; sed -i '0,/^            append_line(mut p, s, pos)$/s//            append_line(mut p, s, pos)\n            if blank { p.separated = true }/' pkg/md/scan.blood
diff $R13/pristine/pkg/md/scan.blood pkg/md/scan.blood
bslot blood build apps/bmd -o $V/bin_mdpub 2>&1 | grep -v tinfo
cp $R13/pristine/pkg/md/scan.blood pkg/md/scan.blood
for f in '1. <style>\n\n1. bar\n' '1. <!-- c\n\n   -->\n1. ?>\n' '1. <style>\n\n   x\n1. bar\n'; do for b in "$BD/ref/cmark-0.31.2 --unsafe" "$R13/tools/bmd --commonmark --html --unsafe-html" "$V/bin_mdpub --commonmark --html --unsafe-html" "$V/bin_md2760 --commonmark --html --unsafe-html"; do echo "$(basename "${b%% *}") $(printf "$f" | $b | tr '\n' '~')"; done; done
cd $R13; timeout 100 venv/bin/python $V/myfuzz.py mdlist 77 4000 $V/bin_mdpub | head -c 1200; timeout 100 venv/bin/python $V/myfuzz.py mdlist 77 4000 $V/bin_md2760 | head -c 900
diff -rq b8/src pristine | grep -v pr_v0
echo PUBDONE
