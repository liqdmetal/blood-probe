from lib import *
import ipaddress
seed=int(sys.argv[1]); N=int(sys.argv[2]); r=random.Random(seed)
IMAX=2**63-1
MN=['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec']
def cdate(s):
    ft=fd=fm=fy=None
    for t in re.split(r'[\x09\x20-\x2f\x3b-\x40\x5b-\x60\x7b-\x7e]+',s):
        if not t: continue
        if ft is None:
            m=re.match(r'(\d{1,2}):(\d{1,2}):(\d{1,2})(?!\d)',t,re.A)
            if m: ft=tuple(map(int,m.groups())); continue
        if fd is None:
            m=re.match(r'(\d{1,2})(?!\d)',t,re.A)
            if m: fd=int(m[1]); continue
        if fm is None and t[:3].lower() in MN: fm=MN.index(t[:3].lower())+1; continue
        if fy is None:
            m=re.match(r'(\d{2,4})(?!\d)',t,re.A)
            if m: fy=int(m[1]); continue
    if None in(ft,fd,fm,fy): return None
    if 70<=fy<=99: fy+=1900
    elif fy<=69: fy+=2000
    h,mi,s=ft
    if not 1<=fd<=31 or fy<1601 or h>23 or mi>59 or s>59: return None
    try: d=datetime.date(fy,fm,fd)
    except ValueError: return None
    return (d.toordinal()-719163)*86400+h*3600+mi*60+s
def isip(h):
    try: ipaddress.ip_address(h); return True
    except ValueError: return False
