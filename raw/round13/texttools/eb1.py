from bg import *
for d in (0,2):
    v=V(dialect=d)
    for g,s in [('root ::= ("a"?)*','aa'),('root ::= ([a-c]?)*','aa'),('root ::= ([a-c]*)*','aa'),('root ::= ("a"*)*','aa'),('root ::= ("a"*)+','aa'),('root ::= ([a-c]?)+','aa'),('root ::= ([a-c]?){2,}','aa'),('root ::= ([a-c]?){2,3}','aa'),('root ::= ("a" | "")*','aa'),('root ::= r*\nr ::= "a"? "b"?','ab'),('root ::= r*\nr ::= [a-c]*','ab'),('root ::= r*\nr ::= ("a" | "b")?','ab'),('root ::= (" "? "a"?)* "x"','a ax'),('root ::= ([a-z]* ","?)* "."','ab,c.')]:
        h,e=v.eb(g); m=lib.bg_matcher_new(h) if h else 0
        print(d,repr(g),s,'compile',e,'matcher',bool(m),'accept',accepts(m,s.encode()) if m else None,'mask0',(lib.bg_matcher_reset(m),len(mask(v,m)) if type(mask(v,m)) is set else mask(v,m)) if m else None)
    for g,s in [('([a-c]?)*','aa'),('(a*)*','aa'),('(a?b?)+','ab')]:
        h,e=v.rx(g); m=lib.bg_matcher_new(h); print(d,'regex',g,accepts(m,s.encode()))
