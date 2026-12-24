import os
o='''/// Probe: tab-separated `op a b c` lines -> one text line each.
namespace pr_num

use std.bigint.BigInt
use decimal.Decimal
use rational.Rational

fn u6(s: str) -> u64 { std.num.parse_u64(s) ?? 0 }

fn i6(s: str) -> i64 { std.num.parse_i64(s) ?? 0 }

fn hx(x: u64) -> str {
    let s = ""
    std.text.push_hex_u64(mut s, x, 16)
    s
}

fn b(s: str) -> BigInt { BigInt.parse(s) ?? BigInt.zero() }

fn rnd(s: str) -> decimal.Rounding {
    match u6(s) {
        0 => .HalfEven,
        1 => .HalfAwayFromZero,
        2 => .HalfTowardZero,
        3 => .TowardZero,
        4 => .AwayFromZero,
        5 => .Ceiling,
        _ => .Floor,
    }
}

fn big(op: str, a: str, bs: str, c: str) -> str {
    if op == "parse" {
        return match (try BigInt.parse_radix(a, u6(bs).to_u32())) {
            .Ok(v) => v.to_str_radix(u6(c).to_u32()),
            .Err(e) => "M${e.at}",
        }
    }
    let x = b(a)
    if op == "pow" { return x.pow(u6(bs).to_u32()).to_str() }
    if op == "shl" { return x.shl(u6(bs)).to_str() }
    if op == "shr" { return x.shr(u6(bs)).to_str() }
    if op == "tof64" { return hx(x.to_f64().to_bits()) }
    if op == "low" { return "${x.to_i64_wrapping()} ${x.to_u64_wrapping()} ${x.bit_len()}" }
    if op == "chk" {
        let p = match (try x.to_i64_checked()) {
            .Ok(v) => "$v",
            .Err(_) => "O",
        }
        let q = match (try x.to_u64_checked()) {
            .Ok(v) => "$v",
            .Err(_) => "O",
        }
        return "$p $q"
    }
    let y = b(bs)
    if op == "add" { return x.add(y).to_str() }
    if op == "sub" { return x.sub(y).to_str() }
    if op == "mul" { return x.mul(y).to_str() }
    if op == "and" { return x.bit_and(y).to_str() }
    if op == "or" { return x.bit_or(y).to_str() }
    if op == "xor" { return x.bit_xor(y).to_str() }
    if op == "dr" {
        return match (try x.div_rem(y)) {
            .Ok(t) => "${t.0.to_str()} ${t.1.to_str()} ${(x.div(y) ?? y).to_str()} ${(x.rem(y) ?? y).to_str()}",
            .Err(_) => "Z",
        }
    }
    "?"
}

fn ds(r: Decimal) -> str { "${r.to_str()}" }

fn dc(op: str, a: str, bs: str, c: str, d: str) -> str {
    if op == "parse" {
        let p = match (try Decimal.parse_with(a, rnd(bs))) {
            .Ok(v) => v.to_str(),
            .Err(e) => match e {
                std.Malformed { .. } => "M",
                std.Overflow {} => "O",
            },
        }
        let q = match (try Decimal.parse_exact(a)) {
            .Ok(v) => v.to_str(),
            .Err(e) => match e {
                std.Malformed { .. } => "M",
                std.Overflow {} => "O",
                decimal.Inexact {} => "I",
            },
        }
        return "$p $q"
    }
    if op == "fromf" {
        return match (try Decimal.from_f64(std.f64.from_bits(u6(a)))) {
            .Ok(v) => v.to_str(),
            .Err(e) => match e {
                std.Malformed { .. } => "M",
                std.Overflow {} => "O",
            },
        }
    }
    let x = Decimal.parse(a) ?? Decimal.zero()
    if op == "tof" { return hx(x.to_f64().to_bits()) }
    if op == "un" {
        let buf: [u8; 64] = [0; 64]
        let n = x.format_scientific_into(mut buf) ?? 0
        let sci = std.bytes.to_str(buf[0..n]) ?? "?"
        let ti = match (try x.to_i64_trunc()) {
            .Ok(v) => "$v",
            .Err(_) => "O",
        }
        let tu = match (try x.to_u64_trunc()) {
            .Ok(v) => "$v",
            .Err(_) => "O",
        }
        let fl = match (try x.floor()) {
            .Ok(v) => ds(v),
            .Err(_) => "O",
        }
        let ce = match (try x.ceil()) {
            .Ok(v) => ds(v),
            .Err(_) => "O",
        }
        let ro = match (try x.round()) {
            .Ok(v) => ds(v),
            .Err(_) => "O",
        }
        return "${ds(x.normalize())} ${ds(x.trunc())} ${ds(x.fract())} $fl $ce $ro $ti $tu $sci ${x.is_integer()} ${ds(x.neg())} ${ds(x.abs())} ${x.signum()}"
    }
    if op == "rdp" {
        let dp = u6(bs).to_u8()
        let r = match (try x.round_dp_with(dp, rnd(c))) {
            .Ok(v) => ds(v),
            .Err(_) => "O",
        }
        let s = match (try x.rescale(dp, rnd(c))) {
            .Ok(v) => ds(v),
            .Err(e) => match e {
                std.Overflow {} => "O",
                decimal.InvalidScale { .. } => "S",
            },
        }
        let t = match (try x.rescale_exact(dp)) {
            .Ok(v) => ds(v),
            .Err(e) => match e {
                std.Overflow {} => "O",
                decimal.InvalidScale { .. } => "S",
                decimal.Inexact {} => "I",
            },
        }
        let buf: [u8; 64] = [0; 64]
        let f = match (try x.format_fixed_into(dp, rnd(c), mut buf)) {
            .Ok(n) => std.bytes.to_str(buf[0..n]) ?? "?",
            .Err(e) => match e {
                std.Overflow {} => "O",
                decimal.InvalidScale { .. } => "S",
            },
        }
        return "$r $s $t $f ${ds(x.trunc_dp(dp))}"
    }
    let y = Decimal.parse(bs) ?? Decimal.zero()
    let r = rnd(c)
    if op == "add" {
        return match (try x.add_with(y, r)) {
            .Ok(v) => ds(v),
            .Err(_) => "O",
        }
    }
    if op == "sub" {
        return match (try x.sub_with(y, r)) {
            .Ok(v) => ds(v),
            .Err(_) => "O",
        }
    }
    if op == "mul" {
        return match (try x.mul_with(y, r)) {
            .Ok(v) => ds(v),
            .Err(_) => "O",
        }
    }
    if op == "div" {
        return match (try x.div_with(y, r)) {
            .Ok(v) => ds(v),
            .Err(e) => match e {
                std.Overflow {} => "O",
                std.DivByZero {} => "Z",
            },
        }
    }
    if op == "divx" {
        return match (try x.div_exact(y)) {
            .Ok(v) => ds(v),
            .Err(e) => match e {
                std.Overflow {} => "O",
                std.DivByZero {} => "Z",
                decimal.Inexact {} => "I",
            },
        }
    }
    if op == "rem" {
        return match (try x.checked_rem(y)) {
            .Ok(v) => ds(v),
            .Err(_) => "Z",
        }
    }
    if op == "cmp" {
        let k = match x.cmp(y) {
            .Less => "L",
            .Equal => "E",
            .Greater => "G",
        }
        return "$k ${x == y} ${std.Hash.hash(x) == std.Hash.hash(y)}"
    }
    let sc = u6(d).to_u8()
    if op == "mulr" {
        return match (try x.mul_rounded(y, sc, r)) {
            .Ok(v) => ds(v),
            .Err(e) => match e {
                std.Overflow {} => "O",
                decimal.InvalidScale { .. } => "S",
            },
        }
    }
    if op == "divr" {
        return match (try x.div_rounded(y, sc, r)) {
            .Ok(v) => ds(v),
            .Err(e) => match e {
                std.Overflow {} => "O",
                std.DivByZero {} => "Z",
                decimal.InvalidScale { .. } => "S",
            },
        }
    }
    "?"
}

fn rt(op: str, a: str, bs: str) -> str {
    let x = match (try Rational.parse(a)) {
        .Ok(v) => v,
        .Err(e) => return match e {
            std.Malformed { .. } => "M",
            std.DivByZero {} => "Z",
        },
    }
    if op == "parse" { return x.to_str() }
    if op == "un" {
        let ex = match x.to_exact_decimal_str() {
            .Some(s) => s,
            .None => "N",
        }
        let (f, e) = x.to_f64_exact()
        return "${x.trunc().to_str()} ${x.floor().to_str()} ${x.ceil().to_str()} ${x.round().to_str()} ${x.round_even().to_str()} ${x.fract().to_str()} $ex ${hx(f.to_bits())} $e ${x.to_ratio_str()} ${x.signum()} ${x.is_int()}"
    }
    if op == "dec" { return x.to_decimal_str(u6(bs)) }
    if op == "pow" {
        return match (try x.pow(i6(bs).to_i32())) {
            .Ok(v) => v.to_str(),
            .Err(e) => match e {
                std.Overflow {} => "O",
                std.DivByZero {} => "Z",
            },
        }
    }
    let y = Rational.parse(bs) ?? Rational.zero()
    if op == "ar" {
        let k = match x.cmp(y) {
            .Less => "L",
            .Equal => "E",
            .Greater => "G",
        }
        let s = "${x.add(y).to_str()} ${x.sub(y).to_str()} ${x.mul(y).to_str()} $k ${x == y} "
        if y.is_zero() { return "${s}Z" }
        let dv = (x.div(y) ?? y).to_str()
        let rm = (x.rem(y) ?? y).to_str()
        let (q, r) = x.div_rem(y) ?? (BigInt.zero(), Rational.zero())
        let (qe, re) = x.div_euclid(y) ?? (BigInt.zero(), Rational.zero())
        return "$s$dv $rm ${q.to_str()} ${r.to_str()} ${qe.to_str()} ${re.to_str()}"
    }
    "?"
}

fn hf(x: f64) -> str { hx(x.to_bits()) }

fn num(op: str, a: str, bs: str) -> str {
    if op == "f64" {
        return match (try std.num.parse_f64(a)) {
            .Ok(v) => hf(v),
            .Err(e) => "M${e.at}",
        }
    }
    if op == "f32" {
        return match (try std.num.parse_f32(a)) {
            .Ok(v) => hx(v.to_bits().to_u64()),
            .Err(e) => "M${e.at}",
        }
    }
    if op == "s64" {
        let x = std.f64.from_bits(u6(a))
        let s = ""
        std.text.push_f64_shortest(mut s, x)
        s.push(" ")
        std.text.push_f64_shortest_compact(mut s, x)
        return s
    }
    if op == "s32" {
        let s = ""
        std.text.push_f32_shortest(mut s, std.f32.from_bits(u6(a).to_u32()))
        return s
    }
    if op == "fix" {
        let x = std.f64.from_bits(u6(a))
        let d = u6(bs)
        let t = ""
        std.text.push_f64_trimmed(mut t, x, d.to_u8())
        return "${std.text.fmt_f64_fixed(x, d)} ${std.text.fmt_f64_fixed_ties_even(x, d)} ${std.text.fmt_f64_sci(x, d)} $t"
    }
    if op == "fix32" {
        let x = std.f32.from_bits(u6(a).to_u32())
        let d = u6(bs)
        return "${std.text.fmt_f32_fixed(x, d)} ${std.text.fmt_f32_fixed_ties_even(x, d)} ${std.text.fmt_f32_sci(x, d)}"
    }
    if op == "int" {
        let r = ""
'''
for t in ["u8","u16","u32","u64","i8","i16","i32","i64"]:
    o+=f'''        match (try std.num.parse_{t}(a)) {{
            .Ok(v) => r.push("$v "),
            .Err(e) => match e {{
                std.Malformed {{ at }} => r.push("M$at "),
                std.Overflow {{}} => r.push("O "),
            }},
        }}
'''
o+='''        return r
    }
    if op == "rad" {
        let rx = u6(bs).to_u8()
        let p = match (try std.num.parse_u64_radix(a, rx)) {
            .Ok(v) => "$v",
            .Err(e) => match e {
                std.Malformed { at } => "M$at",
                std.Overflow {} => "O",
            },
        }
        let q = match (try std.num.parse_i64_radix(a, rx)) {
            .Ok(v) => "$v",
            .Err(e) => match e {
                std.Malformed { at } => "M$at",
                std.Overflow {} => "O",
            },
        }
        return "$p $q"
    }
    if op == "cast" {
        let x = std.f64.from_bits(u6(a))
        let y = i6(bs)
        let z = u6(bs)
        return "${x.to_u8()} ${x.to_i8()} ${x.to_u16()} ${x.to_i16()} ${x.to_u32()} ${x.to_i32()} ${x.to_u64()} ${x.to_i64()} ${hx(x.to_f32().to_bits().to_u64())} ${hx(y.to_f32().to_bits().to_u64())} ${hf(y.to_f64())} ${hx(z.to_f32().to_bits().to_u64())} ${hf(z.to_f64())} ${z.isqrt()}"
    }
    if op == "idiv" {
        let x = i6(a)
        let y = i6(bs)
        return "${x.div_floor(y)} ${x.rem_floor(y)} ${x.saturating_mul(y)} ${x.saturating_add(y)} ${x.saturating_sub(y)}"
    }
    "?"
}

'''
for T,W,half in [("U128",128,None),("U256",256,"U128"),("U512",512,"U256")]:
    f=T.lower()
    o+=f'''fn {f}(op: str, a: str, bs: str, c: str) -> str {{
    if op == "parse" {{
        let p = match (try uint.{T}.parse(a)) {{
            .Ok(v) => "$v",
            .Err(e) => match e {{
                std.Malformed {{ at }} => "M$at",
                std.Overflow {{}} => "O",
            }},
        }}
        let q = match (try uint.{T}.parse_radix(a, u6(bs).to_u32())) {{
            .Ok(v) => "$v",
            .Err(e) => match e {{
                std.Malformed {{ at }} => "M$at",
                std.Overflow {{}} => "O",
            }},
        }}
        return "$p $q"
    }}
    let x = uint.{T}.parse_dec(a) ?? uint.{T}.ZERO
    if op == "sh" {{
        let n = u6(bs)
        return "${{x.shl(n)}} ${{x.shr(n)}} ${{x.wrapping_shl(n)}} ${{x.wrapping_shr(n)}} ${{x.rotate_left(n)}} ${{x.rotate_right(n)}} ${{x.leading_zeros()}} ${{x.trailing_zeros()}} ${{x.popcount()}} ${{x.bit_len()}} ${{x.swap_bytes()}} ${{x.reverse_bits()}} ${{x.isqrt()}} ${{x.bit_not()}} ${{x.wrapping_neg()}} ${{x.is_power_of_two()}}"
    }}
    if op == "pow" {{
        let n = u6(bs)
        let p = match (try x.checked_pow(n)) {{
            .Ok(v) => "$v",
            .Err(_) => "O",
        }}
        return "${{x.wrapping_pow(n)}} $p"
    }}
    let y = uint.{T}.parse_dec(bs) ?? uint.{T}.ZERO
    if op == "ar" {{
        let (oa, fa) = x.overflowing_add(y)
        let (om, fm) = x.overflowing_mul(y)
        let (os, fs) = x.overflowing_sub(y)
        let (ca, cf) = x.carrying_add(y, true)
        let (sa, sf) = x.borrowing_sub(y, true)
        let k = match x.cmp(y) {{
            .Less => "L",
            .Equal => "E",
            .Greater => "G",
        }}
        return "$oa $fa $om $fm $os $fs $ca $cf $sa $sf $k ${{x.saturating_add(y)}} ${{x.saturating_sub(y)}} ${{x.saturating_mul(y)}} ${{x.abs_diff(y)}} ${{x.mul_hi(y)}} ${{x.bit_and(y)}} ${{x.bit_or(y)}} ${{x.bit_xor(y)}}"
    }}
    if op == "dv" {{
        if y.is_zero() {{ return "Z" }}
        let (q, r) = x.div_rem(y) ?? (y, y)
        let cl = x.div_ceil(y) ?? y
        let z = u6(c)
        let (q2, r2) = x.div_rem_u64(z) ?? (y, 0)
        let (m, h) = x.carrying_mul_u64(z, z)
        return "$q $r $cl $q2 $r2 $m $h"
    }}
'''
    if half:
        h=half.lower()
        o+=f'''    if op == "wide" {{
        let u = uint.{half}.parse_dec(bs) ?? uint.{half}.ZERO
        let v = uint.{half}.parse_dec(c) ?? uint.{half}.ZERO
        let w = u.mul_wide(v)
        let w2 = u.mul_add_wide(v, u)
        let d = match (try x.div_rem_{h}(u)) {{
            .Ok(t) => "${{t.0}} ${{t.1}}",
            .Err(e) => match e {{
                std.DivByZero {{}} => "Z",
                std.Overflow {{}} => "O",
            }},
        }}
        return "$w $w2 $d"
    }}
'''
    o+='''    "?"
}

'''
o+='''fn line(ln: str, mut o: std.bytes.Bytes) {
    let p = ln.split("\\t")
    while p.len() < 6 { p.push("") }
    let m = p[0]
    let r = if m == "big" { big(p[1], p[2], p[3], p[4]) } else if m == "dec" { dc(p[1], p[2], p[3], p[4], p[5]) } else if m == "rat" { rt(p[1], p[2], p[3]) } else if m == "num" { num(p[1], p[2], p[3]) } else if m == "u128" { u128(p[1], p[2], p[3], p[4]) } else if m == "u256" { u256(p[1], p[2], p[3], p[4]) } else if m == "u512" { u512(p[1], p[2], p[3], p[4]) } else { "?" }
    o.push_str(r)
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
'''
import re
o=re.sub(r"^use .*\n","",o,flags=re.M)
o=re.sub(r"(?<![.\w])BigInt\b","std.bigint.BigInt",o);o=re.sub(r"(?<![.\w])Decimal\b","decimal.Decimal",o);o=re.sub(r"(?<![.\w])Rational\b","rational.Rational",o)
o=re.sub(r"match \(try (.*)\) \{\n\s*\.Ok\((\w+)\) => (.*),\n(\s*)\.Err\(e\) => (?:return )?match e \{\n((?:.*\n)*?)\4\},\n\s*\}",lambda m:"try {\n let "+m[2]+" = "+m[1]+"?\n "+m[3]+"\n } catch {\n"+m[5]+" }",o)
o=o.replace('let x = try {\n let v = rational','let x = try {\n let v = rational').replace('std.Malformed { .. } => "M",\n        std.DivByZero {} => "Z",','std.Malformed { .. } => return "M",\n        std.DivByZero {} => return "Z",')
o=re.sub(r'std\.Malformed \{ \.\. \} => "M",(\n\s*)std\.DivByZero \{\} => "Z",',r'std.Malformed { .. } => return "M",\1std.DivByZero {} => return "Z",',o)
os.makedirs("apps/pr_num",exist_ok=True)
open("apps/pr_num/main.blood","w").write(o)
open("apps/pr_num/package.blood","w").write('Package {\n    name: "pr_num"\n    src: "."\n    entry: "pr_num.main"\n    ffi: Ffi {}\n    deps: [Dep { name: "uint" }, Dep { name: "decimal" }, Dep { name: "rational" }]\n}\n')
