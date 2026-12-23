#!/usr/bin/env python3
"""bsqlitecli vs Python's sqlite3 (same SQLite library on the box) on one DB."""
import sqlite3, subprocess, tempfile, pathlib, os

BSQ = "/home/a3090/blood-build/tools/bsqlitecli"
D = pathlib.Path(tempfile.mkdtemp(prefix="bsql-"))
db = D / "t.db"
con = sqlite3.connect(db)
cur = con.cursor()
cur.executescript("""
CREATE TABLE t (id INTEGER PRIMARY KEY, name TEXT, score REAL, data BLOB, note TEXT);
INSERT INTO t VALUES (1, 'alice', 9.5, x'00ff10', NULL);
INSERT INTO t VALUES (2, 'bob', 10.25, NULL, '');
INSERT INTO t VALUES (3, 'carol "quote"', -0.5, x'414243', 'tab	inside');
CREATE TABLE u (k TEXT, v INTEGER);
INSERT INTO u VALUES ('a', 1), ('b', 2);
""")
con.commit()
con.close()
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (("  " + str(detail)[:400]) if not cond and detail else ""))


def bsq(args, sql=None):
    return subprocess.run([BSQ] + args, input=(sql.encode() if sql is not None else None), capture_output=True)


def pyrows(sql, params=()):
    c = sqlite3.connect(db)
    c.text_factory = bytes
    cur = c.execute(sql, params)
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description] if cur.description else []
    c.close()
    return cols, rows


def fmt_val(v, py_style=False):
    if v is None:
        return b""
    if isinstance(v, bytes):
        return v
    if isinstance(v, float):
        return repr(v).encode()
    return str(v).encode()


# header + simple select
r = bsq(["--header", str(db), "SELECT id, name, score FROM t ORDER BY id"])
lines = r.stdout.splitlines()
check("header row", lines[0] == b"id\tname\tscore", lines[:1])
check("rows count", len(lines) == 4, lines)
check("row1", lines[1] == b"1\talice\t9.5", lines[1:2])
check("row2 float", lines[2] == b"2\tbob\t10.25", lines[2:3])

# NULL and empty string: sqlite3 CLI prints NULL as empty; empty text also empty.
r = bsq(["--header", str(db), "SELECT id, note FROM t ORDER BY id"])
lines = r.stdout.splitlines()
check("null vs empty", lines[1:] == [b"1\t", b"2\t", b"3\ttab\tinside"], lines)

# blob output raw bytes
r = bsq([str(db), "SELECT data FROM t WHERE id = 1"])
check("blob raw", r.stdout == b"\x00\xff\x10\n", r.stdout)

# stdin script, multiple statements
r = bsq([str(db)], sql="SELECT count(*) FROM t; SELECT sum(score) FROM t;\n")
lines = r.stdout.splitlines()
check("multi-stmt stdin", lines == [b"3", b"19.25"], lines)

# :memory:
r = bsq([":memory:", "SELECT 1+1, 'x', 2.5;"])
check(":memory: select", r.stdout == b"2\tx\t2.5\n", r.stdout)

# DML via bsqlitecli visible to python sqlite3
r = bsq([str(db), "INSERT INTO u VALUES ('c', 3); UPDATE u SET v = v * 10;"])
check("DML rc", r.returncode == 0, r.stderr)
c = sqlite3.connect(db)
rows = c.execute("SELECT k, v FROM u ORDER BY k").fetchall()
c.close()
check("DML persisted", rows == [("a", 10), ("b", 20), ("c", 30)], rows)

# error handling: syntax error exits nonzero with message on stderr
r = bsq([str(db), "SELEC 1;"])
check("syntax error rc!=0", r.returncode != 0, r.returncode)
check("syntax error stderr", len(r.stderr) > 0, r.stderr)
# error mid-script: does it stop? compare with python executescript (stops, prior statements persist)
r = bsq([str(db), "INSERT INTO u VALUES ('d', 4); SELEC broken;"])
c = sqlite3.connect(db); has_d = c.execute("SELECT count(*) FROM u WHERE k='d'").fetchone()[0]; c.close()
print(f"mid-script error: rc={r.returncode} stderr={r.stderr.decode()[:120]!r} prior-stmt-persisted={has_d}")

# constraint violation
r = bsq([str(db), "INSERT INTO t VALUES (1, 'dup', 0, NULL, NULL);"])
check("PK violation rc!=0", r.returncode != 0, (r.returncode, r.stderr[:120]))
check("PK violation stderr", b"UNIQUE" in r.stderr or b"unique" in r.stderr or b"constraint" in r.stderr.lower(), r.stderr[:160])

# --plan on stderr
r = bsq(["--plan", str(db), "SELECT * FROM t WHERE id = 2;"])
check("--plan stderr nonempty", len(r.stderr) > 0, r.stderr[:120])
print("plan stderr:", r.stderr.decode()[:200].replace("\n", " | "))

# WAL db readable
w = D / "w.db"
c = sqlite3.connect(w); c.execute("PRAGMA journal_mode=WAL"); c.execute("CREATE TABLE p(x)"); c.execute("INSERT INTO p VALUES (42)"); c.commit()
r = bsq([str(w), "SELECT x FROM p;"])
check("WAL db", r.stdout == b"42\n", (r.stdout, r.stderr))
c.close()

# nonexistent db path in read-only dir? (bsqlite creates file)
newdb = D / "new.db"
r = bsq([str(newdb), "CREATE TABLE q(a); INSERT INTO q VALUES (5); SELECT * FROM q;"])
check("creates new db", r.returncode == 0 and r.stdout == b"5\n" and newdb.exists(), (r.returncode, r.stdout, r.stderr[:120]))

# unicode / newline in text
r = bsq([str(db), "SELECT 'é\nline2', 'ok';"])
check("unicode+newline in text", r.stdout == "é\nline2\tok\n".encode(), r.stdout)

# column names in --header for expression
r = bsq(["--header", str(db), "SELECT count(*) AS n FROM t;"])
check("header alias", r.stdout.splitlines()[0] == b"n", r.stdout)

fails = [x for x in results if not x[1]]
print(f"\nSUMMARY: {len(results)-len(fails)}/{len(results)} pass, {len(fails)} fail")
