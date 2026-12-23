import os, shutil

base = os.path.expanduser("~/blood-build/src/apps/bjq")
sp = os.path.join(base, "stdlib.blood")
if not os.path.exists(sp + ".orig"):
    shutil.copy(sp, sp + ".orig")
s = open(sp + ".orig", encoding="utf-8").read()

def rep(old, new):
    global s
    assert s.count(old) == 1, "expected exactly one match, got %d: %s" % (s.count(old), old[:90])
    s = s.replace(old, new, 1)

# 1. eval_walk_node: optional output limit (used only when evaluating f for the root of a deep walk)
rep('''priv fn eval_walk_node(
    mut ast: Ast,
    f: NodeId,
    move cur_in: Value,
    in_ub_arg: u64,
    env_max_d: u64,
    outer_ub: u64,
    mut produced: buf<Value>,
) -> u64 needs { QueryHost } fails { Fault } {''',
'''priv fn eval_walk_node(
    mut ast: Ast,
    f: NodeId,
    move cur_in: Value,
    in_ub_arg: u64,
    env_max_d: u64,
    outer_ub: u64,
    stop: Option<u64>,
    mut produced: buf<Value>,
) -> u64 needs { QueryHost } fails { Fault } {''')

rep('''    ast.max_depth_ub = base_ub;
    try { eval_owned_into(mut ast, f, move ready, mut produced)? } catch {''',
'''    ast.max_depth_ub = base_ub;
    try {
        if stop is .Some(limit) {
            eval_limited_buf(mut ast, f, ready, .Some(limit), mut produced)?
        } else {
            eval_owned_into(mut ast, f, move ready, mut produced)?
        }
    } catch {''')

# 2. walk_deep: the outermost f application honours the caller's limit; inner frames stay eager
rep('''priv fn walk_deep(
    mut ast: Ast,
    f: NodeId,
    move start: Value,
    mut out: buf<Value>,
) needs { QueryHost } fails { Fault } {''',
'''/// Only the root application of `f` in a deep walk is limited: limiting every object frame would
/// run the limited evaluator once per nesting level, which clones deep values and turns a
/// 20,000-deep walk quadratic. Inner object frames keep the eager first-output rule.
priv fn walk_root_stop(frames: Vec<WalkPostFrame>, top: Option<u64>) -> Option<u64> {
    if frames.len() == 0u64 { return top }
    .None
}

priv fn walk_deep(
    mut ast: Ast,
    f: NodeId,
    move start: Value,
    top_stop: Option<u64>,
    mut out: buf<Value>,
) needs { QueryHost } fails { Fault } {''')

rep('''            let prod_ub = eval_walk_node(mut ast, f, move leaf_val, leaf_ub, env_max_d, outer_ub, mut produced)?;''',
'''            let prod_ub = eval_walk_node(mut ast, f, move leaf_val, leaf_ub, env_max_d, outer_ub, .None, mut produced)?;''')

assert s.count('''prod_ub = eval_walk_node(mut ast, f, move rebuilt, rebuilt_ub, env_max_d, outer_ub, mut produced)?''') == 2
s = s.replace('''prod_ub = eval_walk_node(mut ast, f, move rebuilt, rebuilt_ub, env_max_d, outer_ub, mut produced)?''',
'''prod_ub = eval_walk_node(mut ast, f, move rebuilt, rebuilt_ub, env_max_d, outer_ub, walk_root_stop(frames, top_stop), mut produced)?''')

# 3. walk_into_at: object children take only the first output of walk(f); array elements take all
rep('''priv fn walk_into_at(
    mut ast: Ast,
    f: NodeId,
    v: Value,
    depth: u64,
    mut out: buf<Value>,
) needs { QueryHost } fails { Fault } {
    if depth >= FAST_WALK_DEPTH {
        walk_deep(mut ast, f, clone_value(v), mut out)?;
        return
    }''',
'''priv fn walk_into_at(
    mut ast: Ast,
    f: NodeId,
    v: Value,
    depth: u64,
    stop: Option<u64>,
    mut out: buf<Value>,
) needs { QueryHost } fails { Fault } {
    if depth >= FAST_WALK_DEPTH {
        walk_deep(mut ast, f, clone_value(v), stop, mut out)?;
        return
    }''')

rep('''                try { walk_into_at(mut ast, f, values.get(i), depth + 1, mut child)? } catch {''',
'''                try { walk_into_at(mut ast, f, values.get(i), depth + 1, .Some(1u64), mut child)? } catch {''')

rep('''                try { walk_into_at(mut ast, f, items.get(i), depth + 1, mut res)? } catch {''',
'''                try { walk_into_at(mut ast, f, items.get(i), depth + 1, .None, mut res)? } catch {''')

rep('''        other => clone_value(other),
    };
    eval_owned_into(mut ast, f, move rebuilt, mut out)?
}''',
'''        other => clone_value(other),
    };
    if stop is .Some(limit) {
        eval_limited_buf(mut ast, f, rebuilt, .Some(limit), mut out)?
    } else {
        eval_owned_into(mut ast, f, move rebuilt, mut out)?
    }
}''')

rep('''    if has_depth_at_least(v, FAST_WALK_DEPTH) {
        walk_deep(mut ast, f, clone_value(v), mut out)?
    } else {
        walk_into_at(mut ast, f, v, 0, mut out)?
    }''',
'''    if has_depth_at_least(v, FAST_WALK_DEPTH) {
        walk_deep(mut ast, f, clone_value(v), .None, mut out)?
    } else {
        walk_into_at(mut ast, f, v, 0, .None, mut out)?
    }''')

rep('''    if has_depth_at_least(input, FAST_WALK_DEPTH) {
        walk_deep(mut ast, arg, move input, mut out)?
    } else {
        let err_opt: Option<Fault> = try {
            walk_into_at(mut ast, arg, input, 0, mut out)?;''',
'''    if has_depth_at_least(input, FAST_WALK_DEPTH) {
        walk_deep(mut ast, arg, move input, .None, mut out)?
    } else {
        let err_opt: Option<Fault> = try {
            walk_into_at(mut ast, arg, input, 0, .None, mut out)?;''')

open(sp, "w", encoding="utf-8").write(s)
print("walk patch applied")
