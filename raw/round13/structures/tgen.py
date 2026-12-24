import random,datetime as D,math,re
def bare(k): return re.fullmatch(r'[A-Za-z0-9_-]+',k) is not None
class G:
    def __init__(s,rnd,v11): s.r=rnd; s.v11=v11; s.nl=rnd.choice(['\n','\n','\n','\r\n'])
    def bs(s,t,ml=False):
        o=''
        for c in t:
            e={'\b':'\\b','\t':'\\t','\n':'\\n','\f':'\\f','\r':'\\r','"':'\\"','\\':'\\\\'}.get(c)
            if s.v11 and c=='\x1b' and s.r.random()<.5: e='\\e'
            if e and not(c=='\t' and s.r.random()<.5): o+=e
            elif ord(c)<32 or ord(c)==127 or s.r.random()<.05:
                if s.v11 and ord(c)<256 and s.r.random()<.4: o+='\\x%02x'%ord(c)
                else: o+='\\u%04X'%ord(c) if ord(c)<65536 else '\\U%08x'%ord(c)
            else: o+=c
        return o
    def st(s,t,key=False):
        r=s.r.random()
        lit=all((ord(c)>=32 or c=='\t') and ord(c)!=127 and c!="'" for c in t)
        if lit and r<.3: return "'"+t+"'"
        if not key and r<.5:
            if r<.4 and "'" not in t and all(c in'\n\t' or ord(c)>=32 and ord(c)!=127 for c in t): return "'''"+s.nl+t.replace('\n',s.nl)+"'''" if s.nl=='\n' or '\n' not in t else '"'+s.bs(t)+'"'
            x=s.bs(t)
            if s.nl=='\n': x=x.replace('\\n','\n') if s.r.random()<.5 and '\\\\n' not in x else x
            if s.r.random()<.3: x=x+'\\'+s.r.choice(['',' '])+s.nl+'  '+s.nl+'\t'
            return '"""'+s.r.choice(['',s.nl] if not x.startswith(('\n','\r')) else [s.nl])+x+'"""'
        return '"'+s.bs(t)+'"'
    def key(s,k): return k if bare(k) and s.r.random()<.8 else s.st(k,True)
    def txt(s):
        n=s.r.choice([0,1,3,8,20,40]);return ''.join(s.r.choice(['a','b','z','0',' ','"',"'",'\\','\n','\t','#','é','€','𝄞','=','.','\x7f','\x01','\x1b',',','[',']','{','}']+list('abcdef')*3) for _ in range(n))
    def name(s): return s.r.choice(['a','b','c','d','e','f','g','a','b','c','k1','x-y','0','1','a.b','','é','a b','_','#','true','inf']) 
    def scalar(s):
        r=s.r.random()
        if r<.3: t=s.txt(); return t,s.st(t)
        if r<.5:
            v=s.r.choice([0,1,-1,s.r.randrange(-100,100),s.r.randrange(-2**63,2**63),2**63-1,-2**63]); q=s.r.random()
            if v>=0 and q<.4:
                b=s.r.choice(['x','o','b']); h=format(v,b); 
                if b=='x' and s.r.random()<.5: h=h.upper()
                if s.r.random()<.2: h='00'+h
                return v,'0'+b+s.us(h)
            h=str(abs(v)); return v,('-' if v<0 else s.r.choice(['','','+']))+s.us(h)
        if r<.65:
            q=s.r.random()
            if q<.15:
                t=s.r.choice(['inf','+inf','-inf','nan','+nan','-nan']); return float(t),t
            a=s.r.choice(['0','1','12','123456789',str(s.r.randrange(10**17))]); f=s.r.choice(['0','5','25',str(s.r.randrange(10**9)),'00000001'])
            e=s.r.choice(['','e5','E-7','e+10','e308','e-320','e400','e00']); t=s.r.choice(['','-','+'])+a+('.'+f if not e or s.r.random()<.5 else '')+e
            return float(t),t
        if r<.75: v=s.r.random()<.5; return v,str(v).lower()
        d='%04d-%02d-%02d'%(s.r.choice([1,1970,2000,2024,2023,9999]),s.r.randrange(1,13),s.r.randrange(1,29)); t='%02d:%02d:%02d'%(s.r.randrange(24),s.r.randrange(60),s.r.randrange(60)); f=s.r.choice(['','.5','.123456','.120','.1234567','.123456789012'])
        if s.v11 and s.r.random()<.3: t=t[:5]; f=''
        z=s.r.choice(['Z','z','+00:00','-07:30','+23:59','-00:00']); sep=s.r.choice(['T','t',' '])
        k=s.r.randrange(4); x=[d,t+f,d+sep+t+f,d+sep+t+f+z][k]
        return ('DT',x),x
    def us(s,h):
        if s.r.random()<.2 and len(h)>1: p=s.r.randrange(1,len(h)); return h[:p]+'_'+h[p:]
        return h
    def ws(s): return s.r.choice(['','',' ','  ','\t'])
    def cm(s): return '#'+s.r.choice(['',' c%d'%s.r.randrange(1000),' "x" = [','\t é€'])
    def mlws(s):
        o=s.ws()
        while s.r.random()<.25: o+=s.r.choice(['',s.cm()])+s.nl+s.ws()
        return o
    def val(s,d):
        r=s.r.random()
        if d>3 or r<.7: return s.scalar()
        if r<.87:
            n=s.r.randrange(5); vs=[];o='['+s.mlws()
            for i in range(n):
                v,t=s.val(d+1); vs.append(v); o+=t+s.mlws()+(','+s.mlws() if i<n-1 or s.r.random()<.3 else '')
            return vs,o+']'
        t={}; n=s.r.randrange(4); W=s.mlws if s.v11 else s.ws; o='{'+W(); its=[]
        for i in range(n):
            p=s.path(1 if s.r.random()<.8 else 2)
            v,x=s.val(d+1)
            if not s.put(t,p,v): continue
            its.append(s.dotted(p)+s.ws()+'='+s.ws()+x+W())
        o+=(','+W() ).join(its)
        if s.v11 and its and s.r.random()<.3: o+=','+W()
        return Inl(t),o+'}'
    def path(s,n): return [s.name() for _ in range(n)]
    def dotted(s,p): return (s.ws()+'.'+s.ws()).join(s.key(k) for k in p)
    def put(s,t,p,v):
        for k in p[:-1]:
            if k in t:
                if type(t[k]) is not Dot: return False
            else:
                # check nothing conflicts before creating
                t[k]=Dot()
            t=t[k]
        if p[-1] in t: return False
        t[p[-1]]=v; return True
    def doc(s):
        o=[];root=Tab()
        def body(t):
            for _ in range(s.r.randrange(5)):
                if s.r.random()<.2: o.append(s.ws()+s.cm())
                if s.r.random()<.15: o.append(s.ws())
                p=s.path(s.r.choice([1,1,1,2,3])); v,x=s.val(0)
                import copy; t2=copy.deepcopy(t)
                if s.put(t2,p,v): s.put(t,p,v); o.append(s.ws()+s.dotted(p)+s.ws()+'='+s.ws()+x+s.r.choice(['','',' ',' '+s.cm()]))
        body(root)
        for _ in range(s.r.choice([0,1,2,4,7])):
            p=s.path(s.r.choice([1,1,2,3])); aot=s.r.random()<.4; t=root; ok=True; mk=[]
            import copy
            snap=copy.deepcopy(root); t=snap
            for k in p[:-1]:
                if k not in t: t[k]=Imp()
                t=t[k]
                if type(t) is AoT: t=t[-1]
                if type(t) not in(Tab,Imp,Dot): ok=False;break
            if not ok: continue
            k=p[-1]
            if aot:
                if k in t and type(t[k]) is not AoT: continue
                n=Tab(); t.setdefault(k,AoT()).append(n)
            else:
                if k in t and type(t[k]) is not Imp: continue
                n=t.get(k) or {}; n=Tab(n); t[k]=n
            root=snap
            if s.r.random()<.2: o.append(s.cm())
            o.append(s.ws()+('[[' if aot else '[')+s.ws()+s.dotted(p)+s.ws()+(']]' if aot else ']')+s.r.choice(['','',' '+s.cm()]))
            body(n)
        d=s.nl.join(o)+s.r.choice([s.nl,s.nl,''])
        return root,d
