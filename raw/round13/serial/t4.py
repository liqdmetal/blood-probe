from h import *
for c in ['- &a old\n- &a\n  *a : v\n','&a\n*a : v\n','&a\n[*a] : v\n','- &a old\n- &a\n  [*a] : v\n','- &a old\n- &a\n  k: *a\n','&a\n? [*a]\n: v\n','&a {[*a] : v}','&a [[*a] : v]','[ &a x, &a [*a] : v]','&a\n{x: *a} : v\n','- &a old\n- ? &a\n    [*a] : v\n','- &a old\n- &a\n  &k [*a] : v\n','- !t &a\n  [*a] : v\n','[&a old, [&k [*k]: v]]']:
    print(repr(c)); print('   ',run([('qr',0,c.encode())])[0]); print('   ',run([('yd',0,c.encode())])[0])
