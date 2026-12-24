import re,sys,os,random
from h import *
import xml.parsers.expat as X
from lxml import etree
root=B+'corpus/xmlconf/'
cs=[]
for f in [root+'xmltest/xmltest.xml',root+'sun/sun-valid.xml',root+'sun/sun-invalid.xml',root+'sun/sun-not-wf.xml',root+'oasis/oasis.xml',root+'ibm/ibm_oasis_valid.xml',root+'ibm/ibm_oasis_invalid.xml',root+'ibm/ibm_oasis_not-wf.xml',root+'eduni/errata-2e/errata2e.xml',root+'eduni/errata-3e/errata3e.xml',root+'eduni/errata-4e/errata4e.xml',root+'eduni/namespaces/1.0/rmt-ns10.xml']:
    s=open(f,encoding='latin1').read()
    s=re.sub(r'<!--.*?-->','',s,flags=re.S)
    for t in re.findall(r'<TEST\b([^>]*)>',s):
        a=dict(re.findall(r'([\w:]+)\s*=\s*"([^"]*)"',t)); 
        if 'URI' not in a: a.update(dict(re.findall(r"([\w:]+)\s*=\s*'([^']*)'",t)))
        p=os.path.dirname(f)+'/'+a.get('URI','?')
        if os.path.exists(p): cs.append((p,a.get('TYPE'),a.get('EDITION'),open(p,'rb').read()))
print(len(cs))
def dec(b):
    if b[:3]==b'\xef\xbb\xbf': return b[3:]
    if b[:2] in(b'\xff\xfe',b'\xfe\xff'): return b.decode('utf-16').encode()
    m=re.match(rb'<\?xml[^>]*encoding\s*=\s*["\']([^"\']+)',b)
    if m and m[1].lower() not in(b'utf-8',b'us-ascii'):
        try: return b.decode(m[1].decode()).encode()
        except Exception: return None
    return b
def expat(b):
    ev=[]
    p=X.ParserCreate('utf-8'); p.ordered_attributes=True; p.buffer_text=True
    def tx(d):
        if ev and ev[-1][0]=='T': ev[-1]=('T',ev[-1][1]+d)
        else: ev.append(('T',d))
    p.StartElementHandler=lambda n,a:ev.append(('S',n,tuple(zip(a[::2],a[1::2]))))
    p.EndElementHandler=lambda n:ev.append(('E',n))
    p.CommentHandler=lambda d:ev.append(('C',d)); p.ProcessingInstructionHandler=lambda t,d:ev.append(('P',t,d))
    p.CharacterDataHandler=tx
    dt=[0]
    def a(*x): dt[0]=1
    def z(): dt[0]=0
    try: p.Parse(b,True)
    except X.ExpatError as e: return None,str(e)
    return ev,''
def nl(s): return s.replace('\r\n','\n').replace('\r','\n')
def blood(o):
    ev=[]
    L=o.decode().split('\n')
    if L[-1].startswith('ERR'): return None,L[-1]
    d=0
    for l in L[:-1]:
        k,n,*r=l.split(' '); k=k.split('.')[-1]; n=bytes.fromhex(n).decode()
        h=lambda x:bytes.fromhex(x).decode()
        if k in('StartTag','EmptyTag'):
            ev.append(('S',n,tuple((h(x.split('=')[0]),h(x.split('=')[1])) for x in r))); d+=1
            if k=='EmptyTag': ev.append(('E',n)); d-=1
        elif k=='EndTag': ev.append(('E',n)); d-=1
        elif k=='Comment': ev.append(('C',nl(h(r[0]))))
        elif k=='Pi':
            if n!='xml': ev.append(('P',n,nl(h(r[0])).lstrip(' \t\n')))
        elif k in('Text','Cdata'):
            t=nl(h(r[0]))
            if d>0 and t:
                if ev and ev[-1][0]=='T': ev[-1]=('T',ev[-1][1]+t)
                else: ev.append(('T',t))
        elif k=='Declaration': ev.append(('D',))
    return ev,''
if __name__=='__main__':
    C=[(p,t,e,dec(b)) for p,t,e,b in cs]; C=[c for c in C if c[3] is not None]
    out=run([('xs',100000,c[3]) for c in C]); o1=run([('xs',1,c[3]) for c in C])
    print('chunk diff',[c[0][len(root):] for c,a,b in zip(C,out,o1) if a!=b][:10])
    n={}
    for (p,t,e,b),o in zip(C,out):
        ev,err=blood(o); k=(t,'acc' if ev is not None else 'rej'); n[k]=n.get(k,0)+1
        x,xe=expat(b)
        if t in('valid','invalid') and ev is None: print('REJ',p[len(root):],err, xe, b[:0])
        if x is not None and ev is not None and b'<!DOCTYPE' not in b:
            x=[q for q in x]; 
            if [q for q in ev if q!=('D',)]!=x: print('DIFF',p[len(root):],b[:200],ev[:5],x[:5])
        if t=='not-wf' and ev is not None and b'<!DOCTYPE' not in b: 0 and print('ACC',p[len(root):],xe,repr(b[:120]))
    print(n)
