r='/home/a3090/blood-r13/c3/src/pkg/'
p=r+'sketch/kll.blood';s=open(p).read()
o='''            let sz: u32 = s.levels[lvl + 1u64] - s.levels[lvl]
            if sz >= s.level_caps[lvl] {
                kll_compact_level(mut s, lvl.to_u32())
                compacted = true
'''
assert s.count(o)==1
s=s.replace(o,'''            let sz: u32 = s.levels[lvl + 1u64] - s.levels[lvl]
            // A lone level 0 holding exactly `k` items is still exact, as it is after `add`.
            if sz > s.level_caps[lvl] || (sz == s.level_caps[lvl] && nl > 1u64) {
                kll_compact_level(mut s, lvl.to_u32())
                compacted = true
''');open(p,'w').write(s)
p=r+'graph/shortest.blood';s=open(p).read()
bad='fail Error.DistanceOverflow {}\n'
def fn(name):
    global s
    i=s.index('fn '+name+'(') if '.' not in name else s.index('pub fn '+name+'<');j=s.index('\n}\n',i);b=s[i:j]
    ln=[x for x in b.split('\n') if 'fail Error.DistanceOverflow' in x];assert len(ln)==1
    ind=ln[0][:len(ln[0])-len(ln[0].lstrip())]
    csr='csr' in name
    b=b.replace(ln[0],ind+('overflowed.push(targets[idx])\n' if csr else 'overflowed.push(lk.node)\n'+ind+'e = lk.next\n')+ind+'continue')
    d='    let dist_vec: Vec<u64> = Vec.filled<u64>(n, U64_INF)\n';assert b.count(d)==1
    b=b.replace(d,d+'    let overflowed: Vec<u32> = []\n')
    k=b.rindex('\n    ')  # tail expression
    b=b[:k]+'\n    check_overflowed_u64(dist_vec.view_of(), overflowed.view_of())?'+b[k:]
    s=s[:i]+b+s[j:]
for n in ('dijkstra_dist_linked_u64','dijkstra_paths_linked_u64','dijkstra_dist_csr_u64','dijkstra_paths_csr_u64','DiGraph.dijkstra_u64_by','UnGraph.dijkstra_u64_by'): fn(n)
h='''// ============================================================================
// Linked-adjacency Dijkstra kernels (u64 & f64)
'''
assert s.count(h)==1
s=s.replace(h,'''/// Fails [[Error.DistanceOverflow]] when a node entered by an overflowing edge ended the search
/// without a finite distance. An overflowing walk to a node that has one is never shortest.
priv fn check_overflowed_u64(dist: [u64], overflowed: [u32]) fails { Error } {
    for v in overflowed {
        if dist[v.to_u64()] == U64_INF {
            fail Error.DistanceOverflow {}
        }
    }
}

'''+h);open(p,'w').write(s)
