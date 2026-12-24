import sys,random,io,collections,struct,warnings,logging,zlib,hashlib
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media');logging.disable(50)
from mkit import *
import pikepdf,pypdf,pypdfium2
R=random.Random(int(sys.argv[1]));N=int(sys.argv[2])
# raw builder with odd-but-legal syntax
def ws():return R.choice([b' ',b' ',b'\n',b'\r\n',b'\t',b' %c (x\n',b'  ',b'\x0c',b'\x00'])
def ser(o):
    if o is None:return b'null'
    if o is True:return b'true'
    if o is False:return b'false'
    if isinstance(o,bytes) and o[:1] in(b'/',b'(',b'<') or isinstance(o,bytes) and o.endswith(b' R'):return o
    if isinstance(o,int):return R.choice([b'%d'%o,b'%d'%o,b'+%d'%o if o>=0 else b'%d'%o,b'%d'%o,b'0%d'%o if o>=0 else b'%d'%o])
    if isinstance(o,float):return (b'%.2f'%o)
    if isinstance(o,list):return b'['+R.choice([b'',b' '])+ws().join(ser(x) for x in o)+R.choice([b'',ws()])+b']'
    if isinstance(o,dict):return b'<<'+R.choice([b'',b' '])+ws().join(k+(ws()) +ser(v) for k,v in o.items())+R.choice([b'',ws()])+b'>>'
    raise Exception(o)
WORD='alpha beta gamma delta Hello World 123 foo-bar x+y (paren) back\\slash'.split()
def lit(s):
    s=s.encode('latin1')
    if R.random()<.2:
        h=s.hex()
        if R.random()<.3:h=h.upper()
        if R.random()<.3:h=' '.join(h[i:i+3] for i in range(0,len(h),3))
        return b'<'+h.encode()+b'>'
    o=b''
    bal=R.random()<.5 and s.count(b'(')==s.count(b')') and s.find(b'(')<=s.find(b')')
    for c in s:
        ch=bytes([c])
        if ch in b'()' and not bal or ch==b'\\':o+=b'\\'+ch
        elif R.random()<.05:o+=b'\\%03o'%c
        elif R.random()<.02:o+=ch+b'\\\n'
        else:o+=ch
    return b'('+o+b')'
