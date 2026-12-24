import collections
from tl import *
def spans(m):return ','.join('N' if m.start(i)<0 else '%d-%d'%(m.start(i),m.end(i)) for i in range(m.re.groups+1))
def findall(rx,b,byte):
    out=[];pos=0;last=-1;n=len(b)
    while pos<=n:
        m=rx.search(b,pos)
        if not m:break
        s,e=m.span()
        if s==e:
            if e!=last:out.append(m);last=e
            pos=e+1
            while not byte and pos<n and b[pos]&0xc0==0x80:pos+=1
        else:out.append(m);pos=e;last=e
    return out
def valid(b):
    try:b.decode();return True
    except UnicodeDecodeError:return False
def check(P,NP,skip,BYTE=False,show=8,T='<$0|${1}>'):
    res=run(['re %d %s %s %s'%(fl,h(p),h(T),' '.join(h(x) for x in hs)) for p,fl,_,_,hs in P],exe='pr_tp')
    ref=collections.Counter();eng=collections.Counter();inv=0
    R={k:Rep(k,show) for k in('find_all','find','is_match','matches','caps','caps_at')}
    for (p,fl,rf,rl,hs),x in zip(P,res):
        if x[:3]=='REF':ref[x.split(' ',2)[2][:70]]+=1;continue
        if x[:2]!='OK':print('DIED',repr(p),fl,x,hs);continue
        eng[x[2]]+=1;parts=x.split('|')[1:]
        for i,b in enumerate(hs):
            v=valid(b)
            if not v and not BYTE:inv+=1;continue
            s=[q.split(' ')[1:] for q in parts[i*6:i*6+6]]
            ff=findall(rf,b,BYTE);fs=[spans(m) for m in ff];f0=['%d-%d'%m.span() for m in ff]
            lo=['%d-%d'%m.span() for m in findall(rl,b,BYTE)];lon=bool(fl&8);want=[lo] if lon else [f0,lo]
            I=(repr(p)[:300],fl,x[2],repr(b)[:300])
            R['find_all'].ck(s[0] in want,*I,'got',s[0],'first',f0,'longest',lo)
            wf=[l[0] if l else 'N' for l in want]
            R['find'].ck(s[1][0] in wf,*I,s[1][0],wf)
            k=len(b)//2
            ma=[rf.search(b,k),rl.search(b,k)]
            if BYTE or not(k<len(b) and b[k]&0xc0==0x80):R['find'].ck(s[1][1] in [m and '%d-%d'%m.span() or 'N' for m in (ma[1:] if lon else ma)],*I,'at',k,s[1][1],[m and m.span() for m in ma])
            R['is_match'].ck((s[1][2]=='true')==bool(ff),*I,s[1][2],f0)
            R['matches'].ck((s[1][3]=='true')==bool(rf.fullmatch(b)),*I,s[1][3])
            if lon and rf.groups==0:continue
            R['caps'].ck(s[2]==fs and(not v or s[4]==fs),*I,'bytes',s[2],'str',s[4],'re2',fs)
            if v and not(k<len(b) and b[k]&0xc0==0x80):R['caps_at'].ck(s[5]==[spans(ma[0]) if ma[0] else 'N'],*I,k,s[5],ma[0] and spans(ma[0]))
    print('patterns',NP,'refused',sum(ref.values()),ref.most_common(8),'engines',dict(eng),'re2-skip',skip,'invalid-utf8 skipped',inv)
    for v in R.values():v.done()
