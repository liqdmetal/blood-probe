# rerun.sh LOG : rerun the timed-out tests of LOG alone, --timeout 300
grep "rerun: blood test" $1 | sed -E "s/.*rerun: blood test '(.*)' --engine.*/\1/" | while IFS= read -r t; do bslot blood test "$t" --engine native "--timeout=$t=300" > /home/a3090/blood-r13/lanes/finalise/log/rr.tmp 2>&1 < /dev/null; echo "rc=$? $(tail -1 /home/a3090/blood-r13/lanes/finalise/log/rr.tmp) :: $t"; done
