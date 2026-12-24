import sys,re
s=open(sys.argv[1]).read()
parts=re.split(r'(?m)^(?=--- a/)',s)
sys.stdout.write(''.join(p for p in parts if re.match(r'--- a/\S*tests\.blood',p)))
