**Version**
`dev` at 37a6a134, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```sh
blood build apps/bsqlite -o bsqlite
./bsqlite :memory: "create virtual table f using fts5(a); insert into f values('foo bar');
  select 'r', rowid from f where f match '\"bar\" AND \"-\" \"foo\"';
  select 's', rowid from f where f match '\"foo\" \"-\" AND \"bar\"';"
```

**Expected vs actual**
- Expected: `r 1` and `s 1`, as SQLite 3.55.0 returns.
- Actual: no rows, and no error.

`"-"` has no tokens. A phrase of only emoji does the same, so an ordinary search box can hit this.

**Cause**

Implicit AND binds tighter than explicit `AND`, and SQLite drops phrases without tokens inside an implicit-AND group. `fts_parse_match` in `pkg/bsqlite/fts5/dml_match.blood` remembers only whether the *previous phrase* was empty, not whether the whole group is, so the explicit `AND` is applied to an empty side.

The patch tracks whether the group has a non-empty phrase. Queries where a whole side is empty still return nothing, as in SQLite: `"foo" AND "-"`, `"-" "-" AND "bar"`, `"foo" AND "-" AND "bar"`.

**Tested**

- About 4,000 generated MATCH queries against SQLite 3.55.0: 423 differed before, 0 after.
- `blood test pkg/bsqlite` at 13e6d06a: 1,622 of 1,622. The new test fails without the source change.

**Patch**

```diff
--- a/pkg/bsqlite/fts5/dml_match.blood
+++ b/pkg/bsqlite/fts5/dml_match.blood
@@ -345,7 +345,9 @@
     let phrases: Vec<FtsPhrase> = []
     let saw_any = false
     let pending_and = false
-    let prev_empty = false
+    // Implicit AND binds tighter than AND: SQLite drops the empty phrases of a
+    // group, and only a group with no tokens at all matches nothing.
+    let group_hit = false
     let force_empty = false
     let i: u64 = 0
     while i < raw.len {
@@ -390,10 +392,7 @@
                 charge(mut retained, 32)?
                 if retained > MAX_RETAINED { fail Error.ResourceLimit }
                 phrases.push(FtsPhrase { tokens: move toks, prefix })
-                prev_empty = false
-            } else {
-                if pending_and { force_empty = true }
-                prev_empty = true
+                group_hit = true
             }
             saw_any = true
             pending_and = false
@@ -414,7 +413,8 @@
             let ws = std.text.from_utf8_slice(word) ?? ""
             if ws == "AND" {
                 if prefix || !saw_any || pending_and { fail Error.Sql { at: 0 } }
-                if prev_empty { force_empty = true }
+                if !group_hit { force_empty = true }
+                group_hit = false
                 pending_and = true
                 continue
             }
@@ -429,10 +429,7 @@
                 charge(mut retained, 32)?
                 if retained > MAX_RETAINED { fail Error.ResourceLimit }
                 phrases.push(FtsPhrase { tokens: move toks, prefix })
-                prev_empty = false
-            } else {
-                if pending_and { force_empty = true }
-                prev_empty = true
+                group_hit = true
             }
             saw_any = true
             pending_and = false
@@ -441,7 +438,7 @@
         }
     }
     if !saw_any || pending_and { fail Error.Sql { at: 0 } }
-    (phrases, force_empty || phrases.len() == 0)
+    (phrases, force_empty || !group_hit)
 }
 
 priv fn fts_cmp_hit(a: FtsTokenHit, b: FtsTokenHit) -> std.Ordering { a.rowid.cmp(b.rowid) }
--- a/pkg/bsqlite/fts5/fts5_tests.blood
+++ b/pkg/bsqlite/fts5/fts5_tests.blood
@@ -2065,3 +2065,16 @@
         fts_t_exec(mut db, "DROP TRIGGER tr_del_corr_sql")?
     }
 }
+
+test "fts5: an empty phrase inside an implicit-AND group is dropped next to an explicit AND" {
+    provide { std.sys.MemFs } {
+        let db = Database.open_memory_rw()?
+        defer Database.close(move db)
+        fts_t_exec(mut db, "CREATE VIRTUAL TABLE f USING fts5(a); INSERT INTO f VALUES ('foo bar');")?
+        assert fts_t_row_count(mut db, "SELECT rowid FROM f WHERE f MATCH '\"bar\" AND \"-\" \"foo\"'")? == 1
+        assert fts_t_row_count(mut db, "SELECT rowid FROM f WHERE f MATCH '\"foo\" \"-\" AND \"bar\"'")? == 1
+        assert fts_t_row_count(mut db, "SELECT rowid FROM f WHERE f MATCH '\"foo\" AND \"-\"'")? == 0
+        assert fts_t_row_count(mut db, "SELECT rowid FROM f WHERE f MATCH '\"-\" \"-\" AND \"bar\"'")? == 0
+        assert fts_t_row_count(mut db, "SELECT rowid FROM f WHERE f MATCH '\"foo\" AND \"-\" AND \"bar\"'")? == 0
+    }
+}
```
