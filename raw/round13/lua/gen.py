# random whole-program differential fuzzer: gen.py seed count
import random,sys,re
import dl
from dl import *
R=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
NUMS=['0','1','2','3','7','10','0.5','1.5','2.25','1e3','1e15','123456789','0x1F','.25','3.','100','255','1e-3','2^31','1e300','5e-324','4294967296']
STRS=['""','"a"','"abc"','"10"','"0x10"','" 5 "','"3.5"','"-2"','"1e2"','"hello world"',"'q\\'x'",'"\\65\\0b"','[[long]]','[==[a]]b]==]','"5x"','"\\n"']
class G:
    def __init__(s): s.n=0; s.depth=0; s.lines=[]; s.scopes=[[]]; s.infn=[]; s.loop=0; s.budget=R.randint(8,30)
    def new(s,ty):
        s.n+=1; nm=R.choice(['x','y','v','acc'])+str(s.n if R.random()<.8 else R.randint(1,max(1,s.n))); return nm
    def decl(s,nm,ty):
        s.scopes[-1].append((nm,ty))
    def vars(s,ty):
        seen={}
        for sc in s.scopes:
            for nm,t in sc: seen[nm]=t
        return [k for k,t in seen.items() if t==ty]
    def e(s,ty,d=0):
        r=R.random()
        if ty=='any': ty=R.choice(['num','str','bool','num','str','nil'])
        if ty=='nil': return 'nil'
        vs=s.vars(ty)
        if d>3 or r<.25:
            if vs and R.random()<.7: return R.choice(vs)
            return {'num':lambda:R.choice(NUMS),'str':lambda:R.choice(STRS),'bool':lambda:R.choice(['true','false']),'arr':lambda:'{%s}'%','.join(s.e('num',4) for _ in range(R.randint(0,4))),'obj':lambda:'mk(%s)'%s.e('num',4),'fn':lambda:'function(...) return ... end'}[ty]()
        if ty=='num':
            k=R.randint(0,13)
            if k<=5: return '%s%s%s'%(s.p(s.mix(d+1)),R.choice([' + ',' - ',' * ',' / ',' % ','^']),s.p(s.mix(d+1)))
            if k==6: return '- '+s.p(s.mix(d+1))
            if k==7: return '#'+s.p2(s.e(R.choice(['str','arr']),d+1))
            if k==8: return '(%s and %s or %s)'%(s.e('bool',d+1),s.e('num',d+1),s.e('num',d+1))
            if k==9: return 'math.%s(%s)'%(R.choice(['floor','ceil','abs','sqrt']),s.mix(d+1))
            if k==10: return 'math.%s(%s,%s)'%(R.choice(['max','min','fmod']),s.mix(d+1),s.mix(d+1))
            if k==11: return 'select("#",%s)'%','.join(s.e('any',d+1) for _ in range(R.randint(1,4)))
            if k==12: return '(tonumber(%s) or -1)'%s.e('str',d+1)
            return '%s.v'%s.p2(s.e('obj',d+1))
        if ty=='str':
            k=R.randint(0,7)
            if k<=3: return '%s .. %s'%(s.p(s.mix2(d+1)),s.p(s.mix2(d+1)))
            if k==4: return 'tostring(%s)'%s.e(R.choice(['num','bool','str']),d+1)
            if k==5: return '%s:sub(%d,%d)'%(s.p2(s.e('str',d+1)),R.randint(-4,4),R.randint(-4,6))
            if k==6: return 'type(%s)'%s.e('any',d+1)
            return '(%s or %s)'%(s.e(R.choice(['str','bool']),d+1)+'' if False else s.e('str',d+1),s.e('str',d+1))
        if ty=='bool':
            k=R.randint(0,6)
            if k==0: return 'not '+s.p(s.e('any',d+1))
            if k==1: return '%s %s %s'%(s.p(s.e('num',d+1)),R.choice(['<','<=','>','>=','==','~=']),s.p(s.e('num',d+1)))
            if k==2: return '%s %s %s'%(s.p(s.e('str',d+1)),R.choice(['<','<=','>','>=','==','~=']),s.p(s.e('str',d+1)))
            if k==3: return '%s %s %s'%(s.p(s.e('any',d+1)),R.choice(['==','~=']),s.p(s.e('any',d+1)))
            if k==4: return '%s %s %s'%(s.e('bool',d+1),R.choice(['and','or']),s.e('bool',d+1))
            if k==5: return '%s %s %s'%(s.p2(s.e('obj',d+1)),R.choice(['<','<=','>','>=','==','~=']),s.p2(s.e('obj',d+1)))
            return s.e('num',d+1)+' '+R.choice(['<','>'])+' '+s.e('str',d+1) if R.random()<.1 else 'true'
        if ty=='obj':
            if R.random()<.6: return '(%s %s %s)'%(s.p2(s.e('obj',d+1)),R.choice(['+','-','*','/','%','^','..']),s.p2(s.e(R.choice(['obj','num','str']),d+1)))
            if R.random()<.3: return '(-%s)'%s.p2(s.e('obj',d+1))
            return 'mk(%s)'%s.e('num',d+1)
        if ty=='arr': return '{%s}'%','.join(s.e('num',d+1) for _ in range(R.randint(0,5)))
        if ty=='fn': return s.func()
    def mix(s,d): return s.e('num' if R.random()<.88 else ('str' if R.random()<.9 else 'any'),d)
    def mix2(s,d): return s.e(R.choice(['str','str','num']) if R.random()<.97 else 'any',d)
    def p(s,x): return x if R.random()<.45 else '(%s)'%x
    def p2(s,x): return x if re.fullmatch(r'[a-z]+\d+',x) else '(%s)'%x
    def func(s):
        np=R.randint(0,3); va=R.random()<.5
        s.scopes.append([]); ps=[]
        for i in range(np):
            nm=s.new('any'); ps.append(nm); s.decl(nm,R.choice(['num','str']))
        if va: ps.append('...')
        sl=s.lines; s.lines=[]; ol=s.loop; s.loop=0; s.infn.append(va)
        s.block(R.randint(0,3))
        if R.random()<.85:
            rs=[s.e('any',2) for _ in range(R.randint(0,3))]
            if va and R.random()<.5: rs.append(R.choice(['...','(...)','select("#",...)','select(2,...)','unpack({...},1,2)']))
            s.lines.append('return '+', '.join(rs))
        body=' '.join(s.lines); s.lines=sl; s.loop=ol; s.infn.pop(); s.scopes.pop()
        return 'function(%s) %s end'%(', '.join(ps),body)
    def args(s):
        a=[s.e('any',2) for _ in range(R.randint(0,4))]
        fs=s.vars('fn')
        if fs and R.random()<.25: a.append('%s(%s)'%(R.choice(fs),s.e('any',3)))
        if s.infn and s.infn[-1] and R.random()<.2: a.append('...')
        return ', '.join(a)
    def block(s,k):
        for _ in range(k): s.stmt()
    def sub(s,k,pre=()):
        s.scopes.append(list(pre)); sl=s.lines; s.lines=[]; s.block(k); b='\n'.join(s.lines); s.lines=sl; s.scopes.pop(); return b
    def stmt(s):
        s.budget-=1
        if s.budget<0: s.lines.append('S(%s)'%s.e('any',3)); return
        k=R.randint(0,23); L=s.lines
        if k<=3:
            ty=R.choice(['num','num','str','bool','arr','fn','obj','fn'])
            ex=s.e(ty,0 if ty!='fn' else 0)
            if ty=='fn' and not ex.startswith('function'): ex=s.func()
            nm=s.new(ty); L.append('local %s = %s'%(nm,ex)); s.decl(nm,ty)
        elif k==4:
            nm=s.new('fn'); s.scopes.append([]); s.scopes.pop()
            f=s.func(); L.append('local function %s%s'%(nm,f[8:])); s.decl(nm,'fn')
        elif k<=7: L.append('S(%s)'%s.args())
        elif k==8 or k==9:
            ty=R.choice(['num','str','bool']); vs=s.vars(ty)
            if len(vs)>1 and R.random()<.5:
                a=R.sample(vs,2); L.append('%s, %s = %s, %s'%(a[0],a[1],s.e(ty,2),s.e(ty,2)))
            elif vs: L.append('%s = %s'%(R.choice(vs),s.e(ty,1)))
        elif k==10 or k==11:
            fs=s.vars('fn')
            if fs:
                f=R.choice(fs); r=R.random()
                if r<.4: L.append('S(P2(%s, %s))'%(f,s.args() or 'nil'))
                elif r<.7:
                    a,b=s.new('any'),s.new('any'); L.append('local %s, %s = %s(%s) S(%s, %s)'%(a,b,f,s.args(),a,b)); s.decl(a,'any_');s.decl(b,'any_')
                elif r<.85: L.append('S((%s(%s)))'%(f,s.args()))
                else: L.append('S(#{%s(%s), (%s(%s))})'%(f,s.args(),f,s.args()) if False else '%s(%s)'%(f,s.args()))
        elif k==12: L.append('if %s then\n%s\nelseif %s then\n%s\nelse\n%s\nend'%(s.e('bool',1),s.sub(R.randint(0,2)),s.e('bool',2),s.sub(1),s.sub(R.randint(0,2))))
        elif k==13:
            nm=s.new('num'); s.loop+=1
            b=s.sub(R.randint(1,3),[(nm,'num')]); s.loop-=1
            L.append('for %s = %s, %s, %s do\n%s\nend'%(nm,R.choice(['1','3','-1','0.5','"2"']),R.choice(['3','5','1','2.5','"4"','-2']),R.choice(['1','2','-1','0.5','-0.75']),b))
        elif k==14:
            a,b=s.new('num'),s.new('num'); s.loop+=1
            bd=s.sub(R.randint(1,2),[(a,'num'),(b,'num')] if a!=b else [(a,'num')]); s.loop-=1
            L.append('for %s, %s in ipairs(%s) do\n%s\nend'%(a,b,s.p2(s.e('arr',2)),bd))
        elif k==15:
            c='c%d'%s.n; s.n+=1; s.loop+=1
            v=s.new('num')
            bd=s.sub(R.randint(1,3),[(v,'num')]); s.loop-=1
            if R.random()<.5: L.append('local %s = 0 while %s < %d do %s = %s + 1 local %s = %s\n%s\nend'%(c,c,R.randint(1,4),c,c,v,c,bd))
            else: L.append('local %s = 0 repeat %s = %s + 1 local %s = %s * 2\n%s\nuntil %s >= %d or %s > 50'%(c,c,c,v,c,bd if 'break' not in bd else 'S(1)',c,R.randint(1,4),v))
        elif k==16:
            if s.loop: L.append('if %s then break end'%s.e('bool',2))
        elif k==17:
            L.append('do\n%s\nend'%s.sub(R.randint(1,3)))
        elif k==18:
            vs=s.vars('arr')
            if vs:
                a=R.choice(vs); L.append(R.choice(['table.insert(%s, %s)'%(a,s.e('num',2)),'table.insert(%s, 1, %s)'%(a,s.e('num',2)),'S(table.remove(%s))'%a,'S(table.remove(%s, 1))'%a if 0 else 'S(#%s, table.concat(%s, "|"))'%(a,a),'%s[#%s+1] = %s'%(a,a,s.e('num',2)),'S(unpack(%s))'%a,'S(pcall(table.sort,%s))'%a if 0 else 'S(%s[%s])'%(a,s.e('num',3))]))
        elif k==19:
            L.append('P(function() %s end)'%('return '+s.e(R.choice(['num','str','bool']),0)))
        elif k==20: L.append('S(pcall(error, %s, 0))'%s.e(R.choice(['num','str','bool']),2))
        elif k==21:
            v=s.vars('num')
            if v:
                c=s.new('fn'); x=R.choice(v); L.append('local %s = function() %s = %s + 1 return %s end S(%s()) S(%s(), %s)'%(c,x,x,x,c,c,x)); s.decl(c,'fn')
        elif k==22:
            g='G%d'%R.randint(1,3); L.append('%s = %s S(%s)'%(g,s.e('any',2),g))
        elif k==23:
            L.append('T.a, T[K(%s)], T.b = %s, %s\nS(T.a, T.b)'%(s.e('num',3),s.e('any',3),s.args() or '1'))
