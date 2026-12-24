g=open('gen.py').read()
s=g.split("s = r'''",1)[1].split('fn dopt(')[0].replace('pr_comp','pr_arch').replace('/// Probe: length-prefixed codec cases.','/// Probe: archives.')
s+=r'''
fn puts(mut o: Vec<u8>, v: [u8]) {
    let n = v.len
    for i in 0..4u64 { o.push(((n >> (i * 8u64)) & 255u64).to_u8()) }
    o.push_bytes(v)
}

fn putn(mut o: Vec<u8>, n: u64) { puts(mut o, std.bytes.of_str(std.text.show(n)).view_of()) }

fn zread(d: [u8]) -> Vec<u8> fails { zip.Error } {
    let opts = zip.Options { max_entries: 200000u64 }
    let a = zip.Archive.from_bytes_with(d, opts)?
    let o: Vec<u8> = Vec.new()
    let n = a.entries().len
    for i in 0..n {
        puts(mut o, std.bytes.of_str(a.entries()[i].path).view_of())
        puts(mut o, std.bytes.of_str(std.text.show(a.entries()[i].method)).view_of())
        putn(mut o, a.entries()[i].crc32.to_u64())
        putn(mut o, a.entries()[i].external_attrs.to_u64())
        match (try a.bytes_at(i, opts)) {
            .Ok(v) => puts(mut o, v.view_of()),
            .Err(e) => puts(mut o, std.bytes.of_str(std.text.show(e)).view_of()),
        }
    }
    o
}

fn zrewrite(d: [u8]) -> Vec<u8> fails { zip.Error } {
    let a = zip.Archive.from_bytes_with(d, zip.Options { max_entries: 200000u64 })?
    a.to_bytes()
}

fn zbuild(d: [u8]) -> Vec<u8> fails { zip.Error } {
    let a = zip.Archive.new()
    let at = 0u64
    while at < d.len {
        let k = d[at]
        let nl = u32_at(d, at + 1u64)
        let dl = u32_at(d, at + 5u64)
        at = at + 9u64
        let name = std.bytes.to_str(d[at..at + nl]) ?? "bad"
        if k == 2u8 {
            a.remove(name)
        } else {
            a.put(name, d[at + nl..at + nl + dl], if k == 0u8 { zip.Method.Stored } else { zip.Method.Deflated })?
        }
        at = at + nl + dl
    }
    a.to_bytes()
}

fn topt(p: u64) -> tar.Options {
    if p == 0u64 { tar.Options.standard() } else if p == 1u64 { tar.Options.extract() } else { tar.Options.raw() }
}

struct Ent {
    h: tar.Header
    data: Vec<u8>
}

fn tents(d: [u8], p1: u64, step: u64) -> Vec<Ent> fails { tar.Error } {
    let r = tar.Reader.with_options(topt(p1))
    let o: Vec<Ent> = Vec.new()
    let at = 0u64
    while at < d.len {
        let e = if at + step > d.len { d.len } else { at + step }
        r.push(d[at..e])
        at = e
        loop {
            match r.next()? {
                .Entry { header } => o.push(Ent { h: header, data: Vec.new() }),
                .Data { at: a, len: l } => {
                    let k = o.len() - 1u64
                    o[k].data.push_bytes(r.buffer()[a..a + l])
                },
                .EntryEnd => {},
                .NeedMore | .End => break,
            }
        }
    }
    r.expect_end()?
    o
}

fn tread(d: [u8], p1: u64, step: u64) -> Vec<u8> fails { tar.Error } {
    let es = tents(d, p1, step)?
    let o: Vec<u8> = Vec.new()
    for e in es {
        puts(mut o, std.bytes.of_str(e.h.path).view_of())
        puts(mut o, std.bytes.of_str(e.h.link).view_of())
        puts(mut o, std.bytes.of_str(std.text.show(e.h.kind)).view_of())
        putn(mut o, e.h.size)
        putn(mut o, e.h.mode.to_u64())
        putn(mut o, e.h.uid)
        putn(mut o, e.h.gid)
        puts(mut o, std.bytes.of_str(std.text.show(e.h.mtime)).view_of())
        putn(mut o, e.h.mtime_nsec.to_u64())
        puts(mut o, std.bytes.of_str(e.h.uname).view_of())
        puts(mut o, std.bytes.of_str(e.h.gname).view_of())
        puts(mut o, e.data.view_of())
    }
    o
}

fn twrite(d: [u8], f: u64) -> Vec<u8> fails { tar.Error } {
    let es = tents(d, 2u64, 65536u64)?
    let w = tar.Writer.for_format(if f == 0u64 { tar.Format.Pax } else if f == 1u64 { tar.Format.Ustar } else { tar.Format.Gnu }, topt(2u64))
    let o: Vec<u8> = Vec.new()
    for e in es { w.write_entry(e.h, e.data.view_of(), mut o)? }
    w.finish(mut o)?
    o
}

'''
s+=r'''
fn tglob(a: [u8], d: [u8], f: u64, ns: u64) -> Vec<u8> fails { tar.Error } {
    let es = tents(d, 2u64, 65536u64)?
    let g = tar.Globals.empty()
    if f & 1u64 != 0u64 { g.uid = .Some(1000u64) }
    if f & 2u64 != 0u64 { g.gid = .Some(4294967294u64) }
    if f & 4u64 != 0u64 { g.uname = .Some("root") }
    if f & 8u64 != 0u64 { g.gname = .Some("grp") }
    if f & 16u64 != 0u64 { g.mtime = .Some(1i64); g.mtime_nsec = ns.to_u32() }
    if f & 32u64 != 0u64 { g.size = .Some(5u64) }
    if f & 64u64 != 0u64 { g.linkpath = .Some("lnk") }
    if f & 128u64 != 0u64 { g.path = .Some("pth") }
    let w = tar.Writer.with_globals(g, topt(2u64))
    let o: Vec<u8> = Vec.new()
    for e in es { w.write_entry(e.h, e.data.view_of(), mut o)? }
    w.finish(mut o)?
    o
}

fn tskip(d: [u8], step: u64) -> Vec<u8> fails { tar.Error } {
    let r = tar.Reader.with_options(topt(2u64))
    let o: Vec<u8> = Vec.new()
    let at = 0u64
    while at < d.len {
        let e = if at + step > d.len { d.len } else { at + step }
        r.push(d[at..e])
        at = e
        loop {
            match r.next()? {
                .Entry { header } => { puts(mut o, std.bytes.of_str(header.path).view_of()); putn(mut o, header.size) },
                .Data { at: a, len: l } => {},
                .EntryEnd => {},
                .NeedMore | .End => break,
            }
        }
        at = at + r.skip_data()
    }
    r.expect_end()?
    o
}

'''
simple={12:"tglob(a, d, p1, p2)",13:"tskip(d, p1)",1:"zread(d)",2:"zrewrite(d)",3:"zbuild(d)",10:"tread(d, p1, p2)",11:"twrite(d, p1)"}
tail=g.split("for k,e in simple.items():",1)[1]
tail="for k,e in simple.items():"+tail
inf={}
exec(tail)
