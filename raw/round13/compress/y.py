import sys; sys.argv=['x','1','0']; exec(open('t7.py').read())
import glob,pyarrow.parquet as pq
for i in ():
    m=open(f'd18_arrow_1_{i}','rb').read(); r=ipc.open_stream(io.BytesIO(m)); e=[b for b in r]
    s,o=call([(20,8,0,b'',m)],'pr_col')[0]
    print(i,s,o[:40] if s else '',str(r.schema).replace('\n',';')[:200],[b.num_rows for b in e])
    for b in e: 
        for c in b.columns: print('   ',c.type,c.null_count,[None if x is None else (x.size,x.is_cpu) for x in c.buffers()],str(c.to_pylist())[:100].encode('ascii','replace'))
    if not s:
        for b in rd(o,0):
            print('   out',str(b.schema)[:100].replace('\n',';')); 
            for c in b.columns: print('   o',c.type,str(c.to_pylist())[:100])
import zipfile
m=open('d18_zip_1_0','rb').read(); print(m.hex()); z=zipfile.ZipFile(io.BytesIO(m)); print([(i.filename,z.read(i)) for i in z.infolist()]); print(call([(1,0,0,b'',m)],'pr_arch'))
for i in (0,4,1):
    m=open(f'd18_parquet_1_{i}','rb').read(); print(i,call([(30,1,0,b'',m)],'pr_col'),pq.read_table(io.BytesIO(m)).column('b').to_pylist()[:8]); f=pq.ParquetFile(io.BytesIO(m)); print(f.metadata.row_group(0).column(1),f.metadata.row_group(0).num_rows)
print('--- empty offsets')
for t in (pa.string(),pa.large_binary(),pa.list_(pa.int8())):
    for ob in (None,pa.py_buffer(b''),pa.py_buffer(bytes(8))):
        try:
            a=pa.Array.from_buffers(t,0,[None,ob,pa.py_buffer(b'')][:2 if pa.types.is_list(t) else 3],children=[pa.array([],pa.int8())] if pa.types.is_list(t) else None); rb=pa.RecordBatch.from_arrays([a],['a']); raw=wr(rb.schema,[rb],0)
            print(t,ob and ob.size,call([(20,8,0,b'',raw)],'pr_col')[0][0], rd(raw,0)[0].column(0).buffers()[1])
        except Exception as e: print(t,repr(e)[:100])