PRE='''local T = setmetatable({}, {__index=function(t,k) return type(k) end, __newindex=function(t,k,v) S("ni",k,v) if k==k and k~=nil then rawset(t,k,v) end end})
local function K(x) if x~=x then return 1 end return x end local mt = {} local function mk(v) return setmetatable({v=v}, mt) end
local function val(o) if type(o)=="table" then return o.v end return o end
for _,op in ipairs{"add","sub","mul","div","mod","pow","concat"} do mt["__"..op]=function(a,b) S(op,val(a),val(b)) return mk(tostring(val(a))..op) end end
mt.__unm=function(a,b) S("unm",rawequal(a,b)) return mk(1) end mt.__eq=function(a,b) S("eq") return tostring(a.v)==tostring(b.v) end
mt.__lt=function(a,b) S("lt",a.v,b.v) return tostring(a.v)<tostring(b.v) end if select("#",...)==0 and %s then mt.__le=function(a,b) S("le") return 1 end end
mt.__call=function(self,...) return self.v,... end mt.__len=function() return 99 end
local function P2(f,...) local function g(ok,...) if ok then return ok,... end return ok,type((...)) end return g(pcall(f,...)) end
'''
cases=[]
for _ in range(N):
    g=G(); g.scopes=[[('G1','any_')]]; g.block(R.randint(4,14)); cases.append(PRE.replace('%s',R.choice(['true','false']))+'\n'.join(g.lines))
Z=re.compile(rb'(?<![\w.])-0(?![\w.x])')
on=dl.norm
dl.norm=lambda x: Z.sub(b'0',on(x)).replace(b'\\045nan',b'nan')
bad=0
ok=0
for i in range(0,len(cases),500):
    ch=[dl.PRE+c for c in cases[i:i+500]]
    B=blood(ch);Rf=ref(ch)
    for c,b,r in zip(cases[i:i+500],B,Rf):
        ok+= b.rstrip().endswith(b'@OK')
        if dl.norm(b)!=dl.norm(r):
            bad+=1
            if bad<=4:
                pre=dl.PRE+PRE.split('\n%')[0]
                full=dl.PRE+c; m=dl.ddmin(c,lambda t: dl.differs(dl.PRE+t))
                print('=== fail',bad); print(m[-900:]); print(' B',blood([dl.PRE+m])[0][-300:]); print(' R',ref([dl.PRE+m])[0][-300:])
print('programs',N,'ran-to-OK',ok,'diffs',bad)
