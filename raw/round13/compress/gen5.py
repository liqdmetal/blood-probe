g=open('gen3.py').read()
base=open('gen.py').read()
s=base.split("s = r'''",1)[1].split('fn dopt(')[0].replace('pr_comp','pr_misc')
s+=r'''
fn u64_at(s: [u8], at: u64) -> u64 { u32_at(s, at) | (u32_at(s, at + 4u64) << 32u64) }

fn puts(mut o: Vec<u8>, v: [u8]) {
    let n = v.len
    for i in 0..4u64 { o.push(((n >> (i * 8u64)) & 255u64).to_u8()) }
    o.push_bytes(v)
}

fn txt(s: str) -> Vec<u8> {
    let o: Vec<u8> = Vec.new()
    o.push_bytes(std.bytes.of_str(s).view_of())
    o
}

fn zinfo(d: [u8]) -> Vec<u8> fails { std.compress.zstd.Error } {
    let r = std.compress.zstd.scan_frame(d)?
    txt("${std.text.show(r.0)} ${r.1}")
}

fn zinsp(d: [u8]) -> Vec<u8> fails { std.compress.zstd.Error } {
    txt(std.text.show(std.compress.zstd.inspect_frame_header(d)?))
}

fn bits(a: [u8], d: [u8]) -> Vec<u8> fails { arrow.Error } {
    let off = u64_at(a, 0u64)
    let len = u64_at(a, 8u64)
    let o: Vec<u8> = Vec.new()
    puts(mut o, std.bytes.of_str(std.text.show(arrow.count_set_bits(d, off, len))).view_of())
    puts(mut o, arrow.copy_bit_slice(d, off, len).view_of())
    let n = arrow.NullBuffer.from_buffer(arrow.Buffer.from_slice(d), off, len)?
    puts(mut o, std.bytes.of_str(std.text.show(n.null_count())).view_of())
    let o2 = u64_at(a, 16u64)
    let l2 = u64_at(a, 24u64)
    let m = n.slice(o2, l2)?
    puts(mut o, std.bytes.of_str(std.text.show(m.null_count())).view_of())
    puts(mut o, m.to_ipc_bytes().view_of())
    let q = arrow.NullBuffer.from_buffer(arrow.Buffer.from_slice(d), u64_at(a, 32u64), l2)?
    let z = arrow.NullBuffer.and(m, q)?
    puts(mut o, std.bytes.of_str(std.text.show(z.null_count())).view_of())
    puts(mut o, z.to_ipc_bytes().view_of())
    let w = n.into_slice(o2, l2)?
    puts(mut o, std.bytes.of_str(std.text.show(w.null_count())).view_of())
    o
}

fn bitb(d: [u8]) -> Vec<u8> {
    let b = arrow.BitmapBuilder.new()
    let nb = arrow.NullBuilder.new()
    let i = 0u64
    while i + 2u64 <= d.len {
        let n = d[i].to_u64()
        let k = d[i + 1u64]
        if k < 2u8 { b.append_n(n, k == 1u8) } else { b.append(k == 3u8) }
        if k == 0u8 { nb.append_n_null(n) } else if k == 1u8 { nb.append_n_valid(n) } else if k == 2u8 { nb.append_null() } else { nb.append_valid() }
        i = i + 2u64
    }
    let o: Vec<u8> = Vec.new()
    puts(mut o, std.bytes.of_str("${b.len()} ${b.set_count()}").view_of())
    puts(mut o, b.finish_buffer().as_bytes())
    let f = nb.finish()
    puts(mut o, std.bytes.of_str("${f.len()} ${f.null_count()}").view_of())
    puts(mut o, f.to_ipc_bytes().view_of())
    o
}

fn str_scan(a: [u8], d: [u8], p1: u64, p2: u64) -> Vec<u8> fails { arrow.Error } {
    let r = arrow.StreamReader.new(d)?
    let l = r.next_layout(d)? ?? { fail arrow.Error.UnexpectedEof }
    let v = l.binary_view(d, 0u64)?.slice(p1, p2)?
    txt("${arrow.count_bytes_eq_view(v, a)} ${arrow.total_bytes_len_view(v)}")
}

fn build(d: [u8]) -> Vec<u8> fails { arrow.Error } {
    let i64b = arrow.Int64Builder.new()
    let i32b = arrow.Int32Builder.new()
    let f64b = arrow.Float64Builder.new()
    let sb = arrow.StringBuilder.new()
    let lb = arrow.LargeStringBuilder.with_capacity(0u64, 0u64)
    let bb = arrow.BooleanBuilder.new()
    let i16b = arrow.Int16Builder.with_capacity(0u64)
    let i8b = arrow.Int8Builder.with_capacity(0u64)
    let fb = arrow.FixedSizeBinaryBuilder.with_capacity(3i32, 0u64)?
    let i = 0u64
    while i + 9u64 <= d.len {
        let k = d[i]
        let v = std.bytes.load_i64_le(d, i + 1u64)
        let w = std.bytes.load_i32_le(d, i + 1u64)
        let f = std.f64.from_bits(u64_at(d, i + 1u64))
        if k == 0u8 {
            i64b.append_null(); i32b.append_null(); f64b.append_null(); sb.append_null(); lb.append_null(); bb.append_null(); i16b.append_null(); i8b.append_null(); fb.append_null()
        } else if k == 1u8 {
            i64b.append(v); i32b.append(w); f64b.append(f); sb.append(std.text.show(v))?; lb.append(std.text.show(w)); bb.append(d[i + 1u64] > 100u8); i16b.append(d[i + 1u64].to_i16()); i8b.append((d[i + 1u64] & 127u8).to_i8()); fb.append(d[i + 1u64..i + 4u64])?
        } else {
            let n = k.to_u64()
            let vs: Vec<i64> = Vec.new()
            let ws: Vec<i32> = Vec.new()
            let fs: Vec<f64> = Vec.new()
            let ss: Vec<str> = Vec.new()
            for _ in 0..n { vs.push(v); ws.push(w); fs.push(f); ss.push(std.text.show(w)); bb.append(true); i16b.append(7i16); i8b.append(-7i8); fb.append(b"abc")?; lb.append("") }
            i64b.append_slice(vs.view_of()); i32b.append_slice(ws.view_of()); f64b.append_slice(fs.view_of()); sb.append_slice(ss.view_of())?
        }
        i = i + 9u64
    }
    let cs: Vec<arrow.Array> = Vec.new()
    cs.push(i64b.finish())
    cs.push(i32b.finish())
    cs.push(f64b.finish())
    cs.push(sb.finish())
    cs.push(lb.finish())
    cs.push(bb.finish())
    cs.push(i16b.finish())
    cs.push(i8b.finish())
    cs.push(fb.finish())
    let fd: Vec<arrow.Field> = Vec.new()
    for j in 0..cs.len() { fd.push(arrow.Field.new("c${j}", cs[j].data_type(), true)) }
    let sch = arrow.Schema.new(fd)
    let w = arrow.StreamWriter.new(sch.clone())?
    w.write_batch(arrow.RecordBatch.new(sch, cs)?)?
    let o: Vec<u8> = Vec.new()
    let b = w.finish()
    o.push_bytes(b.view_of())
    o
}

'''
simple={1:"zinfo(d)",2:"zinsp(d)",3:"bits(a, d)",5:"str_scan(a, d, p1, p2)",6:"build(d)"}
inf={4:"bitb(d)"}
exec("for k,e in simple.items():"+base.split("for k,e in simple.items():",1)[1])
