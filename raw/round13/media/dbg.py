import sys
sys.argv=['x','5','1']
s=open('/home/a3090/blood-r13/lanes/media/t_flac.py').read().split("cs=[flac()")[0]
s=s.replace("def subf(b,s,bps):","LOG=[]\ndef subf(b,s,bps):").replace("hd(8+o)","hd(8+o);LOG.append(('f',o,bp,w,bs))").replace("hd(31+o)","hd(31+o);LOG.append(('l',o,bp,w,pr,sh,bs))").replace("if k=='c':","LOG.append((k,bp,w,bs))\n    if k=='c':").replace("m=1 if","LOG.append(('po',po));m=1 if").replace("nf=R.randint(1,4)","nf=1").replace("m=[(0,si)]","m=[(0,si)];LOG.append(('mc',m0(bl)))").replace("b.p((1<<pb)-1,pb)","LOG.append(('esc',m,nb));b.p((1<<pb)-1,pb)")
s=s.replace("def flac():","def m0(b):return b\ndef flac():").replace("h=B();","LOG.append(('hdr',bc,sc,ca,zc,var));h=B();")
exec(s)
import collections
cs=[]
for _ in range(400):
    LOG.clear();c=flac();cs.append((c,list(LOG)))
rs=run([rec(20,c[0]) for c,l in cs])
bad=[(c,l) for (c,l),r in zip(cs,rs) if r[0]];good=[(c,l) for (c,l),r in zip(cs,rs) if not r[0]]
print(len(bad),len(good))
def feats(l):
    f=set()
    for t in l:
        f.add(t[0])
        if t[0]=='hdr':f|={('bc',t[1]),('sc',t[2]),('ca',t[3]),('zc',t[4]),('var',t[5])}
        if t[0]=='esc':f.add(t)
        if t[0]=='po':f.add(t)
        if t[0]=='l' or t[0]=='f':f|={(t[0],t[1]),('w',t[3]>0)}
    return f
B=collections.Counter(x for c,l in bad for x in feats(l));G=collections.Counter(x for c,l in good for x in feats(l))
print(sorted(((B[x]/(B[x]+G[x]),B[x],x) for x in B if B[x]>3),reverse=True,key=lambda t:t[:2])[:12])
bad.sort(key=lambda t:len(t[0][0]))
for c,l in bad[:12]:print(c[2:],l)
