from lib import *
import json,glob,os
n=b=big=0;fl=[]
for f in sorted(glob.glob('corpus/hpack-test-case-master/*/story_*.json')):
    j=json.load(open(f)); 
    if not all('wire' in c for c in j['cases']): continue
    sizes=[c.get('header_table_size') for c in j['cases']]
    if any(s and s>4096 for s in sizes): big+=1; continue
    want=''.join('OK'+''.join(' '+H(k)+':'+H(v) for h in c['headers'] for k,v in h.items())+';' for c in j['cases'])
    o=run(['HP\t'+'\t'.join(c['wire'] for c in j['cases'])])[0].replace('!',''); n+=1; b+=len(j['cases'])
    if o!=want: fl.append((f,o[:80]))
print('stories',n,'blocks',b,'skipped big table',big,'bad',len(fl),fl[:10])
# RFC 7541 appendix C.3-C.6 (4096 table; C.5/C.6 use a 256-byte table)
C3=['828684410f7777772e6578616d706c652e636f6d','828684be58086e6f2d6361636865','828785bf400a637573746f6d2d6b65790c637573746f6d2d76616c7565']
C4=['828684418cf1e3c2e5f23a6ba0ab90f4ff','828684be5886a8eb10649cbf','828785bf408825a849e95ba97d7f8925a849e95bb8e8b4bf']
C5=['4803333032580770726976617465611d4d6f6e2c203231204f637420323031332032303a31333a323120474d546e1768747470733a2f2f7777772e6578616d706c652e636f6d','4803333037c1c0bf','88c1611d4d6f6e2c203231204f637420323031332032303a31333a323220474d54c05a04677a69707738666f6f3d4153444a4b48514b425a584f5157454f50495541585157454f49553b206d61782d6167653d333630303b2076657273696f6e3d31']
C6=['488264025885aec3771a4b6196d07abe941054d444a8200595040b8166e082a62d1bff6e919d29ad171863c78f0b97c8e9ae82ae43d3','4883640effc1c0bf','88c16196d07abe941054d444a8200595040b8166e084a62d1bffc05a839bd9ab77ad94e7821dd7f2e6c7b335dfdfcd5b3960d5af27087f3672c1ab270fb5291f9587316065c003ed4ee5b1063d5007']
import hpack
for nm,c,sz in(('C3',C3,4096),('C4',C4,4096),('C5',C5,256),('C6',C6,256)):
    c=list(c)
    if sz==256: c[0]='3fe101'+c[0]
    d=hpack.Decoder(); w=''.join('OK'+''.join(' '+H(k)+':'+H(v) for k,v in d.decode(bytes.fromhex(x),raw=True))+';' for x in c)
    o=run(['HP\t'+'\t'.join(c)])[0]; print(nm,o==w, '' if o==w else (o,w))
