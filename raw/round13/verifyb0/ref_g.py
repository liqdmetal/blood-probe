import ctypes as C,sys,random,re
libp=sys.argv[1]; mode=sys.argv[2]
B=C.CDLL(libp)
u64,i32,u32,sz=C.c_uint64,C.c_int32,C.c_uint32,C.c_size_t
def d(n,r,a):
    f=getattr(B,n); f.restype=r; f.argtypes=a; return f
vnew=d('bg_vocab_new',u64,[C.c_void_p,sz,C.c_char_p,sz,C.c_void_p,sz,u32])
ceb=d('bg_compile_ebnf_ex',u64,[u64,C.c_char_p,sz,C.c_char_p,sz,C.c_void_p,sz])
crx=d('bg_compile_regex',u64,[u64,C.c_char_p,sz,u32,C.c_void_p,sz])
gfree=d('bg_grammar_free',None,[u64]); forks=d('bg_grammar_has_forks',u32,[u64])
mnew=d('bg_matcher_new',u64,[u64]); mfree=d('bg_matcher_free',None,[u64]); mreset=d('bg_matcher_reset',i32,[u64])
acc=d('bg_matcher_accept_bytes',i32,[u64,C.c_char_p,sz]); comp=d('bg_matcher_is_complete',i32,[u64])
fill=d('bg_matcher_fill_bitmask',i32,[u64,C.c_void_p,sz]); words=d('bg_vocab_mask_words',u32,[u64])
jump=d('bg_matcher_find_jump_forward',i32,[u64,C.c_char_p,sz])
B.blood_thread_enter()
EXTRA=[b'ab',b'ac',b'aa',b'bc',b'abc',b'\xc3\xa9',b'\xf0\x9f']
toks=[bytes([i]) for i in range(256)]+EXTRA+[b'<eos>']
def vocab(dia):
    o=[0]
    for t in toks:o.append(o[-1]+len(t))
    data=b''.join(toks)
    h=vnew((u32*len(o))(*o),len(o),data,len(data),(u32*1)(len(toks)-1),1,dia); assert h; return h
def comp_e(v,s):
    e=(i32*1)(); h=ceb(v,s.encode(),len(s.encode()),b'root',4,e,1); return h,e[0]
def comp_r(v,s):
    e=(i32*1)(); h=crx(v,s.encode(),len(s.encode()),0,e,1); return h,e[0]
def run(m,b):
    mreset(m)
    if b:
        r=acc(m,b,len(b))
        if r!=1: return r
    return 1 if comp(m)==1 else 0
import time
SLOW=[0,None];CUR=[None]
def msk(v,m):
    t0=time.time(); r=msk0(v,m); dt=time.time()-t0
    if dt>SLOW[0]: SLOW[:]=[dt,(CUR[0],r if isinstance(r,int) else 'ok')]
    return r
def msk0(v,m):
    w=words(v); a=(u32*w)(); r=fill(m,a,w)
    if r: return r
    return {i for i in range(len(toks)) if a[i>>5]>>(i&31)&1}
if mode=='min':
    try:
        import xgrammar as xg
        ti=xg.TokenizerInfo([bytes([i]) for i in range(256)]+[b'</s>'],vocab_type=xg.VocabType.RAW,stop_token_ids=[256]); xc=xg.GrammarCompiler(ti)
    except Exception as ex: print('noxg',ex); xc=None
    def xr(g,s,kind='e'):
        if not xc: return None
        try: cg=xc.compile_grammar(g) if kind=='e' else xc.compile_regex(g)
        except Exception as ex: return 'CE'
        m=xg.GrammarMatcher(cg)
        if s and not m.accept_string(s): return 0
        return int(m.accept_token(256))
    for dia in 0,1,2:
        v=vocab(dia); print('dialect',dia)
        for g,ss in [('root ::= [a-z ]+ "end"',['the end','xend','end']),('root ::= [a]+ "ac"',['aac']),('root ::= [0-9]+ "0"',['10']),('root ::= [a-b]* "ac"',['ac']),('root ::= [a-b]? "ac"',['ac']),('root ::= [a-b]{1,3} "ac"',['aac']),('root ::= ([a-b]+){2}',['aa']),('root ::= [ 0-9]+ [ 0-9]+',['12']),('root ::= [a-b]+ r\nr ::= "ac"',['aac']),('root ::= .* "end"',['the end']),
          ('root ::= ([a-c]?)*',['','aa']),('root ::= ([a-c]*)*',['aa']),('root ::= ([a-c]?)+',['aa']),('root ::= ([a-c]?){2,}',['aa']),('root ::= r*\nr ::= [a-c]*',['aa']),('root ::= ([a-z]* ","?)* "."',['ab,c.']),('root ::= ("a"?)*',['aa'])]:
            h,e=comp_e(v,g); m=mnew(h); mreset(m); k=msk(v,m)
            print(' ',repr(g),'err',e,'forks',forks(h),'blood',[(s,run(m,s.encode())) for s in ss],'mask',k if isinstance(k,int) else len(k),'xg',[xr(g,s) for s in ss] if dia==0 else '')
        for p,ss in [('a.',['aé','a😀',b'a\xc3','ab',b'a\xff']),('b[^a]',['bé',b'b\x80']),('.c',['éc']),('é.',['éé']),('[^é]',['a','ü']),('\\D',['é']),('([a-c]?)*',['aa']),('a[^\\d]',['aé']),('[^a-y]',['z','é']),('(?s)a.',['aé'])]:
            h,e=comp_r(v,p)
            if not h: print(' ',p,'CE',e); continue
            m=mnew(h); print(' rx',p,[(s,run(m,s if isinstance(s,bytes) else s.encode())) for s in ss],'xg',[xr(p,s,'r') for s in ss if isinstance(s,str)] if dia==0 else '')
