g=open('gen.py').read()
s=g.split("s = r'''",1)[1].split('fn dopt(')[0].replace('pr_comp','pr_col').replace('/// Probe: length-prefixed codec cases.','/// Probe: columnar.')
s+=r'''
fn u64_at(s: [u8], at: u64) -> u64 { u32_at(s, at) | (u32_at(s, at + 4u64) << 32u64) }

fn wopt(p1: u64) -> arrow.IpcWriteOptions {
    let c = p1 >> 8u64
    arrow.IpcWriteOptions { alignment: p1 & 255u64, compression: if c == 0u64 { arrow.IpcCompression.None } else if c == 1u64 { arrow.IpcCompression.Lz4Frame } else { arrow.IpcCompression.Zstd } }
}

fn vec(move b: std.bytes.Bytes) -> Vec<u8> {
    let o: Vec<u8> = Vec.new()
    o.push_bytes(b.view_of())
    o
}

fn art(d: [u8], p1: u64, p2: u64) -> Vec<u8> fails { arrow.Error } {
    let r = if p2 == 2u64 { arrow.read_file(d)? } else { arrow.read_stream(d)? }
    if p2 == 1u64 { return vec(arrow.write_file_with(r.0, r.1.view_of(), wopt(p1))?) }
    vec(arrow.write_stream_with(r.0, r.1.view_of(), wopt(p1))?)
}

fn aslice(a: [u8], d: [u8], p1: u64) -> Vec<u8> fails { arrow.Error } {
    let r = arrow.StreamReader.new(d)?
    let b = r.next_batch(d)? ?? { fail arrow.Error.UnexpectedEof }
    let off = u64_at(a, 0u64)
    let len = u64_at(a, 8u64)
    let c = if p1 == 0u64 { b.into_slice(off, len)? } else { b.slice(off, len)? }
    let w = arrow.StreamWriter.new(c.schema.clone())?
    w.write_batch(c)?
    vec(w.finish())
}

fn afilter(d: [u8]) -> Vec<u8> fails { arrow.Error } {
    let r = arrow.StreamReader.new(d)?
    let b = r.next_batch(d)? ?? { fail arrow.Error.UnexpectedEof }
    let c = match b.column(b.num_columns() - 1u64) {
        .Boolean(a) => arrow.filter_batch(b, a.view())?,
        _ => fail arrow.Error.TypeMismatch,
    }
    let w = arrow.StreamWriter.new(c.schema.clone())?
    w.write_batch(c)?
    vec(w.finish())
}

fn line(mut o: Vec<u8>, s: str) {
    o.push_bytes(std.bytes.of_str(s).view_of())
    o.push(10u8)
}

fn mask(mut o: Vec<u8>, m: arrow.BooleanArray) {
    let n = m.len()
    for i in 0..n {
        let c: u8 = match m.get(i) { .Some(v) => if v { 49u8 } else { 48u8 }, .None => 78u8 }
        o.push(c)
    }
    o.push(10u8)
}

fn acomp(a: [u8], d: [u8], p1: u64, p2: u64) -> Vec<u8> fails { arrow.Error } {
    let r = arrow.StreamReader.new(d)?
    let l = r.next_layout(d)? ?? { fail arrow.Error.UnexpectedEof }
    let v = l.primitive_view(d, p1)?.slice(u64_at(a, 0u64), u64_at(a, 8u64))?
    let o: Vec<u8> = Vec.new()
    let t = std.bytes.load_i64_le(a, 16u64)
    if p2 == 0u64 {
        match (try arrow.sum_i64_view(v)) { .Ok(x) => line(mut o, std.text.show(x)), .Err(e) => line(mut o, std.text.show(e)), }
        line(mut o, std.text.show(arrow.min_i64_view(v)?))
        line(mut o, std.text.show(arrow.max_i64_view(v)?))
        mask(mut o, arrow.gt_i64_view(v, t)?)
        mask(mut o, arrow.ge_i64_view(v, t)?)
        mask(mut o, arrow.lt_i64_view(v, t)?)
        mask(mut o, arrow.eq_i64_view(v, t)?)
        let k = l.primitive_view(d, p1 + 1u64)?.slice(u64_at(a, 0u64), u64_at(a, 8u64))?
        match (try arrow.filter_sum_i64_view(v, k, t)) { .Ok(x) => line(mut o, std.text.show(x)), .Err(e) => line(mut o, std.text.show(e)), }
    } else if p2 == 1u64 {
        match (try arrow.sum_i32_view(v)) { .Ok(x) => line(mut o, std.text.show(x)), .Err(e) => line(mut o, std.text.show(e)), }
        line(mut o, std.text.show(arrow.sum_i32_wrapping_view(v)?))
    } else {
        line(mut o, std.text.show(arrow.sum_f64_view(v)?))
        mask(mut o, arrow.gt_f64_view(v, std.f64.from_bits(u64_at(a, 16u64)))?)
    }
    o
}

fn pstat(d: [u8], p1: u64) -> Vec<u8> fails { parquet.Error } {
    let m = parquet.read_metadata_slice(d)?
    let o: Vec<u8> = Vec.new()
    match (try parquet.sum_column_slice(d, m, p1)) {
        .Ok(x) => {
            let b = std.bytes.Bytes.new()
            x.sum.push_decimal(mut b)
            line(mut o, "${x.count} ${x.nulls}")
            o.push_bytes(b.view_of())
            o.push(10u8)
        },
        .Err(e) => { line(mut o, std.text.show(e)); line(mut o, "") },
    }
    match (try parquet.stats_column_slice(d, m, p1)) {
        .Ok(x) => line(mut o, std.text.show(x)),
        .Err(e) => line(mut o, std.text.show(e)),
    }
    o
}

fn pfilt(a: [u8], d: [u8], p1: u64) -> Vec<u8> fails { parquet.Error } {
    let m = parquet.read_metadata_slice(d)?
    let ps: Vec<parquet.Predicate> = Vec.new()
    let at = 0u64
    while at < a.len {
        let c = u32_at(a, at)
        let k = u32_at(a, at + 4u64)
        let t = u32_at(a, at + 8u64)
        let n = u32_at(a, at + 12u64)
        at = at + 16u64
        let op: parquet.CmpOp = if k == 0u64 { .Eq } else if k == 1u64 { .Ne } else if k == 2u64 { .Lt } else if k == 3u64 { .Le } else if k == 4u64 { .Gt } else { .Ge }
        let bv: Vec<u8> = Vec.new()
        bv.push_bytes(a[at..at + n])
        let val: parquet.PredValue = if t == 0u64 { .Int { v: std.bytes.load_i64_le(a, at) } } else if t == 1u64 { .Float { v: std.f64.from_bits(u64_at(a, at)) } } else { .Bytes { v: bv } }
        ps.push(parquet.Predicate { col_index: c, op: op, value: val })
        at = at + n
    }
    let sc: Vec<u64> = Vec.new()
    if p1 < 1000u64 { sc.push(p1) }
    let r = parquet.filter_sum_slice(d, m, ps, sc)?
    let o: Vec<u8> = Vec.new()
    line(mut o, std.text.show(r.count))
    if p1 < 1000u64 {
        line(mut o, std.text.show(r.has_val[0]))
        let b = std.bytes.Bytes.new()
        r.sums[0].push_decimal(mut b)
        o.push_bytes(b.view_of())
    }
    o
}

'''
simple={20:"art(d, p1, p2)",21:"aslice(a, d, p1)",22:"afilter(d)",23:"acomp(a, d, p1, p2)",30:"pstat(d, p1)",31:"pfilt(a, d, p1)"}
tail="for k,e in simple.items():"+g.split("for k,e in simple.items():",1)[1]
inf={}
exec(tail)
