# autodiff.py NEW SECONDS SEED : --engine auto with Rust named boundaries, vs rg
import random,subprocess,sys,time
NEW,T,S=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]); r=random.Random(S)
OLD='/home/a3090/blood-r13/tools/bgrep'; RG='/home/a3090/blood-build/ref/rg'
B=[r'\b{start}',r'\b{end}',r'\b{start-half}',r'\b{end-half}']
A=['foo','a','b','[ab]+','.',r'\w+',r'\W','(a|b)','(?:foo|x)','a{2}','x?',' ',r'\b','^','$']
inp=''.join(' '.join(r.choice(['foo','xfoo','foox','a','ab','aab','b-a','_a','é','']) for _ in range(3))+'\n' for _ in range(30)).encode()
def run(t,p,f): 
    q=subprocess.run([t,'--no-config']+f+['-e',p],input=inp,capture_output=True,timeout=10); return q.returncode,q.stdout
n=od=nd=reg=0; t0=time.time()
while time.time()-t0<T:
    p=''.join(r.choice(B) if r.random()<.4 else r.choice(A) for _ in range(r.randint(2,5)))+r.choice(['']*5+[r'(a)\1','(?=a)'])
    f=r.choice([['--engine','auto'],['--auto-hybrid-regex']])+r.choice([[],['-o'],['-c'],['-i']])
    R=run(RG,p,f); o=run(OLD,p,f); w=run(NEW,p,f); n+=1; od+=o!=R; nd+=w!=R; 
    if w!=R and (o==R): reg+=1
    if w!=R and nd<4: print(f,p,R[0],w[0],'old=new' if o==w else 'changed',len(R[1]),len(w[1]))
print(f'auto seed={S} cases={n} old_diffs={od} new_diffs={nd} regressions={reg}')
