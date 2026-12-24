import sys; sys.argv=['x','1','0']; exec(open('t7.py').read())
C=collections.Counter()
for dl in (False,True):
  for t in (pa.null(),pa.struct([]),pa.struct([pa.field('a',pa.int8())]),pa.list_(pa.int8()),pa.int8()):
    for tr in range(40):
        dt=pa.dictionary(pa.int32(),t); base=arr(t,9,0); s=pa.schema([pa.field('c',dt)]); bs=[]; k=3
        for _ in range(3):
            k=R.randrange(1,9) if not dl else min(9,k+R.randrange(3)); bs.append(pa.record_batch([pa.DictionaryArray.from_arrays(pa.array([R.randrange(k) for _ in range(5)],pa.int32()),base.slice(0,k))],schema=s))
        raw=wr(s,bs,0,ipc.IpcWriteOptions(emit_dictionary_deltas=dl)); r=rd(raw,0)
        # count delta messages
        n=0; st_=io.BytesIO(raw); mr=ipc.MessageReader.open_stream(st_); ty_=[]
        while 1:
            try: m=mr.read_next_message(); ty_.append(m.type)
            except StopIteration: break
        for m_ in (0,1):
            x,o=call([(20,8,m_,b'',raw)],'pr_col')[0]; ok=x or (same(rd(o,m_),r)); C[dl,str(t),m_,x,o if x else ok]+=1
[print(v,k) for k,v in sorted(C.items(),key=str)]
