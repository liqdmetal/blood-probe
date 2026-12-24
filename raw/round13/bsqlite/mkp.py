import subprocess,os,shutil
P='/home/a3090/blood-r13/pristine'; B='/home/a3090/blood-r13/b6/src'; L='/home/a3090/blood-r13/lanes/bsqlite'
D='pkg/bsqlite/functions/datetime.blood'; DT='pkg/bsqlite/functions/datetime_tests.blood'
def rd(p): return open(p).read()
def one(s,a,b,n=1):
    assert s.count(a)==n,(a,s.count(a)); return s.replace(a,b)
sets={}
s=rd(f'{P}/{D}')
s=one(s,'priv const DT_DEFAULT_YMD','''/// The Julian day number of a Unix instant. SQLite divides the integral Julian
/// milliseconds once; adding a rounded quotient to 2440587.5 rounds twice.
priv fn dt_julian_day(ms: i64) -> f64 {
    (ms - DT_MS_MIN).to_f64() / 86400000.0
}

priv const DT_DEFAULT_YMD''')
s=one(s,'2440587.5 + ms.to_f64() / 86400000.0','dt_julian_day(ms)',2)
sets['julianday-double-rounding']={D:s,DT:rd(f'{P}/{DT}')+'''
test "julianday divides the Julian milliseconds once" {
    assert_dt_row_at_zone(0, "SELECT quote(julianday(2487256.9570662) = 2487256.957066204), quote(julianday(530542.504943829) = 530542.504943831), quote(julianday('1970-01-01'))", [
        b"1", b"1", b"2440587.5",
    ])?
}
'''}
s=rd(f'{P}/{D}')
s=one(s,'    if dt_eq_ci(s, "subsec") {','    if dt_eq_ci(s, "subsec") || dt_eq_ci(s, "subsecond") {')
s=one(s,'dt_eq_ci_str(mt, "subsec")','dt_eq_ci_str(mt, "subsec") || dt_eq_ci_str(mt, "subsecond")')
sets['subsecond-modifier-null']={D:s,DT:rd(f'{P}/{DT}')+'''
test "subsecond is the long spelling of subsec" {
    assert_dt_row_at_zone(0, "SELECT datetime('2024-01-01 10:00:00.5', 'subsecond'), quote(unixepoch('1970-01-01 00:00:01.25', 'SubSecond'))", [
        b"2024-01-01 10:00:00.500", b"1.25",
    ])?
}
'''}
s=rd(f'{P}/{D}')
s=one(s,'    .Some((if neg { 0.0 - val } else { val }, i))\n','''    // The digit loop above rounds at every step; the shared parser rounds once.
    let exact: f64 = parse_f64_opt(s[start..i]) ?? val
    .Some((if neg { 0.0 - exact } else { exact }, i))
''')
sets['date-modifier-number-rounding']={D:s,DT:rd(f'{P}/{DT}')+'''
test "a decimal modifier is parsed with one rounding" {
    assert_dt_row_at_zone(0, "SELECT strftime('%f', '2024-01-01', '+26.2865 seconds'), strftime('%f', '2024-01-01', '-23.3855 seconds'), strftime('%f', '2024-01-01', '+19.7025 seconds')", [
        b"26.287", b"36.614", b"19.703",
    ])?
}
'''}
V='pkg/bsqlite/value.blood';E='pkg/bsqlite/sql/eval.blood';U='pkg/bsqlite/write/upsert.blood';QT='pkg/bsqlite/query_tests.blood'
FM='pkg/bsqlite/fts5/dml_match.blood';FT='pkg/bsqlite/fts5/fts5_tests.blood'
sets['unary-minus-negative-zero']={V:rd(f'{B}/{V}'),E:rd(f'{B}/{E}'),U:rd(f'{B}/{U}'),DT:rd(f'{P}/{DT}')+'''
test "negating a stored zero gives 0.0, as SQLite's 0 - x" {
    provide { std.sys.MemFs } {
        // INTEGER affinity turns 0.0 into 0 but leaves -0.0 as a REAL.
        assert write_test_script(
            "CREATE TABLE t(a REAL, b INT); INSERT INTO t VALUES(0.0, 1); UPDATE t SET b = -a; SELECT b, typeof(b) FROM t"
        )? == "0\\tinteger\\n"
    }
}
'''}
sets['fts5-implicit-and-empty-phrase']={FM:rd(f'{B}/{FM}'),FT:rd(f'{P}/{FT}')+'''
test "fts5: an empty phrase inside an implicit-AND group is dropped next to an explicit AND" {
    provide { std.sys.MemFs } {
        let db = Database.open_memory_rw()?
        defer Database.close(move db)
        fts_t_exec(mut db, "CREATE VIRTUAL TABLE f USING fts5(a); INSERT INTO f VALUES ('foo bar');")?
        assert fts_t_row_count(mut db, "SELECT rowid FROM f WHERE f MATCH '\\"bar\\" AND \\"-\\" \\"foo\\"'")? == 1
        assert fts_t_row_count(mut db, "SELECT rowid FROM f WHERE f MATCH '\\"foo\\" \\"-\\" AND \\"bar\\"'")? == 1
        assert fts_t_row_count(mut db, "SELECT rowid FROM f WHERE f MATCH '\\"foo\\" AND \\"-\\"'")? == 0
        assert fts_t_row_count(mut db, "SELECT rowid FROM f WHERE f MATCH '\\"-\\" \\"-\\" AND \\"bar\\"'")? == 0
        assert fts_t_row_count(mut db, "SELECT rowid FROM f WHERE f MATCH '\\"foo\\" AND \\"-\\" AND \\"bar\\"'")? == 0
    }
}
'''}
W=L+'/pt'; allf={}
for slug,fs in sets.items():
    shutil.rmtree(W,ignore_errors=True); out=''
    for f,c in fs.items():
        for r,t in (('a',rd(f'{P}/{f}')),('b',c)):
            os.makedirs(os.path.dirname(f'{W}/{r}/{f}'),exist_ok=True); open(f'{W}/{r}/{f}','w').write(t)
    out=subprocess.run(['diff','-ruN','a','b'],cwd=W,stdout=subprocess.PIPE).stdout.decode()
    open(f'{L}/{slug}.patch','w').write(out)
    print(slug,len(out.splitlines()))
# combined tree: start pristine files then apply all patches
for f in {f for fs in sets.values() for f in fs}: shutil.copy(f'{P}/{f}',f'{B}/{f}')
# test files all append at EOF -> merge by hand
for slug,fs in sets.items():
    for f,c in fs.items():
        if f in (DT,FT):
            base=rd(f'{P}/{f}'); open(f'{B}/{f}','a').write(c[len(base):]); continue
        subprocess.run(['diff','-u',f'{P}/{f}','-'],input=c.encode(),stdout=open(W+'/p','wb')); subprocess.run(['patch','-s',f'{B}/{f}',W+'/p'],check=True)
