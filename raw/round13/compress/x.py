import sys; sys.argv=['x','1','0']; exec(open('t7.py').read())
import glob
for f in sorted(glob.glob('col_f2s_*')):
    b=open(f,'rb').read(); h=struct.unpack_from('<BIIII',b); d=b[17+h[3]:]
    try: ref=rd(d,1)
    except Exception as e: ref=[]; print('REF',repr(e)[:200])
    st,o=call([(20,h[1],2,b'',d)],'pr_col')[0]; print(f,h[1],st,ref and str(ref[0].schema).replace('\n',';')[:200])
    try: g=rd(o,0)
    except Exception as e: print('OUT',repr(e)[:200]); continue
    print(same(g,ref),len(g),len(ref))
    for x,y in zip(g,ref):
        for i,(u,v) in enumerate(zip(x.columns,y.columns)):
            if not u.equals(v): print(i,u.type,len(u),str(u.to_pylist())[:200],str(v.to_pylist())[:200])
