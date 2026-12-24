**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**

Two branches whose commit times alternate:

```sh
git init -q r && cd r && T=$(git write-tree)
c() { n=$1 t=$2; shift 2; GIT_AUTHOR_DATE="$((1000000000+t)) +0000" GIT_COMMITTER_DATE="$((1000000000+t)) +0000" git commit-tree $T -m $n "$@"; }
base=$(c base 10); a1=$(c a1 20 -p $base); b1=$(c b1 30 -p $base)
a2=$(c a2 40 -p $a1); b2=$(c b2 50 -p $b1); m=$(c m 60 -p $a2 -p $b2)
git log --topo-order --format=%s $m | xargs
git log --date-order --format=%s $m | xargs
```

Walk the same commit with `git.rev.WalkOptions { order: git.rev.SortOrder.Topo }`. The new test in the patch does this and compares with the `git` command.

**Expected vs actual**

| | order |
|---|---|
| `git --topo-order` (2.47.1) | `m b2 b1 a2 a1 base` |
| `pkg/git`, `SortOrder.Topo` | `m b2 a2 b1 a1 base` |
| `git --date-order` | `m b2 a2 b1 a1 base` |

The comment on `Topo` in `pkg/git/rev.blood` names `git rev-list --topo-order`, whose manual page says it avoids "showing commits on multiple lines of history intermixed". The same comment mentions "committer timestamp tie-breaking", which is what the code does, but that gives `--date-order`.

**Cause**

`topo_order_entries` takes the next commit from a heap ordered by commit time. Git uses a plain stack for `--topo-order`. The existing tests only have histories where both orders agree. The patch uses a stack.

**Tested**

- `blood test pkg/git`: 96 of 96 with this patch alone at 13e6d06a, and 97 of 97 at 9dff1fc1 together with a `status` patch I'm reporting separately. The new test fails without the source change.
- Random histories against git 2.47.1: 51 of 120 walks differed before, 0 of 180 after.

With `first_parent` set as well, 10 of 180 walks still differ from git (18 before the patch).

**Patch**

