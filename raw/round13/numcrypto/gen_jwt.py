import os
o='''/// Probe.
namespace pr_jwt

@derive(std.Json)
struct Any {
    pub exp: Option<f64>
}

fn alg(s: str) -> jwt.Algorithm {
    if s == "HS256" { return .HS256 }
    if s == "HS384" { return .HS384 }
    if s == "HS512" { return .HS512 }
    .EdDSA
}

fn hexd(s: str) -> Vec<u8> { std.enc.hex_decode_vec(s) ?? [] }

fn vkey(a: str, k: [u8]) -> jwt.VerifyingKey fails { jwt.Error } {
    if a == "HS256" { return jwt.VerifyingKey.hs256(k)? }
    if a == "HS384" { return jwt.VerifyingKey.hs384(k)? }
    if a == "HS512" { return jwt.VerifyingKey.hs512(k)? }
    jwt.VerifyingKey.ed25519_public(k)?
}

fn skey(a: str, k: [u8]) -> jwt.SigningKey fails { jwt.Error } {
    if a == "HS256" { return jwt.SigningKey.hs256(k)? }
    if a == "HS384" { return jwt.SigningKey.hs384(k)? }
    if a == "HS512" { return jwt.SigningKey.hs512(k)? }
    jwt.SigningKey.ed25519_seed(k)?
}

fn one(p: Vec<str>, mode: u64) -> str fails { jwt.Error } {
    let a = p[1]
    let k = hexd(p[2])
    let now = std.num.parse_i64(p[3]) ?? 0
    let lee = std.num.parse_u64(p[4]) ?? 0
    let key = vkey(a, k)?
    let v = jwt.Validation { allowed_algorithms: jwt.AlgorithmSet.only(alg(a)), now, leeway: lee, require_exp: false }
    if p[5] != "" { v.audience = .Some(p[5].clone()) }
    if p[6] != "" { v.issuer = .Some(p[6].clone()) }
    if mode == 0 {
        let t = jwt.verify(p[7], key, v)?
        return t.payload_json
    }
    if mode == 1 {
        let t = jwt.verify_claims(p[7], key, v)?
        return "ok"
    }
    let t = jwt.verify_typed<Any>(p[7], key, v)?
    "ok"
}

fn wrap(p: Vec<str>, mode: u64) -> str {
    try { "OK " + one(p, mode)? } catch { e => "$e" }
}

fn signit(p: Vec<str>) -> str fails { jwt.Error } {
    let k = skey(p[1], hexd(p[2]))?
    let h = jwt.Header.with_kid(alg(p[1]), p[3])
    let c = jwt.Claims.empty()
    c.iss = .Some(p[4].clone())
    c.sub = .Some(p[5].clone())
    c.aud = .Some(.Many([p[4].clone(), p[5].clone()]))
    c.exp = .Some(std.num.parse_i64(p[6]) ?? 0)
    let t = jwt.sign(h, c, k)?
    let u = jwt.sign_raw_payload(h, p[7], k)?
    "$t $u"
}

fn line(ln: str, mut o: std.bytes.Bytes) {
    let p = ln.split("\\t")
    while p.len() < 8 { p.push("") }
    if p[0] == "v" {
        o.push_str("${wrap(p, 0)}\\t${wrap(p, 1)}\\t${wrap(p, 2)}")
    } else {
        o.push_str(try { signit(p)? } catch { e => "$e" })
    }
    o.push_byte('\\n')
}

pub fn main() -> u8 needs { std.os.Libc } fails { std.os.Errno } {
    std.os.filter { s, mut o =>
        std.bytes.each_line(s, mut o) { ln, mut out =>
            line(std.bytes.to_str(ln) ?? "bad", mut out)
        }
    }?
    0
}
'''.replace('"OK " + one(p, mode)?','"OK ${one(p, mode)?}"')
os.makedirs("apps/pr_jwt",exist_ok=True)
open("apps/pr_jwt/main.blood","w").write(o)
open("apps/pr_jwt/package.blood","w").write('Package {\n    name: "pr_jwt"\n    src: "."\n    entry: "pr_jwt.main"\n    ffi: Ffi {}\n    deps: [Dep { name: "jwt" }]\n}\n')
x='''/// Probe extras.
namespace pr_ext

fn u6(s: str) -> u64 { std.num.parse_u64(s) ?? 0 }

fn hx(x: u64) -> str {
    let s = ""
    std.text.push_hex_u64(mut s, x, 16)
    s
}

fn run(p: Vec<str>) -> str {
    let m = p[0]
    if m == "f16" {
        let w = u6(p[1]).to_u32()
        let d = u6(p[2])
        let h = u6(p[3]).to_u16()
        return "${std.f32.from_bits(w).to_f16().to_bits()} ${std.f64.from_bits(d).to_f16().to_bits()} ${std.f16.from_bits(h).to_f32().to_bits()} ${std.f16.from_bits(h).to_f64().to_bits()} ${std.f32.from_bits(w).to_f64().to_bits()}"
    }
    if m == "f32c" {
        let x = std.f32.from_bits(u6(p[1]).to_u32())
        return "${x.to_u8()} ${x.to_i8()} ${x.to_u16()} ${x.to_i16()} ${x.to_u32()} ${x.to_i32()} ${x.to_u64()} ${x.to_i64()}"
    }
    if m == "b3" {
        let d = std.enc.hex_decode_vec(p[1]) ?? []
        let h = std.hash.Blake3.new()
        let c = u6(p[2])
        let at: u64 = 0
        while c > 0 && at + c < d.len() {
            h.update(d[at..at + c])
            at += c
        }
        h.update(d[at..d.len()])
        let k: [u8; 32] = [7; 32]
        return "${std.enc.hex_str(h.finish())} ${std.enc.hex_str(std.hash.blake3(d))} ${std.enc.hex_str(std.hash.blake3_keyed(k, d))} ${std.enc.hex_str(std.hash.blake3_derive_key("ctx", d))} ${std.hash.xxh64(d, c)} ${std.hash.crc32(d)} ${std.hash.crc32c(d)}"
    }
    if m == "alloc" {
        let a = decimal.Decimal.parse(p[1]) ?? decimal.Decimal.zero()
        let w: Vec<u64> = []
        for i in 3..p.len() { w.push(u6(p[i])) }
        return try {
            let v = decimal.Decimal.allocate(a, w, u6(p[2]).to_u8())?
            let s = ""
            for x in v { s.push("${x.to_str()} ") }
            s
        } catch {
            decimal.InvalidScale { .. } => "S",
            std.Malformed { .. } => "M",
            decimal.Inexact {} => "I",
            std.Overflow {} => "O",
        }
    }
    if m == "sum" {
        let v: Vec<decimal.Decimal> = []
        for i in 1..p.len() { v.push(decimal.Decimal.parse(p[i]) ?? decimal.Decimal.zero()) }
        return match (try decimal.Decimal.sum(v)) {
            .Ok(x) => x.to_str(),
            .Err(_) => "O",
        }
    }
    if m == "js" {
        let e = try { std.json.decode<decimal.Decimal>(p[1])?.to_str() } catch { std.json.Bad { .. } => "B" }
        let x = decimal.Decimal.parse(p[2]) ?? decimal.Decimal.zero()
        let y = decimal.Decimal.parse(p[3]) ?? decimal.Decimal.zero()
        let b = x.to_le_bytes()
        let c = decimal.Decimal.from_le_bytes(b) catch { std.Malformed { .. } => decimal.Decimal.zero() }
        let d = decimal.Decimal.from_be_bytes(x.to_be_bytes()) catch { std.Malformed { .. } => decimal.Decimal.zero() }
        return "$e ${std.enc.hex_str(b)} ${c.to_str()} ${d.to_str()} ${x.encode_json_number()} ${std.json.encode(x)} ${x.saturating_add(y).to_str()} ${x.saturating_sub(y).to_str()} ${x.saturating_mul(y).to_str()}"
    }
    if m == "ff" {
        return try { decimal.Decimal.from_f64(std.f64.from_bits(u6(p[1])))?.to_str() } catch {
            std.Malformed { .. } => "M",
            std.Overflow {} => "O",
        }
    }
    if m == "lerp" {
        let a = std.f64.from_bits(u6(p[1]))
        let b = std.f64.from_bits(u6(p[2]))
        let t = std.f64.from_bits(u6(p[3]))
        let t2 = std.f64.from_bits(u6(p[4]))
        return "${hx(a.lerp(b, t).to_bits())} ${hx(a.lerp(b, t2).to_bits())} ${hx(a.lerp(b, 0.0).to_bits())} ${hx(a.lerp(b, 1.0).to_bits())} ${hx(a.lerp(a, t).to_bits())} ${hx(a.smoothstep(b, t).to_bits())}"
    }
    "?"
}

pub fn main() -> u8 needs { std.os.Libc } fails { std.os.Errno } {
    std.os.filter { s, mut o =>
        std.bytes.each_line(s, mut o) { ln, mut out =>
            let p = (std.bytes.to_str(ln) ?? "bad").split("\\t")
            out.push_str(run(p))
            out.push_byte('\\n')
        }
    }?
    0
}
'''
os.makedirs("apps/pr_ext",exist_ok=True)
open("apps/pr_ext/main.blood","w").write(x)
open("apps/pr_ext/package.blood","w").write('Package {\n    name: "pr_ext"\n    src: "."\n    entry: "pr_ext.main"\n    ffi: Ffi {}\n    deps: [Dep { name: "decimal" }]\n}\n')
