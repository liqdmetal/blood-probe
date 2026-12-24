from lib import *
import hpack, urllib.parse
from hpack.huffman_table import decode_huffman
from hpack.huffman import HuffmanEncoder
from hpack.huffman_constants import REQUEST_CODES,REQUEST_CODES_LENGTH
seed=int(sys.argv[1]); N=int(sys.argv[2]); which=sys.argv[3:] ; r=random.Random(seed)
def on(x): return not which or x in which
# ---- huffman: own bitwise reference
CODES={}
for i,(c,l) in enumerate(zip(REQUEST_CODES,REQUEST_CODES_LENGTH)): CODES[(l,c)]=i
def huf(b):
    bits=''.join(f'{x:08b}' for x in b); out=bytearray(); cur=0;l=0
    for ch in bits:
        cur=cur*2+(ch=='1'); l+=1
        s=CODES.get((l,cur))
        if s is not None:
            if s==256: return None
            out.append(s); cur=0;l=0
        elif l>30: return None
    if l>7 or cur!=(1<<l)-1: return None
    return bytes(out)
enc=HuffmanEncoder(REQUEST_CODES,REQUEST_CODES_LENGTH)
def rb(n): 
    m=r.random()
    if m<.5: return bytes(r.randrange(32,127) for _ in range(n))
    if m<.7: return bytes(r.randrange(256) for _ in range(n))
    return bytes(r.choice(b'aeiost012 /-%.') for _ in range(n))
if on('HUF'):
    cs=[]
    for i in range(N):
        s=rb(r.randrange(0,60)); e=enc.encode(s)
        if r.random()<.5 and e:
            e=bytearray(e); k=r.random()
            if k<.5: e[r.randrange(len(e))]^=1<<r.randrange(8)
            elif k<.7: e+=bytes([r.choice([255,254,0,127])])
            elif k<.8: e=e[:-1]
            else: e=bytearray(rb(r.randrange(1,20)))
            e=bytes(e)
        w=huf(e); cs.append(('HUF\t'+H(e),'ERR' if w is None else 'OK '+H(w),None))
    check('huffman',cs)
from hpack.table import HeaderTable
ST=[(bytes(a),bytes(b)) for a,b in HeaderTable.STATIC_TABLE]
class E(Exception): pass
def myhp(blocks):
    dyn=[];cap=4096;out=''
    for b in blocks:
        p=0; fs=[]; ups=0
        def integer(mask):
            nonlocal p
            if p>=len(b): raise E
            n=b[p]&mask; p+=1
            if n<mask: return n
            sh=0
            while 1:
                if p>=len(b): raise E
                c=b[p]; p+=1; n+=(c&127)<<sh; sh+=7
                if n>0xffffffff or sh>35: raise E
                if c<128: return n
        def string():
            nonlocal p
            if p>=len(b): raise E
            h=b[p]>=128; n=integer(127)
            if p+n>len(b): raise E
            v=b[p:p+n]; p+=n
            if h: v=huf(v)
            if v is None: raise E
            return v
        def ent(n):
            if n==0 or n>61+len(dyn): raise E
            return ST[n-1] if n<=61 else dyn[n-62]
        def fit():
            while sum(32+len(a)+len(c) for a,c in dyn)>cap: dyn.pop()
        try:
            while p<len(b):
                t=b[p]
                if t>=128: fs.append((*ent(integer(127)),''))
                elif t>=64 or t<32:
                    n=integer(63 if t>=64 else 15); nm=string() if n==0 else ent(n)[0]; v=string()
                    fs.append((nm,v,'!' if 16<=t<32 else ''))
                    if t>=64: dyn.insert(0,(nm,v)); fit()
                else:
                    c=integer(31)
                    if fs or c>4096 or ups==2 or (ups and c<cap): raise E
                    ups+=1; cap=c; fit()
        except E: return out+'ERR'
        out+='OK'+''.join(' '+n.hex()+':'+v.hex()+x for n,v,x in fs)+';'
        if len(fs)>128 or sum(32+len(a)+len(c) for a,c,_ in fs)>65536: return out+'BIGREF'
    return out
