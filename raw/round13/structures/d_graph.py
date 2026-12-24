import random,sys,collections
import networkx as nx
from cm import *
seed=int(sys.argv[1]);N=int(sys.argv[2]);R=random.Random(seed)
M=2**64-1
L=[];E=[];st=collections.Counter()
def ints(s,c=','): return [int(x) for x in s.split(c)[:-1]]
def mk(kind):
    n0=R.choice([1,2,3,5,8,12,25,60]);n=n0
    dens=R.choice([.3,.8,1.2,2,4]);m=int(n*dens)+R.randrange(3)
    W=R.choice([1,3,20,1000]) if R.random()<.9 else 2**62
    dag=R.random()<.3
    nodes=list(range(n0));edges=[];tok=[]
    def add():
        a,b=R.randrange(n),R.randrange(n)
        if dag and kind!='u': a,b=min(a,b),max(a,b)
        if dag and a==b: return
        w=R.randrange(W+1) if W<2**60 else R.choice([W,W*2,1,0,W*3])
        if kind=='i': w=2000000+R.randrange(-3 if R.random()<.2 else 0,30) if R.random()<.7 else R.randrange(30)
        edges.append((a,b,w));tok.append(f'{a},{b},{w}')
    for _ in range(m): add()
    if R.random()<.4:
        for _ in range(R.randrange(1,6)):
            if edges and R.random()<.6:
                i=R.randrange(len(edges));tok.append(f'x,{i}');edges[i]=edges[-1];edges.pop()
        for _ in range(R.randrange(0,4)):
            if n>1:
                i=R.randrange(n);tok.append(f'n,{i}')
                edges=[e for e in edges if i not in e[:2]];l=n-1
                f=lambda x:i if x==l else x
                edges=[(f(a),f(b),w) for a,b,w in edges];nodes[i]=nodes[l];nodes.pop();n-=1
        for _ in range(R.randrange(5)): add()
    if kind!='u' and R.random()<.25: tok.append('r');edges=[(b,a,w) for a,b,w in edges]
    return n0,n,nodes,edges,tok
