# stdlib fuzz: lib.py seed count
import random,sys,re
import dl
from dl import *
R=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
def q(s): return '"'+''.join('\\%03d'%ord(c) for c in s)+'"' if any(not(32<=ord(c)<127) or c in '"\\' for c in s) else '"'+s+'"'
def num():
    r=R.random()
    if r<.3: return str(R.randint(-12,12))
    if r<.4: return repr(R.uniform(-1e3,1e3))
    if r<.5: return repr(R.choice([-1,1])*R.random()*10**R.randint(-320,300))
    if r<.6: return repr(float(R.choice([-1,1])*R.randint(0,2**R.randint(1,62))))
    if r<.7: return str(round(R.uniform(-100,100),R.randint(0,3)))
    if r<.8: return repr(R.randint(1,99999)/2**R.randint(0,20))
    if r<.9: return repr(R.randint(1,999)*10.0**R.randint(-20,25))
    return R.choice(['1/0','-1/0','0','0.5','1.5','2.5','-0.5','1e15','1e14','99999999999999.5','999999.5','0.1','2^53','5e-324','1.7976931348623157e308','2.2250738585072014e-308'])
def inum(): return str(R.choice([R.randint(-8,12),R.randint(-3,3),R.randint(-2**31,2**31),R.randint(-2**30,2**30)//2**R.randint(0,30),R.randint(-20,20)/4]))
def subj(): return ''.join(R.choice(R.choice(['ab','abc ','a1b2','(a)[b]','xyz.,-%','AbC\n\t_','\0\x01a\xff'])) for _ in range(R.randint(0,14)))
def cls():
    r=R.random()
    if r<.35: return R.choice('abc1 ')
    if r<.45: return '.'
    if r<.7: return '%'+R.choice('acdlpsuwxzACDLPSUWXZ.%()[]-')
    s='['+R.choice(['','^'])
    for _ in range(R.randint(1,3)): s+=R.choice(['a','b','a-c','0-9','%w','%s','%d','%]','-','^','%-','.',']' if s in('[','[^') else 'z','A-Z'])
    return s+']'
def pat(d=0):
    s=''
    for _ in range(R.randint(0,4) if d else R.randint(1,4)):
        r=R.random()
        if r<.18 and d<2: s+='('+pat(d+1)+')'
        elif r<.22: s+='()'
        elif r<.25: s+='%b'+R.choice(['()','[]','ab','aa'])
        elif r<.29: s+='%f'+R.choice(['[%w]','[a]','[^%w]','[%s]'])
        elif r<.32: s+='%'+R.choice('1123')
        else: s+=cls()+R.choice(['','','','*','+','-','?'])
    if d==0:
        if R.random()<.15: s='^'+s
        if R.random()<.15: s+='$'
        if R.random()<.06 and s: i=R.randrange(len(s)); s=s[:i]+s[i+1:]
        if R.random()<.04: s+=R.choice(['%','[','(',')','%b','%bx','%f','[^','[]','[a-','[%'])
    return s
def fmt():
    c=R.choice('ddiuoxXcfeEgGgfsq')
    fl=''.join(R.sample('-+ #0',R.choice([0,0,1,1,2,3])))
    if c in 'sq': fl=fl.replace('0','').replace('#','').replace('+','').replace(' ','')
    if c=='c': fl=fl.replace('0','').replace('#','').replace('+','').replace(' ','')
    if c in 'diu': fl=fl.replace('#','')
    if c in 'uoxX': fl=fl.replace('+','').replace(' ','')
    w=R.choice(['','',str(R.randint(1,30))]); p=R.choice(['','','.','.0','.%d'%R.randint(0,25)])
    if c=='c': p=''
    if c=='q': return '%q'
    return '%'+fl+w+p+c
def fval(f):
    c=f[-1]
    if c in 'sq': return q(subj().replace('\r','').replace('\0','')) if R.random()<.8 else num()
    if c in 'di': return str(R.choice([R.randint(-20,20),R.randint(-2**53,2**53),0,R.randint(-100,100)/4]))
    if c in 'uoxX': return str(R.choice([R.randint(0,20),R.randint(0,2**53),0,R.randint(0,400)/4]))
    if c=='c': return str(R.randint(1,255))
    return num()
def ntext():
    r=R.random()
    if r<.3: return num().replace('^','')
    if r<.5: return R.choice(['','-','+',' ','\t'])+R.choice(['0x%x'%R.randint(0,2**40),'0X%X'%R.randint(0,999),str(R.randint(0,10**R.randint(1,30))),'%d.%d'%(R.randint(0,99),R.randint(0,99)),'.%d'%R.randint(0,99),'%d.'%R.randint(0,99),'%de%d'%(R.randint(0,99),R.randint(-330,310)),'%d.%dE+%d'%(R.randint(0,99),R.randint(0,99),R.randint(0,40))])+R.choice(['',' ','\n','x','e'])
    return ''.join(R.choice('0123456789.eE+-xX aF') for _ in range(R.randint(0,7)))
def case():
    k=R.randint(0,21)
    if k<=3:
        s,p=subj(),pat(); f=R.choice(['find','match','match']); return 'P(string.%s,%s,%s%s)'%(f,q(s),q(p),R.choice(['','',','+inum()]))
    if k==4: return 'P(function() local n=0 local r={} for a,b in string.gmatch(%s,%s) do n=n+1 r[#r+1]=tostring(a)..":"..tostring(b) if n>50 then break end end return n,table.concat(r,";") end)'%(q(subj()),q(pat()))
    if k<=6:
        rp=R.choice([q(R.choice(['x','%0','%1','<%0>','%%','%1%0','%2','','a%1b'])),'{a="1",b=2,c=false,[1]="P"}','function(...) return select("#",...)..tostring((...)) end','function(a,b) return b end','function() return nil end','string.upper','42'])
        return 'P(string.gsub,%s,%s,%s%s)'%(q(subj()),q(pat()),rp,R.choice(['','',','+inum()]))
    if k<=10:
        f=fmt(); return 'P(string.format,%s,%s)'%(q('<'+f+'>'),fval(f))
    if k==11: return 'print(%s)'%num()
    if k==12: return 'P(string.format,"%%.17g",%s)'%num()
    if k<=14: return 'S(tonumber(%s))'%q(ntext())
    if k==15:
        b=R.randint(2,36); return 'P(tonumber,%s,%d)'%(q(R.choice(['',' ','-'][:2])+''.join(R.choice('0123456789abcxyzABZ'[:R.choice([2,8,10,14,19])]) for _ in range(R.randint(0,9)))+R.choice(['',' ','.','0'])),b)
    if k==16: return R.choice(['P(string.sub,%s,%s,%s)'%(q(subj()),inum(),inum()),'P(string.byte,%s,%s,%s)'%(q(subj()),inum(),inum()),'P(string.sub,%s,%s)'%(q(subj()),inum()),'P(string.rep,%s,%s)'%(q(subj()),R.randint(-2,5)),'P(string.reverse,%s)'%q(subj()),'P(string.find,%s,%s,%s,true)'%(q(subj()),q(subj()[:2]),inum())])
    if k==17: return R.choice(['P(math.%s,%s)'%(R.choice(['floor','ceil','abs','sqrt','frexp','deg','rad']),num()),'P(math.%s,%s,%s)'%(R.choice(['fmod','max','min','pow']),num(),num()),'P(math.ldexp,%s,%s)'%(num(),R.randint(-1100,1100)),'P(function() return %s %% %s end)'%(num(),num())])
    if k==18:
        a=[R.randint(-9,9) for _ in range(R.randint(0,12))]
        return 'local t={%s} P(table.sort,t%s) S(unpack(t))'%(','.join(map(str,a)),R.choice(['',',function(a,b) return a>b end']))
    if k==19:
        a=','.join(R.choice([num(),q(subj()[:3])]) for _ in range(R.randint(0,5))); return 'P(table.concat,{%s},%s%s)'%(a,R.choice(['nil','","','1']),R.choice(['',',2',',1,2',',0,1',',2,1']))
    if k==20:
        a=','.join(str(i) for i in range(R.randint(0,5))); return 'local t={%s} P(table.insert,t,%d,99) S(unpack(t)) S(table.maxn(t)) S(table.remove(t)) S(#t)'%(a,R.randint(1,len(a.split(','))if a else 1))
    return 'P(select,%s,1,nil,3) P(unpack,{1,2,3},%s,%s)'%(inum(),R.randint(-3,5),R.randint(-3,8))
cases=[case() for _ in range(N)]
bad=0;cat={}
def known(c,b,r):
    if re.search(r'\(\).*%[1-9]',c) and b'E' in b: return 1
    if ',"%' in c and 0: return 1
    return 0
for i in range(0,N,4000):
    ch=[dl.PRE+c for c in cases[i:i+4000]]
    for c,b,r in zip(cases[i:i+4000],blood(ch),ref(ch)):
        if dl.norm(b)!=dl.norm(r) and not known(c,b,r):
            bad+=1; k=re.sub(r'[^a-z.].*','',c.split('(',1)[1],flags=re.S); cat[k]=cat.get(k,0)+1
            if cat[k]<=6: print(c,'\n  B',b[:160],'\n  R',r[:160])
print('cases',N,'diffs',bad,cat)
