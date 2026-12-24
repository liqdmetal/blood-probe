import random
LITS=["NULL","0","1","2","-1","3","10","9223372036854775807","-9223372036854775808","4611686018427387904","9007199254740993","1.0","0.5","-2.5","1e3","1e18","9223372036854775808.0","-0.0","''","'1'","'1.0'","' 1'","'1 '","'abc'","'ABC'","'aBc '","'abc '","'b'","'a'","'0x10'","'1e1'","'3xyz'","'%b%'","'a_c'","x''","x'31'","x'616263'","x'00ff'","'é'","'É'","'10'","'9'","TRUE","FALSE"]
TYPES=["INTEGER","INT","TEXT","REAL","NUMERIC","BLOB","","VARCHAR(10)","DOUBLE","DECIMAL(5,2)","BOOLEAN"]
COLL=["","",""," COLLATE NOCASE"," COLLATE RTRIM"," COLLATE BINARY"]
class T:
    def __init__(s,name,cols): s.name=name;s.cols=cols
class G:
    def __init__(s,r): s.r=r; s.tables=[]; s.views=[]
    def c(s,l): return s.r.choice(l)
    def p(s,x): return s.r.random()<x
    def lit(s): return s.c(LITS) if s.p(.8) else str(s.r.randint(-5,12))
    def schema(s, nt=3, extras=True):
        out=[]
        for i in range(nt):
            nm='t%d'%(i+1)
            strict=extras and s.p(.12)
            cols=[]; defs=[]
            mode=s.r.random()
            wr=False
            if mode<.5: defs.append('id INTEGER PRIMARY KEY')
            elif mode<.65: defs.append('id INT PRIMARY KEY');
            elif mode<.8: defs.append('id INT NOT NULL'); wr=False
            else: defs.append('id INT PRIMARY KEY' + s.c([' ',' DESC'])); wr=True
            if strict: defs[0]=defs[0]
            for cn in ['a','b','c','d'][:s.r.randint(2,4)]:
                ty=s.c(["INT","TEXT","REAL","BLOB","ANY"]) if strict else s.c(TYPES)
                d=cn+' '+ty+s.c(COLL)
                if s.p(.1): d+=' DEFAULT '+s.c(["5","'x'","NULL","(1+1)","-3.5"])
                cols.append(cn); defs.append(d)
            if extras and s.p(.25):
                g=T(nm,cols[:]);
                defs.append('g %s AS (%s) %s'%(s.c(["","INT","TEXT","REAL"]),s.expr([(cn,) for cn in cols],2,det=True,sub=False),s.c(["STORED","VIRTUAL"])))
                cols.append('g')
            if s.p(.15): defs.append('UNIQUE(%s)'%','.join(['id',s.c(cols)]))
            opts=[]
            if wr: opts.append('WITHOUT ROWID')
            if strict: opts.append('STRICT')
            out.append('CREATE TABLE %s(%s)%s'%(nm,', '.join(defs),' '+', '.join(opts) if opts else ''))
            s.tables.append(T(nm,cols))
        for i in range(s.r.randint(0,4)):
            out.append(s.index(i))
        return out
    def index(s,i,uniq=False):
        t=s.c(s.tables)
        cs=s.r.sample(t.cols,s.r.randint(1,min(3,len(t.cols))))
        if s.p(.2): cs.append('id')
        q='CREATE %sINDEX i%d ON %s(%s)'%('UNIQUE ' if uniq else '',i,t.name,', '.join(c+s.c(COLL)+s.c(["",""," DESC"," ASC"]) for c in cs))
        if s.p(.3):
            c=s.c(t.cols)
            q+=' WHERE '+s.c([c+' IS NOT NULL',c+' > 0',c+' = '+s.lit(),c+" < 'b'",c+' IS NULL','id > 3 AND '+c+' IS NOT NULL', c+' IN (1,2,3)'])
        return q
    def insert(s,t,ids,val=None):
        cs=[c for c in t.cols if c!='g']
        return 'INSERT INTO %s(id,%s) VALUES %s'%(t.name,','.join(cs),', '.join('(%d,%s)'%(i,','.join(s.lit() for _ in cs)) for i in ids))
    # expressions: scope = list of (sqltext,)
    def expr(s,scope,d,det=False,sub=True,agg=None):
        E=lambda dd=d-1: s.expr(scope,dd,det,sub,agg)
        if agg and s.p(.25 if d>0 else .5): return s.c(agg)
        if d<=0:
            if scope and s.p(.7): return s.c(scope)[0]
            return s.lit()
        k=s.r.randint(0,25)
        if k<=3: return s.expr(scope,0,det,sub,agg)
        if k<=6: return '(%s %s %s)'%(E(),s.c(['+','-','*','/','%','||','&','|','<<','>>']),E())
        if k<=11: return '(%s %s %s)'%(E(),s.c(['=','==','<>','!=','<','<=','>','>=','IS','IS NOT','IS NOT DISTINCT FROM','IS DISTINCT FROM']),E())
        if k<=13: return '(%s %s %s)'%(E(),s.c(['AND','OR']),E())
        if k==14: return '(%s %s)'%(s.c(['NOT','-','+','~','- ']),E())
        if k==15: return '(%s %s)'%(E(),s.c(['IS NULL','IS NOT NULL','NOTNULL','ISNULL','IS TRUE','IS NOT TRUE','IS FALSE','IS NOT FALSE']))
        if k==16: return '(%s %sBETWEEN %s AND %s)'%(E(),s.c(['','NOT ']),E(),E())
        if k==17: return '(%s %sIN (%s))'%(E(),s.c(['','NOT ']),', '.join(E(0) for _ in range(s.r.randint(0,4))))
        if k==18: return '(%s %s%s %s)'%(E(),s.c(['','NOT ']),s.c(['LIKE','GLOB']),E(0))
        if k==19:
            q='CASE'
            if s.p(.5): q+=' '+E()
            for _ in range(s.r.randint(1,2)): q+=' WHEN %s THEN %s'%(E(),E())
            if s.p(.6): q+=' ELSE '+E()
            return '('+q+' END)'
        if k==20: return 'CAST(%s AS %s)'%(E(),s.c(['INTEGER','TEXT','REAL','NUMERIC','BLOB']))
        if k==21: return '(%s%s)'%(E(),s.c([' COLLATE NOCASE',' COLLATE RTRIM',' COLLATE BINARY']))
        if k in(22,23):
            f=s.c(['abs(%s)','typeof(%s)','length(%s)','upper(%s)','lower(%s)','quote(%s)','hex(%s)','trim(%s)','ltrim(%s)','rtrim(%s)','round(%s)','unicode(%s)','sign(%s)','coalesce(%s,%s)','ifnull(%s,%s)','nullif(%s,%s)','iif(%s,%s,%s)','max(%s,%s)','min(%s,%s)','min(%s,%s,%s)','substr(%s,%s)','substr(%s,%s,%s)','instr(%s,%s)','replace(%s,%s,%s)','round(%s,1)','trim(%s,%s)','octet_length(%s)','likely(%s)','concat(%s,%s)','char(%s)',"concat_ws(',',%s,%s)"])
            return f%tuple(E() for _ in range(f.count('%s')))
        if k==24 and s.p(.5):
            n=s.r.randint(2,3)
            L=lambda:'('+', '.join(E(0) for _ in range(n))+')'
            if s.p(.5): return '(%s %s %s)'%(L(),s.c(['=','<>','<','<=','>','>=','IS','IS NOT']),L())
            return '(%s %sIN (VALUES %s))'%(L(),s.c(['','NOT ']),', '.join('('+', '.join(s.lit() for _ in range(n))+')' for _ in range(2))) if sub else '1'
        if sub and s.tables:
            t=s.c(s.tables); sc=[(c,) for c in t.cols+['id']]
            w=' WHERE '+s.expr(sc,1,det,False) if s.p(.6) else ''
            x=s.r.randint(0,3)
            if x==0: return '(%s %sIN (SELECT %s FROM %s%s))'%(E(),s.c(['','NOT ']),s.expr(sc,s.c([0,0,1]),det,False),t.name,w)
            if x==1: return '(%sEXISTS (SELECT 1 FROM %s%s))'%(s.c(['','NOT ']),t.name,w)
            if x==2: return '(SELECT %s(%s) FROM %s%s)'%(s.c(['count','max','min']),s.c(t.cols),t.name,w)
            return '(SELECT %s FROM %s%s ORDER BY id LIMIT 1)'%(s.expr(sc,1,det,False),t.name,w)
        return s.expr(scope,0,det,sub,agg)
    def pred(s,scope,d):
        x=s.r.random()
        if x<.35:
            a=s.c(scope)[0]
            b=s.lit() if s.p(.7) else s.c(scope)[0]
            return '%s %s %s'%(a,s.c(['=','<','>','<=','>=','IS','=','=']),b)
        if x<.42: return '%s IN (%s)'%(s.c(scope)[0],', '.join(s.lit() for _ in range(s.r.randint(1,4))))
        if x<.47: return '%s BETWEEN %s AND %s'%(s.c(scope)[0],s.lit(),s.lit())
        if x<.51: return '%s IS %sNULL'%(s.c(scope)[0],s.c(['','NOT ']))
        if x<.54: return "%s LIKE %s"%(s.c(scope)[0],s.c(["'a%'","'%b%'","'ABC'","'1%'","'abc'"]))
        if x<.75: return '(%s) %s (%s)'%(s.pred(scope,d),s.c(['AND','AND','OR']),s.pred(scope,d))
        return s.expr(scope,d)
    def source(s,maxj=3):
        """returns from text, scope, idcols"""
        n=s.c([1,1,1,2,2,maxj])
        txt='';scope=[];ids=[]
        for i in range(n):
            al='x%d'%i
            t=s.c(s.tables)
            y=s.r.random()
            if y<.8: src=t.name+' '+s.c(['AS ',''])+al
            else:
                sc=[(c,) for c in t.cols]
                src='(SELECT id, %s FROM %s%s) AS %s'%(', '.join('%s AS %s'%(c if s.p(.6) else s.expr(sc,1),c) for c in t.cols),t.name,' WHERE '+s.pred(sc,1) if s.p(.5) else '',al)
            new=[(al+'.'+c,) for c in t.cols]+[(al+'.id',)]
            if i==0: txt=src
            else:
                j=s.c([' JOIN ',' LEFT JOIN ',' LEFT JOIN ',', ',' CROSS JOIN ',' INNER JOIN ',' LEFT OUTER JOIN '])
                txt+=j+src
                if j!=', ' and (s.p(.9) or 'LEFT' in j):
                    if s.p(.6):
                        txt+=' ON %s = %s'%(s.c(scope)[0],s.c(new)[0])
                        if s.p(.4): txt+=' AND '+s.pred(scope+new,1)
                    elif s.p(.15) and i==1: txt+=' USING (%s)'%s.c(['id','a','b'])
                    else: txt+=' ON '+s.pred(scope+new,1)
            scope+=new; ids.append(al+'.id')
        return txt,scope,ids
    def select(s):
        """-> (sql, loose)"""
        r=s.r.random()
        if r<.45: return s.sel_plain(),False
        if r<.65: return s.sel_group(),True
        if r<.75: return s.sel_window(),True
        if r<.85: return s.sel_comp(),True
        if r<.92: return s.sel_distinct(),True
        return s.sel_cte(),True
    def okey(s,sc,d):
        while 1:
            e=s.expr(sc,d)
            if not e.replace('COLLATE','').replace('NOCASE','').replace('RTRIM','').replace('BINARY','').strip('(-+ )').replace('.','').isdigit(): return e
    def sel_plain(s):
        f,sc,ids=s.source()
        cols=[s.expr(sc,s.c([0,1,2,3])) for _ in range(s.r.randint(1,3))]
        q='SELECT %s FROM %s'%(', '.join(cols),f)
        if s.p(.7): q+=' WHERE '+s.pred(sc,2)
        if s.p(.4):
            q+=' ORDER BY '+', '.join([s.okey(sc,s.c([0,0,1]))+s.c(['',' DESC',' ASC',' NULLS LAST',' DESC NULLS FIRST']) for _ in range(s.r.randint(1,2))]+ids)
            if s.p(.5): q+=' LIMIT %d'%s.r.randint(0,6)+(' OFFSET %d'%s.r.randint(0,4) if s.p(.4) else '')
        return q
    def aggs(s,sc):
        a=lambda d=1:s.expr(sc,s.c([0,0,d]),sub=False)
        o=[]
        for _ in range(3):
            x=s.c(['count(*)','count(%s)','sum(%s)','total(%s)','avg(%s)','min(%s)','max(%s)','count(DISTINCT %s)','sum(DISTINCT %s)','max(DISTINCT %s)'])
            if '%s' in x: x=x%a()
            if s.p(.25): x+=' FILTER (WHERE %s)'%s.pred(sc,1)
            o.append(x)
        return o
    def sel_group(s):
        f,sc,ids=s.source(2)
        ag=s.aggs(sc)
        gb=[s.okey(sc,s.c([0,0,1])) for _ in range(s.r.randint(0,2))]
        cols=ag[:s.r.randint(1,3)]+gb+([s.expr([(g,) for g in gb],1,agg=ag,sub=False)] if s.p(.4) else [])
        q='SELECT %s FROM %s'%(', '.join(cols),f)
        if s.p(.5): q+=' WHERE '+s.pred(sc,1)
        if gb: q+=' GROUP BY '+', '.join(gb)
        if s.p(.4) and gb: q+=' HAVING '+s.expr([(g,) for g in gb],1,agg=ag,sub=False)
        return q
    def sel_window(s):
        t=s.c(s.tables); sc=[(c,) for c in t.cols+['id']]
        fn=s.c(['row_number()','rank()','dense_rank()','percent_rank()','cume_dist()','ntile(%d)'%s.r.randint(1,4),'lag(%s)'%s.c(sc)[0],'lead(%s,2,%s)'%(s.c(sc)[0],s.lit()),'first_value(%s)'%s.c(sc)[0],'last_value(%s)'%s.c(sc)[0],'nth_value(%s,2)'%s.c(sc)[0],'count(*)','count(%s)'%s.c(sc)[0],'sum(%s)'%s.c(sc)[0],'total(%s)'%s.c(sc)[0],'min(%s)'%s.c(sc)[0],'max(%s)'%s.c(sc)[0],"group_concat(%s,'-')"%s.c(sc)[0],'avg(id)'])
        aggf=fn.split('(')[0] in('count','sum','total','min','max','group_concat','avg')
        if aggf and s.p(.2): fn+=' FILTER (WHERE %s)'%s.pred(sc,1)
        parts=[]
        if s.p(.5): parts.append('PARTITION BY '+s.expr(sc,s.c([0,1]),sub=False))
        fr=''
        if s.p(.5):
            ty=s.c(['ROWS','RANGE','GROUPS'])
            b=s.c(['UNBOUNDED PRECEDING','CURRENT ROW','%d PRECEDING'%s.r.randint(0,3),'%d FOLLOWING'%s.r.randint(0,2)])
            e=s.c(['UNBOUNDED FOLLOWING','CURRENT ROW','%d FOLLOWING'%s.r.randint(0,3),'%d PRECEDING'%s.r.randint(0,2)])
            fr=' %s BETWEEN %s AND %s'%(ty,b,e)
            if s.p(.3): fr+=s.c([' EXCLUDE CURRENT ROW',' EXCLUDE GROUP',' EXCLUDE TIES',' EXCLUDE NO OTHERS'])
        det = fn.split('(')[0] in ('rank','dense_rank','percent_rank','cume_dist')
        if 'RANGE' in fr:
            parts.append('ORDER BY '+s.c(['id',s.c(sc)[0]] if aggf and 'group' not in fn else ['id'])+s.c(['',' DESC']))
        else:
            parts.append('ORDER BY '+s.expr(sc,s.c([0,1]),sub=False)+s.c(['',' DESC',' DESC NULLS LAST',' NULLS LAST',' NULLS FIRST'])+('' if det and s.p(.7) else ', id'))
        if s.p(.3) and parts[-1].endswith(', id'):
            q='SELECT id, %s OVER w, sum(id) OVER w FROM %s'%(fn,t.name);
            wh=' WHERE '+s.pred(sc,1) if s.p(.3) else ''
            return q+wh+' WINDOW w AS (%s%s)'%(' '.join(parts),fr)
        q='SELECT id, %s OVER (%s%s) FROM %s'%(fn,' '.join(parts),fr,t.name)
        if s.p(.3): q+=' WHERE '+s.pred(sc,1)
        return q
    def simple(s,n):
        t=s.c(s.tables); sc=[(c,) for c in t.cols+['id']]
        return 'SELECT %s FROM %s%s'%(', '.join(s.expr(sc,s.c([0,0,1])) for _ in range(n)),t.name,' WHERE '+s.pred(sc,1) if s.p(.6) else '')
    def sel_comp(s):
        n=s.r.randint(1,2); q=s.simple(n)
        for _ in range(s.r.randint(1,2)): q+=s.c([' UNION ',' UNION ALL ',' EXCEPT ',' INTERSECT '])+(s.simple(n) if s.p(.85) else 'VALUES (%s)'%','.join(s.lit() for _ in range(n)))
        if s.p(.3): q='SELECT count(*), min(c1), max(c1) FROM (SELECT * FROM (%s)) AS z(c1)'%q if False else 'SELECT count(*) FROM (%s)'%q
        elif s.p(.3): q+=' ORDER BY 1'
        return q
    def sel_distinct(s):
        f,sc,ids=s.source(2)
        q='SELECT DISTINCT %s FROM %s'%(', '.join(s.expr(sc,s.c([0,0,1])) for _ in range(s.r.randint(1,2))),f)
        if s.p(.5): q+=' WHERE '+s.pred(sc,1)
        return q
    def sel_cte(s):
        n=2
        q='WITH q1(u,v) AS (%s), q2 AS (SELECT u, v, count(*) AS n FROM q1 GROUP BY u, v) '%(s.simple(2))
        sc=[('q1.u',),('q1.v',)]
        x=s.r.random()
        if x<.4: return q+'SELECT %s, q1.u FROM q1 WHERE %s'%(s.expr(sc,1),s.pred(sc,1))
        if x<.7:
            t=s.c(s.tables)
            return q+'SELECT q1.u, q1.v, x.id FROM q1 %s %s x ON %s = x.%s'%(s.c(['JOIN','LEFT JOIN']),t.name,s.c(sc)[0],s.c(t.cols))
        return q+'SELECT n, u FROM q2 WHERE v IN (SELECT v FROM q1 WHERE %s)'%s.pred([('u',),('v',)],1)
