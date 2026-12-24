import os
os.chdir('/home/a3090/blood-r13/lanes/media')
s=open('t_jpg.py').read()
s=s.replace("sz=im.size; im.draft(None,(max(1,sz[0]*scale//8),max(1,sz[1]*scale//8)))","sz=im.size;k=8//scale;im._size=(-(-sz[0]//k),-(-sz[1]//k));t=im.tile[0];im.tile=[t._replace(extents=(0,0)+im._size)];im.decoderconfig=(k,0)")
open('t_jpg.py','w').write(s)
s=open('t_gif.py').read()
a,b=s.split("if __name__=='__main__':")
b="""if __name__=='__main__':
    from PIL import Image,ImageSequence
    cs=[gen() for _ in range(N)]
    rs=run([rec(2,c[0]) for c in cs]);r1=run([rec(1,c[0]) for c in cs]);st=collections.Counter()
    for c,r,q in zip(cs,rs,r1):
        W,H=c[1],c[2];de=None;e=[]
        try:
            im=Image.open(io.BytesIO(c[0]))
            for k in range(im.n_frames): im.seek(k);im.load();e.append((im.info.get('duration',0),np.array(im.convert('RGBA'))))
        except Exception as x: de=repr(x)
        if r[0] or de:
            st[(r[1].decode()[:40] if r[0] else 'ok',de)]+=1
            if st['s']<6:st['s']+=1;print('REJ',r[1][:20],de,W,H,[(f[:4],f[6],f[7]) for f in c[3]])
            continue
        o=r[1];sz=12+W*H*4;n=(len(o)-4)//sz
        if n!=len(e): st['nframes']+=1;print('N',n,len(e));continue
        for k,(d,p) in enumerate(e):
            dl,w,h=struct.unpack_from('<III',o,k*sz);g=np.frombuffer(o[k*sz+12:k*sz+sz],np.uint8).reshape(H,W,4)
            if dl!=c[3][k][8]*10: st['delay']+=1
            if p.shape!=g.shape: st['pilshape']+=1;break
            vis=(g==p).all()
            if not vis:
                va=(g[...,3]==p[...,3]).all() and (g[p[...,3]>0]==p[p[...,3]>0]).all()
                kk='hidden' if va else 'pix'
                st[kk]+=1
                if st[kk]<5:print(kk,'frame',k,W,H,'bg',c[5],'gp',bool(c[4]),[(f[:4],f[6],f[7]) for f in c[3]],'n',int((g!=p).any(-1).sum()),g[(g!=p).any(-1)][:3].tolist(),p[(g!=p).any(-1)][:3].tolist())
                break
            if k==0 and (q[0] or q[1][8:]!=g.tobytes()): st['decode!=frame0']+=1
        else: st['same']+=1
    print('gif',N,dict(st))
"""
open('t_gif.py','w').write(a+b)
