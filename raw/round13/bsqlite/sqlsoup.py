import random,sys
from bsqlib import *
from bsqgen import G,LITS
seed=int(sys.argv[1]); r=random.Random(seed); cnt=collections.Counter()
KW="SELECT FROM WHERE GROUP BY ORDER HAVING LIMIT OFFSET UNION ALL EXCEPT INTERSECT VALUES WITH AS ( ) , , . * + - / % || = < > <= >= <> == AND OR NOT NULL IS IN LIKE GLOB BETWEEN CASE WHEN THEN ELSE END CAST COLLATE NOCASE EXISTS JOIN LEFT ON USING OVER PARTITION ROWS RANGE GROUPS UNBOUNDED PRECEDING FOLLOWING CURRENT ROW EXCLUDE TIES FILTER WINDOW DISTINCT t1 t2 id a b c x0 1 0 -1 2.5 9223372036854775807 count sum max min row_number lag ntile nth_value abs substr printf json_each json_extract RETURNING INSERT INTO UPDATE SET DELETE ON CONFLICT DO NOTHING ; ? ?1 :a excluded new old RAISE ABORT".split(" ")+LITS
def go(st):
    try: return run_blood([(":memory:",st)],30)[0]
    except (RuntimeError,subprocess.TimeoutExpired) as e:
        if len(st)<=13:
            print("CRASH/HANG",type(e).__name__,str(e)[-250:]); [print("   ",s[1][:600]) for s in st[-1:]]; cnt["crash"]+=1; return []
        h=st[:12]; q=st[12:]; m=len(q)//2; return go(h+q[:m])+go(h+q[m:])
for k in range(60):
    g=G(random.Random(seed*1000+k)); setup=g.schema(2); setup=setup[:6]
    while len(setup)<8: setup.append("SELECT 1")
    for t in g.tables[:2]: setup+= [g.insert(t,range(1,5)), g.insert(t,range(5,9))]
    st=[("X",s) for s in setup[:12]]
    for _ in range(400):
        x=r.random()
        try: s=g.select()[0]
        except Exception: continue
        if x<.75:
            tk=s.split(" ")
            for _ in range(r.randint(1,4)):
                i=r.randrange(len(tk)); y=r.random()
                if y<.3: tk[i]=r.choice(KW)
                elif y<.5: tk.insert(i,r.choice(KW))
                elif y<.7: del tk[i]; tk=tk or ["x"]
                elif y<.85: j=r.randrange(len(tk)); tk[i],tk[j]=tk[j],tk[i]
                else: j=r.randrange(len(tk)); tk[i:i]=tk[j:j+r.randint(1,8)]
            s=" ".join(tk)
        elif x<.85: s=" ".join(r.choice(KW) for _ in range(r.randint(2,25)))
        else: s=s[:r.randrange(1,len(s)+1)]
        st.append((r.choice("QRX"),s))
    for b in go(st): cnt[b[0]]+=1
print(dict(cnt))
