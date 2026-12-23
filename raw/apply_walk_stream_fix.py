import os, shutil

base = os.path.expanduser("~/blood-build/src/apps/bjq")
sp = os.path.join(base, "stdlib.blood")
st = os.path.join(base, "eval/stage.blood")
if not os.path.exists(st + ".orig"):
    shutil.copy(st, st + ".orig")

s = open(sp, encoding="utf-8").read()
assert "priv fn walk_limited(" not in s, "already patched?"

s += '''
/// Rebuilds containers the way jq's `walk` does before applying `f`: object children are
/// demanded one output at a time (jq's `reduce` takes only the first), array elements are
/// collected completely (`map`), and `f` itself is NOT applied to the rebuilt value.
priv fn walk_rebuild_at(
    mut ast: Ast,
    f: NodeId,
    v: Value,
    depth: u64,
) -> Value needs { QueryHost } fails { Fault } {
    if depth >= FAST_WALK_DEPTH {
        let tmp: buf<Value> = std.buf.new<Value>();
        walk_deep(mut ast, f, clone_value(v), .None, mut tmp)?;
        if tmp.len() == 0u64 { fail runtime("internal: walk rebuild produced nothing") }
        let rebuilt_v: Value = take_slot_null(mut tmp, 0u64);
        drain_buf_iter(mut tmp);
        return rebuilt_v
    }
    match v {
        Value.Object(JsonObj { keys, values, .. }) => {
            let acc: ObjAccum = ObjAccum.new();
            for i in 0..keys.len() {
                let child: buf<Value> = std.buf.new<Value>();
                try { walk_into_at(mut ast, f, values.get(i), depth + 1, .Some(1u64), mut child)? } catch {
                    err => {
                        drain_buf_iter(mut child);
                        drop_value_iter(acc.into_value());
                        fail err
                    },
                };
                if child.len() != 0 {
                    reverse_buf(mut child);
                    let first_c = child.pop();
                    drain_buf_iter(mut child);
                    acc.set(keys.get(i), move first_c)
                }
            }
            guard_container_depth(mut ast, acc.into_value(), 1)?
        },
        Value.List { items } => {
            let res: buf<Value> = std.buf.new<Value>();
            for i in 0..items.len() {
                try { walk_into_at(mut ast, f, items.get(i), depth + 1, .None, mut res)? } catch {
                    err => {
                        drain_buf_iter(mut res);
                        fail err
                    },
                }
            }
            guard_container_depth(mut ast, Value.List { items: move res }, 1)?
        },
        other => clone_value(other),
    }
}

/// Stage-level `walk(f)`: rebuild lazily, then run `f` on the rebuilt value straight into the
/// caller's pipe so outputs emitted before a fault reach the sink (jq streams them too).
priv fn walk_limited(
    mut ast: Ast,
    f: NodeId,
    v: Value,
    conts: Vec<Cont>,
    at: u64,
    stop: Option<u64>,
    mut sink: EvalSink,
) needs { std.sys.Stdio, QueryHost } fails { Fault } {
    if has_depth_at_least(v, FAST_WALK_DEPTH) {
        // Very deep documents keep the buffered per-level pipeline.
        let tmp: buf<Value> = std.buf.new<Value>();
        walk_deep(mut ast, f, clone_value(v), .None, mut tmp)?;
        reverse_buf(mut tmp)
        while tmp.len() > 0u64 {
            if sink_reached(sink, stop) { return }
            let popped: Value = tmp.pop();
            eval_pipe_owned_limited(mut ast, conts, at, move popped, stop, mut sink)?
        }
        return
    }
    let rebuilt: Value = walk_rebuild_at(mut ast, f, v, 0u64)?;
    eval_stage_limited(mut ast, f, conts, at, rebuilt, stop, mut sink)?
}
'''
open(sp, "w", encoding="utf-8").write(s)

t = open(st, encoding="utf-8").read()
old = "                Builtin.Paths => paths_limited(mut ast, .Some(a), false, v, conts, at, stop, mut sink)?,\n"
assert t.count(old) == 1
t = t.replace(old, old + "                Builtin.Walk => walk_limited(mut ast, a, v, conts, at, stop, mut sink)?,\n", 1)
open(st, "w", encoding="utf-8").write(t)
print("walk stream patch applied")
