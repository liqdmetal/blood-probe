# interop: blood H2Conn <-> python-h2, lockstep by replaying growing scripts
import sys,random,re
sys.path.insert(0,'/home/a3090/blood-r13/lanes/netproto')
from lib import run,H
import h2.connection,h2.config,h2.events as E,h2.errors,h2.settings as ST,h2.exceptions
seed,N,ROUNDS=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3])
r=random.Random(seed)
def fl(hs): return '.'.join(H(a)+'-'+H(b) for a,b in hs)
def unf(s): return [tuple(bytes.fromhex(x) for x in p.split('-')) for p in s.split('.')] if s else []
b2=lambda hs:[(a if isinstance(a,bytes) else a.encode(),b if isinstance(b,bytes) else b.encode()) for a,b in hs]
def body():
    k=r.random()
    n=0 if k<.15 else r.randrange(1,60) if k<.6 else r.randrange(1000,20000) if k<.9 else r.choice([16383,16384,16385,65535,65536,70000])
    return r.randbytes(n)
def xh():
    o=[]
    for _ in range(r.randrange(0,5)):
        o.append((r.choice(['x-a','x-b','cookie','accept','te-x','user-agent','x-'+'q'*r.randrange(1,40)]),r.choice(['','v','some value','%d'%r.randrange(10**9),'z'*r.randrange(1,300),'a\tb','caf\xe9'])))
    return o
