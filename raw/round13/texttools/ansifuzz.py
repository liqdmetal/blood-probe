import random,sys
from tt import tt
rnd=random.Random(int(sys.argv[1]));N=int(sys.argv[2])
C1=[b'\xc2'+bytes([i]) for i in range(0x80,0xa0)]
def model(b,keep=False):
    # VT500 parser over bytes; C1 only as UTF-8 C2 80..9F. returns text kept
    o=bytearray();i=0;n=len(b);st='g';pend='N'
    def c1(i): return i+1<n and b[i]==0xc2 and 0x80<=b[i+1]<=0x9f
    while i<n:
        c=b[i]
        if st=='g':
            if c==0x1b: st='e';i+=1;continue
            if c1(i):
                k=b[i+1]-0x40;i+=2
                st={0x5b:'c',0x5d:'O',0x50:'S',0x58:'S',0x5e:'S',0x5f:'S'}.get(k,'g');continue
            o.append(c);i+=1
        elif st in('e','i','c'):
            if c in(0x18,0x1a): st='g';i+=1
            elif c==0x1b: st='e';i+=1
            elif c1(i): st='g'
            elif c<0x20 or c==0x7f:
                if c not in(0,0x7f): o.append(c)
                i+=1
            elif st=='c':
                if 0x20<=c<=0x3f:i+=1
                elif c<=0x7e: st='g';i+=1
                else: st='g'
            elif c<=0x2f: st='i';i+=1
            elif st=='e' and c in b'[]PX^_': st={0x5b:'c',0x5d:'O'}.get(c,'S');i+=1
            elif c<=0x7e: st='g';i+=1
            else: st='g'
        else:
            if c in(0x18,0x1a):st='g';i+=1
            elif c==7 and st=='O':st='g';i+=1
            elif c==0x1b:
                st='g'
                if i+1<n and b[i+1]==0x5c:i+=2
                else: st='g'
                if i<n and b[i]==0x1b: st='e';i+=1
            elif c1(i):
                st='g'
                if b[i+1]==0x9c:i+=2
            else:i+=1
    return bytes(o),{'O':'O','S':'S'}.get(st,'N')
def seq():
    r=rnd.random();P=lambda *a:rnd.choice(a)
    if r<.35:return b'\x1b['+bytes(rnd.choice(b'0123456789;:?>! ') for _ in range(P(0,1,3,8,20,36,37,38,70)))+P(b'm',b'H',b'K',b'~',b'',b'\xc3\xa9',b'\x18',b'\n',b'\x7fm')
    if r<.5:return P(b'\x1b]',b'\xc2\x9d')+P(b'0;t',b'8;;http://x',b'x'*40,'é\u0099'.encode())+P(b'\x07',b'\x1b\\',b'\xc2\x9c',b'\x18',b'\x1b[m',b'')
    if r<.6:return P(b'\x1bP',b'\x1b_',b'\x1b^',b'\x1bX',b'\xc2\x90',b'\xc2\x9f')+P(b'q',b'a\x07b',b'y'*33)+P(b'\x1b\\',b'\xc2\x9c',b'\x1a',b'')
    if r<.7:return b'\x1b'+P(b'7',b'(B',b'#8',b'c',b'  F',b'(',b'\n7',b'\x1b[1m',b'')
    if r<.8:return P(*C1)
    return P('é'.encode(),'Â£'.encode(),b'\xc2',b'\xc2\xa0',b'\n',b'\t',b'\x7f',b'\x00',b'\x18','漢'.encode(),b'\xff')
L=[];M=[]
for _ in range(N):
    b=b''.join(rnd.choice([b'a'*rnd.choice([0,1,2,5,14,15,16,30,31,32,33,63,64,130]),seq(),seq()]) for _ in range(rnd.randrange(1,7)))
    L.append(b)
R=tt(['a %s a'%(b.hex() or '')  for b in L if b]);L=[b for b in L if b]
bad=[]
for b,r in zip(L,R):
    if r=='DIED':continue
    h,p,_=r.split('|');m,mp=model(b)
    if bytes.fromhex(h).replace(b'\xef\xbf\xbd',b'\xc2')!=m or p!=mp:bad.append((b,bytes.fromhex(h),p,m,mp))
bad.sort(key=lambda x:len(x[0]))
print(len(L),'bad',len(bad))
for x in bad[:12]:print(*x)
# shift invariance
S=[]
sm=[b for b in L if len(b)<60][:300]
for b in sm:
    for k in range(0,66,rnd.choice([1,2,3])):S.append((b,k))
R=tt(['a %s a'%(b'z'*k+b).hex() for b,k in S]);base=dict((b,r) for (b,k),r in zip(S,R) if k==0);c=0
for (b,k),r in zip(S,R):
    if r.split('|')[0]!=(b'z'*k).hex()+base[b].split('|')[0] or r.split('|')[1]!=base[b].split('|')[1]:
        c+=1
        if c<5:print('SHIFT',k,b,r,base[b])
print('shift',len(S),c)
