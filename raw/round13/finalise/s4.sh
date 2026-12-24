cd /home/a3090/blood-r13/lanes/finalise; . ../../env21.sh
while ! grep -q "BUILDS DONE" log/B.txt; do sleep 1; done
./svgt.sh style-comment-important
cp w/style-comment-important/pkg/svg/parse.blood t3/pkg/svg/parse.blood; cp t3/pkg/svg/parse.blood t4/pkg/svg/parse.blood
python3 - <<'P'
p='t3/pkg/svg/svg_tests.blood'; s=open(p).read()
s=s.replace('let red: [str; 9] = [','let red: [str; 10] = [').replace('        "fill:#ff0000 !important",\n','        "fill/* a:b; */:#ff0000",\n        "fill:#ff0000 !important",\n',1); open(p,'w').write(s)
P
cp t3/pkg/svg/svg_tests.blood t4/pkg/svg/
cp -a ../../head/pkg/md/. t3/pkg/md/
cd t3; bslot blood test pkg/svg > ../log/svg-combined.log 2>&1; tail -1 ../log/svg-combined.log
bslot blood build apps/pr_media -o ../pr_media_new > ../log/pr_media_new.log 2>&1; echo S4DONE
