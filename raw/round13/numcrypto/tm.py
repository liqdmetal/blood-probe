import struct,subprocess,time,hashlib
d=b"a"*(64<<20)
for op in(1,2,4,6):
  b=bytes([op,2])+struct.pack("<I",len(d))+d+struct.pack("<I",0)
  for x in("./pr_crypto","base/pr_crypto","sw/pr_crypto")*2:
    t=time.time();o=subprocess.run([x],input=b,capture_output=True).stdout;print(op,x,round(time.time()-t,2),o[5:13].hex())
