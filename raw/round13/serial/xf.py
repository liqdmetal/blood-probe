from xs import *
import sys
random.seed(int(sys.argv[1])); N=int(sys.argv[2])
base=[dec(b) for p,t,e,b in cs if len(b)<600 and b'<!DOCTYPE' not in b]; base=[b for b in base if b]+[b"<a x='1' y:z=\"2&lt;\">t&amp;<b/><![CDATA[x<]]>&#x41;<!--c--><?p q?></a>",'<é ü="ж">😀</é>'.encode()]
fr=[b'<',b'>',b'</',b'/>',b'"',b"'",b'=',b' ',b'\n',b'\t',b'&',b';',b'&lt;',b'&#65;',b'&#x1F600;',b'&#0;',b'&#xD800;',b'&#1114111;',b'&#1114112;',b'&#00065;',b'<!--',b'-->',b'--',b'-',b'<![CDATA[',b']]>',b']]',b']',b'<?',b'?>',b'?',b'a',b':',b'.',b'0',b'<a>',b'</a>',b'<b/>',b'<b x="1"/>','é'.encode(),b'\xc2\xb7',b'\xe2\x80\xa8',b'\xef\xbf\xbe',b'\x01',b'\x7f',b'\xff',b'\r',b'\r\n',b' x="1"',b"xmlns",b'\xc2\x85',b'&#X41;',b'&quot;',b'&apos;',b'&gt;',b'&unk;']
def mut(b):
    for _ in range(random.randint(1,3)):
        i=random.randint(0,len(b)); k=random.random()
        if k<.65: b=b[:i]+random.choice(fr)+b[i:]
        elif k<.9: b=b[:i]+b[i+random.randint(1,4):]
        else: b=b[:i]+b[i:i+10]+b[i:]
    return b
C=[mut(random.choice(base)) for _ in range(N)]
out=run([('xs',100000,c) for c in C]); o1=run([('xs',1,c) for c in C]); o3=run([('xs',random.randint(2,9),c) for c in C])
wf=bad=cd=0; acc={}
for b,o,p,q in zip(C,out,o1,o3):
    if p!=o or q!=o: cd+=1; cd<5 and print('CHUNK',b[:200],o[-200:],p[-200:])
    ev,err=blood(o); x,xe=expat(b)
    if x is not None:
        wf+=1
        if ev is None or [e for e in ev]!=x:
            # attribute whitespace / pi tolerance
            f=lambda L:[('S',e[1],tuple((k,re.sub('[\t\r\n]',' ',v.replace('\r\n','\n'))) for k,v in e[2])) if e[0]=='S' else e for e in L]
            if ev is None or f(ev)!=f(x): bad+=1; bad<12 and print('DIFF',b[:300],ev and ev[:8],err,x[:8])
    elif ev is not None:
        k=xe.split(':')[0]
        acc[k]=acc.get(k,0)+1
        if 'invalid token' in xe and not re.search(rb'&(?!(#\d+|#x[0-9a-fA-F]+|[A-Za-z_:][\w:.-]*);)',b) and not re.search(rb'<\?[Xx][Mm][Ll]',b) and acc.get('p',0)<15:
            # must be tag-level?
            acc['p']=acc.get('p',0)+1; print('ACC',b[:250],xe)
print(N,'wf',wf,'bad',bad,'chunk',cd,acc)
# escape round trip
S=[''.join(random.choice(['a','<','>','&','"',"'",'\r','\n','\t',']]>','é','😀','\x00','\x1f','\x7f','\ufffe','\uffff','\ufffd','\x85','\ue000',' '*9]) for _ in range(random.randint(0,12))) for _ in range(6000)]
bad=0
for m,w in(('xt','<a>%s</a>'),('xa','<a b="%s"/>')):
    for s,o in zip(S,run([(m,0,s.encode()) for s in S])):
        want=re.sub('[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]','',s)
        try: e=etree.fromstring((w%o.decode()).encode()); got=(e.text if m=='xt' else e.get('b')) or ''
        except Exception as ex: got=repr(ex)
        if got!=want: bad+=1; bad<5 and print(m,repr(s),o,repr(got))
print('escape',len(S)*2,bad)
