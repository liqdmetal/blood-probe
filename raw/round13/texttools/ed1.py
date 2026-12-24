import re
P='/home/a3090/blood-r13/c4/src/pkg/'
def sub(f,a,b,n=1):
    s=open(P+f).read(); assert s.count(a)==n,(f,a,s.count(a)); open(P+f,'w').write(s.replace(a,b))
sub('vt/ops_m2_tests.blood','let fill: str = "00000000\\x1b[2;1H','let fill: str = "\\x1bc00000000\\x1b[2;1H')
sub('grammar/vm/step_multi.blood','''    let pops: u32 = 0u32;

    while work.len() > 0u64 {
        if ar.limit_hit { break };
        if pops >= MAX_EPS_POPS {
            ar.limit_hit = true;
            break
        };
        pops += 1u32;
        let top: u64 = work.len() - 1u64;
        let st: MachineState = work[top];
        let _ = work.pop() ?? st;

        let inst''','''    let pops: u32 = 0u32;
    // A repeated nullable body (`([a-z]?)*`) makes the skip edges below cyclic. Short walks stay
    // free of bookkeeping, and longer ones drop states they already expanded.
    let seen: Vec<MachineState> = [];
    let spill: SeenSpill = SeenSpill { buckets: [] };

    while work.len() > 0u64 {
        if ar.limit_hit { break };
        if pops >= MAX_EPS_POPS {
            ar.limit_hit = true;
            break
        };
        pops += 1u32;
        let top: u64 = work.len() - 1u64;
        let st: MachineState = work[top];
        let _ = work.pop() ?? st;
        if pops > STEP_DEDUP_POPS && seen_contains_or_add_spill(ar.frames.view_of(), mut seen, mut spill, st) {
            continue
        };

        let inst''')
sub('grammar/types.blood','priv const MAX_EPS_POPS: u32 = 16384u32;','''priv const MAX_EPS_POPS: u32 = 16384u32;
/// Work items one fork byte step expands before it starts dropping repeated states.
priv const STEP_DEDUP_POPS: u32 = 32u32;''')
sub('grammar/types.blood','''    priv any_val_no_ws_pc: i32,
    priv ref_paths: Vec<str>,
''','''    priv any_val_no_ws_pc: i32,
    // Variable-length EBNF class repetitions whose exits `finalize_builder` checks for overlap.
    priv class_rep_pcs: Vec<u32>,
    priv ref_paths: Vec<str>,
''')
sub('grammar/schema/emit.blood','''        any_val_no_ws_pc: -1i32,
        ref_paths: [],
''','''        any_val_no_ws_pc: -1i32,
        class_rep_pcs: [],
        ref_paths: [],
''')
sub('grammar/ebnf/lower.blood','''        return .Some(emit_inst(mut b, Inst.PatSeg {
            bitmap: bm,
            min_len: qmin,
            max_len: qmax,
            next: next_pc,
        }))
''','''        let pc: u32 = emit_inst(mut b, Inst.PatSeg {
            bitmap: bm,
            min_len: qmin,
            max_len: qmax,
            next: next_pc,
        });
        if qmin < qmax { b.class_rep_pcs.push(pc); };
        return .Some(pc)
''')
sub('grammar/ebnf.blood','''priv fn finalize_builder(move b: Builder, entry_pc: u32) -> Option<CompiledGrammar> {
    if b.err_code != 0i32 { return .None };
''','''/// Whether some variable-length EBNF class repetition can be followed by a byte of its own class,
/// as in `[a-z]+ "end"`. The deterministic VM never leaves a class while the byte still matches,
/// so such a grammar needs the fork VM. Instructions this walk does not model, and walks past
/// `MAX_EPS_POPS`, count as overlapping.
priv fn class_exit_overlaps(b: Builder) -> bool {
    if b.class_rep_pcs.len() == 0u64 { return false };
    let ret_pcs: Vec<u32> = [];
    for i in 0..b.insts.len() {
        if b.insts[i] is .Call { ret, .. } { ret_pcs.push(ret); };
    };
    for i in 0..b.ct_nodes.len() {
        if b.ct_nodes[i].push_ret_pc >= 0i32 { ret_pcs.push(b.ct_nodes[i].push_ret_pc.to_u32()); };
    };
    let stamp: Vec<u32> = Vec.filled<u32>(b.insts.len(), 0u32);
    let work: Vec<u32> = [];
    let budget: u32 = MAX_EPS_POPS;
    for ci in 0..b.class_rep_pcs.len() {
        let .PatSeg { bitmap, next: exit_pc, .. } = b.insts[b.class_rep_pcs[ci].to_u64()] else { return true };
        let mark: u32 = ci.to_u32() + 1u32;
        work.clear();
        work.push(exit_pc);
        while work.pop() is .Some(pc) {
            let pu: u64 = pc.to_u64();
            if stamp[pu] == mark { continue };
            stamp[pu] = mark;
            if budget == 0u32 { return true };
            budget -= 1u32;
            match b.insts[pu] {
                .Eof => { () }
                .End => {
                    // Any caller may be the one being returned to.
                    if budget.to_u64() < ret_pcs.len() { return true };
                    budget -= ret_pcs.len().to_u32();
                    for i in 0..ret_pcs.len() { work.push(ret_pcs[i]); };
                }
                .Jump { target } => { work.push(target); }
                .Fork { first, second } => { work.push(second); work.push(first); }
                .Call { callee, .. } => { work.push(callee); }
                .Lit { off, len, next } => {
                    if len == 0u32 {
                        work.push(next);
                    } else if char_in_bitmap(bitmap, b.lits[off.to_u64()]) {
                        return true
                    };
                }
                .ChoiceTrie { root } => {
                    let node: CTrieNode = b.ct_nodes[root.to_u64()];
                    for i in 0..node.edge_len.to_u64() {
                        if char_in_bitmap(bitmap, b.ct_edges[node.edge_off.to_u64() + i].byte) { return true };
                    };
                }
                .PatSeg { bitmap: other, min_len, next, .. } => {
                    if ((bitmap[0] & other[0]) | (bitmap[1] & other[1]) | (bitmap[2] & other[2]) | (bitmap[3] & other[3])) != 0u64 {
                        return true
                    };
                    if min_len == 0u32 { work.push(next); };
                }
                _ => { return true }
            };
        };
    };
    false
}

priv fn finalize_builder(move b: Builder, entry_pc: u32) -> Option<CompiledGrammar> {
    if b.err_code != 0i32 { return .None };
    let has_forks: bool = b.has_forks || class_exit_overlaps(b);
''')
sub('grammar/ebnf.blood','        has_forks: b.has_forks,','        has_forks,')
s=open(P+'grammar/grammar_tests.blood').read()
i=s.find('bg_compile_ebnf'); print(s[i-1500:i+800])
