# generates main.blood
simple = {  # op: expr failing
 1:"std.compress.deflate.inflate(d, dopt(p1))",
 2:"std.compress.deflate.inflate_zlib(d, dopt(p1))",
 3:"zlib_exact(d, p1)",
 4:"gz_stream(d, p1, p2)",
 6:"std.compress.zstd.decompress(d, p1)",
 7:"zstd_stream(d, p1, p2)",
 8:"zstd_dict_dec(a, d, p1)",
 9:"lz4.decompress_block(d, p1)",
 10:"lz4.decompress_frame(d, p1)",
 11:"lz4_slice(d, p1)",
 12:"snappy.decompress(d, p1)",
 13:"snappy.decompress_frame(d, p1)",
 14:"snappy_stream(d, p1, p2)",
 15:"brotli.decompress(d, p1)",
 16:"xz.decompress(d, p1)",
 17:"snappy_slice(d, p1)",
 18:"lz4_block_dict_dec(a, d, p1)",
 19:"zstd_stream_dict(a, d, p1, p2)",
 20:"deflate_prefix(d, p1)",
 21:"gz_bounded(d, p1, p2)",
 22:"zstd_bounded(d, p1, p2)",
 23:"zlib_consumed(d, p1)",
 40:"lz4.compress_block(d)",
 41:"lz4.compress_block_with_dict(d, a)",
 42:"snappy.compress(d)",
 43:"zstd_enc(d, p1, p2, a)",
 44:"zstd_dict_comp(a, d, p1)",
 45:"lz4_accel(d, p1)",
}
inf = {
 30:"std.compress.deflate.deflate_level(d, p1.to_u8())",
 31:"std.compress.deflate.deflate_zlib_level(d, p1.to_u8())",
 32:"std.compress.gzip.compress_level(d, p1.to_u8())",
 33:"std.compress.zstd.compress(d)",
 34:"lz4_frame(d, p1, p2)",
 35:"snappy.compress_frame(d)",
 36:"snappy_enc_stream(d, p1)",
 37:"xz_enc(d, p1)",
}
s = r'''/// Probe: length-prefixed codec cases.
namespace pr_comp

fn u32_at(s: [u8], at: u64) -> u64 {
    s[at].to_u64() | (s[at + 1].to_u64() << 8u64) | (s[at + 2].to_u64() << 16u64) | (s[at + 3].to_u64() << 24u64)
}

fn put32(mut out: std.bytes.Bytes, n: u64) {
    out.push_byte((n & 255u64).to_u8())
    out.push_byte(((n >> 8u64) & 255u64).to_u8())
    out.push_byte(((n >> 16u64) & 255u64).to_u8())
    out.push_byte(((n >> 24u64) & 255u64).to_u8())
}

fn emit(mut out: std.bytes.Bytes, st: u8, v: [u8]) {
    out.push_byte(st)
    put32(mut out, v.len)
    out.push_bytes(v)
}

fn dopt(max: u64) -> std.compress.deflate.Options {
    std.compress.deflate.Options { max_out: max }
}

fn zlib_exact(d: [u8], n: u64) -> Vec<u8> fails { std.compress.deflate.Error } {
    std.compress.deflate.inflate_into_exact(d, n, 1000000u64)?
}

fn chunk_end(at: u64, step: u64, len: u64) -> u64 {
    let s = if step == 0u64 { 1u64 } else { step }
    if at + s > len { len } else { at + s }
}

fn gz_stream(d: [u8], max: u64, step: u64) -> Vec<u8> fails { std.compress.gzip.Error } {
    let dec = std.compress.gzip.Decoder.with_options(std.compress.gzip.Options { max_out: max })
    let out: Vec<u8> = Vec.new()
    let at = 0u64
    while at < d.len {
        let e = chunk_end(at, step, d.len)
        dec.push_bounded(d[at..e], 0u64, mut out)?
        at = e
    }
    dec.finish(mut out)?
    out
}

fn gz_bounded(d: [u8], max: u64, step: u64) -> Vec<u8> fails { std.compress.gzip.Error } {
    let dec = std.compress.gzip.Decoder.with_options(std.compress.gzip.Options { max_out: max })
    let out: Vec<u8> = Vec.new()
    let at = 0u64
    let inner = (step * 7u64) % 97u64 + 1u64
    while at < d.len {
        let e = chunk_end(at, step, d.len)
        dec.push_bounded(d[at..e], inner, mut out)?
        at = e
        loop {
            let r = dec.push_bounded(b"", inner, mut out)?
            if r.1 == 0u64 { break }
        }
    }
    loop {
        let n = dec.finish_bounded(inner, mut out)?
        if n == 0u64 { break }
    }
    dec.finish(mut out)?
    out
}

fn zstd_stream(d: [u8], max: u64, step: u64) -> Vec<u8> fails { std.compress.zstd.Error } {
    let dec = std.compress.zstd.Decoder.with_options(std.compress.zstd.DecodeOptions { max_out: max, max_window: 134217728u64 })
    let out: Vec<u8> = Vec.new()
    let at = 0u64
    while at < d.len {
        let e = chunk_end(at, step, d.len)
        dec.push(d[at..e], mut out)?
        at = e
    }
    dec.finish(mut out)?
    out
}

fn zstd_bounded(d: [u8], max: u64, step: u64) -> Vec<u8> fails { std.compress.zstd.Error } {
    let dec = std.compress.zstd.Decoder.with_options(std.compress.zstd.DecodeOptions { max_out: max, max_window: 134217728u64 })
    let out: Vec<u8> = Vec.new()
    let at = 0u64
    let inner = (step * 7u64) % 97u64 + 1u64
    while at < d.len {
        let e = chunk_end(at, step, d.len)
        let r = dec.push_bounded(d[at..e], inner, mut out)?
        at = at + r.0
    }
    loop {
        let r = dec.push_bounded(b"", inner, mut out)?
        if r.1 == 0u64 { break }
    }
    dec.finish(mut out)?
    out
}

fn zstd_dict_dec(a: [u8], d: [u8], max: u64) -> Vec<u8> fails { std.compress.zstd.Error } {
    let dict = std.compress.zstd.Dict.parse(a)?
    std.compress.zstd.decompress_with_dict(d, dict, max)?
}

fn zstd_stream_dict(a: [u8], d: [u8], max: u64, step: u64) -> Vec<u8> fails { std.compress.zstd.Error } {
    let dict = std.compress.zstd.Dict.parse(a)?
    let dec = std.compress.zstd.Decoder.with_dict(std.compress.zstd.DecodeOptions { max_out: max, max_window: 134217728u64 }, dict)
    let out: Vec<u8> = Vec.new()
    let at = 0u64
    while at < d.len {
        let e = chunk_end(at, step, d.len)
        dec.push(d[at..e], mut out)?
        at = e
    }
    dec.finish(mut out)?
    out
}

fn zstd_dict_comp(a: [u8], d: [u8], wl: u64) -> Vec<u8> fails { std.compress.zstd.Error } {
    let dict = std.compress.zstd.Dict.parse(a)?
    std.compress.zstd.compress_with_dict_options(d, dict, std.compress.zstd.EncodeOptions { window_log: wl })
}

fn zstd_enc(d: [u8], wl: u64, step: u64, a: [u8]) -> Vec<u8> fails { std.compress.zstd.EncodeError } {
    let fl = if a.len > 0 { a[0u64].to_u64() } else { 0u64 }
    let cs: Option<u64> = if fl & 1u64 == 1u64 { .Some(d.len) } else { .None }
    let e = std.compress.zstd.Encoder.with_options(std.compress.zstd.EncodeOptions { window_log: wl, checksum: fl & 2u64 == 2u64, content_size: cs })
    let out: Vec<u8> = Vec.new()
    let at = 0u64
    while at < d.len {
        let n = chunk_end(at, step, d.len)
        e.push(d[at..n], mut out)
        if fl & 4u64 == 4u64 { e.flush(mut out) }
        at = n
    }
    e.finish(mut out)?
    out
}

fn lz4_slice(d: [u8], n: u64) -> Vec<u8> fails { lz4.Error } {
    let buf: Vec<u8> = Vec.with_capacity(n)
    for _ in 0..n { buf.push(0u8) }
    let k = lz4.decompress_frame_slice(d, mut buf[..])?
    buf.truncate(k)
    buf
}

fn lz4_block_dict_dec(a: [u8], d: [u8], n: u64) -> Vec<u8> fails { lz4.Error } {
    let buf: Vec<u8> = Vec.with_capacity(n + a.len)
    buf.push_bytes(a)
    for _ in 0..n { buf.push(0u8) }
    let k = lz4.decompress_block_slice_at(d, mut buf[..], a.len)?
    let out: Vec<u8> = Vec.new()
    out.push_bytes(buf[a.len..a.len + k])
    out
}

fn lz4_accel(d: [u8], acc: u64) -> Vec<u8> fails { lz4.Error } {
    let n = lz4.compress_bound(d.len)
    let buf: Vec<u8> = Vec.with_capacity(n)
    for _ in 0..n { buf.push(0u8) }
    let sc = lz4.CompressScratch.new()
    let k = lz4.compress_block_slice_accel(d, mut buf[..], acc.to_u32(), mut sc)?
    buf.truncate(k)
    buf
}

fn lz4_frame(d: [u8], bs: u64, fl: u64) -> Vec<u8> {
    let b: lz4.BlockSize = if bs == 0u64 { .K64 } else if bs == 1u64 { .K256 } else if bs == 2u64 { .M1 } else { .M4 }
    lz4.compress_frame_with_options(d, lz4.FrameOptions { block_size: b, content_size: fl & 1u64 == 1u64, content_checksum: fl & 2u64 == 2u64, block_checksum: fl & 4u64 == 4u64 })
}

fn snappy_slice(d: [u8], n: u64) -> Vec<u8> fails { snappy.Error } {
    let buf: Vec<u8> = Vec.with_capacity(n)
    for _ in 0..n { buf.push(0u8) }
    let k = snappy.decompress_frame_slice(d, mut buf[..])?
    buf.truncate(k)
    buf
}

fn snappy_stream(d: [u8], max: u64, step: u64) -> Vec<u8> fails { snappy.Error } {
    let dec = snappy.FrameDecoder.new(max)
    let out: Vec<u8> = Vec.new()
    let at = 0u64
    while at < d.len {
        let e = chunk_end(at, step, d.len)
        dec.feed_into(d[at..e], mut out)?
        at = e
    }
    dec.finish()?
    out
}

fn snappy_enc_stream(d: [u8], step: u64) -> Vec<u8> {
    let enc = snappy.FrameEncoder.new()
    let out: Vec<u8> = Vec.new()
    let at = 0u64
    while at < d.len {
        let e = chunk_end(at, step, d.len)
        enc.write_into(d[at..e], mut out)
        at = e
    }
    enc.finish_into(mut out)
    out
}

fn xz_enc(d: [u8], c: u64) -> Vec<u8> {
    let ck: xz.Check = if c == 0u64 { .None } else if c == 1u64 { .Crc32 } else if c == 4u64 { .Crc64 } else { .Sha256 }
    xz.compress_with(d, xz.EncodeOptions { check: ck })
}

fn deflate_prefix(d: [u8], n: u64) -> Vec<u8> fails { std.compress.deflate.Error } {
    let out: Vec<u8> = Vec.new()
    let r = std.compress.deflate.inflate_zlib_prefix_into(d, dopt(n), mut out)?
    let t: Vec<u8> = Vec.new()
    t.push_bytes(std.bytes.of_str(std.text.show(r)).view_of())
    t.push(10u8)
    t.push_bytes(out[..])
    t
}

fn zlib_consumed(d: [u8], n: u64) -> Vec<u8> fails { std.compress.deflate.Error } {
    let out: Vec<u8> = Vec.new()
    let r = std.compress.deflate.inflate_zlib_consumed_into(d, dopt(n), mut out)?
    let t: Vec<u8> = Vec.new()
    t.push_bytes(std.bytes.of_str(std.text.show(r)).view_of())
    t.push(10u8)
    t.push_bytes(out[..])
    t
}

'''
for k,e in simple.items():
    s+=f'''fn op{k}(a: [u8], d: [u8], p1: u64, p2: u64, mut out: std.bytes.Bytes) {{
    match (try {e}) {{
        .Ok(v) => emit(mut out, 0u8, v[..]),
        .Err(e) => emit(mut out, 1u8, std.bytes.of_str(std.text.show(e)).view_of()),
    }}
}}

'''
s+="fn run(op: u8, a: [u8], d: [u8], p1: u64, p2: u64, mut out: std.bytes.Bytes) {\n    match op {\n"
for k in simple: s+=f"        {k}u8 => op{k}(a, d, p1, p2, mut out),\n"
for k,e in inf.items(): s+=f"        {k}u8 => emit(mut out, 0u8, ({e})[..]),\n"
s+='''        _ => emit(mut out, 2u8, b""),
    }
}

pub fn main() -> u8 needs { std.os.Libc } fails { std.os.Errno } {
    std.os.filter { s, mut o =>
        let at = 0u64
        while at + 17u64 <= s.len {
            let op = s[at]
            let p1 = u32_at(s, at + 1u64)
            let p2 = u32_at(s, at + 5u64)
            let al = u32_at(s, at + 9u64)
            let dl = u32_at(s, at + 13u64)
            at = at + 17u64
            run(op, s[at..at + al], s[at + al..at + al + dl], p1, p2, mut o)
            at = at + al + dl
        }
    }?
    0
}
'''
open('main.blood','w',newline='\n').write(s)