def sx(w): return w-2000000 if w>=1000000 else w
def case():
    k=R.choice('ddui');n0,n,nodes,ed,tok=mk(k)
    s,g=R.randrange(n),R.randrange(n)
    G=nx.Graph() if k=='u' else nx.DiGraph();G.add_nodes_from(range(n))
    adj=collections.defaultdict(dict)
    for a,b,w in ed:
        w2=sx(w) if k=='i' else w
        for x,y in ((a,b),(b,a)) if k=='u' else ((a,b),):
            if y not in adj[x] or w2<adj[x][y]: adj[x][y]=w2
    for a in adj:
        for b,w in adj[a].items(): G.add_edge(a,b,weight=w)
    # big weights: overflow -> oracle
    D=nx.single_source_dijkstra_path_length(G,s) if k!='i' else None
    rev=G if k=='u' else G.reverse()
    Dg=nx.single_source_dijkstra_path_length(rev,g) if k!='i' else {}
    hm=R.choice([0,1,2])
    hd=[0 if hm==0 else (Dg.get(i,R.randrange(100)) if hm==1 else R.randrange(Dg.get(i,50)+1)) for i in range(n0)]
    hd=[min(h,M) for h in hd]
    def path_ok(p,a,b,cost):
        if not p: return False
        if p[0]!=a or p[-1]!=b: return False
        c=0
        for x,y in zip(p,p[1:]):
            if y not in adj[x]: return False
            c+=adj[x][y]
        return c==cost
    def ckd(o,D):
        it=o.split('/')[:-1]
        if len(it)!=n: return False
        for i,x in enumerate(it):
            d,p=x.split(';')
            if i not in D:
                if d!='-' or p: return False
            elif d!=str(D[i]) or not path_ok(ints(p),s,i,D[i]): return False
        return True
    maxd=max(D.values()) if D else 0
    def reach(a):
        return {a}|nx.descendants(G,a) if k!='u' else nx.node_connected_component(G,a)
    def ckfull(o):
        if o=='ERR': st['ovf']+=1; return any(D[x]+w>=M for x in D for y,w in adj[x].items())
        return maxd<M and ckd(o,D)
    def ckp(o):
        if g not in D: return o=='none'
        if D[g]>=M: return o=='ERR'
        if o in('ERR','none'): return False
        c,p=o.split(':');return int(c)==D[g] and path_ok(ints(p),s,g,D[g])
    def ckbfs(o):
        p=ints(o);d=nx.single_source_shortest_path_length(G,s)
        return sorted(p)==sorted(d) and all(d[a]<=d[b] for a,b in zip(p,p[1:]))
    def cktree(o):
        d=nx.single_source_shortest_path_length(G,s)
        return o==''.join(f"{d.get(i,'-')}," for i in range(n))
    def ckpre(o):
        # valid dfs preorder: simulate
        p=ints(o)
        if set(p)!=reach(s) or len(set(p))!=len(p) or p[0]!=s: return False
        seen={s};stk=[s]
        for v in p[1:]:
            while stk and all(y in seen for y in adj[stk[-1]]): stk.pop()
            if not stk or v not in adj[stk[-1]]: return False
            seen.add(v);stk.append(v)
        return True
    def ckpost(o):
        # valid postorder: reversed(post) is preorder-like of finishing: check for each v, white-path condition via brute: reconstruct by reverse-dfs
        p=ints(o)
        if set(p)!=reach(s) or len(p)!=len(set(p)) or p[-1]!=s: return False
        pos={v:i for i,v in enumerate(p)}
        # edge u->v with v after u in postorder => back edge: v ancestor of u => v reaches u thru nodes finishing <= pos v
        for u in p:
            for v in adj[u]:
                if pos[v]>pos[u]:
                    ok={v};st_=[v]
                    while st_:
                        x=st_.pop()
                        for y in adj[x]:
                            if y not in ok and pos[y]<pos[v]: ok.add(y);st_.append(y)
                    if u not in ok: return False
        return True
    def cktopo(o):
        ac=k!='u' and nx.is_directed_acyclic_graph(G)
        if not ac:
            if not o.startswith('CYC'): return False
            v=int(o[3:]);return any(v in c and (len(c)>1 or v in adj[v]) for c in nx.strongly_connected_components(G))
        if o.startswith('C'): return False
        p=ints(o);pos={v:i for i,v in enumerate(p)}
        return len(p)==n==len(pos) and all(pos[a]<pos[b] for a in adj for b in adj[a])
    def cs(o): return [ints(c) for c in o.split('/')[:-1]]
    def ckcc(o): 
        H=G if k=='u' else G.to_undirected()
        return sorted(map(sorted,cs(o)))==sorted(map(sorted,nx.connected_components(H)))
    def ckscc(o):
        c=cs(o)
        if sorted(map(sorted,c))!=sorted(map(sorted,nx.strongly_connected_components(G))): return False
        w={v:i for i,x in enumerate(c) for v in x}
        return all(w[b]<=w[a] for a in adj for b in adj[a])
    def cke(o):
        e=[tuple(map(int,x.split(','))) for x in o.split('/')[:-1]]
        x=[(nodes[a],nodes[b],w) for a,b,w in ed]
        if k=='u': f=lambda t:(min(t[:2]),max(t[:2]),t[2]);e=list(map(f,e));x=list(map(f,x))
        return sorted(e)==sorted(x)
    od=[0]*n;idg=[0]*n
    for a,b,w in ed: od[a]+=1;idg[b]+=1
    def ckn(o):
        if k=='u':
            for a,b,w in ed: pass
            want1=''.join(f'{od[i]+idg[i]},{nodes[i]}/' for i in range(n))
            if o==want1: st['loop2']+=1;return True
            sl=[sum(1 for a,b,w in ed if a==b==i) for i in range(n)]
            want2=''.join(f'{od[i]+idg[i]-sl[i]},{nodes[i]}/' for i in range(n))
            if o==want2: st['loop1']+=1;return True
            return False
        return o==''.join(f'{od[i]},{idg[i]},{nodes[i]}/' for i in range(n))
    if k=='i':
        neg=False;H=G.subgraph(reach(s)).copy()
        neg=nx.negative_edge_cycle(H)
        if not neg: Di=nx.single_source_bellman_ford_path_length(G,s)
        st['neg']+=neg
        f=lambda o: o=='NEG' if neg else ckd(o,Di)
        cks=[cke,ckn,f,f]
    elif k=='d':
        fl=f'{int(g in reach(s))}{int(g in adj[s])}{int(nx.is_directed_acyclic_graph(G))}'
        cks=[cke,ckn,ckfull,ckfull,ckp,ckp,ckp,ckp,ckp,ckbfs,cktree,ckpre,ckpost,ckpre,ckpost,cktopo,cktopo,ckscc,ckscc,ckcc,ckcc,lambda o:o==fl]
    else:
        # cyclic incl. parallel edges and loops
        ncc=nx.number_connected_components(G);cyc=len(ed)>n-ncc
        cks=[cke,ckn,ckfull,ckfull,ckp,ckp,ckp,ckp,ckp,ckp,ckbfs,cktree,ckpre,ckpost,ckcc,ckcc,lambda o:o==f'{int(cyc)}'*2]
    st[k]+=1
    def ck(o):
        p=o.split(' ')
        if len(p)!=len(cks): return 'fields %d/%d'%(len(p),len(cks))
        b=[i for i,(c,x) in enumerate(zip(cks,p)) if not c(x)]
        return True if not b else f'bad fields {b}: '+' | '.join(p[i][:200] for i in b)
    L.append(' '.join([k,str(n0),str(s),str(g),','.join(map(str,hd))]+tok));E.append(ck)
while len(L)<N: case()
print('seed',seed,'graphs',len(L),'bad',cmp('pr_graph',L,E,ctx=0),dict(st))