def build():
    objs={};nx=[1]
    def new(v=None):
        n=nx[0];nx[0]+=R.choice([1,1,1,2]);objs[n]=v;return n
    ref=lambda n:b'%d 0 R'%n
    cat=new();root=new();font=new({b'/Type':b'/Font',b'/Subtype':b'/Type1',b'/BaseFont':b'/Helvetica'})
    pages=[];texts=[]
    def mk(parent,depth,inh):
        kids=[];cnt=0
        for _ in range(R.randint(1,3)):
            if depth<3 and R.random()<.3:
                n=new();i=dict(inh);d={b'/Type':b'/Pages',b'/Parent':ref(parent)}
                if R.random()<.4:i['mb']=[0,0,R.randint(50,900),R.randint(50,900)];d[b'/MediaBox']=i['mb']
                if R.random()<.3:i['rot']=R.choice([0,90,180,270]);d[b'/Rotate']=i['rot']
                k,c=mk(n,depth+1,i);d[b'/Kids']=[ref(x) for x in k];d[b'/Count']=c;objs[n]=d;kids.append(n);cnt+=c
            else:
                n=new();d={b'/Type':b'/Page',b'/Parent':ref(parent)};i=dict(inh)
                if R.random()<.4:i['mb']=[0,0,R.randint(50,900),R.randint(50,900)];d[b'/MediaBox']=i['mb'] if R.random()<.8 else ref(new(i['mb']))
                if R.random()<.3:i['rot']=R.choice([0,90,180,270]);d[b'/Rotate']=i['rot']
                if R.random()<.3:i['cb']=[5,5,40,40];d[b'/CropBox']=i['cb']
                if R.random()<.5:d[b'/Resources']={b'/Font':{b'/F1':ref(font)}}
                w=[R.choice(WORD) for _ in range(R.randint(1,4))];texts.append(w)
                cs=b'BT /F1 12 Tf 20 700 Td '+b' 0 -14 Td '.join(R.choice([lit(x)+b' Tj',b'['+lit(x[:2])+b' '+lit(x[2:])+b'] TJ']) for x in w)+b' ET'
                parts=[cs]
                if R.random()<.3:
                    k=cs.find(b' Td ')+4;parts=[cs[:k],cs[k:]]
                cr=[]
                for p in parts:
                    f=R.choice([None,b'/FlateDecode',b'/FlateDecode',b'/ASCIIHexDecode',[b'/ASCIIHexDecode',b'/FlateDecode']]);dd={}
                    data=p
                    if f==b'/FlateDecode':data=zlib.compress(p)
                    if f==b'/ASCIIHexDecode':data=p.hex().encode()+b'>'
                    if isinstance(f,list):data=zlib.compress(p).hex().encode()+b'>'
                    if f:dd[b'/Filter']=f
                    cr.append(new(('S',dd,data)))
                d[b'/Contents']=ref(cr[0]) if len(cr)==1 else [ref(x) for x in cr]
                if R.random()<.2:d[b'/Annots']=[{b'/Type':b'/Annot',b'/Subtype':b'/Link',b'/Rect':[0,0,9,9],b'/Dest':[ref(pages[0][0]) if pages else ref(n),b'/Fit']}]
                objs[n]=d;kids.append(n);cnt+=1;pages.append((n,i,cs))
        return kids,cnt
    inh={'mb':[0,0,612,792],'rot':0}
    k,c=mk(root,0,inh)
    objs[root]={b'/Type':b'/Pages',b'/Kids':[ref(x) for x in k],b'/Count':c,b'/MediaBox':[0,0,612,792],b'/Resources':{b'/Font':{b'/F1':ref(font)}}}
    objs[cat]={b'/Type':b'/Catalog',b'/Pages':ref(root)}
    pre=R.choice([b'',b'',b'junk\n'])
    out=bytearray(b'%PDF-1.'+R.choice([b'4',b'5',b'7'])+b'\n%\xe2\xe3\xcf\xd3\n');off={}
    order=list(objs);R.shuffle(order)
    for n in order:
        v=objs[n];off[n]=len(out)
        out+=b'%d 0 obj'%n+R.choice([b'\n',b' ',b'\r\n'])
        if isinstance(v,tuple):
            dd=dict(v[1]);dd[b'/Length']=len(v[2]) 
            if R.random()<.15:
                ln=nx[0];nx[0]+=1;dd[b'/Length']=ref(ln);objs[ln]=len(v[2]);order.append(ln)
            out+=ser(dd)+R.choice([b'\n',b' ',b''])+b'stream'+R.choice([b'\n',b'\r\n'])+v[2]+R.choice([b'\nendstream',b'\r\nendstream',b'endstream'])
        else:out+=ser(v)
        out+=R.choice([b'\nendobj\n',b' endobj\n'])
    sz=nx[0];x=len(out);tr={b'/Size':sz,b'/Root':ref(cat)}
    out+=b'xref\n'
    if R.random()<.5:
        out+=b'0 %d\n'%sz
        for n in range(sz):out+=(b'%010d 00000 n'%off[n] if n in off else b'0000000000 65535 f')+R.choice([b' \n',b'\r\n'])
    else:
        out+=b'0 1\n0000000000 65535 f \n';ns=sorted(off);i=0
        while i<len(ns):
            j=i
            while j+1<len(ns) and ns[j+1]==ns[j]+1:j+=1
            out+=b'%d %d\n'%(ns[i],j-i+1)+b''.join(b'%010d 00000 n \n'%off[q] for q in ns[i:j+1]);i=j+1
    out+=b'trailer'+R.choice([b'\n',b' '])+ser(tr)+b'\nstartxref\n%d\n%%%%EOF'%x+R.choice([b'',b'\n',b'\r\n\r\n'])
    return bytes(out),pages,texts
