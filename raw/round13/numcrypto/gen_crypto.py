import os
hs=[("Sha1","sha1",20),("Sha256","sha256",32),("Sha384","sha384",48),("Sha512","sha512",64),("Sha3_224","sha3_224",28),("Sha3_256","sha3_256",32),("Sha3_384","sha3_384",48),("Sha3_512","sha3_512",64),("Keccak256","keccak256",32)]
o='''/// Probe: records of op:u8 nargs:u8 (len:u32 bytes)* -> status:u8 len:u32 bytes.
namespace pr_crypto

fn k32(b: [u8]) -> [u8; 32] {
    let r: [u8; 32] = [0; 32]
    for i in 0..32 { r[i] = b[i] }
    r
}

fn k12(b: [u8]) -> [u8; 12] {
    let r: [u8; 12] = [0; 12]
    for i in 0..12 { r[i] = b[i] }
    r
}

fn k16(b: [u8]) -> [u8; 16] {
    let r: [u8; 16] = [0; 16]
    for i in 0..16 { r[i] = b[i] }
    r
}

fn n(b: [u8]) -> u64 { std.bytes.load_u64_le(b, 0) }

fn n32(b: [u8]) -> u32 { std.bytes.load_u64_le(b, 0).to_u32() }

fn emit(mut o: std.bytes.Bytes, b: [u8]) {
    o.push_byte(1)
    o.push_u32_le(b.len.to_u32())
    o.push_bytes(b)
}

fn bad(mut o: std.bytes.Bytes, code: u8) {
    o.push_byte(0)
    o.push_u32_le(1)
    o.push_byte(code)
}

'''
def split(h, upd="h.update"):
    return f'''    let at: u64 = 0
    let i: u64 = 0
    while i + 4 <= sp.len {{
        let want = std.bytes.load_u32_le(sp, i).to_u64()
        let to = if at + want > d.len {{ d.len }} else {{ at + want }}
        h.update(d[at..to])
        at = to
        i += 4
    }}
    h.update(d[at..d.len])
'''
for T,f,L in hs:
    fork = "" if f in("sha1","sha256","sha384","sha512") else ""
    o+=f'''fn h_{f}(d: [u8], sp: [u8], mut o: std.bytes.Bytes) {{
    let h = std.crypto.{T}.new()
{split("h")}    let a: [u8; {L}] = [0; {L}]
    h.finish_into(mut a)
    let b = h.finish()
    let c = std.crypto.{f}(d)
    if a != b || b != c {{
        o.push_byte(2)
        o.push_u32_le({L})
        o.push_bytes(b)
    }} else {{
        emit(mut o, b)
    }}
}}

'''
for T,f,L in [("HmacSha256","hmac_sha256",32),("HmacSha384","hmac_sha384",48),("HmacSha512","hmac_sha512",64)]:
    o+=f'''fn m_{f}(k: [u8], d: [u8], sp: [u8], mut o: std.bytes.Bytes) {{
    let h = std.crypto.{T}.new(k)
{split("h")}    let g = h.fork()
    let a: [u8; {L}] = [0; {L}]
    h.finish_into(mut a)
    let b = g.finish()
    let c = std.crypto.{f}(k, d)
    if a != b || b != c || !std.crypto.{f}_verify(k, d, c) {{
        o.push_byte(2)
        o.push_u32_le(1)
        o.push_byte(0)
    }} else {{
        emit(mut o, b)
    }}
}}

'''
for T,f in [("Blake2b","blake2b"),("Blake2s","blake2s")]:
    o+=f'''fn m_{f}(k: [u8], d: [u8], sp: [u8], ol: u64, mut o: std.bytes.Bytes) fails {{ std.crypto.{T}Error }} {{
    let h = std.crypto.{T}.new_keyed(k, ol)?
{split("h")}    let a: Vec<u8> = Vec.filled(ol, 0)
    h.finish_into(mut a[0..ol])
    let c = std.crypto.{f}_keyed(k, d, ol)?
    if a != c {{
        o.push_byte(2)
        o.push_u32_le(1)
        o.push_byte(0)
    }} else {{
        emit(mut o, a)
    }}
}}

'''
for T,f in [("Shake128","shake128"),("Shake256","shake256")]:
    o+=f'''fn x_{f}(d: [u8], sp: [u8], ol: u64, sq: [u8], mut o: std.bytes.Bytes) {{
    let h = std.crypto.{T}.new()
{split("h")}    let r = std.bytes.Bytes.zeroed(ol)
    let p: u64 = 0
    let j: u64 = 0
    while j + 4 <= sq.len {{
        let want = std.bytes.load_u32_le(sq, j).to_u64()
        let to = if p + want > ol {{ ol }} else {{ p + want }}
        h.squeeze(mut r.slice_mut(p, to))
        p = to
        j += 4
    }}
    h.squeeze(mut r.slice_mut(p, ol))
    let c = std.crypto.{f}(d, ol)
    if r.view_of() != c {{
        o.push_byte(2)
        o.push_u32_le(1)
        o.push_byte(0)
    }} else {{
        emit(mut o, c)
    }}
}}

'''
o+='''fn aerr(e: std.crypto.AeadError) -> u8 {
    match e {
        .BadTag => 1,
        .InvalidKeyLength => 2,
        .InvalidNonceLength => 3,
        .InputTooLong => 4,
    }
}

fn variant(v: u64) -> std.crypto.Argon2Variant {
    if v == 0 { return .Argon2d }
    if v == 1 { return .Argon2i }
    .Argon2id
}

fn run(op: u8, src: [u8], sp: [u64], mut o: std.bytes.Bytes) {
    let a0 = src[sp[0]..sp[1]]
    let a1 = src[sp[2]..sp[3]]
    let a2 = src[sp[4]..sp[5]]
    let a3 = src[sp[6]..sp[7]]
    let a4 = src[sp[8]..sp[9]]
    let a5 = src[sp[10]..sp[11]]
    let a6 = src[sp[12]..sp[13]]
    let a7 = src[sp[14]..sp[15]]
'''
for i,(T,f,L) in enumerate(hs): o+=f"    if op == {i+1} {{ h_{f}(a0, a1, mut o) }}\n"
o+='''    if op == 10 { emit(mut o, std.crypto.md5(a0)) }
    if op == 11 { x_shake128(a0, a1, n(a2), a3, mut o) }
    if op == 12 { x_shake256(a0, a1, n(a2), a3, mut o) }
    if op == 13 {
        match (try m_blake2b(a0, a1, a2, n(a3), mut o)) {
            .Ok(_) => (),
            .Err(_) => bad(mut o, 1),
        }
    }
    if op == 14 {
        match (try m_blake2s(a0, a1, a2, n(a3), mut o)) {
            .Ok(_) => (),
            .Err(_) => bad(mut o, 1),
        }
    }
    if op == 15 { emit(mut o, std.crypto.hmac_sha1(a0, a1)) }
    if op == 16 { m_hmac_sha256(a0, a1, a2, mut o) }
    if op == 17 { m_hmac_sha384(a0, a1, a2, mut o) }
    if op == 18 { m_hmac_sha512(a0, a1, a2, mut o) }
'''
for i,h in enumerate(("sha256","sha384","sha512")):
    o+=f'''    if op == {20+i} {{
        let prk = std.crypto.hkdf_{h}_extract(a0, a1)
        match (try std.crypto.hkdf_{h}_expand(prk, a2, n(a3))) {{
            .Ok(v) => emit(mut o, v),
            .Err(_) => bad(mut o, 1),
        }}
    }}
'''
for i,h in enumerate(("sha1","sha256","sha512")):
    o+=f'''    if op == {23+i} {{
        match (try std.crypto.pbkdf2_hmac_{h}(a0, a1, n32(a2), n(a3))) {{
            .Ok(v) => emit(mut o, v),
            .Err(_) => bad(mut o, 1),
        }}
    }}
'''
o+='''    if op == 26 {
        match (try std.crypto.ScryptParams.new(n(a2).to_u8(), n32(a3), n32(a4))) {
            .Ok(p) => {
                match (try std.crypto.scrypt(a0, a1, p, n(a5))) {
                    .Ok(v) => emit(mut o, v),
                    .Err(_) => bad(mut o, 2),
                }
            },
            .Err(_) => bad(mut o, 1),
        }
    }
    if op == 27 {
        // a4 = variant,mem,iter,par,outlen as u64s
        let p = std.crypto.Argon2Params {
            mem_kib: std.bytes.load_u64_le(a4, 8).to_u32(),
            iterations: std.bytes.load_u64_le(a4, 16).to_u32(),
            parallelism: std.bytes.load_u64_le(a4, 24).to_u32(),
            variant: variant(std.bytes.load_u64_le(a4, 0)),
        }
        match (try std.crypto.argon2(a0, a1, a2, a3, p, std.bytes.load_u64_le(a4, 32))) {
            .Ok(v) => emit(mut o, v),
            .Err(_) => bad(mut o, 1),
        }
    }
    if op == 30 {
        // gcm seal: key nonce aad plain ; three paths compared
        let out = std.bytes.Bytes.new()
        match (try std.crypto.aes_gcm_seal(a0, a1, a2, a3, mut out)) {
            .Ok(_) => {
                match (try std.crypto.AesGcmKey.new(a0)) {
                    .Ok(k) => {
                        let o2 = std.bytes.Bytes.new()
                        let o3 = std.bytes.Bytes.zeroed(a3.len + 16)
                        let o4 = std.bytes.Bytes.new()
                        let c1 = a3.len / 3
                        let c2 = c1 + a3.len / 2
                        let r2 = (try k.seal(a1, a2, a3, mut o2)) is .Ok(_)
                        let r3 = (try k.seal_into(k12(a1), a2, a3, mut o3.slice_mut(0, a3.len + 16))) is .Ok(_)
                        let r4 = (try k.seal_spans(k12(a1), a2, a3[0..c1], a3[c1..c2], a3[c2..a3.len], mut o4)) is .Ok(_)
                        if !r2 || !r3 || !r4 || o2.view_of() != out.view_of() || o3.view_of() != out.view_of() || o4.view_of() != out.view_of() {
                            o.push_byte(2)
                            o.push_u32_le(1)
                            o.push_byte(0)
                        } else {
                            emit(mut o, out.view_of())
                        }
                    },
                    .Err(e) => bad(mut o, aerr(e)),
                }
            },
            .Err(e) => bad(mut o, aerr(e)),
        }
    }
    if op == 31 {
        let out = std.bytes.Bytes.new()
        out.push_str("pre")
        let r = (try std.crypto.aes_gcm_open(a0, a1, a2, a3, mut out)) is .Ok(_)
        let o2 = std.bytes.Bytes.new()
        let r2 = false
        if (try std.crypto.AesGcmKey.new(a0)) is .Ok(k) {
            r2 = (try k.open(a1, a2, a3, mut o2)) is .Ok(_)
        }
        if r != r2 || (r && out.view_range(3, out.len()) != o2.view_of()) || (!r && out.len() != 3) {
            o.push_byte(2)
            o.push_u32_le(1)
            o.push_byte(0)
        } else if r {
            emit(mut o, o2.view_of())
        } else {
            bad(mut o, 1)
        }
    }
    if op == 32 {
        let out = std.bytes.Bytes.new()
        let o3 = std.bytes.Bytes.zeroed(a3.len + 16)
        let o4 = std.bytes.Bytes.new()
        let c1 = a3.len / 3
        let c2 = c1 + a3.len / 2
        let r1 = (try std.crypto.chacha20_poly1305_seal(k32(a0), k12(a1), a2, a3, mut out)) is .Ok(_)
        let r3 = (try std.crypto.chacha20_poly1305_seal_into(k32(a0), k12(a1), a2, a3, mut o3.slice_mut(0, a3.len + 16))) is .Ok(_)
        let r4 = (try std.crypto.chacha20_poly1305_seal_spans(k32(a0), k12(a1), a2, a3[0..c1], a3[c1..c2], a3[c2..a3.len], mut o4)) is .Ok(_)
        if !r1 || !r3 || !r4 || o3.view_of() != out.view_of() || o4.view_of() != out.view_of() {
            o.push_byte(2)
            o.push_u32_le(1)
            o.push_byte(0)
        } else {
            emit(mut o, out.view_of())
        }
    }
    if op == 33 {
        let out = std.bytes.Bytes.new()
        out.push_str("pre")
        let r = (try std.crypto.chacha20_poly1305_open(k32(a0), k12(a1), a2, a3, mut out)) is .Ok(_)
        let r2 = false
        let o2 = std.bytes.Bytes.new()
        if a3.len >= 16 {
            o2 = std.bytes.Bytes.zeroed(a3.len - 16)
            r2 = (try std.crypto.chacha20_poly1305_open_into(k32(a0), k12(a1), a2, a3, mut o2.slice_mut(0, a3.len - 16))) is .Ok(_)
        }
        if r != r2 || (r && out.view_range(3, out.len()) != o2.view_of()) || (!r && out.len() != 3) {
            o.push_byte(2)
            o.push_u32_le(1)
            o.push_byte(0)
        } else if r {
            emit(mut o, o2.view_of())
        } else {
            bad(mut o, 1)
        }
    }
    if op == 34 {
        let out = std.bytes.Bytes.new()
        if (try std.crypto.chacha20_xor(k32(a0), n32(a1), a2, a3, mut out)) is .Ok(_) {
            emit(mut o, out.view_of())
        } else {
            bad(mut o, 1)
        }
    }
    if op == 35 {
        let t: [u8; 16] = [0; 16]
        std.crypto.poly1305_mac(k32(a0), a1, mut t)
        emit(mut o, t)
    }
    if op == 40 { emit(mut o, std.crypto.ed25519_public(k32(a0))) }
    if op == 41 { emit(mut o, std.crypto.ed25519_sign_bytes(k32(a0), a1)) }
    if op == 42 {
        if std.crypto.ed25519_verify_bytes(k32(a0), a1, a2) is .Valid { emit(mut o, "") } else { bad(mut o, 1) }
    }
    if op == 43 { emit(mut o, std.crypto.x25519(k32(a0), k32(a1))) }
    if op == 44 { emit(mut o, std.crypto.x25519_public(k32(a0))) }
    if op == 45 {
        match (try std.crypto.x25519_shared(k32(a0), k32(a1))) {
            .Ok(v) => emit(mut o, v),
            .Err(_) => bad(mut o, 1),
        }
    }
    if op == 50 {
        let k = std.crypto.SipKey.from_bytes(k16(a0))
        let r: [u8; 16] = [0; 16]
        std.bytes.store_u64_le_slice(mut r, 0, k.hash13(a1))
        std.bytes.store_u64_le_slice(mut r, 8, k.hash24(a1))
        emit(mut o, r)
    }
}

pub fn main() -> u8 needs { std.os.Libc } fails { std.os.Errno } {
    std.os.filter { s, mut o =>
        let at: u64 = 0
        while at + 2 <= s.len {
            let op = s[at]
            let na = s[at + 1].to_u64()
            at += 2
            let sp: [u64; 16] = [0; 16]
            for i in 0..na {
                let l = std.bytes.load_u32_le(s, at).to_u64()
                sp[2 * i] = at + 4
                sp[2 * i + 1] = at + 4 + l
                at += 4 + l
            }
            run(op, s, sp, mut o)
        }
    }?
    0
}
'''
os.makedirs("apps/pr_crypto",exist_ok=True)
open("apps/pr_crypto/main.blood","w").write(o)
open("apps/pr_crypto/package.blood","w").write('Package {\n    name: "pr_crypto"\n    src: "."\n    entry: "pr_crypto.main"\n    ffi: Ffi {}\n    deps: []\n}\n')
