"""scalar function fuzz. sfuzz.py seed n family show"""
import sys,random,time,collections,re
from bsqlib import *
seed=int(sys.argv[1]);n=int(sys.argv[2]);fam=sys.argv[3];show_n=int(sys.argv[4])
r=random.Random('%d%s'%(seed,fam)); c=r.choice; p=lambda x:r.random()<x
def q(s): return "'"+s.replace("'","''")+"'"
def num():
    x=r.random()
    if x<.3: return str(r.randint(-20,200))
    if x<.5: return repr(round(r.uniform(-1000,1000),r.randint(1,6)))
    if x<.7: return repr(r.uniform(-1,1)*10**r.randint(-12,20))
    if x<.8: return c(['0.5','1.5','2.5','-0.5','-1.5','1.005','2.675','1.45','8.345','0.285','1e15','123456789012345678','4503599627370497.5','4503599627370495.5','0.1','0.05','99.995','9.995','1e-5','1e300','5e-324'])
    return c(['9223372036854775807','-9223372036854775808','NULL',"'12abc'","' 7 '","'1e2'","x'3132'","''","'abc'","'0x1F'","'.5'","'5.'","'-'","'+3'","'1e'","'1e+'","'--1'","'1_000'","1_000","0x1F","0x7fffffffffffffff","0xffffffffffffffff","1.","'9223372036854775808'","'-9223372036854775809'","'9223372036854775807'","'1.5e3abc'"])
def text(): return c(["'abc'","'héllo'","'日本語'","'a\u0300b'","'😀x'","''","'  ab  '","'aXbXc'","x'616200'","x'e697a5'","x'ff41'","'AbC'","'%'","'_'","'a%b_c'","'ß'","'ÀÉ'","'it''s'","NULL","12.5","-3","'abcabc'"])
def big_date():
    x=r.random()
    y=c([r.randint(0,9999),r.randint(1900,2100),r.randint(1960,2040)]); 
    d='%04d-%02d-%02d'%(y,r.randint(1,12),r.randint(1,31))
    t=c(['','',' %02d:%02d'%(r.randint(0,24),r.randint(0,59)),' %02d:%02d:%02d'%(r.randint(0,23),r.randint(0,59),r.randint(0,59)),'T%02d:%02d:%02d.%d'%(r.randint(0,23),r.randint(0,59),r.randint(0,59),r.randint(0,99999))])
    if t: t+=c(['','','','Z','+05:30','-08:00',' +01:00','z',' Z','+14:00','-15:00'])
    if x<.65: return q(d+t)
    if x<.75: return repr(r.uniform(0,5373484.5))
    if x<.8: return str(r.randint(-10**11,3*10**11))
    if x<.85: return q('%02d:%02d%s'%(r.randint(0,24),r.randint(0,59),c(['',':30',':59.999',':30.5+02:00'])))
    if x<.9: return c(["'-0044-03-15'","'0000-01-01'","'9999-12-31 23:59:59.999'","NULL","'2024-02-30'","'2023-02-29'","'2024-1-01'","'2024-01-01 '","' 2024-01-01'","'2024-01-01  10:00'","'20240101'","'2024-01-01 24:00'","'2024-01-01 24:01'","'2024-13-01'","'2024-01-00'","'10:00:60'","''","'2024-01-01T'","'2024-01-01 1:00'"])
    return repr(round(r.uniform(2400000,2500000),r.randint(0,9)))
def mod():
    x=r.random()
    if x<.45: return q('%s%s %s'%(c(['+','-','','+']),c([str(r.randint(0,400)),'%.2f'%r.uniform(0,50),'%d.5'%r.randint(0,20),str(r.randint(0,5000))]),c(['days','day','months','month','years','year','hours','hour','minutes','minute','seconds','second','DAYS'])))
    if x<.55: return q('%s%04d-%02d-%02d%s'%(c('+-'),r.randint(0,30),r.randint(0,11),r.randint(0,30),c(['',' 01:02',' 23:59:59',' 01:02:03.4'])))
    if x<.62: return q('%s%02d:%02d%s'%(c(['+','-','']),r.randint(0,23),r.randint(0,59),c(['',':10',':10.25'])))
    return q(c(['start of month','start of year','start of day','weekday 0','weekday 3','weekday 6','unixepoch','auto','julianday','ceiling','floor','subsec','subsecond','utc','localtime','Start Of Month','weekday 7','weekday','start of week','weekday 1.5','weekday 2.0']))