if on('HP'):
    from hpack import Encoder,Decoder,HeaderTuple,NeverIndexedHeaderTuple
    names=[b':path',b':method',b'x-a',b'cookie',b'accept',b'content-type',b'foo',b'authorization',b'etag',b'date']
    cs=[]
    for i in range(N//4):
        e=Encoder(); blocks=[]
        for _ in range(r.randrange(1,8)):
            if r.random()<.2: e.header_table_size=r.choice([0,40,100,500,4096,2000])
            hs=[]
            for _ in range(r.randrange(0,7)):
                n=r.choice(names) if r.random()<.8 else bytes(r.randrange(97,123) for _ in range(r.randrange(1,150)))
                v=rb(r.choice([0,1,3,8,40,130,700])); 
                hs.append((n,v) if r.random()<.8 else (n,v,True))
            b=e.encode(hs,huffman=r.random()<.6)
            if r.random()<.15 and b:
                b=bytearray(b)
                k=r.random()
                if k<.6: b[r.randrange(min(len(b),1+r.randrange(len(b))))]=r.randrange(256)
                elif k<.8: b=b[:r.randrange(len(b))]
                else: b=bytes([r.choice([0x20,0x3f,0x80,0xff,0x7f,0x0f])])+bytes(r.randrange(256) for _ in range(r.randrange(4)))+b
                b=bytes(b)
            blocks.append(b)
        out=myhp(blocks)
        def ck(o,out=out):
            if o==out: return True
            if o.endswith('BIG') and 'BIGREF' in out: return True
            return out
        cs.append(('HP\t'+'\t'.join(H(b) for b in blocks),ck,None))
    check('hpack',cs)
# ---- chunked reference (RFC 9112 7.1, code's documented strictness)
TC=set(b"!#$%&'*+-.^_`|~0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
tok=rb"[!#$%&'*+\-.^_`|~0-9A-Za-z]+"
extre=re.compile(rb'(?:[ \t]*;[ \t]*'+tok+rb'(?:[ \t]*=[ \t]*(?:'+tok+rb'|"(?:[^"\\\x00-\x08\x0a-\x1f\x7f]|\\[^\x00-\x08\x0a-\x1f\x7f])*"))?)*[ \t]*$')
trre=re.compile(tok+rb':[^\x00-\x08\x0a-\x1f\x7f]*$')
def chunked(b):
    """(state, consumed, body)"""
    p=0;out=b''
    while 1:
        e=b.find(b'\r\n',p)
        if e<0: return 'MORE',out,p
        ln=b[p:e]; m=re.match(rb'[0-9A-Fa-f]+',ln)
        if not m or len(m[0])>32: return 'ERR',out,p
        if not extre.match(ln[m.end():]): return 'ERR',out,p
        n=int(m[0],16); p=e+2
        if n>=2**64: return 'ERR',out,p
        if len(out)+n>100000: return 'BIG',out,p
        if n==0: break
        if len(b)-p<n+2:
            if len(b)-p==n+1 and b[p+n]!=13: return 'ERR',out,p
            return 'MORE',out+b[p:p+n],p
        if b[p+n:p+n+2]!=b'\r\n': return 'ERR',out,p
        out+=b[p:p+n]; p+=n+2
    while 1:
        e=b.find(b'\r\n',p)
        if e<0: return 'MORE',out,p
        if e==p: return 'DONE',out,p+2
        if not trre.match(b[p:e]): return 'ERR',out,p
        p=e+2
def mkchunk():
    b=b''
    for _ in range(r.choice([0,1,2,3,10])):
        n=r.choice([1,2,3,5,8,15,16,17,33,100,513,700]); 
        h=(b'%x' if r.random()<.7 else b'%X')%n
        if r.random()<.1:h=b'0'*r.choice([1,5,14,15,29,30,31,40])+h
        x=b''
        if r.random()<.15: x=r.choice([b';a',b';a=b',b'; a="x\\"y"',b' ;a = b;c',b'; ',b' ',b';a="',b';a="\r\n"',b';a=',b';;a',b';a="b"c',b';a\t=\t"q;="',b'\t;z',b';a=b c'])
        b+=h+x+b'\r\n'+bytes(r.randrange(256) for _ in range(n))+b'\r\n'
    b+=r.choice([b'0',b'0',b'000',b'0;a=b'])+b'\r\n'
    for _ in range(r.choice([0,0,0,1,2])): b+=r.choice([b'X-A: b',b'a:',b'Foo:\tb c\t',b'A: \xff',b'Bad name: x',b': x',b'nocolon',b' fold',b'a: \x01'])+b'\r\n'
    return b+b'\r\n'
def mut(b,alpha=b'\r\n 0;aF:"\x00\t\xff,-'):
    b=bytearray(b)
    for _ in range(r.choice([1,1,2])):
        k=r.random(); i=r.randrange(len(b)+1)
        if k<.35 and i<len(b): b[i]=r.choice(alpha)
        elif k<.6: b[i:i]=bytes([r.choice(alpha)])
        elif k<.85: del b[i:i+1]
        else: b=b[:i]
    return bytes(b)
if on('CH'):
    cs=[]
    for i in range(N):
        b=mkchunk()
        if r.random()<.5: b=mut(b)
        if r.random()<.3: b+=b'GET / HTTP'
        st,out,p=chunked(b)
        def ck(o,st=st,out=out,p=p,b=b):
            a=o.split('\t'); s=[x.split(' ')[0] for x in a]
            if len(a)!=3: return 'arity'
            if s[0]!=s[1] or s[0]!=s[2]: return 'incons '+st
            if s[0]=='ERR' and st!='ERR' and re.search(rb'[ \t]\r\n',b): return True
            if s[0]!=st and not (st=='MORE' and s[0] in('ERR','BIG')): return st
            if st in('DONE',): 
                if a[0]!=f'DONE {p} {out.hex()}' or a[1]!=a[0] or a[2]!=f'DONE {out.hex()}': return f'DONE {p} {out.hex()}'
            if s[0]=='MORE' and (a[0].split(' ')[2]!=a[1].split(' ')[2] or a[2].split(' ')[1]!=a[0].split(' ')[2]): return 'morediff'
            return True
        cs.append((f'CH\t{H(b)}\t{cuts(r,len(b))}',ck,repr(b[:200])))
    check('chunked',cs)
if on('WS'):
    def ws(b):
        if len(b)<1: return 'MORE'
        return None
    cs=[]
    for i in range(N):
        op=r.choice([0,1,2,8,9,10,3,7,11,15]) if r.random()<.5 else r.choice([1,2])
        fin=r.random()<.8; rsv=0 if r.random()<.9 else r.randrange(1,8); masked=r.random()<.6
        n=r.choice([0,1,2,7,31,32,33,64,125,126,127,255,256,257,300,512,1000,65535,65536,65537]) if r.random()<.1 else r.choice([0,1,2,5,125,126,130,40,300,257])
        form=0 if n<126 else 1 if n<65536 else 2
        nonmin=False
        if r.random()<.05 and form<2: form+=1; nonmin=True
        pl=r.randbytes(n) if r.random()<.3 else (('é€😀a'*(n//10+1)).encode()[:n] if op!=8 else ((r.choice([1000,1001,1004,1005,1006,1015,999,1007,2999,3000,4999,5000,1011])).to_bytes(2,'big')+b'bye'*50)[:n]); key=r.randbytes(4)
        b=bytes([fin<<7|rsv<<4|op])+bytes([(masked<<7)|(n if form==0 else 126 if form==1 else 127)])+(b'' if form==0 else n.to_bytes(2 if form==1 else 8,'big'))
        hd=b
        if masked: b+=key+bytes(x^key[j&3] for j,x in enumerate(pl))
        else: b+=pl
        full=len(b); trunc=r.random()<.2
        if trunc: b=b[:r.randrange(len(b))]
        else: b+=r.randbytes(r.choice([0,0,3]))
        ctl=op>=8
        badhdr=rsv or op in(3,4,5,6,7,11,12,13,14,15) or (ctl and (not fin or n>125 or form>0)) or nonmin
        want=f"F{int(fin)} {op} {'M' if masked else 'U'} {full} {pl.hex()}"
        amb=False
        if op==1 and fin:
            try: pl.decode()
            except UnicodeDecodeError: amb=True
        if op==8 and n:
            c=int.from_bytes(pl[:2],'big')
            try: pl[2:].decode()
            except UnicodeDecodeError: amb=True
            if n==1 or not(3000<=c<5000 or c in(1000,1001,1002,1003,1007,1008,1009,1010,1011,1012,1013,1014)): amb=True
            if n>=2 and c in (1012,1013,1014): continue
        badhdr=badhdr or amb
        def ck(o,bad=badhdr,tr=trunc and len(b)<full,want=want,nm=nonmin):
            if bad: return True if o=='ERR' or (tr and o=='MORE') else 'ERR'
            if tr: return True if o=='MORE' else 'MORE'
            return True if o==want else want
        cs.append(('WS\t'+H(b),ck,repr(b[:16])+str(len(b))))
        if not nonmin and not rsv and fin and masked and (not ctl or n<=125):
            cs.append((f'WE\t{H(pl)}\t{op}\t{H(key)}',H(b[:full]) if not trunc else (lambda o:True),None))
    check('ws',cs)
    import base64,hashlib
    cs=[]
    for i in range(300):
        k=base64.b64encode(r.randbytes(16)); cs.append(('WK\t'+H(k),base64.b64encode(hashlib.sha1(k+b'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest()).decode(),None))
    check('wskey',cs)
D3=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];DL=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
M3=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
def refdate(s):
    for f in range(3):
        if f==0:
            m=re.fullmatch(r'(\w{3}), (\d\d) (\w{3}) (\d{4}) (\d\d):(\d\d):(\d\d) GMT',s,re.A)
            if m: wd,d,mo,y,h,mi,se=m.groups(); names=D3; y=int(y)
        elif f==1:
            m=re.fullmatch(r'(\w+), (\d\d)-(\w{3})-(\d\d) (\d\d):(\d\d):(\d\d) GMT',s,re.A)
            if m: wd,d,mo,y,h,mi,se=m.groups(); names=DL; y=int(y); y+=1900 if y>=70 else 2000
        else:
            m=re.fullmatch(r'(\w{3}) (\w{3}) ([ \d]\d) (\d\d):(\d\d):(\d\d) (\d{4})',s,re.A)
            if m: wd,mo,d,h,mi,se,y=m.groups(); names=D3; y=int(y)
        if m: break
    else: return None
    if wd not in names or mo not in M3: return None
    mo=M3.index(mo)+1; d=int(d); h,mi,se=int(h),int(mi),int(se)
    if y<1 or h>23 or mi>59 or se>60: return None
    try: dt=datetime.date(y,mo,d)
    except ValueError: return None
    if dt.weekday()!=names.index(wd): return None
    if se==60 and not(h==23 and mi==59 and d==calendar.monthrange(y,mo)[1]): return None
    t=((dt.toordinal()-719163)*86400+h*3600+mi*60+se)*10**9
    if not -2**63<=t<2**63: return None
    return t
if on('DT'):
    cs=[]
    for i in range(N):
        t=r.randrange(-9500000000,9500000000) if r.random()<.5 else r.randrange(0,4*10**9)
        dt=datetime.datetime(1970,1,1)+datetime.timedelta(seconds=t); f=r.randrange(3)
        hms=dt.strftime('%H:%M:%S')
        if f==0: s=f'{D3[dt.weekday()]}, {dt.day:02} {M3[dt.month-1]} {dt.year:04} {hms} GMT'
        elif f==1: s=f'{DL[dt.weekday()]}, {dt.day:02}-{M3[dt.month-1]}-{dt.year%100:02} {hms} GMT'
        else: s=f'{D3[dt.weekday()]} {M3[dt.month-1]} {dt.day:2} {hms} {dt.year:04}'
        if r.random()<.4: s=mut(s.encode(),b' 0123456789:,-GMTa').decode()
        w=refdate(s); cs.append(('DT\t'+H(s),'NONE' if w is None else str(w),s))
        if 0<=t<9200000000: cs.append(('DH\t\t%d'%t,(lambda o,x=(f'{D3[dt.weekday()]}, {dt.day:02} {M3[dt.month-1]} {dt.year:04} {hms} GMT').encode().hex(): True if x in o else x),str(t)))
    check('date',cs)
def sse(b):
    if b.startswith(b'\xef\xbb\xbf'): b=b[3:]
    lines=re.split(rb'\r\n|\n|\r',b)[:-1]
    out='';data=None;ev=b'';lid=b'';ret=''
    for l in lines:
        if l==b'':
            if data is not None: out+=' ['+(ev or b'message').hex()+'|'+data.hex()+'|'+lid.hex()+'|'+ret+']'
            data=None;ev=b'';ret=''; continue
        if l[:1]==b':': continue
        n,_,v=l.partition(b':')
        if v[:1]==b' ': v=v[1:]
        if n==b'data': data=v if data is None else data+b'\n'+v
        elif n==b'event': ev=v
        elif n==b'id':
            if b'\0' not in v: lid=v
        elif n==b'retry' and re.fullmatch(rb'[0-9]+',v) and int(v)<2**64: ret=str(int(v))
    return out
if on('SS'):
    cs=[]
    parts=[b'data: a',b'data:',b'data',b'data:  x',b'event: foo',b'event:',b'id: 7',b'id',b'id: \x00a',b'retry: 100',b'retry: 1_0',b'retry: +5',b'retry:',b'retry: 007',b'retry: 99999999999999999999999',b': c',b'foo: b',b'datax: 1',b'Data: z',b'data : z',b'\xef\xbb\xbfdata: q',b'',b'',b'',b'',b'data: \xc3\xa9:z',b'retry: -1',b'retry: 5 ']
    for i in range(N):
        b=b'\xef\xbb\xbf' if r.random()<.1 else b''
        for _ in range(r.randrange(1,14)): b+=r.choice(parts)+r.choice([b'\n',b'\r',b'\r\n'])
        if r.random()<.3: b+=r.choice(parts)
        w=sse(b); cs.append((f'SS\t{H(b)}\t{cuts(r,len(b))}',w+'\t'+w,repr(b)))
    check('sse',cs)
    cs=[]
    for i in range(N//2):
        t=lambda:''.join(r.choice('ab \r\n:é\u2028\x00') for _ in range(r.randrange(0,9)))
        d=t(); ev=t() if r.random()<.5 else None; idd=t() if r.random()<.5 else None
        cs.append((f'SE\t{H(d)}\t{"-" if ev is None else H(ev)}\t{"-" if idd is None else H(idd)}',(ev,idd,d),None))
    out=run([c[0] for c in cs]); bad=0
    for c,o in zip(cs,out):
        ev,idd,d=c[1]; got=sse(bytes.fromhex(o))
        nd=re.sub(r'\r\n|\r','\n',d)
        # try both arg orders
        ok=False
        g=re.findall(r'\[(.*?)\|(.*?)\|(.*?)\|',got)
        if len(g)==1 and bytes.fromhex(g[0][1]).decode()==nd: ok=True
        if not ok:
            bad+=1
            if bad<6: print('SSE enc',c[1],bytes.fromhex(o),got)
    print('## sse-encode',len(cs),'bad',bad)
if on('FM'):
    cs=[]
    for i in range(N):
        s=''.join(r.choice(['a','b','=','&','+','%20','%C3%A9','é','%26','%3d','%','%zz','%ff','%4','c',';','%00','%2B']) for _ in range(r.randrange(0,14)))
        w=''
        def dec(x):
            if re.search('%(?![0-9a-fA-F]{2})',x): return x
            b=urllib.parse.unquote_to_bytes(x.replace('+',' ').encode())
            try: b.decode()
            except UnicodeDecodeError: return x
            return b.decode()
        for p in s.split('&'):
            if p=='': continue
            k,_,v=p.partition('='); w+=' '+H(dec(k))+'='+H(dec(v))
        cs.append(('FM\t'+H(s),w,s))
    check('form',cs)
if on('CK'):
    cs=[]
    for i in range(N):
        s=''.join(r.choice(['a','b','=',';','; ',' ','"','\t','ab','a=','b=','%20','é',',']) for _ in range(r.randrange(0,14)))
        n=r.choice(['a','b','ab']); w='~'
        for p in s.split(';'):
            if '=' not in p: continue
            k,_,v=p.partition('=')
            if k.strip()==n:
                v=v.strip()
                if len(v)>=2 and v[0]==v[-1]=='"': v=v[1:-1]
                w='='+H(v); break
        cs.append((f'CK\t{H(s)}\t{H(n)}',w,s+' / '+n))
    check('cookie-get',cs)
