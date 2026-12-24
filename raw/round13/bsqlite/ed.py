f='../../b6/src/apps/pr_bsq/main.blood'
s=open(f).read()
s=s.replace('''        let raw: Vec<u8> = unhex(ln[2..ln.len])
''','''        let cut: u64 = 2
        while cut < ln.len && ln.byte(cut) != ' ' { cut += 1 }
        let raw: Vec<u8> = unhex(ln[2..cut])
        let ps: Vec<bsqlite.OwnedVal> = params(ln[cut..ln.len])
''')
s=s.replace("db.returning(sql)","db.returning_params(sql, ps.view_of())").replace("db.query(sql)","db.query_params(sql, ps.view_of())")
s=s.replace('''priv fn session(''','''/// Each parameter: ` n`, ` i<dec>`, ` r<bits>`, ` t<hex>` or ` b<hex>`.
priv fn params(t: str) -> Vec<bsqlite.OwnedVal> {
    let out: Vec<bsqlite.OwnedVal> = []
    let i: u64 = 0
    while i < t.len {
        i += 1
        let j: u64 = i
        while j < t.len && t.byte(j) != ' ' { j += 1 }
        let k: u8 = t.byte(i)
        let body: str = t[i + 1..j]
        if k == 'i' { out.push(bsqlite.OwnedVal.Int((try std.num.parse_i64(body)).ok() ?? 0)) }
        else if k == 'r' { out.push(bsqlite.OwnedVal.Real(std.f64.from_bits((try std.num.parse_u64(body)).ok() ?? 0))) }
        else if k == 't' { out.push(bsqlite.OwnedVal.Text(unhex(body))) }
        else if k == 'b' { out.push(bsqlite.OwnedVal.Blob(unhex(body))) }
        else { out.push(bsqlite.OwnedVal.Null) }
        i = j
    }
    out
}

priv fn session(''')
open(f,'w').write(s)