def date():
    f=c(['date','time','datetime','julianday','unixepoch','strftime','strftime','timediff'])
    ms=''.join(', '+mod() for _ in range(c([0,1,1,2,3])))
    if f=='timediff': return 'timediff(%s,%s)'%(big_date(),big_date())
    if f=='strftime':
        fm=''.join(c(['%d','%e','%f','%F','%G','%g','%H','%I','%j','%J','%k','%l','%m','%M','%p','%P','%R','%s','%S','%T','%u','%U','%V','%w','%W','%Y','%%','-',' ','x']) for _ in range(r.randint(1,4)))
        if p(.03): fm+=c(['%','%q','%E'])
        return 'strftime(%s,%s%s)'%(q(fm),big_date(),ms)
    return '%s(%s%s)'%(f,big_date(),ms)
def jval(d=2):
    x=r.random()
    if d and x<.25: return '['+c(['',' '])+','.join(jval(d-1) for _ in range(r.randint(0,4)))+c(['',' ','','','',','])+']'
    if d and x<.5: return '{'+','.join(c(['"a"','"b"','"c"','"a.b"','""','"é"','a','"\\u0061"',"'q'",'"a b"','$x','"0"'] if p(.5) else ['"a"','"b"','"c"','"a b"'])+c([':',' : '])+jval(d-1) for _ in range(r.randint(0,4)))+c(['','','',',',' '])+'}'
    return c(['1','-2','3.5','1e3','null','true','false','"x"','"a\\nb"','"\\u00e9"','"\\ud83d\\ude00"','""','"é"','0','-0','-0.0','1E+2','12345678901234567890','0x1A','.5','5.','+3',"'sq'",'Infinity','-Infinity','NaN','"\\/"','"a\\"b"',"'it\\'s'",'"\\x41"','"tab\\t"','01','1.0','100000000000000000000.5'] if p(.6) else ['1','2','"s"','null','true'])
def path(): return q('$'+''.join(c(['.a','.b','.c','[0]','[1]','[#-1]','[#]','[2]','."a.b"','."a b"','."a"','[#-2]','.""','.é','.x']) for _ in range(c([0,1,1,2,3]))) if p(.95) else c(['a','$.','$[','','$[a]','$a','$..a','$[-1]','$[#-]','$ .a']))
def sqlj(): return c([q(jval()),q(jval()),q(jval()),'json(%s)'%q(jval()),"'x'",'1','2.5','NULL',"'[1]'","json_array(1,'a')"])
def js():
    f=r.randint(0,17); J=q(jval(3))
    if p(.02): J=c(['NULL','5','1.5',"''","'{'","'[1,2'","'nul'","'{\"a\":1}x'","' {} '","'/*c*/[1]'","'[1]//x'"])
    if f==0: return 'json(%s)'%J
    if f==1: return 'json_valid(%s)'%J
    if f==2: return 'json_valid(%s,%d)'%(J,c([1,2,3,4,5,6,8,15]))
    if f==3: return 'json_extract(%s,%s)'%(J,', '.join(path() for _ in range(c([1,1,2]))))
    if f in(4,5): return '%s %s %s'%(J,c(['->','->>']),c([path(),path(),"'a'","'b'",'0','1','-1',"'0'","'a.b'","'a b'","'[0]'"]))
    if f==6: return 'json_type(%s%s)'%(J,', '+path() if p(.7) else '')
    if f==7: return 'json_array_length(%s%s)'%(J,', '+path() if p(.6) else '')
    if f in(8,9,10): return '%s(%s, %s)'%(c(['json_set','json_insert','json_replace','json_array_insert']),J,', '.join(path()+', '+sqlj() for _ in range(c([1,1,2]))))
    if f==11: return 'json_remove(%s%s)'%(J,''.join(', '+path() for _ in range(c([0,1,1,2]))))
    if f==12: return 'json_patch(%s,%s)'%(J,q(jval(3)))
    if f==13: return 'json_quote(%s)'%c([sqlj(),num(),text()])
    if f==14: return 'json_array(%s)'%', '.join(c([sqlj,num,text])() for _ in range(3))
    if f==15: return 'json_object(%s)'%', '.join(q(c(['a','b"','é','a\nb']))+', '+c([sqlj,num,text])() for _ in range(2))
    if f==16: return 'json_error_position(%s)'%J
    return "(SELECT group_concat(quote(key)||'/'||quote(value)||'/'||type||'/'||quote(atom)||'/'||fullkey||'/'||path,'|') FROM json_%s(%s%s))"%(c(['each','tree']),J,', '+path() if p(.4) else '')