class C:
    def __init__(s,k):
        s.k=k; s.role=r.choice('SC'); s.mode=r.choice('BSZG') if s.role=='S' else r.choice('BS')
        s.cfg=(r.choice([1,3,100]),r.choice([200000]),r.choice([65535,65535,20000,100000,5000]) if s.mode!='B' else r.choice([65535,65535,30000]),r.choice([65535,65535,200000]))
        s.ops=[]; s.p=h2.connection.H2Connection(h2.config.H2Configuration(client_side=s.role=='S',header_encoding=None,validate_inbound_headers=True)); 
        s.p.initiate_connection()
        if r.random()<.6:
            d={}
            if r.random()<.5:d[4]=r.choice([0,1,5,100,1000,20000,65535,200000,2**31-1])
            if r.random()<.3:d[5]=r.choice([16384,16385,2**24-1])
            if r.random()<.3:d[1]=r.choice([0,1,100,4096,65536])
            if r.random()<.2 and s.role=='C':d[3]=r.choice([1,2,100])
            s.p.update_settings(d)
        s.out=s.p.data_to_send(); s.sent={}; s.got={}; s.exp={}; s.err=[]; s.seen=0; s.bgot={}; s.want={}; s.nid=1; s.st={}; s.reply={}; s.dead=False
        s.pend={}
    def feed(s,b):
        n=len(b)
        c='.'.join(map(str,range(1,n))) if n<40 and r.random()<.3 else '.'.join(str(x) for x in sorted({r.randrange(1,n) for _ in range(r.randrange(0,5))})) if n>1 else ''
        s.ops.append('f,%s,%s'%(b.hex(),c))
    def line(s): return 'H2\t%s\t%s\t%s\t%s'%(s.role,s.mode,','.join(map(str,s.cfg)),';'.join(s.ops))
    def fail(s,m):
        if not s.dead: s.dead=True; s.err.append(m)
    def absorb(s,o):
        parts=o.split('|')
        if s.seen==0:
            s.init=parts[0]; new=parts[0:1]
        else: new=[]
        ps=parts[1:-1]; s.active=parts[-1]
        for i,x in enumerate(ps[s.seen:],s.seen):
            new.append(x); 
            ev,_,out=x.partition('>')
            for t in ev.split():
                if t[:2] in('E:','!E') : s.fail('blood err %s op %s'%(t,s.ops[i][:200])); continue
                if t[0]=='=': s.st[s.ops[i]]=int(t[1:]); s.newid=int(t[1:]); s.idof(i,int(t[1:])); continue
                s.bev(t)
        s.seen=len(ps)
        for x in new:
            _,_,out=x.partition('>')
            if out:
                try: evs=s.p.receive_data(bytes.fromhex(out))
                except Exception as e: s.fail('peer rejects: %r'%e); return
                for e in evs: s.pev(e)
        s.out+=s.p.data_to_send()
    def idof(s,i,n): s.want[n]=s.pend[i]; s.exp[n]=s.pend[i]
    def bev(s,t):
        f=t.split(':'); k=f[0]; n=int(f[1])
        g=s.bgot.setdefault(n,{'h':None,'b':b'','t':None,'end':False,'i':0})
        if k=='M': g.update(h=unf(f[2]),b=bytes.fromhex(f[3]),t=unf(f[4]) or None,end=True)
        elif k=='H': g['h']=unf(f[2]) if s.mode!='G' else None; g['end']|=f[3]=='1'; g['k']=f[2]
        elif k=='D':
            d=bytes.fromhex(f[2]); g['b']+=d; g['end']|=f[3]=='1'; g['rel']=g.get('rel',0)+len(d)
        elif k=='T': g['t']=unf(f[2]); g['end']=True
        elif k=='I': g['i']+=1
        else: s.fail('unexpected '+t[:80])
    def pev(s,e):
        t=type(e).__name__; n=getattr(e,'stream_id',None)
        if t in('RequestReceived','ResponseReceived'): s.got[n]={'h':list(map(tuple,e.headers)),'b':b'','t':None,'end':False,'i':0}
        elif t=='DataReceived':
            s.got[n]['b']+=e.data
            s.credit=getattr(s,'credit',[]); s.credit.append((n,e.flow_controlled_length))
        elif t=='TrailersReceived': s.got[n]['t']=list(map(tuple,e.headers))
        elif t=='StreamEnded': s.got[n]['end']=True
        elif t=='InformationalResponseReceived': pass
        elif t in('StreamReset','ConnectionTerminated','PushedStreamReceived'): s.fail('peer saw %r'%e)
    # peer side sender
    def psend(s):
        for n,q in list(s.sent.items()):
            while q:
                k,v=q[0]
                if k=='h': s.p.send_headers(n,v[0],end_stream=v[1]); q.pop(0)
                elif k=='t': s.p.send_headers(n,v,end_stream=True); q.pop(0)
                elif k=='d':
                    d,end=v
                    w=min(s.p.local_flow_control_window(n),16384)
                    pad=r.choice([None,None,0,5,255])
                    over=0 if pad is None else pad+1
                    m=min(len(d),w-over,r.choice([1,100,5000,16384]))
                    if m<0: pad=None; m=min(len(d),w)
                    if len(d)>0 and m<=0: break
                    fin=m==len(d)
                    s.p.send_data(n,d[:m],end_stream=end and fin,pad_length=pad)
                    if fin: q.pop(0)
                    else: q[0]=('d',(d[m:],end))
                if r.random()<.2: break
    def step(s,last):
        # credits
        for n,l in getattr(s,'credit',[]):
            if s.got[n]['end']:
                s.p.increment_flow_control_window(l) if l else None; continue
            if l:
                s.p.increment_flow_control_window(l); 
                try: s.p.increment_flow_control_window(l,n)
                except Exception: pass
        s.credit=[]
        if s.role=='S':
            if not last and r.random()<.8:
                for _ in range(r.randrange(1,4)):
                    if s.p.open_outbound_streams>=min(s.cfg[0],s.p.remote_settings.max_concurrent_streams): break
                    n=s.p.get_next_available_stream_id(); d=body(); tr=[('x-t','1'),('grpc-status','0')] if r.random()<.3 else None
                    m=r.choice(['GET','POST','PUT','HEAD'])
                    hs=[(':method',m),(':scheme','https'),(':authority','a.example'),(':path','/p/%d'%r.randrange(5))]+xh()
                    if r.random()<.5: hs.append(('content-length',str(len(d))))
                    if s.mode=='G': hs[0]=(':method','POST'); hs[3]=(':path','/s/m'); hs+=[('te','trailers'),('content-type','application/grpc')]
                    es=not d and not tr
                    hs=[(a,b) for a,b in hs]
                    s.exp[n]={'h':b2(hs),'b':d,'t':b2(tr) if tr else None,'m':m}
                    q=[('h',(hs,es))]
                    if d or (tr and r.random()<.5): q.append(('d',(d,not tr)))
                    if tr: q.append(('t',tr))
                    s.sent[n]=q
                    if r.random()<.5: s.psend()
        # app reply on blood server
            for n,g in list(s.bgot.items()):
                if s.mode!='B' and g.get('rel') and not g['end'] and (last or r.random()<.7):
                    s.ops.append(('w' if r.random()<.6 else 'l')+',%d,%d'%(n,g['rel'])); g['rel']=0
                if n in s.reply or not(g['end'] or (s.mode!='B' and r.random()<.3)): continue
                if not last and r.random()<.3: continue
                d=body(); tr=[('x-t','2'),('y','')] if r.random()<.3 else None; m=s.exp[n]['m'] if s.mode!='G' else 'POST'
                hs=[(':status',str(r.choice([200,200,404,500])))]+[(a,b) for a,b in xh() if a!='cookie']
                if m=='HEAD': tr=None
                if r.random()<.5: hs.append(('content-length',str(len(d))))
                s.reply[n]={'h':b2(hs),'b':d if m!='HEAD' else b'','t':b2(tr) if tr else None}
                if s.mode=='B':
                    if tr or r.random()<.5 : s.ops.append('r,%d,%s,%s,%s'%(n,fl(b2(hs)),H(d),fl(b2(tr)) if tr else ''))
                    else:
                        s.ops.append('R,%d,%s,0'%(n,fl(b2(hs))))
                        if m!='HEAD': s.chunks(n,d,'E',None)
                else:
                    if m=='HEAD' or (not d and not tr and r.random()<.5): s.ops.append('h,%d,%s,1'%(n,fl(b2(hs)))) if not(m!='HEAD' and d) else 0
                    else:
                        s.ops.append('h,%d,%s,0'%(n,fl(b2(hs)))); s.chunks(n,d,'d',tr)
        else:
            if not last and r.random()<.8 and (s.mode=='B' or 1):
                for _ in range(r.randrange(1,4)):
                    lim=min(s.cfg[0],s.p.local_settings.max_concurrent_streams)
                    if sum(1 for n in s.exp if not s.bgot.get(n,{}).get('end')) + sum(1 for i in s.pend if i>=s.seen)>=lim: break
                    d=body(); tr=[('x-t','1')] if r.random()<.3 else None; m=r.choice(['GET','POST','HEAD'])
                    hs=[(':method',m),(':scheme','https'),(':authority','a.example:81'),(':path','/')]+[(a,b) for a,b in xh() if a!='cookie']
                    if r.random()<.5: hs.append(('content-length',str(len(d))))
                    if s.mode=='B': s.pend[len(s.ops)]={'h':b2(hs),'b':d,'t':b2(tr) if tr else None,'m':m}; s.ops.append('q,%s,%s,%s'%(fl(b2(hs)),H(d),fl(b2(tr)) if tr else ''))
                    else:
                        n=s.nid; s.nid+=2
                        es=not d and not tr
                        s.pend[len(s.ops)]={'h':b2(hs),'b':d,'t':b2(tr) if tr else None,'m':m}
                        s.ops.append('o,%s,%d'%(fl(b2(hs)),es))
                        if not es: s.chunks(n,d,'d',tr)
            for n,g in list(s.bgot.items()):
                if s.mode!='B' and g.get('rel') and not g['end'] and (last or r.random()<.7):
                    s.ops.append(('w' if r.random()<.6 else 'l')+',%d,%d'%(n,g['rel'])); g['rel']=0
            for n,g in list(s.got.items()):
                if n in s.reply or not(g['end'] or r.random()<.3): continue
                if not last and r.random()<.3: continue
                m=s.exp[n]['m']; d=body(); tr=[('x-t','2'),('y','')] if r.random()<.3 else None
                hs=[(':status',str(r.choice([200,404])))]+xh()
                if m=='HEAD': tr=None
                if r.random()<.5: hs.append(('content-length',str(len(d))))
                if m=='HEAD': d=b''
                s.reply[n]={'h':b2(hs),'b':d,'t':b2(tr) if tr else None}
                es=not d and not tr; q=[]
                if r.random()<.2: q.append(('h',([(':status','103'),('link','x')],False)))
                q.append(('h',(hs,es)))
                if d: q.append(('d',(d,not tr)))
                if tr: q.append(('t',tr))
                s.sent[n]=q
        s.psend()
        k=r.random()
        if k<.2: s.p.ping(r.randbytes(8))
        elif k<.35: s.p.update_settings({4:r.choice([0,10,1000,65535,300000])})
        elif k<.4: s.p.update_settings({1:r.choice([0,64,4096])})
        if last: s.p.update_settings({4:400000}); s.p.increment_flow_control_window(2000000)
        s.out+=s.p.data_to_send()
        if s.out: s.feed(s.out); s.out=b''
    def chunks(s,n,d,op,tr):
        i=0
        while i<len(d):
            m=r.choice([1,1000,16384,16385,100000]); c=d[i:i+m]; i+=m
            s.ops.append('%s,%d,%s,%d'%(op,n,c.hex(),i>=len(d) and not tr and r.random()<.5))
            if s.ops[-1][-1]=='1': return
        if tr: s.ops.append('t,%d,%s'%(n,fl(b2(tr))))
        else: s.ops.append('%s,%d,,1'%(op,n))
    def final(s):
        if s.err: return
        recv,sent=(s.bgot,s.reply) if s.role=='S' else (s.got,s.reply)
        def cmp(w,g,what,hdr=True):
            if g is None: s.fail(what+' missing'); return
            for k in('h','b','t'):
                if k=='h' and not hdr: continue
                if (w[k] or None)!=(g[k] or None): s.fail('%s %s differs: lens %d %d'%(what,k,len(w[k] or ''),len(g[k] or ''))); return
            if not g['end']: s.fail(what+' not ended')
        if s.role=='S':
            for n,w in s.exp.items(): cmp(w,s.bgot.get(n),'req %d'%n,s.mode!='G')
            for n,w in s.reply.items(): cmp(w,s.got.get(n),'resp %d'%n)
        else:
            for n,w in s.exp.items(): cmp(w,s.got.get(n),'req %d'%n)
            for n,w in s.reply.items(): cmp(w,s.bgot.get(n),'resp %d'%n)
        if s.active!='0': s.fail('active '+s.active)