class Inl(dict): pass
class Dot(dict): pass
class Tab(dict): pass
class Imp(dict): pass
class AoT(list): pass
def ndt(x):
    x=x.replace('t','T').replace(' ','T').replace('z','+00:00').replace('Z','+00:00')
    m=re.fullmatch(r'(\d{4}-\d\d-\d\dT|)(\d\d:\d\d)(:\d\d)?(\.\d+)?([+-]\d\d:\d\d)?',x)
    if m:
        fr=((m[4] or '.')[1:]+'000000')[:6]; z=m[5] or ''
        if z=='-00:00': z='+00:00'
        return m[1]+m[2]+(m[3] or ':00')+'.'+fr+z
    return x
def norm(v):
    if isinstance(v,tuple): return ('D',ndt(v[1]))
    if isinstance(v,dict): return ('T',tuple(sorted((k,norm(x)) for k,x in v.items())))
    if isinstance(v,list): return ('A',tuple(norm(x) for x in v))
    if isinstance(v,bool): return ('b',v)
    if isinstance(v,int): return ('i',v)
    if isinstance(v,float): return ('f','nan' if v!=v else v.hex())
    if isinstance(v,str): return ('s',v)
    if isinstance(v,D.datetime):
        b=v.replace(tzinfo=None).isoformat(timespec='microseconds'); z=''
        if v.tzinfo:
            q=int(v.utcoffset().total_seconds())//60; z='%s%02d:%02d'%('-' if q<0 else '+',abs(q)//60,abs(q)%60)
        return ('D',b+z)
    if isinstance(v,D.time): return ('D',v.isoformat(timespec='microseconds'))
    if isinstance(v,D.date): return ('D',v.isoformat())
    raise Exception(type(v))
def tagd(j):
    if isinstance(j,list): return [tagd(x) for x in j]
    if set(j)=={'type','value'} and isinstance(j['value'],str):
        t,v=j['type'],j['value']
        if t=='string': return v
        if t=='integer': return int(v)
        if t=='float': return float(v)
        if t=='bool': return v=='true'
        return ('DT',v)
    return {k:tagd(x) for k,x in j.items()}
