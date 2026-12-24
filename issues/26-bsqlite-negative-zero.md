**Version**
`dev` at 37a6a134, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```sh
blood build apps/bsqlite -o bsqlite
./bsqlite :memory: "create table t(a REAL, b INT); insert into t values(0.0,1); update t set b=-a; select b, typeof(b) from t;"
./bsqlite :memory: "create table s(a REAL, b INT AS (-a) STORED) strict; insert into s(a) values(0.0); select b, typeof(b) from s;"
```

**Expected vs actual**

| statement | bsqlite | SQLite 3.55.0 |
|---|---|---|
| 1 | `0.0 real` | `0 integer` |
| 2 | `constraint failed` | `0 integer` |

**Cause**

`arith_neg` in `pkg/bsqlite/value.blood` returns `Val.Real(-f)`, which turns `0.0` into `-0.0`. INTEGER affinity then keeps the value as a REAL, and a STRICT table refuses it.

SQLite computes `0 - x` for a stored value, which gives `0.0`. Only a literal keeps the sign: `-0.0`, also written `-(+0.0)`. The patch does the same.

**Tested**

- 38 expressions in 4 contexts (select, insert, update, stored generated column) against SQLite 3.55.0: no differences with the patch.
- The new test fails without the source change.
- `blood test pkg/bsqlite` at ec1f99f8: 1,616 of 1,619. The other 3 hit the 30 s limit on a busy machine and pass when run alone. Unpatched code times out the same way here.

**Patch**

```diff
--- a/pkg/bsqlite/functions/datetime_tests.blood
+++ b/pkg/bsqlite/functions/datetime_tests.blood
@@ -671,3 +671,16 @@
         b"'2100-04-01 08:00:00'",
     ])?
 }
+
+test "negating a stored zero gives 0.0, as SQLite's 0 - x" {
+    provide { std.sys.MemFs } {
+        // INTEGER affinity turns 0.0 into 0 but leaves -0.0 as a REAL.
+        assert write_test_script(
+            "CREATE TABLE t(a REAL, b INT); INSERT INTO t VALUES(0.0, 1); UPDATE t SET b = -a; SELECT b, typeof(b) FROM t"
+        )? == "0\tinteger\n"
+        // A literal keeps the sign, also behind a unary plus.
+        assert write_test_script(
+            "CREATE TABLE r(b INT); INSERT INTO r VALUES(-0.0), (-(+0.0)); SELECT b, typeof(b) FROM r"
+        )? == "0.0\treal\n0.0\treal\n"
+    }
+}
--- a/pkg/bsqlite/sql/eval.blood
+++ b/pkg/bsqlite/sql/eval.blood
@@ -240,6 +240,10 @@
         }
         .Positive(inner) => eval_expr(q, row, inner, mut tmp)?,
         .Neg(inner) => {
+            // A literal keeps its sign: SQLite folds -0.0 to a negative zero.
+            let lit = inner
+            while q.exprs[lit.raw].kind is .Positive(next) { lit = next }
+            if q.exprs[lit.raw].kind is .Lit(.Real(f)) { return Val.Real(-f) }
             let v: Val = eval_expr(q, row, inner, mut tmp)?
             arith_neg(v, row.buf(q, tmp))
         }
--- a/pkg/bsqlite/value.blood
+++ b/pkg/bsqlite/value.blood
@@ -636,7 +636,8 @@
             .None => return Val.Real(-i.to_f64())
         }
     }
-    if x is .Real(f) { return Val.Real(-f) }
+    // SQLite computes 0 - x, so a stored zero never becomes -0.0.
+    if x is .Real(f) { return Val.Real(0.0 - f) }
     Val.Null
 }
 
--- a/pkg/bsqlite/write/upsert.blood
+++ b/pkg/bsqlite/write/upsert.blood
@@ -643,6 +643,9 @@
         .Alias(inner) => fast_eval_val(terms, stored, proposed, bindings, inner, mut scratch),
         .Positive(inner) => fast_eval_val(terms, stored, proposed, bindings, inner, mut scratch),
         .Neg(inner) => {
+            let lit = inner
+            while q.exprs[lit.raw].kind is .Positive(next) { lit = next }
+            if q.exprs[lit.raw].kind is .Lit(.Real(f)) { return .Some(Val.Real(-f)) }
             let .Some(v) = fast_eval_val(terms, stored, proposed, bindings, inner, mut scratch) else { return .None }
             .Some(arith_neg(v, Buf { row: scratch.view_of(), lits: q.lits.view_of(), agg: b"" }))
         }
```