def dm(h,d): return h==d or (not isip(h) and h.endswith('.'+d))
def pm(p,c): return p==c or (p.startswith(c) and (c[-1]=='/' or p[len(c)]=='/'))
class Jar:
    def __init__(s,mb,pd,mc): s.c=[];s.seq=0;s.mb=mb;s.pd=pd;s.mc=mc
    def prune(s,now): s.c=[c for c in s.c if c['e'] is None or c['e']>now]
    def store(s,host,path,https,hd,now):
        host=host.lower()
        parts=hd.split(';')
        if '=' not in parts[0]: return False
        n,_,v=parts[0].partition('='); n=n.strip(' \t'); v=v.strip(' \t')
        if not n or not re.fullmatch(r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+",n) or len(n)+len(v)>s.mb: return False
        dom=pa=ma=ex=None; sec=False; ss=None; hdom=False
        for p in parts[1:]:
            k,_,x=p.partition('='); k=k.strip(' \t').lower(); x=x.strip(' \t')
            if k=='path': pa=x if x[:1]=='/' else None
            elif k=='domain':
                if x: dom=x
            elif k=='secure': sec=True
            elif k=='max-age':
                if re.fullmatch(r'-?\d+',x,re.A): ma=-2**63 if x[0]=='-' or int(x)==0 else min(IMAX,now+int(x))
            elif k=='expires':
                t=cdate(x)
                if t is not None: ex=t
            elif k=='samesite': ss=x.lower()
        if sec and not https: return False
        if ss=='none' and not sec: return False
        ho=True; D=host
        if dom is not None:
            d=dom[1:] if dom[0]=='.' else dom
            d=d.lower()
            if not d or not dm(host,d): return False
            if not isip(host):
                l=d.rstrip('.')
                if not l or '' in l.split('.'): return False
                if '.' not in l:
                    if host!=d: return False
                else: ho=False
            D=d
        P=pa
        if P is None:
            q=re.split('[?#]',path)[0]
            P='/' if q[:1]!='/' or q.count('/')<=1 else q[:q.rfind('/')]
        if n.lower().startswith('__secure-') and not(sec and https): return False
        if n.lower().startswith('__host-') and not(sec and https and dom is None and pa=='/'): return False
        e=ma if ma is not None else ex
        expd=e is not None and e<=now
        s.prune(now)
        if not https:
            for c in s.c:
                if c['s'] and c['n']==n and (dm(D,c['d']) or dm(c['d'],D)) and pm(P,c['p']): return False
        for c in s.c:
            if (c['n'],c['d'],c['p'])==(n,D,P):
                if expd: s.c.remove(c); return True
                c.update(v=v,h=ho,s=sec,e=e); return True
        if expd: return True
        if not s.pd or not s.mc: return False
        def ev(L):
            L=[c for c in L if https or not c['s']]
            if not L: return False
            s.c.remove(min(L,key=lambda c:(c['s'],c['q']))); return True
        while sum(c['d']==D for c in s.c)>=s.pd:
            if not ev([c for c in s.c if c['d']==D]): return False
        while len(s.c)>=s.mc:
            if not ev(s.c): return False
        s.c.append(dict(n=n,v=v,d=D,p=P,h=ho,s=sec,e=e,q=s.seq)); s.seq+=1
        return True
    def q(s,host,path,https,now):
        host=host.lower(); p=re.split('[?#]',path)[0] or '/'
        L=[c for c in s.c if (c['e'] is None or c['e']>now) and (host==c['d'] if c['h'] else dm(host,c['d'])) and (https or not c['s']) and pm(p,c['p'])]
        L.sort(key=lambda c:(-len(c['p']),c['q']))
        return '; '.join(c['n']+'='+c['v'] for c in L) if L else None
hosts=['a.com','www.a.com','x.www.a.com','b.a.com','WWW.A.com','localhost','1.2.3.4','com','b.org','a.com.','4.a.com']
paths=['/','/a','/a/','/a/b','/a/b/c?x=/y/z','/ab','','x','/a#b/c','/a/b/']
def dt(now):
    t=now+r.choice([-100,-1,0,1,5,50,1000]); d=datetime.datetime(1970,1,1)+datetime.timedelta(seconds=t); m=MN[d.month-1]
    return r.choice([d.strftime('Wed, %d ')+m+d.strftime(' %Y %H:%M:%S GMT'),d.strftime('%d-')+m.upper()+d.strftime('-%y %H:%M:%S'),m+d.strftime('uary %d %H:%M:%S %Y'),d.strftime('%Y ')+m+d.strftime(' %d %H:%M:%S'),'garbage','32 jan 2020 00:00:00','1 jan 1600 0:0:0','1 jan 2060 0:0:0','1 jan 99 0:0:0','30 feb 2050 0:0:0','1 jan 2050 24:0:0',d.strftime('%dth ')+m+d.strftime(' %Yx %H:%M:%Sz'),'1:1:1 1:1:1 jan 5 2050','005 jan 2050 1:1:1 6'])
cs=[]
for i in range(N):
    big=r.random()<.3
    lim=(r.choice([20,4096]),r.choice([0,1,3,50]) if not big else r.choice([5,50]),r.choice([0,2,5,3000]) if not big else r.choice([8,20,90]))
    j=Jar(*lim); now=r.choice([1000000000,1700000000]); ops=[];w=''
    names=['a','b','c','__Secure-x','__host-y','sid'] if not big else ['k%d'%k for k in range(r.choice([10,100]))]
    hs=r.sample(hosts,r.choice([1,2,4,11])); ps=r.sample(paths,r.choice([1,3,10]))
    for _ in range(r.randrange(1,25) if not big else r.randrange(100,900)):
        now+=r.choice([0,0,0,1,3,60]); h=r.choice(hs);p=r.choice(ps);s=r.random()<.6;k=r.random()
        if k<.75:
            hd=r.choice(names)+r.choice(['=']*8+[' = ','',' =\t'])+r.choice(['v','w%d'%r.randrange(99),'','"q"','a=b','long'*6])
            for _ in range(r.choice([0,0,1,1,2,3,4])):
                hd+=r.choice([';','; ',' ; '])+r.choice(['Path=/','path=/a','Path=/a/b','Path=','Path=a','PATH=/a/','Domain=a.com','Domain=.a.com','domain=www.a.com','Domain=','Domain=com','Domain=localhost','Domain=.','Domain=1.2.3.4','Domain=..a.com','Domain=A.COM','Secure','secure=x','Secure','HttpOnly','SameSite=None','SameSite=lax','SameSite=q','Max-Age=0','Max-Age=-1','Max-Age=5','Max-Age=100','Max-Age=99999999999999999999999','Max-Age=x','Max-Age=+5','max-age=-','','=','x=y','Expires='+dt(now),'Expires='+dt(now)])
            ops.append(f's:{H(h)}:{H(p)}:{int(s)}:{now}:{H(hd)}'); a=j.store(h,p,s,hd,now); w+=('Y' if a else 'N')+str(len(j.c))+' '
        elif k<.97:
            q=j.q(h,p,s,now); ops.append(f'q:{H(h)}:{H(p)}:{int(s)}:{now}'); w+='~ ' if q is None else '='+H(q)+' '
        else: j.prune(now); ops.append(f'p:{now}'); w+='P '
    def ck(o,w=w,ops=ops):
        a=o.split(' ');b=w.split(' ')
        if a==b: return True
        for k,(x,y) in enumerate(zip(a,b)):
            if x!=y:
                return f'op{k} got {x} want {y} :: '+' | '.join(':'.join(bytes.fromhex(z).decode() if len(z)%2==0 and re.fullmatch('[0-9a-f]+',z) and len(z)!=10 else z for z in q.split(':')) for q in ops[max(0,k-6):k+1])
        return 'len'
    cs.append(('JR\t'+','.join(map(str,lim))+'\t'+'\t'.join(ops),ck,str(lim)))
check('jar',cs)
