import sys
r='/home/a3090/blood-r13/c3/src/pkg/'
open(r+'sketch/kll_tests.blood','a').write('''
test "kll: merge stays exact when the combined count is exactly k" {
    for k in [8u16, 20u16, 200u16] {
        let n: u64 = k.to_u64()
        for split in [1u64, n / 2u64, n - 1u64] {
            let a: Kll = Kll.new(k, 1u64)?
            let b: Kll = Kll.new(k, 2u64)?
            for i in 0u64..n {
                if i < split { a.add(i.to_f64())? } else { b.add(i.to_f64())? }
            }
            a.merge(b)?
            assert a.count() == n
            assert a.num_levels() == 1u32
            assert a.retained_count() == n
            assert a.normalized_rank_error() == 0.0
            for i in 0u64..n {
                assert a.rank(i.to_f64(), .Inclusive)? == (i + 1u64).to_f64() / n.to_f64()
            }
            assert Kll.from_bytes(a.to_bytes())?.to_bytes() == a.to_bytes()
            // One more observation still compacts as it does for a single stream.
            a.add(n.to_f64())?
            assert a.count() == n + 1u64
            assert a.num_levels() == 2u32
        }
    }
}
''')
open(r+'graph/graph_tests.blood','a').write('''
test "Full u64 Dijkstra ignores overflowing edges into nodes that have a finite distance" {
    // Undirected single edge: the only overflowing walk goes back to the start.
    let half: u64 = 1u64 << 63u64
    let ug: UnGraph<(), u64> = UnGraph.with_capacity<(), u64>(2u64, 1u64)
    for _ in 0u64..2u64 { let _ = ug.add_node(())? }
    let _ = ug.add_edge(nid(0u64), nid(1u64), half)?
    assert ug.dijkstra_distances_u64(nid(0u64))?.distance(nid(1u64)) == .Some(half)
    assert ug.dijkstra_u64(nid(0u64))?.distance(nid(1u64)) == .Some(half)
    assert ug.dijkstra_u64_by(nid(0u64), |w: view u64| -> u64 { w.to_owned() })?.distance(nid(1u64)) == .Some(half)
    assert ug.to_csr().dijkstra_distances_u64(nid(0u64))?.distance(nid(1u64)) == .Some(half)
    assert ug.to_csr().dijkstra_u64(nid(0u64))?.distance(nid(1u64)) == .Some(half)

    // The overflowing edge into 2 is scanned before the finite route 0 -> 3 -> 2 is settled.
    let g: DiGraph<(), u64> = DiGraph.with_capacity<(), u64>(4u64, 4u64)
    for _ in 0u64..4u64 { let _ = g.add_node(())? }
    let _ = g.add_edge(nid(0u64), nid(1u64), 1u64)?
    let _ = g.add_edge(nid(1u64), nid(2u64), std.u64.MAX - 1u64)?
    let _ = g.add_edge(nid(0u64), nid(3u64), 4u64)?
    let _ = g.add_edge(nid(3u64), nid(2u64), 5u64)?
    assert g.dijkstra_distances_u64(nid(0u64))?.distance(nid(2u64)) == .Some(9u64)
    assert g.dijkstra_u64(nid(0u64))?.distance(nid(2u64)) == .Some(9u64)
    assert g.dijkstra_u64_by(nid(0u64), |w: view u64| -> u64 { w.to_owned() })?.distance(nid(2u64)) == .Some(9u64)
    assert g.to_csr().dijkstra_distances_u64(nid(0u64))?.distance(nid(2u64)) == .Some(9u64)
    assert g.to_csr().dijkstra_u64(nid(0u64))?.distance(nid(2u64)) == .Some(9u64)
}
''')
