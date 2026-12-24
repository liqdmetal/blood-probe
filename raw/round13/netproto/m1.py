import sys,random,re,html,urllib.parse
sys.path.insert(0,'/home/a3090/blood-r13/lanes/netproto')
import lib
from lib import H
lib_run=lib.run
def check(name,cases,lim=8):
    out=lib_run([c[0] for c in cases],'pr_np3'); bad=0
    for (l,e,d),o in zip(cases,out):
        if o!=e:
            bad+=1
            if bad<=lim: print('MISMATCH',name,repr(d)[:400],'\n  got ',o[:300],'\n  want',e[:300])
    print('##',name,'cases',len(cases),'bad',bad,flush=True)
r=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
U=2**64
def num(): return r.choice(['','0','1','5','9','10','99','100','007',str(U-1),str(U),str(U+1),str(U*7),'000'+str(U),'x','+1','1 ',str(r.randrange(120))])
def rng(h,size):
    s=h.strip(' \t')
    if not s: return 'N'
    if s[:6].lower()!='bytes=': return 'I'
    m=re.fullmatch(r'([0-9]*)-([0-9]*)',s[6:])
    if not m or m.groups()==('',''): return 'I'
    a,b=m.groups()
    if a=='':
        n=int(b)
        return 'U' if n==0 or size==0 else '%d-%d'%(max(0,size-n),size)
    a=int(a)
    if b!='' and int(b)<a: return 'I'
    if a>=size: return 'U'
    e=size if b=='' else min(size,int(b)+1)
    return '%d-%d'%(a,e)
cs=[]
for _ in range(N):
    h=r.choice(['bytes=']*8+['Bytes=','byte=','bytes =','bytes','bytes= ',''])+num()+r.choice(['-']*9+['','--',','])+num()+r.choice(['']*6+[' ',',','\t',',1-2'])
    if r.random()<.1:h=' '+h
    s=r.choice([0,1,2,10,100,101,U-1]); cs.append(('BR\t%s\t%d'%(H(h),s),rng(h,s),(h,s)))
check('range',cs)
# conditional
import datetime
base=1700000000
def dat(t): return (datetime.datetime(1970,1,1)+datetime.timedelta(seconds=t)).strftime('%a, %d %b %Y %H:%M:%S GMT')
tags=['"a"','"b"','W/"a"','W/"b"','""','"a,b"','W/""','"a b"','a','"a','w/"a"','*']
def plist(vals):  # returns None invalid / '*' / list
    lines=[v.strip(' \t') for v in vals]
    if lines==['*']: return '*'
    out=[]
    for l in lines:
        i=0
        while i<len(l):
            if l[i] in ' \t,': i+=1; continue
            m=re.compile(r'(W/)?"([\x21\x23-\x7e\x80-\xff]*)"').match(l,i)
            if not m: return None
            out.append((bool(m[1]),m[2])); i=m.end()
            j=i
            while j<len(l) and l[j] in ' \t': j+=1
            if j<len(l) and l[j]!=',': return None
            i=j
    return out
def pt(t):
    m=re.fullmatch(r'(W/)?"([\x21\x23-\x7e]*)"',t); return (bool(m[1]),m[2]) if m else None
def match(vals,et,strong):
    p=plist(vals)
    if p is None: return False
    if p=='*': return True
    c=pt(et) if et else None
    return bool(c) and any(x[1]==c[1] and (not strong or not(x[0] or c[0])) for x in p)
cs=[]
for _ in range(N):
    me=r.choice(['GET','GET','HEAD','POST','PUT']); hs=[]
    def et(n):
        v=r.choice([', ',',',' ,, ']).join(r.choice(tags) for _ in range(r.choice([1,1,2,3]))) if r.random()<.95 else ''
        hs.append((n,v))
    if r.random()<.4: et('If-Match')
    if r.random()<.4: et('If-None-Match')
    if r.random()<.05: et('if-none-match')
    t1=base+r.choice([-1,0,1,100]); t2=base+r.choice([-1,0,1,100])
    if r.random()<.4: hs.append(('If-Unmodified-Since',r.choice([dat(t1)]*5+['junk'])))
    if r.random()<.4: hs.append(('If-Modified-Since',r.choice([dat(t2)]*5+['junk'])))
    r.shuffle(hs)
    mod=r.choice([None,base,base]); e=r.choice([None,'"a"','W/"a"','"a,b"','""'])
    g=lambda n:[v for k,v in hs if k.lower()==n]
    gd=lambda n:next((x for x in(t1,t2,) if g(n) and g(n)[0]==dat(x)),None)
    def ev():
        if g('if-match'):
            if not match(g('if-match'),e,True): return 'F'
        elif gd('if-unmodified-since') is not None and mod is not None and mod>gd('if-unmodified-since'): return 'F'
        if g('if-none-match'):
            if match(g('if-none-match'),e,False): return 'N' if me in('GET','HEAD') else 'F'
        elif me in('GET','HEAD') and gd('if-modified-since') is not None and mod is not None and mod<=gd('if-modified-since'): return 'N'
        return 'P'
    q=me+' /x HTTP/1.1\r\nHost: a\r\n'+''.join('%s: %s\r\n'%x for x in hs)+('Content-Length: 0\r\n' if me in('POST','PUT') else '')+'\r\n'
    cs.append(('CC\t%s\t%s\t%s'%(H(q),mod or '',H(e or '')),ev(),(q,mod,e)))
