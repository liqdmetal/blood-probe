from h import *
for c in ['!t[a]','&a[a]','[!t[a]]','[&a{b: c}]','{!t{} : a}','!<x>[a]','!<x>"a"','[!<x>"a"]','!<x>&a b','!<x>!<y> b','[!t, &a]','{!t, &a : !t}','!t','&a','&a\n','- !t\n- &a','!t [a]','&a\n&b [x]\n','&a\n&b [x,\n y] : v\n','- &a\n  &b {*a : *b} : v\n','&a\n&b [*a] # c\n','&a\n  &b [*a]: 1\n  k: 2\n','- - &x\n    &b [*x]: 1\n']:
    print(repr(c),run([('qr',0,c.encode())])[0])