def feats(b):
    p=pikepdf.open(io.BytesIO(b));o=[]
    for q in p.pages:
        c=q.obj.get('/Contents');cs=b''
        if isinstance(c,pikepdf.Array):cs=b'\n'.join(x.read_bytes() for x in c)
        elif c is not None:cs=c.read_bytes()
        res=q.resources
        o.append(([float(x) for x in q.mediabox],[float(x) for x in q.cropbox],int(q.rotation),cs.split(),sorted(res.get('/Font',{}).keys())))
    return o
cs=[]
st=collections.Counter()
while len(cs)<N:
    b,pg,tx=build();kind='classic'
    try:
        m=R.random()
        if m>.4:
            p=pikepdf.open(io.BytesIO(b));o=io.BytesIO()
            a=dict(object_stream_mode=R.choice([pikepdf.ObjectStreamMode.generate,pikepdf.ObjectStreamMode.preserve]),compress_streams=R.random()<.5,linearize=R.random()<.3)
            if R.random()<.2:a['recompress_flate']=True
            p.save(o,**a);b=o.getvalue();kind='pike%s'%a['linearize']
        if m>.75:
            w=pypdf.PdfWriter(io.BytesIO(b),incremental=True);w.pages[0].rotate(90);w.add_metadata({'/T':'x'});o=io.BytesIO();w.write(o);b=o.getvalue();kind='incr'
        f=feats(b)
    except Exception as x:
        st['gen '+repr(x)[:80]]+=1;continue
    cs.append((b,f,tx,kind))
r30=run([rec(30,c[0]) for c in cs]);r31=run([rec(31,c[0]) for c in cs]);r33=run([rec(33,c[0]) for c in cs])
sp=[]
for c in cs:
    n=len(c[1]);k=R.randrange(4)
    if k==0:s='1-%d'%n;sel=list(range(n))
    else:
        sel=[R.randrange(n) for _ in range(R.randint(1,4))];s=','.join(str(i+1) for i in sel)
        if k==2:sel=sorted(set(sel));s=','.join(str(i+1) for i in sel)
    sp.append((s,sel))
r32=run([rec(32,bytes([len(s)])+s.encode()+c[0]) for c,(s,_) in zip(cs,sp)])
sh=0
def rep(*a):
    global sh
    sh+=1
    if sh<14:print(*[str(x)[:500] for x in a])
for i,(c,a,t,q,d,(s,sel)) in enumerate(zip(cs,r30,r31,r33,r32,sp)):
    fn=lambda tag:open(f'/home/a3090/blood-r13/lanes/media/pdf_{tag}_{i}.pdf','wb').write(c[0])
    if a[0]:st['check rej']+=1;rep('CHK',i,c[3],a[1]);fn('chk') if sh<14 else 0
    elif struct.unpack('<II',a[1][:8])!=(len(c[1]),)*2 or q[1]!=struct.pack('<I',len(c[1])):st['count']+=1;rep('COUNT',i,a,q,len(c[1]))
    if t[0]:st['text rej']+=1;rep('TXT',i,c[3],t[1])
    else:
        w=t[1].decode('latin1').split();e=[x for y in c[2] for x in y]
        if w!=e:st['text diff']+=1;rep('TDIFF',i,c[3],w,e);fn('txt') if sh<14 else 0
        else:st['text ok']+=1
    if d[0]:st['split rej']+=1;rep('SPLIT',i,c[3],s,len(c[1]),d[1])
    else:
        try:
            g=feats(d[1]);e=[c[1][k] for k in sel]
            if g!=e:st['split diff']+=1;rep('SDIFF',i,c[3],s,g,e);fn('split') if sh<14 else 0
            else:st['split ok']+=1
            pypdf.PdfReader(io.BytesIO(d[1]),strict=True).pages[0]
            z=pikepdf.open(io.BytesIO(d[1])).check_pdf_syntax() if hasattr(pikepdf.Pdf,'check_pdf_syntax') else 0
            if z:st['qpdf warn']+=1;rep('QW',i,z)
        except Exception as x:st['ref cannot read '+repr(x)[:80]]+=1;rep('REFREAD',i,x)
import pickle;pickle.dump((cs,r32,r31),open("/home/a3090/blood-r13/lanes/media/pdf.pkl","wb"));print("pdf",N,dict(st))