check('conditional',cs)
cs=[]
for _ in range(N//4):
    a=r.choice(tags);b=r.choice(tags); pa=pt(a) ;pb=pt(b)
    a2=a+r.choice(['',' ',',"a"','']); ok=pa and pb and not pa[0] and not pb[0] and pa[1]==pb[1] and a2.strip()==a
    cs.append(('IR\t%s\t%s'%(H(a2),H(b)),'1' if ok else '0',(a2,b)))
check('ifrange',cs)
# trace
cs=[]
for _ in range(N):
    v=r.choice(['00','00','01','fe','ff','0G','cc']); t='%032x'%r.choice([0,1,r.randrange(2**128)]); p='%016x'%r.choice([0,1,r.randrange(1,2**64),r.randrange(1,2**64)]); f='%02x'%r.randrange(256)
    s='-'.join((v,t,p,f))+r.choice(['']*4+['-','-x','x','-00',' '])
    if r.random()<.2:
        i=r.randrange(len(s)); s=s[:i]+r.choice('Af-g0 ')+s[i+r.choice([0,1]):]
    m=re.fullmatch(r'([0-9a-f]{2})-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})(-.*)?',s.strip(' \t'))
    e='-'
    if m and m[1]!='ff' and not(m[1]=='00' and m[5] is not None) and int(m[2],16) and int(m[3],16):
        fl=m[4] if m[1]=='00' else '%02x'%(int(m[4],16)&1)
        e='%d 00-%s-%s-%s'%(int(m[1],16),m[2],m[3],fl)
    cs.append(('TC\t'+H(s),e,s))
check('traceparent',cs)
cs=[]
for _ in range(N//2):
    s=r.choice(['',' ','\t'])+r.choice(['0','5','120',str(U-1),str(U),'-1','+1','1.5','x','','00000000000000000000000009',str(r.randrange(U*3))])+r.choice(['',' ','s'])
    m=re.fullmatch('[0-9]+',s.strip()); e=str(int(m[0])) if m and int(m[0])<U else '-'
    cs.append(('RA\t'+H(s),e,s))
check('retry-after',cs)
A=['a','b','=','&','+','%20','%','%4','%zz','%C3%A9','%FF','%00','é','%26','%3d',';','?']
def dec(x):
    if re.search('%(?![0-9a-fA-F]{2})',x): raise ValueError
    return urllib.parse.unquote_to_bytes(x.replace('+',' ')).decode('utf8')
cs=[]
for _ in range(N):
    s=''.join(r.choice(A[:7]+['%C3%A9','%26','%3d'] if r.random()<.96 else A) for _ in range(r.randrange(0,14)))
    try: e=''.join(H(dec(p.partition('=')[0]))+'='+H(dec(p.partition('=')[2]))+'&' for p in s.split('&') if p)
    except ValueError: e='ERR'
    cs.append(('QP\t'+H(s),e,s))
check('query pairs',cs)
cs=[]
for _ in range(N//4):
    s=''.join(r.choice(['<','>','&','"',"'",'a','é','&amp;','\n','`','=','/']) for _ in range(r.randrange(0,40)))
    o=lib_run(['HT\t'+H(s)],'pr_np3')[0] if 0 else None; cs.append(('HT\t'+H(s),s))
bad=0
for (l,s),o in zip(cs,lib_run([c[0] for c in cs],'pr_np3')):
    t=bytes.fromhex(o).decode(); m=re.fullmatch(r'<p title="([^"<>]*)">([^<>]*)</p>',t,re.S)
    if not m or html.unescape(m[1])!=s or html.unescape(m[2])!=s: bad+=1; print('HT',repr(s),repr(t)) if bad<5 else 0
print('## html',len(cs),'bad',bad)
# router
def pat(segs): return '/'+'/'.join(segs)
cs=[]; conf=0
ME='GHPUDAO'; MN={'G':'GET','H':'HEAD','P':'POST','U':'PUT','D':'DELETE','A':'PATCH','O':'OPTIONS'}; ORD='GHPUDAO'
S=['a','b','ab','abc','x','','a%20b','{p}','{q}','*w','v-{p}','{p}.js']
def rx(p):
    segs=p[1:].split('/'); out=[];names=0
    for i,s in enumerate(segs):
        if s.startswith('*'): out.append(('w',s))
        elif s.startswith('{') and s.endswith('}'): out.append(('p',s))
        elif '{' in s: a,b=s.split('{')[0],s.split('}')[1]; out.append(('x',(a,b)))
        else: out.append(('s',s))
    return out
def tb(s): return re.search(r'(\.| |%20|%2e|%5c|%00|%0.|%1.|%7f)$',s,re.I) is not None
def mt(rt,segs,off):
    """returns list of (spec, captures)"""
    caps=[];spec=[]; pos=off
    for i,(k,v) in enumerate(rt):
        if k=='w':
            if i>=len(segs): return None
            rest='/'.join(segs[i:]); caps.append((pos,len(rest))); spec.append(3); return spec,caps
        if i>=len(segs): return None
        s=segs[i]
        if k=='s':
            if s!=v: return None
            spec.append(0)
        elif k=='x':
            a,b=v
            if len(s)<=len(a)+len(b) or not s.startswith(a) or not s.endswith(b) or tb(s): return None
            caps.append((pos+len(a),len(s)-len(a)-len(b))); spec.append(1)
        else:
            if s=='' or tb(s): return None
            caps.append((pos,len(s))); spec.append(2)
        pos+=len(s)+1
    return (spec,caps) if len(rt)==len(segs) else None
L=[]
for _ in range(N//2):
    routes=[]
    for _ in range(r.choice([1,2,4,8,20])):
        k=r.randrange(1,4); names=['p','q','z','y']; sg=[]
        for i in range(k):
            s=r.choice(S)
            if s.startswith('*'):
                if i<k-1: s='a'
            s=s.replace('{p}','{%s%d}'%(r.choice('pq') if r.random()<.05 else 'p',i)).replace('{q}','{p%d}'%i)
            sg.append(s)
        routes.append((r.choice('GGGPHUD'),pat(sg)))
    seen=set();rs=[]
    for m,p in routes:
        key=(m,re.sub(r'\{.*?\}','{}',re.sub(r'\*.*','*',p)))
        if key in seen: continue
        seen.add(key); rs.append((m,p))
    qs=[]
    for _ in range(12):
        m,p=r.choice(rs)
        t=re.sub(r'\{.*?\}',lambda _:r.choice(['a','zz','ab','v-','1.js','']),re.sub(r'\*w',lambda _:r.choice(['','a','a/b','/x','a%20c']),p))
        if r.random()<.3:
            i=r.randrange(len(t)+1); t=t[:i]+r.choice(['/','a','%','%2f','%41','.js','?','#','v-'])+t[i:]
        if r.random()<.2: t+='?q=1'
        qs.append((r.choice(m+m+m+ME),t))
    if r.random()<.1: qs.append((r.choice('OG'),'*'))
    L.append((rs,qs))
out=lib_run(['RT\t%s\t%s'%(';'.join(m+','+H(p) for m,p in rs),';'.join(m+','+H(t) for m,t in qs)) for rs,qs in L],'pr_np3')
tot=bad=0; import collections; C=collections.Counter()
for (rs,qs),o in zip(L,out):
    if '|' not in o: C[o[:6]]+=1; continue
    for (m,t),g in zip(qs,o.split('|')):
        tot+=1
        def ref():
            if t=='*': return ('*',) if m=='O' else 'B'
            if '#' in t or not t.startswith('/'): return 'B'
            path,qq,q=t.partition('?')
            exact=[i for i,(mm,p) in enumerate(rs) if p==path and '{' not in p and '*' not in p]
            if not exact and (re.search('%(?![0-9a-fA-F]{2})',path) or re.search('%2f',path,re.I)): return 'B'
            segs=path[1:].split('/')
            best=None
            for i,(mm,p) in enumerate(rs):
                x=mt(rx(p),segs,1)
                if x:
                    if best is None or x[0]<best[0]: best=(x[0],x[1],[i])
                    elif x[0]==best[0]: best[2].append(i)
            if not best: return 'N'
            d={rs[i][0]:i for i in best[2]}
            if m in d: i=d[m]
            elif m=='H' and 'G' in d: i=d['G']
            else:
                a=set(d)|({'H'} if 'G' in d else set()); return 'W'
            return 'F%d%s%s'%(i,''.join(',%d+%d'%c for c in best[1]),'?'+H(q) if qq else '')
        w=ref()
        if w==('*',): ok=g[0]=='*'
        elif w=='W': ok=g[0]=='W'
        else: ok=g==w
        if not ok:
            bad+=1
            if bad<8: print('RT',rs,m,t,'got',g,'want',w)
print('## router tables',len(L),'rejected',dict(C),'queries',tot,'bad',bad)
