import sys; seed=int(sys.argv[1]);NN=int(sys.argv[2]); sys.argv=['x',str(seed),'0']
s=open('t8.py').read().split("for i in range(N):")[0]; exec(s)
import polars as pl, duckdb, pandas as pd, fastparquet, tempfile, re, traceback
T_=tempfile.mkdtemp(dir=L); fn=T_+'/x.parquet'
IT=[pa.int8(),pa.int16(),pa.int32(),pa.int64(),pa.uint8(),pa.uint16(),pa.uint32(),pa.uint64(),pa.date32(),pa.timestamp('us')]
C=collections.Counter(); con=duckdb.connect(); con.execute("SET threads=2")
def stat(raw,j): return call([(30,j,0,b'',raw)],'pr_col')[0]
for i in range(NN):
    n=R.choice([0,1,7,8,300,R.randrange(5000),R.randrange(40000)])
    T=[R.choice(IT*2+[pa.float64()]*4+[pa.string()]*3+[pa.binary()]*2) for _ in range(3)]
    cols=[col(t,n) for t in T]; tb=pa.table([c[1] for c in cols],names=['c0','c1','c2'])
    w=R.choice(['polars','duck','fast'])
    try:
        if w=='polars': df=pl.from_arrow(tb); df.write_parquet(fn,compression=(cc:=R.choice(['uncompressed','snappy','zstd','gzip'])),statistics=R.choice([True,False,'full']),row_group_size=R.choice([100,5000,None]),data_page_size=R.choice([None,100,4000])); o=cc
        elif w=='duck':
            con.register('tb',tb); o="COMPRESSION %s, ROW_GROUP_SIZE %d, PARQUET_VERSION %s"%(R.choice(['uncompressed','snappy','zstd','gzip']),R.choice([2048,122880]),R.choice(['V1','V2'])); con.execute(f"COPY tb TO '{fn}' (FORMAT parquet, {o})")
        else:
            if n==0: continue
            df=tb.to_pandas(types_mapper={pa.int8():pd.Int8Dtype(),pa.int16():pd.Int16Dtype(),pa.int32():pd.Int32Dtype(),pa.int64():pd.Int64Dtype(),pa.uint8():pd.UInt8Dtype(),pa.uint16():pd.UInt16Dtype(),pa.uint32():pd.UInt32Dtype(),pa.uint64():pd.UInt64Dtype()}.get); o=R.choice([None,'SNAPPY','GZIP','ZSTD']); fastparquet.write(fn,df,compression=o,row_group_offsets=R.choice([100,50000]),stats=R.random()<.7)
    except Exception as e: C[w,'werr',str(e)[:60]]+=1; continue
    raw=open(fn,'rb').read()
    try: back=pq.read_table(fn)
    except Exception as e: C[w,'pyarrow cannot read',str(e)[:80]]+=1; continue
    md=pq.ParquetFile(fn)
    for j,t in enumerate(T):
        name='c%d'%j
        a=back.column(name); pt=md.schema.column(md.schema_arrow.names.index(name)).physical_type; enc=set(e for g in range(md.metadata.num_row_groups) for e in md.metadata.row_group(g).column(j).encodings)
        st,o2=stat(raw,j); k=(w,pt,str(sorted(enc)))
        if st: C[k,'ERR',o2]+=1; open(L+'p3_%s_%d'%(w,i),'wb').write(raw); continue
        L3=o2.split(b'\n',2)
        if b'ColStats' not in L3[2]: C[k,'STATERR',L3[2][:80]]+=1; continue
        v=a.to_pylist() if pt in('DOUBLE','BYTE_ARRAY') else a.cast(pa.int32() if a.type==pa.date32() else a.type if pa.types.is_integer(a.type) else pa.int64()).to_pylist()
        nn=[x for x in v if x is not None]; g=lambda q:re.search(r'\b'+q+r': ([^,}\]]*)',L3[2].decode()).group(1).strip()
        ok=int(g('count'))==len(nn) and int(g('nulls'))==len(v)-len(nn)
        if ok and pt in('INT32','INT64'):
            ok=int(L3[1])==sum(nn)
            if ok and nn: ok=(int(g('min_int')),int(g('max_int')))==(min(nn),max(nn)) if max(nn)<2**63 else int(g('max_uint'))==max(nn)
        fl=[x for x in nn if x==x] if pt=='DOUBLE' else []
        if ok and fl: ok=float(g('min_float'))==min(fl) and float(g('max_float'))==max(fl)
        C[k,'ok' if ok else 'BAD']+=1
        if not ok: print(k,o2[:300],i,n,o,str(sorted(nn)[:3])); open(L+'p3_%s_%d'%(w,i),'wb').write(raw)
        # filter vs python
        if nn and pt!='BYTE_ARRAY':
            x=R.choice(nn); op=R.randrange(6); isf=pt=='DOUBLE'
            if not isf and x>=2**63: continue
            r=call([(31,9999,0,struct.pack('<IIII',j,op,int(isf),8)+struct.pack('<d' if isf else '<q',x),raw)],'pr_col')[0]; e=sum(OPS[op](y,x) for y in nn)
            if r[0] or int(r[1].split()[0])!=e: C[k,'FILTBAD']+=1; print('FILT',k,op,x,r,e)
import shutil; shutil.rmtree(T_)
for k,v in sorted(C.items(),key=str): print(v,k)