cs=[C(i) for i in range(N)]
PRE=len(sys.argv)<5
if PRE:
    for c in cs:
        c.feed(c.out); c.out=b""
    for c,o in zip(cs,run([c.line() for c in cs],"pr_np3")): c.absorb(o)
for k in range(ROUNDS+90):
    live=[c for c in cs if not c.dead]
    for c in live:
        try: c.step(k>=ROUNDS)
        except h2.exceptions.H2Error as e: c.fail('peer raise %r'%e)
    live=[c for c in cs if not c.dead]
    for c,o in zip(live,run([c.line() for c in live],'pr_np3')):
        try: c.absorb(o)
        except (KeyError,ValueError,IndexError) as e: c.fail('absorb %r %s'%(e,o[:200]))
for c in cs: c.final()
print("refused",sum(1 for c in cs if c.err and "!E:0:7" in c.err[0]))
bad=[c for c in cs if c.err and "!E:0:7" not in c.err[0]]; tot=sum(len(c.exp) for c in cs)
print('conv',N,'exchanges',tot,'bytes',sum(len(w['b']) for c in cs for w in list(c.exp.values())+list(c.reply.values())),'bad',len(bad))
import collections
print(collections.Counter(re.sub(r'\d+','#',c.err[0])[:60] for c in bad).most_common(6))
for c in bad[:8]: print(c.k,c.role,c.mode,c.cfg,c.err[0][:400])
