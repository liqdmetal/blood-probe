"""Emit exact power-of-two norm cases with a high-precision decimal reference."""
from decimal import Decimal, localcontext
from struct import pack, unpack


def bits(value):
    return unpack(">Q", pack(">d", float(value)))[0]


print("""namespace blas

test "dnrm2 agrees with high precision norms across scales and orders" {
    provide { Ref } {""")
with localcontext() as ctx:
    ctx.prec = 110
    for power in (-900, -400, 0, 400, 900):
        scale = Decimal(2) ** power
        small = scale / (2 ** 27)
        for count in (16, 64, 256):
            expected = bits(scale * (1 + Decimal(count) / (2 ** 54)).sqrt())
            print(f"""        for pos in [0u64, {count // 2}u64, {count}u64] {{
            let x: Vec<f64> = []
            for i in 0u64..{count + 1}u64 {{
                x.push(std.f64.from_bits(if i == pos {{ {bits(scale)}u64 }} else {{ {bits(small)}u64 }}))
            }}
            let norm = Blas.dnrm2({count + 1}u64, x.view_of(), 1u64)?
            assert norm.to_bits() == {expected}u64
        }}""")
print("    }\n}")