```diff
--- a/pkg/git/rev.blood
+++ b/pkg/git/rev.blood
@@ -13,8 +13,8 @@
 pub enum SortOrder {
     /// Descending committer timestamp (default `git log` / `git rev-list` order).
     CommitDate
-    /// Topological order: every child appears before all of its parents, with committer timestamp
-    /// tie-breaking (`git rev-list --topo-order`).
+    /// Topological order: every child appears before all of its parents, and commits on separate
+    /// lines of history are not interleaved (`git rev-list --topo-order`).
     Topo
 }
 
@@ -838,7 +838,9 @@
     out
 }
 
-/// Kahn's topological sort over `collected` with committer-timestamp descending tie-breaking.
+/// Kahn's topological sort over `collected` with a LIFO ready stack, like Git's
+/// `REV_SORT_IN_GRAPH_ORDER`: each line of history is followed to its end before the next one,
+/// starting from the newest tip and from the last parent of a merge.
 priv fn topo_order_entries(
     collected: Vec<git.Oid>,
     commits: std.Map<git.Oid, git.object.Commit>,
@@ -858,34 +860,26 @@
             }
         }
     }
-    let ready: Vec<HeapItem> = []
-    let seq: u64 = 0u64
-    for oid in collected {
-        if (in_deg.get_cloned(oid) ?? 1u64) == 0u64 {
-            if commits.get_view(oid) is .Some(c) {
-                heap_push(mut ready, HeapItem { timestamp: c.committer.timestamp, seq: seq, oid: oid })
-                seq += 1u64
-            }
-        }
+    let ready: Vec<git.Oid> = []
+    let ti: u64 = collected.len()
+    while ti > 0u64 {
+        ti -= 1u64
+        if (in_deg.get_cloned(collected[ti]) ?? 1u64) == 0u64 { ready.push(collected[ti]) }
     }
     let out: Vec<Entry> = Vec.with_capacity<Entry>(collected.len())
-    while heap_pop(mut ready) is .Some(item) {
-        if commits.get_cloned(item.oid) is .Some(c) {
+    while ready.len() > 0u64 {
+        let next: git.Oid = try { ready.pop()? } catch { std.NotFound { .. } => break }
+        if commits.get_cloned(next) is .Some(c) {
             let plim: u64 = if first_parent && c.parents.len() > 1u64 { 1u64 } else { c.parents.len() }
             let parents: Vec<git.Oid> = []
             for pi in 0u64..plim { parents.push(c.parents[pi]) }
-            out.push(Entry { oid: item.oid, commit: c })
+            out.push(Entry { oid: next, commit: c })
             if max_count > 0u64 && out.len() >= max_count { break }
             for pid in parents {
                 if in_deg.get_cloned(pid) is .Some(d) {
                     let nd: u64 = if d > 0u64 { d - 1u64 } else { 0u64 }
                     in_deg.insert(pid, nd)
-                    if nd == 0u64 {
-                        if commits.get_view(pid) is .Some(pc) {
-                            heap_push(mut ready, HeapItem { timestamp: pc.committer.timestamp, seq: seq, oid: pid })
-                            seq += 1u64
-                        }
-                    }
+                    if nd == 0u64 { ready.push(pid) }
                 }
             }
         }
--- a/pkg/git/rev_tests.blood
+++ b/pkg/git/rev_tests.blood
@@ -704,3 +704,30 @@
         assert disjoint_shallow_primary is .None
     }
 }
+
+test "topo order follows each line of history like git rev-list --topo-order" {
+    provide { std.sys.SystemEnv, std.sys.SystemFs, std.sys.SystemProcess, std.sys.SystemStdio } {
+        let tmp: std.r#test.TempDir = std.r#test.TempDir.with_prefix("blood-git-rev-topo")?
+        defer std.r#test.TempDir.close_quiet(move tmp)
+        let dir: str = std.path.join(tmp.path(), "repo")
+        let tree: str = rt_init_dir(dir)?
+        // Two branches whose timestamps alternate: a1 < b1 < a2 < b2 < a3.
+        let base: str = rt_commit(dir, tree, "base", 10u64, [])?
+        let a1: str = rt_commit(dir, tree, "a1", 20u64, [base.clone()])?
+        let b1: str = rt_commit(dir, tree, "b1", 30u64, [base.clone()])?
+        let a2: str = rt_commit(dir, tree, "a2", 40u64, [a1.clone()])?
+        let b2: str = rt_commit(dir, tree, "b2", 50u64, [b1.clone()])?
+        let a3: str = rt_commit(dir, tree, "a3", 60u64, [a2.clone()])?
+        let m: str = rt_commit(dir, tree, "m", 70u64, [a3.clone(), b2.clone()])?
+        let repo: Repo = open(dir)?
+        let store: git.object.Store = git.object.Store.open(repo)?
+        let tc: git.rev.WalkOptions = git.rev.WalkOptions { order: git.rev.SortOrder.Topo }
+        let no_excludes: Vec<Oid> = []
+        let from_merge: Vec<str> = rt_walk(mut store, [Oid.parse(m)?], no_excludes, tc)?
+        rt_assert_hex_eq(from_merge, [m.clone(), b2.clone(), b1.clone(), a3.clone(), a2.clone(), a1.clone(), base.clone()])
+        rt_assert_hex_eq(from_merge, rt_revlist(dir, ["--topo-order", m.clone()])?)
+        let from_tips: Vec<str> = rt_walk(mut store, [Oid.parse(b2)?, Oid.parse(a3)?], no_excludes, tc)?
+        rt_assert_hex_eq(from_tips, rt_revlist(dir, ["--topo-order", b2.clone(), a3.clone()])?)
+        rt_assert_hex_eq(rt_walk_range(repo, mut store, "${a1}..${m}", tc)?, rt_revlist(dir, ["--topo-order", m.clone(), "^${a1}"])?)
+    }
+}
```
