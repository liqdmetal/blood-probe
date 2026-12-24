from tl import *
Q=[]
for p in ['\\xff','\\xff+','\\xff*a','\\xff{2}','\\xffa','a\\xff','(\\xff)+','a\\xff+','a+\\xff','[\\xfe\\xff]+','[\\x80-\\xff]+','a*\\xff','\\xffb*','\\xff|q','(?-u:\\xff+)','(?-u:\\xff)','(?-u:a+\\xff)','(?-u)a+\\xff']:
    for fl in (0,1,4,5):
        for b in (b'a\xffb',b'a\xff\xffb'):Q.append((p,fl,b))
for (p,fl,b),x in zip(Q,run(['re %d %s - %s'%(fl,h(p),h(b)) for p,fl,b in Q],exe='pr_tp')):print('%-14s fl=%d %-14r %s'%(p,fl,b,x[:110]))
