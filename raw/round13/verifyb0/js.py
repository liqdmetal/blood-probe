import sys; lib=sys.argv[1]
src=open('/home/a3090/blood-r13/lanes/verifyb0/ref_g.py').read().split("if mode=='min':")[0]; sys.argv=[lib,lib,'x']; exec(src)
cs=d('bg_compile_json_schema',u64,[u64,C.c_char_p,sz,u32,i32,C.c_void_p,sz])
for dia in 0,1,2:
    v=vocab(dia)
    for p in ('^a.$','^a[^b]$'):
        s=('{"type":"string","pattern":"%s"}'%p).encode(); e=(i32*1)(); h=cs(v,s,len(s),0,-1,e,1)
        if not h: print(dia,p,'CE',e[0]); continue
        m=mnew(h); print(dia,p,[run(m,x) for x in ('"aé"'.encode(),b'"a\xc3"',b'"ac"')])
