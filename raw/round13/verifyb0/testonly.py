import sys,re
# keep only *_tests.blood file sections
s=open(sys.argv[1]).read()
for sec in re.split(r'(?m)^(?=diff -ruN )',s):
    if '_tests.blood' in sec.split('\n')[0]: sys.stdout.write(sec)
