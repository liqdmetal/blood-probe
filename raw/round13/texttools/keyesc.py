from bg import *
for d in (0,1,2):
    v=V(dialect=d)
    for sch,ii in [('{"type":"object","properties":{"é":{"type":"integer"}}}',['{"é":1}','{"é":"x"}','{"\\u00e9":1}','{"\\u00e9":"x"}']),('{"type":"object","properties":{"a":{"type":"integer"}}}',['{"a":"x"}','{"\\u0061":"x"}','{"\\u0061":1}','{"b":"x"}']),('{"type":"object","properties":{"/":{"type":"integer"}}}',['{"/":"x"}','{"\\/":"x"}']),('{"type":"object","properties":{"a":{"type":"integer"}},"additionalProperties":{"type":"string"},"required":["a"]}',['{"a":1,"\\u0061":"x"}'])]:
        for fl in (0,1):
            h,e=v.js(sch,fl); m=lib.bg_matcher_new(h) if h else 0
            print(d,fl,sch,e,[(i,accepts(m,i.encode())) for i in ii] if m else None)
