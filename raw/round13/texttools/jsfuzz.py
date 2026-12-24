import random,sys,json,time,os,copy
from bg import *
import jsonschema
seed,n=int(sys.argv[1]),int(sys.argv[2]); rnd=random.Random(seed); P=lambda *a:rnd.choice(a)
DIA=int(os.environ.get('DIA','2')); FEAT=os.environ.get('FEAT','all'); MAXT=float(os.environ.get('MAXT','80'))
v=V(dialect=DIA,extra=[b'":',b'{"',b'": "',b'", "',b'}}',b'10',b'tru',b'\\u00',b'a"',b', ',b'[]','é'.encode(),b'-1',b'.5'])
KEYS=['a','b','c','ab','x1','é','a b']
def sch(d):
    k=rnd.random()
    if d<=0: k=k*.55
    if k<.10:return {'type':P('string','integer','number','boolean','null')}
    if k<.22:
        s={'type':'string'}; q=rnd.random()
        if q<.4:
            a=rnd.randrange(0,4)
            if rnd.random()<.7:s['minLength']=a
            if rnd.random()<.7:s['maxLength']=a+rnd.randrange(0,4)
        elif q<.8: s['pattern']=P('^a+$','^[a-c]{2,3}$','^(ab|c)*$','a','^b','c$','^é.$','^.{1,2}$','^[^a]+$','ab|c','^\\d+$','^\\w*$','^a|b$','^$','(a|b)c','^"$','^\\\\$','^\\S+$')
        else: s['format']=P('date','ipv4','uuid','time','date-time','ipv6','email')
        if s.get('format') in('email','ipv6','date-time','time'):s.pop('format')
        return s
    if k<.42:
        s={'type':P('integer','integer','number')}; I=s['type']=='integer'
        def b(): 
            z=P(-100,-10,-1,0,1,5,9,10,99,100,rnd.randrange(-300,300)); 
            return z if I or rnd.random()<.6 else z+P(.5,.25,.1)
        if rnd.random()<.5:s[P('minimum','exclusiveMinimum')]=b()
        if rnd.random()<.5:s[P('maximum','exclusiveMaximum')]=b()
        if rnd.random()<.25:s['multipleOf']=P(2,3,5,7,10) if I else P(1,2,5,.5,.25,.1)
        return s
    if k<.50:return {'enum':[rnd.choice(VALS) for _ in range(rnd.randrange(1,4))]}
    if k<.55:return {'const':rnd.choice(VALS)}
    if k<.75:
        s={'type':'object'}; ks=rnd.sample(KEYS,rnd.randrange(0,4))
        if ks:s['properties']={x:sch(d-1) for x in ks}
        if rnd.random()<.6:s['required']=rnd.sample(ks,rnd.randrange(0,len(ks)+1))
        q=rnd.random()
        if q<.4:s['additionalProperties']=False
        elif q<.55:s['additionalProperties']=sch(d-1)
        elif q<.6:s['additionalProperties']=True
        if rnd.random()<.15:s['minProperties']=rnd.randrange(0,3)
        if rnd.random()<.15:s['maxProperties']=s.get('minProperties',0)+rnd.randrange(0,3)
        if rnd.random()<.12:s['patternProperties']={P('^a','^x','b$'):sch(d-1)}
        if rnd.random()<.08 and ks:s['dependentRequired']={ks[0]:rnd.sample(ks,rnd.randrange(1,len(ks)+1))}
        if rnd.random()<.06:s['propertyNames']={'pattern':'^[a-c]+$'}
        return s
    if k<.88:
        s={'type':'array'}
        if rnd.random()<.4:s['prefixItems']=[sch(d-1) for _ in range(rnd.randrange(1,3))]
        if rnd.random()<.75:s['items']=P(sch(d-1),sch(d-1),sch(d-1),False)
        if rnd.random()<.35:s['minItems']=rnd.randrange(0,4)
        if rnd.random()<.35:s['maxItems']=s.get('minItems',0)+rnd.randrange(0,3)
        return s
    if k<.95:return {P('anyOf','anyOf','oneOf'):[sch(d-1) for _ in range(rnd.randrange(1,4))]}
    if k<.975:
        return {'allOf':[sch(d-1) for _ in range(rnd.randrange(1,3))]}
    return {'type':rnd.sample(['string','integer','null','boolean','number','array','object'],rnd.randrange(1,4))}