def pf():
    fl=''.join(c(['-','+',' ','0','#','!',',']) for _ in range(c([0,0,1,1,2])))
    sp='%'+fl+c(['','','5','12','*'])+c(['','','.0','.2','.5','.10','.*'])+c(list('difeEgGxXoscqQwuz%'))
    a=[]
    if '*' in sp.split('.')[0]: a.append(str(r.randint(-8,12)))
    if '.*' in sp: a.append(str(r.randint(0,12)))
    a.append(c([num,num,text])())
    return "printf(%s, %s)"%(q('['+sp+']'),', '.join(a))
def st():
    f=c(['substr(T,I)','substr(T,I,I)','instr(T,T)','replace(T,T,T)','trim(T,T)','ltrim(T,T)','rtrim(T,T)','upper(T)','lower(T)','length(T)','octet_length(T)','unicode(T)','char(I,I)','quote(N)','quote(T)','hex(N)','hex(T)','unhex(T)',"unhex(hex(T))","unhex('4142-43','-')",'round(N)','round(N,I)','round(N,I)','round(N,I)','abs(N)','sign(N)','ceil(N)','floor(N)','trunc(N)','sqrt(N)','mod(N,N)','typeof(N+0)','typeof(N||T)','CAST(N AS INTEGER)','CAST(N AS TEXT)','CAST(N AS REAL)','CAST(N AS NUMERIC)','CAST(T AS NUMERIC)','typeof(CAST(N AS NUMERIC))','N+N','N*N','N/N','N%N','N<<I','N>>I','N&N','~N','T LIKE T','T GLOB T',"T LIKE T ESCAPE 'b'","likelihood(N,0.5)",'N || N','concat(N,T,N)','concat_ws(T,N,N)','T<T','N<N','N=N','T=N','iif(N,1)','zeroblob(I)','max(N,N,T)','min(N,T)',"glob('*[a-c]*',T)","T GLOB '[^a]*'","format('%s',N)",'degrees(N)','radians(N)','power(N,I)','exp(I)','ln(N)','log10(N)','log2(N)','pi()','atan2(N,N)'])
    o=''
    i=0
    while i<len(f):
        ch=f[i]
        solo=(i==0 or not f[i-1].isalpha()) and (i+1==len(f) or not f[i+1].isalpha())
        if ch=='T' and solo: o+=text()
        elif ch=='N' and solo: o+=num()
        elif ch=='I' and solo: o+=str(r.randint(-4,8))
        else: o+=ch
        i+=1
    return o
def win():
    pass
gen={'date':date,'json':js,'printf':pf,'str':st}[fam]
qs=[('Q','SELECT '+gen()) for _ in range(n)]
t0=time.time()
def go(x):
    try: return run_blood([(':memory:',x)])[0]
    except (RuntimeError,subprocess.TimeoutExpired) as e:
        if len(x)==1: print('CRASH',x[0][1],str(e)[:300]); return [('err','CRASH')]
        m=len(x)//2; return go(x[:m])+go(x[m:])
res=go(qs); c0=ref_conn(':memory:')
cnt=collections.Counter();by=collections.defaultdict(list)
for (k,s),b in zip(qs,res):
    a=ref_exec(c0,s)
    if unsup(b): cnt['unsup']+=1; continue
    if a[0]==b[0]=='err': cnt['botherr']+=1; continue
    if a==b: cnt['ok']+=1; continue
    if a[0]==b[0]=='rows' and nz(a)==nz(b): cnt['negzero']+=1; continue
    if a[0]==b[0]=='rows' and 'printf' not in s and fam=='str':
        x,y=a[1][0][0],b[1][0][0]
        if x[0]==y[0]=='r' and loose(x)==loose(y) and not s.startswith('SELECT round'): cnt['ulp']+=1; continue
    cnt['DIFF']+=1
    key=re.sub(r"'[^']*'|[-0-9.]+",'#',s)[:14] if fam!='printf' else ''.join(ch for ch in s.split(']')[0][16:] if not ch.isdigit())
    by[key].append((s,a,b))
i=0
for k,l in sorted(by.items(),key=lambda z:-len(z[1])):
    print('##',k,len(l))
    for s,a,b in sorted(l,key=lambda z:len(z[0]))[:show_n]:
        f=lambda x:x[1] if x[0]!='rows' else showrows(x[1])
        print('  ',s,'\n      ref',str(f(a))[:400],'\n      bl ',str(f(b))[:400])
print(fam,dict(cnt),'%.1fs'%(time.time()-t0))
