cd /home/a3090/blood-r13; . ./env21.sh; cd lanes/lua; PY=../../venv/bin/python
sed "s/'\"0x10\"',//; s/if bad<=4:/if bad<=40:/; s/'0','1','2'/'1','2'/; s/% (s.e('num',3),s.args/% (s.e('num',3),s.args/" gen.py > gen4.py
(for s in 31 32 33 34; do timeout 400 $PY gen4.py $s 6000; done > g4.log 2>&1; timeout 300 $PY nl.py 5 20000 > nl.log 2>&1) &
(timeout 400 $PY lib.py 9 200000 > l3.log 2>&1; timeout 400 $PY syn.py 3 60000 > s3.log 2>&1; timeout 300 $PY safe.py > safe2.log 2>&1) &
wait; echo done > final.done