VALS=['a','ab','b','',0,1,-1,10,100,1.5,True,False,None,'é','a"b','\\',[1],[],{},{'a':1},'a\nb',-0.5,'12',255,-255,99]
def inst(s,d=4):
    if s is True or not isinstance(s,dict) or d<=0:return copy.deepcopy(rnd.choice(VALS))
    if rnd.random()<.06:return copy.deepcopy(rnd.choice(VALS))
    if 'enum' in s:return copy.deepcopy(P(*s['enum']))
    if 'const' in s:return copy.deepcopy(s['const'])
    for q in('anyOf','oneOf','allOf'):
        if q in s:return inst(P(*s[q]),d-1)
    t=s.get('type'); t=P(*t) if isinstance(t,list) else t
    if t=='string':
        if 'format' in s:return {'date':P('2024-02-29','2023-02-29','2024-13-01','2024-1-01','0000-01-01','2024-04-31'),'ipv4':P('1.2.3.4','256.1.1.1','01.2.3.4','255.255.255.255','1.2.3'),'uuid':P('123e4567-e89b-12d3-a456-426614174000','123E4567-E89B-12D3-A456-426614174000','123e4567e89b12d3a456426614174000')}[s['format']]
        return ''.join(P('a','a','b','c','é','1',' ','"','\\','\n','漢','😀','a','b','ab') for _ in range(rnd.randrange(0,P(3,6))))
    if t in('integer','number'):
        c=[0,1,-1,10,rnd.randrange(-320,320),rnd.randrange(-12,12)]
        for q in('minimum','maximum','exclusiveMinimum','exclusiveMaximum'):
            if q in s:c+=[s[q],s[q]+1,s[q]-1]*2
        if 'multipleOf' in s:c+=[s['multipleOf']*rnd.randrange(-40,40)]*4
        if t=='number':c+=[x+P(.5,.25,.1,.01) for x in c]
        x=P(*c); return round(x,6) if isinstance(x,float) else x
    if t=='boolean':return P(True,False)
    if t=='null':return None
    if t=='object':
        o={}
        pr=s.get('properties',{})
        for x in pr:
            if x in s.get('required',[]) and rnd.random()<.95 or rnd.random()<.5:o[x]=inst(pr[x],d-1)
        for x in KEYS+['zz']:
            if x not in o and rnd.random()<.08:o[x]=inst(s.get('additionalProperties',True),d-1)
        return o
    if t=='array':
        m=s.get('minItems',0);k=m+P(0,0,1,2,-1); r=[]; pi=s.get('prefixItems',[])
        for i in range(max(k,0)): r.append(inst(pi[i] if i<len(pi) else s.get('items',True),d-1))
        return r
    return copy.deepcopy(rnd.choice(VALS))
def fmtok(s):return True
from fractions import Fraction as Fr
def mo(val,dB,inst,sc):
    if isinstance(inst,(int,float)) and not isinstance(inst,bool) and (Fr(repr(inst))/Fr(repr(dB))).denominator!=1: yield jsonschema.ValidationError('mo')
import regex
from setre import search
import re._parser as sp
def pt(val,p,inst,sc):
    if isinstance(inst,str) and not search(sp.parse(p),inst,False): yield jsonschema.ValidationError('pt')
Val=jsonschema.validators.extend(jsonschema.Draft202012Validator,{'multipleOf':mo,'pattern':pt})
FC=None
cnt=dict(sch=0,uns=0,inst=0,valid=0,mask=0);F={};errs={}
def fail(k,*a):
    F[k]=F.get(k,0)+1
    if F[k]<=int(os.environ.get('MF','6')):print('FAIL',k,*a,flush=True)
def sz_(s):return len(json.dumps(s))
def esc(o,mode):
    if mode==0:return json.dumps(o,ensure_ascii=False)
    if mode==1:return json.dumps(o,ensure_ascii=False,separators=(',',':'))
    if mode==2:return json.dumps(o,indent=1,ensure_ascii=False)
    return json.dumps(o)
def nodup(o):return True
T0=time.time(); BAD=[]
for it in range(n):
    if time.time()-T0>MAXT:break
    s=sch(P(0,1,1,2,3)); s2=dict(s) 
    any_order=rnd.random()<.5; fl=1|4|(8 if any_order else 0)
    js=json.dumps(s,ensure_ascii=False)
    h,e=v.js(js,fl); cnt['sch']+=1
    if not h:cnt['uns']+=1;errs.setdefault(e,[]).append(js);continue
    m=lib.bg_matcher_new(h); val=Val(s)
    seenv=0; last=None
    for _ in range(14):
        o=inst(s); ok=val.is_valid(o); mode=P(0,1,2,3); t=esc(o,mode); g=accepts(m,t.encode()); cnt['inst']+=1; cnt['valid']+=ok
        if g not in(0,1):fail('err',js,t,g);continue
        if g and not ok:BAD.append(('unsound',js,t,fl));
        if ok and not g:
            BAD.append(('narrow_o' if any_order else 'narrow',js,t,fl))
        last=t
        g2=steps(v,m,t.encode())
        if g2!=g:fail('stepwise',js,t,g,g2)
    if rnd.random()<.25:
        lib.bg_matcher_reset(m)
        for x in last.encode()[:20]:
            mk=mask(v,m);pr={i for i in range(len(v.toks)) if lib.bg_matcher_probe_token(m,i)==1};cnt['mask']+=1
            if mk!=pr:fail('mask',js,last,x,(sorted(mk-pr)[:5],sorted(pr-mk)[:5]) if type(mk) is set else mk);break
            if lib.bg_matcher_accept_token(m,x)!=1:break
    lib.bg_matcher_free(m);lib.bg_grammar_free(h)
BAD=[b for b in BAD if os.environ.get('NOF') is None or 'format' not in b[1]]
BAD.sort(key=lambda z:(len(z[1])+len(z[2])))
pk={}
for b in BAD:
    pk[b[0]]=pk.get(b[0],0)+1
    if pk[b[0]]<=int(os.environ.get('MB','14')):print(*b)
print(cnt,F,pk)
for k,x in errs.items():
    x.sort(key=len);print('compile err',k,len(x),x[:int(os.environ.get('ME','8'))])
