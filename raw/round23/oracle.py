"""Generate independent Blood tests using Python integer and fraction arithmetic."""
from fractions import Fraction
import sys


def money(units, scale):
    sign = "-" if units < 0 else ""
    digits = str(abs(units)).zfill(scale + 1)
    if scale:
        digits = digits[:-scale] + "." + digits[-scale:]
    return sign + digits


def decimal_cases():
    print('namespace decimal.tests\n\ntest "equal allocation matches integer division in minor units" {')
    for i, (amount, scale, count, weight) in enumerate([
        (0, 2, 8, 1), (-7, 3, 20, 13), (10000, 2, 4, 8),
        (2**65 - 1, 0, 2, 7), (2**96 - 1, 28, 17, 91),
        (1, 28, 1, 2**64 - 1), (-(2**96 - 1), 5, 23, 5),
    ]):
        q, r = divmod(abs(amount), count)
        sign = -1 if amount < 0 else 1
        bigger = money(sign * (q + bool(r)), scale)
        base = money(sign * q, scale)
        print(f'''    let s{i} = decimal.Decimal.allocate(dec("{money(amount, scale)}"), [{weight}u64; {count}], {scale}u8)?
    assert s{i}.len() == {count}u64
    for j in 0u64..{count}u64 {{
        assert s{i}[j].exact_eq(if j < {r}u64 {{ dec("{bigger}") }} else {{ dec("{base}") }})
    }}''')
    print("}")


def rational_cases():
    print('namespace rational.tests\n\ntest "signed remainders match independent truncated division" {')
    for i, (a, b) in enumerate([
        (Fraction(sa * n, d), Fraction(sb * m, e))
        for n, d, m, e in [(5, 6, 7, 12), (17, 7, 3, 7), (19, 11, 4, 9),
                           (2**63 - 1, 1, 7, 2**62), (1, 3, 1, 9), (0, 1, 2, 5)]
        for sa in (-1, 1) for sb in (-1, 1)
    ]):
        r = a - int(a / b) * b
        print(f'''    let a{i} = rational.Rational.from_ratio({a.numerator}i64, {a.denominator}i64)?
    let b{i} = rational.Rational.from_ratio({b.numerator}i64, {b.denominator}i64)?
    assert a{i}.rem(b{i})? == rational.Rational.from_ratio({r.numerator}i64, {r.denominator}i64)?''')
    print("}")


{"decimal": decimal_cases, "rational": rational_cases}[sys.argv[1]]()