else:
    # differential fuzz against python re on bytes, using regular grammars only
    T0=time.time(); PG=[0,None]
    seed,n=int(sys.argv[3]),int(sys.argv[4]); R=random.Random(seed); A='abc,'
    def cls():
        c=''.join(sorted(R.sample(A,R.randint(1,3)))); n='^' if R.random()<.15 else ''; return '[%s%s]'%(n,c),'[%s%s]'%(n,c)
    def q():
        x=R.random()
        if x<.35: return ''
        if x<.8: return R.choice('?*+')
        a=R.randint(0,2); return '{%d,%d}'%(a,a+R.randint(1,2)) if R.random()<.7 else '{%d,}'%a
    def gen(dep,rules):
        x=R.random()
        if dep==0 or x<.45:
            if R.random()<.65: e,p=cls()
            else: s=''.join(R.choice(A) for _ in range(R.randint(1,2))); e,p='"%s"'%s,'(?:%s)'%s
            k=q(); return e+k,'(?:%s%s)'%(p,k)
        parts=[gen(dep-1,rules) for _ in range(R.randint(2,3))]
        if x<.75: e=' '.join(a for a,_ in parts); p=''.join(b for _,b in parts)
        else: e=' | '.join(a for a,_ in parts); p='|'.join(b for _,b in parts)
        k=q()
        if mode=='eb' and R.random()<.25:
            nm='r%d'%len(rules); rules.append('%s ::= %s'%(nm,e)); return nm+k,'(?:(?:%s)%s)'%(p,k)
        return '(%s)%s'%(e,k),'(?:(?:%s)%s)'%(p,k)
    import regex
    v=vocab(R.choice([0,2])); bad=0;lim=0;tot=0;ng=0;fk=0;ce=0
    for _ in range(n):
        rules=[]; e,p=gen(R.randint(1,3),rules); src='\n'.join(['root ::= '+e]+rules)
        tg=time.time(); CUR[0]=src; h,er=comp_e(v,src)
        if not h: ce+=1; continue
        ng+=1; fk+=forks(h); m=mnew(h); rp=regex.compile(p.encode())
        for _ in range(12):
            s=''.join(R.choice(A) for _ in range(R.randint(0,7))).encode()
            got=run(m,s)
            try: exp=1 if rp.fullmatch(s,timeout=1) else 0
            except TimeoutError: continue
            tot+=1
            if got==-5: lim+=1; (lim<4 and print('LIMIT',repr(src),s)); continue
            if got==-7: got=0
            if got!=exp:
                bad+=1
                if bad<6: print('BAD',repr(src),s,'got',got,'exp',exp)
            # mask vs partial match after an accepted prefix
            pre=s[:R.randint(0,len(s))]; mreset(m)
            if not pre or acc(m,pre,len(pre))==1:
                k=msk(v,m)
                if isinstance(k,int): lim+=1; continue
                for i,t in enumerate(toks[:-1]):
                    if any(c not in b'abc,x' for c in t): continue
                    try: ex=bool(rp.fullmatch(pre+t,partial=True,timeout=1))
                    except TimeoutError: continue
                    # partial match may over-report; verify only via matcher accept
                    mreset(m); r2=acc(m,pre+t,len(pre+t))==1
                    if r2!=(i in k):
                        bad+=1; 
                        if bad<6: print('MASK',repr(src),pre,t,r2,i in k)
                    if r2!=ex and bad<6: bad+=1; print('PART',repr(src),pre+t,r2,ex)
        mfree(m); gfree(h)
        dt=time.time()-tg
        if dt>PG[0]: PG=[dt,src]
    print('seed',seed,'grammars',ng,'compile_err',ce,'forks',fk,'strings',tot,'bad',bad,'limit',lim,'slowest mask %.3fs'%SLOW[0],SLOW[1],'slowest grammar',PG)
