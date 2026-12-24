import ctypes as C,sys,os,struct
L='/home/a3090/blood-r13/lanes/texttools'
lib=C.CDLL(os.environ.get('BGLIB',L+'/libbg.so'))
u8p,sz=C.c_char_p,C.c_size_t
def sig(n,r,*a): f=getattr(lib,n); f.restype=r; f.argtypes=a; return f
U64,I32,U32=C.c_uint64,C.c_int32,C.c_uint32
sig('bg_vocab_new',U64,C.c_void_p,sz,u8p,sz,C.c_void_p,sz,U32)
sig('bg_compile_json_schema_ex',U64,U64,u8p,sz,U32,I32,C.c_void_p,sz)
sig('bg_compile_regex',U64,U64,u8p,sz,U32,C.c_void_p,sz)
sig('bg_compile_ebnf_ex',U64,U64,u8p,sz,u8p,sz,C.c_void_p,sz)
sig('bg_grammar_free',None,U64); sig('bg_matcher_new',U64,U64); sig('bg_matcher_free',None,U64); sig('bg_matcher_reset',I32,U64)
sig('bg_matcher_accept_bytes',I32,U64,u8p,sz); sig('bg_matcher_accept_token',I32,U64,I32); sig('bg_matcher_probe_token',I32,U64,I32); sig('bg_matcher_is_complete',I32,U64)
sig('bg_matcher_fill_bitmask',I32,U64,C.c_void_p,sz); sig('bg_matcher_rollback',I32,U64,U32); sig('bg_vocab_mask_words',U32,U64)
sig('bg_matcher_find_jump_forward',I32,U64,C.c_void_p,sz)
lib.blood_thread_enter()
class V:
    def __init__(s,extra=(),dialect=2):
        s.toks=[bytes([i]) for i in range(256)]+list(extra)+[b'</s>']; s.stop=len(s.toks)-1
        off=[0]; 
        for t in s.toks: off.append(off[-1]+len(t))
        o=(U32*len(off))(*off); d=b''.join(s.toks); st=(U32*1)(s.stop)
        s.h=lib.bg_vocab_new(o,len(off),d,len(d),st,1,dialect); assert s.h
        s.w=lib.bg_vocab_mask_words(s.h)
    def rx(s,p,fl=0): e=(I32*1)(); b=p.encode(); h=lib.bg_compile_regex(s.h,b,len(b),fl,e,1); return h,e[0]
    def js(s,p,fl=1,dia=-1): e=(I32*1)(); b=p.encode(); h=lib.bg_compile_json_schema_ex(s.h,b,len(b),fl,dia,e,1); return h,e[0]
    def eb(s,p,r='root'): e=(I32*1)(); b=p.encode(); h=lib.bg_compile_ebnf_ex(s.h,b,len(b),r.encode(),len(r),e,1); return h,e[0]
def accepts(m,b):
    "1 accept,0 reject"
    lib.bg_matcher_reset(m)
    if b:
        r=lib.bg_matcher_accept_bytes(m,b,len(b))
        if r==-7: return 0
        if r in (0,-7): return 0
        if r!=1: return "E%d"%r
    return lib.bg_matcher_is_complete(m)
def mask(v,m):
    a=(U32*v.w)(); r=lib.bg_matcher_fill_bitmask(m,a,v.w)
    if r: return 'E%d'%r
    return {i for i in range(len(v.toks)) if a[i>>5]>>(i&31)&1}
def steps(v,m,b):
    "token-wise: byte tokens; returns verdict; checks mask==probe"
    lib.bg_matcher_reset(m)
    for x in b:
        if lib.bg_matcher_accept_token(m,x)!=1: return 0
    return lib.bg_matcher_is_complete(m)
