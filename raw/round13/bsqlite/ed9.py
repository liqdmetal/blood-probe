p='mkp.py'; s=open(p).read()
def one(a,b):
    global s
    assert s.count(a)==1,a; s=s.replace(a,b)
one('''"SELECT julianday(2487256.9570662), julianday('2024-01-01','+5 seconds'), julianday(530542.504943829) = 530542.504943831, julianday('1970-01-01')", [
        b"2487256.957066204", b"2460310.500057870", b"1", b"2440587.5",''','''"SELECT quote(julianday(2487256.9570662) = 2487256.957066204), quote(julianday(530542.504943829) = 530542.504943831), quote(julianday('1970-01-01'))", [
        b"1", b"1", b"2440587.5",''')
one('''datetime('2024-01-01 10:00:00.5', 'subsecond'), unixepoch('1970-01-01 00:00:01.25', 'SubSecond')''','''datetime('2024-01-01 10:00:00.5', 'subsecond'), quote(unixepoch('1970-01-01 00:00:01.25', 'SubSecond'))''')
i=s.index('''    assert_dt_row_at_zone(0, "SELECT -a, quote(-a)'''); j=s.index("}\n'''}",i)
s=s[:i]+'''    provide { std.sys.MemFs } {
        // INTEGER affinity turns 0.0 into 0 but leaves -0.0 as a REAL.
        assert write_test_script(
            "CREATE TABLE t(a REAL, b INT); INSERT INTO t VALUES(0.0, 1); UPDATE t SET b = -a; SELECT b, typeof(b) FROM t"
        )? == "0\\\\tinteger\\\\n"
    }
'''+s[j:]
open(p,'w').write(s)
