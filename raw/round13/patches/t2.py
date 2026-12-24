import subprocess
RG="/home/a3090/blood-build/ref/rg"; T="/home/a3090/blood-r13/tools/bgrep"
for a in (['--engine','auto',r'\b{start}foo'],['--engine','auto',r'\b{end}'],['--engine','auto',r'[--\]x]b'],['--engine','auto',r'(?x:[--\]α-ω])b'],['--engine','auto',r'[\w--b]c'],['--engine','auto',r'[\w&&c]c'],['--engine','auto',r'foo'],['--auto-hybrid-regex',r'\b{start}foo'],[r'\b{start}foo'],[r'[--\]x]b']):
    print(a,[ (r.returncode,r.stdout) for r in (subprocess.run([b,"--no-config"]+a,input=b"foo\nabc\nABC\na{start}\n-\n]\n",capture_output=True) for b in (RG,T))])
