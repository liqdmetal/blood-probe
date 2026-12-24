import os,shutil,subprocess
R='/home/a3090/blood-r13/';L=R+'lanes/texttools/';H=R+'head/pkg/';N=R+'c4/src/pkg/'
rd=lambda p:open(p).read()
G='grammar/grammar_tests.blood';gt=rd(H+G)
dot=rd(N+G)[len(gt):];i=dot.index('\npriv fn ebnf_verdicts');dot=dot[:i]
assert rd(N+G).startswith(gt)
ov=rd(L+'gt_ov.blood');nl=rd(L+'gt_nl.blood')
def ins(s,anchor,t):
    assert s.count(anchor)==1; return s.replace(anchor,t.lstrip('\n')+'\n'+anchor)
A1='test "compile forms report BG_ERR_HANDLE on out_err before reading the source bytes" {';A2='test "w33anyof: anyOf object-sibling merge dereferences ref branch constraints" {'
ty=rd(H+'grammar/types.blood');nt=rd(N+'grammar/types.blood')
c='''/// Work items one fork byte step expands before it starts dropping repeated states.
priv const STEP_DEDUP_POPS: u32 = 32u32;
''';f='''    // Variable-length EBNF class repetitions whose exits `finalize_builder` checks for overlap.
    priv class_rep_pcs: Vec<u32>,
'''
assert nt.count(c)==1 and nt.count(f)==1 and nt.replace(c,'').replace(f,'')==ty
n=lambda p:{p:rd(N+p)}
S={'grammar-regex-dot-negclass-multibyte':{**n('grammar/dfa/regex_parse.blood'),G:gt+dot},
'grammar-ebnf-class-repeat-overlap':{**n('grammar/ebnf.blood'),**n('grammar/ebnf/lower.blood'),**n('grammar/schema/emit.blood'),'grammar/types.blood':nt.replace(c,''),G:ins(gt,A1,ov)},
'grammar-ebnf-nullable-class-loop-limit':{**n('grammar/vm/step_multi.blood'),'grammar/types.blood':nt.replace(f,''),G:ins(gt,A2,nl)},
'git-topo-order-interleaves':{**n('git/rev.blood'),**n('git/rev_tests.blood')},
'git-status-ignored-normal':{**n('git/status.blood'),**n('git/git_tests.blood')}}
D=L+'pd/'
for s,fs in S.items():
    shutil.rmtree(D,ignore_errors=True)
    for p,t in fs.items():
        for x,tx in(('a',rd(H+p)),('b',t)):
            q=D+x+'/pkg/'+p;os.makedirs(os.path.dirname(q),exist_ok=True);open(q,'w').write(tx)
    o=subprocess.run(['diff','-ruN','a','b'],cwd=D,capture_output=True,text=True).stdout
    open(L+s+'.patch','w').write(o);print(s,o.count('\n'))
shutil.rmtree(D)
