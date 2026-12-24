g=open('gen.py').read()
s=g.split("s = r'''",1)[1].split('fn zlib_exact(')[0].replace('pr_comp','pr_state')
s+='''
struct St {
    dc: std.compress.deflate.CompressScratch
    di: std.compress.deflate.InflateScratch
    zc: std.compress.zstd.CompressScratch
    zd: std.compress.zstd.DecompressScratch
    lc: lz4.CompressScratch
    ld: lz4.DecompressScratch
    sc: snappy.CompressScratch
    sd: snappy.DecompressScratch
    ze: std.compress.zstd.Encoder
    zs: std.compress.zstd.Decoder
}

'''
f={50:("std.compress.deflate.deflate_level_with_scratch_into(d, p1.to_u8(), mut st.dc, mut o)",0),
51:("std.compress.deflate.deflate_zlib_level_with_scratch_into(d, p1.to_u8(), mut st.dc, mut o)",0),
52:("std.compress.gzip.compress_level_with_scratch_into(d, p1.to_u8(), mut st.dc, mut o)",0),
53:("std.compress.zstd.compress_with_scratch_into(d, mut st.zc, mut o)",0),
54:("lz4.compress_block_into(d, mut st.lc, mut o)",1),
55:("lz4.compress_frame_with_scratch_into(d, lz4.FrameOptions { acceleration: p1.to_u32() }, mut st.lc, mut o)",0),
56:("snappy.compress_into(d, mut st.sc, mut o)",1),
57:("snappy.compress_frame_with_scratch_into(d, mut st.sc, mut o)",0),
58:("lz4.compress_block_with_dict_into(d, a, mut st.lc, mut o)",1),
60:("std.compress.deflate.inflate_with_scratch_into(d, dopt(p1), mut st.di, mut o)",1),
61:("std.compress.deflate.inflate_zlib_with_scratch_into(d, dopt(p1), mut st.di, mut o)",1),
62:("std.compress.zstd.decompress_with_scratch_into(d, p1, mut st.zd, mut o)",1),
63:("lz4.decompress_frame_with_scratch_into(d, p1, mut st.ld, mut o)",1),
64:("snappy.decompress_with_scratch_into(d, p1, mut st.sd, mut o)",1),
65:("snappy.decompress_frame_with_scratch_into(d, p1, mut st.sd, mut o)",1),
66:("zsd(d, p1, p2, mut st.zs, mut o)",1),
67:("zse(d, p2, mut st.ze, mut o)",1),
68:("std.compress.deflate.inflate_zlib_prefix_with_scratch_into(d, dopt(p1), mut st.di, mut o)",2),
69:("std.compress.deflate.inflate_prefix_with_scratch_into(d, dopt(p1), 32768u64, mut st.di, mut o)",2),
70:("lzloop(d, p1, mut st.lc)",1),71:("snloop(d, p1, mut st.sc)",1),72:("zsloop(d, p1, mut st.zc)",0),
}
s+='''
fn lzloop(d: [u8], n: u64, mut sc: lz4.CompressScratch) -> u64 fails { lz4.Error } {
    let bad = 0u64
    for i in 0..n {
        let o: Vec<u8> = Vec.new()
        lz4.compress_block_into(d, mut sc, mut o)?
        let r = lz4.decompress_block(o.view_of(), d.len)?
        if r.view_of() != d { bad = bad + 1u64 }
    }
    bad
}

fn snloop(d: [u8], n: u64, mut sc: snappy.CompressScratch) -> u64 fails { snappy.Error } {
    let bad = 0u64
    for i in 0..n {
        let o: Vec<u8> = Vec.new()
        snappy.compress_into(d, mut sc, mut o)?
        let r = snappy.decompress(o.view_of(), d.len)?
        if r.view_of() != d { bad = bad + 1u64 }
    }
    bad
}

fn zsloop(d: [u8], n: u64, mut sc: std.compress.zstd.CompressScratch) -> u64 {
    let bad = 0u64
    for i in 0..n {
        let o: Vec<u8> = Vec.new()
        std.compress.zstd.compress_with_scratch_into(d, mut sc, mut o)
        match (try std.compress.zstd.decompress(o.view_of(), d.len)) {
            .Ok(r) => { if r.view_of() != d { bad = bad + 1u64 } },
            .Err(_) => { bad = bad + 1000u64 },
        }
    }
    bad
}

fn zsd(d: [u8], max: u64, step: u64, mut dec: std.compress.zstd.Decoder, mut out: Vec<u8>) -> u64 fails { std.compress.zstd.Error } {
    dec.reset()
    let at = 0u64
    while at < d.len {
        let e = if at + step > d.len { d.len } else { at + step }
        dec.push(d[at..e], mut out)?
        at = e
    }
    dec.finish_reuse(mut out)?
}

fn zse(d: [u8], step: u64, mut e: std.compress.zstd.Encoder, mut out: Vec<u8>) -> u64 fails { std.compress.zstd.EncodeError } {
    e.reset()
    let at = 0u64
    while at < d.len {
        let n = if at + step > d.len { d.len } else { at + step }
        e.push(d[at..n], mut out)
        at = n
    }
    e.finish_reuse(mut out)?
    0u64
}

'''
for k,(e,t) in f.items():
    s+=f'fn op{k}(a: [u8], d: [u8], p1: u64, p2: u64, mut st: St, mut out: std.bytes.Bytes) {{\n    let o: Vec<u8> = Vec.new()\n    o.push_bytes(b"PFX")\n'
    if t==0: s+=f"    let n = {e}\n    let t = std.text.show(n)\n    let c = 0u8\n"
    else: s+=f"    let c = 0u8\n    let t = match (try {e}) {{\n        .Ok(v) => std.text.show(v),\n        .Err(e) => {{ c = 1u8; std.text.show(e) }},\n    }}\n"
    s+="    let r: Vec<u8> = Vec.new()\n    r.push_bytes(std.bytes.of_str(t).view_of())\n    r.push(10u8)\n    r.push_bytes(o.view_of())\n    emit(mut out, c, r.view_of())\n}\n\n"
s+="fn run(op: u8, a: [u8], d: [u8], p1: u64, p2: u64, mut st: St, mut out: std.bytes.Bytes) {\n    match op {\n"
for k in f: s+=f"        {k}u8 => op{k}(a, d, p1, p2, mut st, mut out),\n"
t=g.split("s+='''        _ => emit",1)[1].split("'''")[0]
s+="        _ => emit"+t
s=s.replace("p1, p2, mut o)\n","p1, p2, mut st, mut o)\n").replace("        let at = 0u64\n        while at + 17u64","""        let st = St {
            dc: std.compress.deflate.CompressScratch.new(), di: std.compress.deflate.InflateScratch.new(),
            zc: std.compress.zstd.CompressScratch.new(), zd: std.compress.zstd.DecompressScratch.new(),
            lc: lz4.CompressScratch.new(), ld: lz4.DecompressScratch.new(), sc: snappy.CompressScratch.new(), sd: snappy.DecompressScratch.new(),
            ze: std.compress.zstd.Encoder.with_options(std.compress.zstd.EncodeOptions { window_log: 15 }),
            zs: std.compress.zstd.Decoder.with_options(std.compress.zstd.DecodeOptions { max_window: 134217728u64 }),
        }
        let at = 0u64
        while at + 17u64""")
open('main.blood','w',newline='\n').write(s)
