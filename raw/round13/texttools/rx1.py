from bg import *
v=V()
for p,ss in [('a.',['aé','ab','a😀']),('(?:a.)+',['aé','aéaa','abab','aéab']),('b[^a]',['bé','bz']),('b[^a]😀',['bé😀','bz😀']),('b[^a-c]c',['béc','bzc']),('[^a]c',['éc','zc']),('.c',['éc','zc']),('é.',['éc','éé']),('[é].',['éé','é龥']),('[é]b',['éb']),('.b.',['éb龥','abé'])]:
    h,e=v.rx(p); m=lib.bg_matcher_new(h)
    print(p,e,[(s,accepts(m,s.encode()),steps(v,m,s.encode())) for s in ss])
