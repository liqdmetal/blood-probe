import os
o='''/// Probe.
namespace pr_bits

fn u6(s: str) -> u64 { std.num.parse_u64(s) ?? 0 }

fn bp(d: [u8], rx: u8, at0: u64) -> str {
    let at = at0
    let a = try { "${std.bytes.parse_u64(d, rx, mut at)?}" } catch {
        std.Malformed { at } => "M$at",
        std.Overflow {} => "O",
    }
    let b2 = at0
    let b = try { "${std.bytes.parse_i64(d, rx, mut b2)?}" } catch {
        std.Malformed { at } => "M$at",
        std.Overflow {} => "O",
    }
    "$a $at $b $b2"
}

fn hexs(d: [u8]) -> str {
    let r = ""
'''
for T,n in(("U128",16),("U256",32),("U512",64)):
    o+=f'''    r.push(match (try uint.{T}.from_be_slice(d)) {{
        .Ok(v) => "${{v}} ",
        .Err(_) => "O ",
    }})
    r.push(match (try uint.{T}.from_le_slice(d)) {{
        .Ok(v) => {{
            let b: [u8; {n*2}] = [0; {n*2}]
            let k = v.format_hex_lower_into(mut b) ?? 0
            let u: [u8; {n*2}] = [0; {n*2}]
            let q = v.format_hex_upper_into(mut u) ?? 0
            "${{v}} ${{std.bytes.to_str(b[0..k]) ?? "?"}} ${{std.bytes.to_str(u[0..q]) ?? "?"}} ${{std.bytes.to_str(v.to_hex_bytes_lower()) ?? "?"}} ${{std.enc.hex_str(v.to_be_bytes())}} ${{std.enc.hex_str(v.to_le_bytes())}} "
        }},
        .Err(_) => "O ",
    }})
'''
o+='''    r
}

fn bits(a: u64, b: u64, c: u64) -> str {
    let r = ""
'''
for w in(8,16,32,64):
    o+=f'''    {{
        let x = a.to_u{w}()
        let y = b.to_u{w}()
        let i = x.to_i{w}()
        let j = y.to_i{w}()
        r.push("${{x.trailing_zeros()}} ${{x.leading_zeros()}} ${{x.popcount()}} ${{x.swap_bytes()}} ${{x.reverse_bits()}} ${{x.rotate_left(y)}} ${{x.rotate_right(y)}} ${{i.rotate_left(j)}} ${{i.rotate_right(j)}} ${{i.reverse_bits()}} ${{x.mul_hi(y)}} ${{x.wrapping_add(y)}} ${{i.wrapping_mul(j)}} ${{x.saturating_mul(y)}} ${{x.saturating_add(y)}} ${{i.saturating_mul(j)}} ${{i.saturating_add(j)}} ${{x.isqrt()}} ")
        r.push(match (try i.checked_mul(j)) {{
            .Ok(v) => "$v ",
            .Err(_) => "O ",
        }})
        r.push(match (try x.checked_mul(y)) {{
            .Ok(v) => "$v ",
            .Err(_) => "O ",
        }})
        r.push(match (try i.checked_sub(j)) {{
            .Ok(v) => "$v ",
            .Err(_) => "O ",
        }})
        r.push(try {{ "${{i.checked_div(j)?}} ${{i.checked_rem(j)?}} " }} catch {{
            std.DivByZero {{}} => "Z ",
            std.Overflow {{}} => "O ",
        }})
    }}
'''
o=o.replace('a.to_u64()','a').replace('b.to_u64()','b')
o+='''    let w = a.mul_wide(b)
    r.push(try {
        let (q, m) = std.u64.div_rem_wide(w, c)?
        "$q $m "
    } catch {
        std.DivByZero {} => "Z ",
        std.Overflow {} => "O ",
    })
    r.push("${a.clmul(b)} ${a.prefix_xor()} ${a.clear_lowest()}")
    r
}

pub fn main() -> u8 needs { std.os.Libc } fails { std.os.Errno } {
    std.os.filter { s, mut o =>
        std.bytes.each_line(s, mut o) { ln, mut out =>
            let p = (std.bytes.to_str(ln) ?? "bad").split("\\t")
            if p[0] == "p" {
                out.push_str(bp(p[1], u6(p[2]).to_u8(), u6(p[3])))
            } else if p[0] == "h" {
                out.push_str(hexs(std.enc.hex_decode_vec(p[1]) ?? []))
            } else {
                out.push_str(bits(u6(p[1]), u6(p[2]), u6(p[3])))
            }
            out.push_byte('\\n')
        }
    }?
    0
}
'''
os.makedirs("apps/pr_bits",exist_ok=True)
open("apps/pr_bits/main.blood","w").write(o)
open("apps/pr_bits/package.blood","w").write('Package {\n    name: "pr_bits"\n    src: "."\n    entry: "pr_bits.main"\n    ffi: Ffi {}\n    deps: [Dep { name: "uint" }]\n}\n')
