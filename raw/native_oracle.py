"""Independent oracle for the literal assertions in native_tests.blood.

Reads raw/native/pkg/nativecheck/native_tests.blood (or a given copy),
recomputes the step table, fold values and word32 packing with Python
integers, and checks every literal assertion against those values. It also
rejects missing, duplicate or unexpected cases. It never edits the file.
Standard library only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

STEP_CASES = 12
FOLD_NS = (0, 1, 2, 5, 10, 100, 1000)
WORD_CASES = ((1, 2, 3, 4), (255, 0, 0, 255), (0, 0, 0, 0))
DEFAULT = Path(__file__).resolve().parent / "native" / "pkg" / "nativecheck" / "native_tests.blood"


class OracleError(ValueError):
    pass


def step(x):
    return (x * 1103515245 + 12345) % 2147483648


def fold(n):
    acc = 0
    for i in range(n):
        acc = (acc + step(i)) % 2147483647
    return acc


def word32(b0, b1, b2, b3):
    return int.from_bytes(bytes((b0, b1, b2, b3)), "little")


def test_block(text, name):
    pattern = re.compile(r'test\s+"' + re.escape(name) + r'"\s*\{(.*?)\}', re.S)
    blocks = pattern.findall(text)
    if len(blocks) != 1:
        raise OracleError(f"expected exactly one test block {name!r}, found {len(blocks)}")
    return blocks[0]


def check_step(text):
    block = test_block(text, "linear step matches the reference table")
    table = re.search(r"let\s+expected\s*=\s*\[(.*?)\]", block, re.S)
    if not table:
        raise OracleError("step test is missing the expected table")
    entries = table.group(1).strip().rstrip(",").split(",")
    if not all(re.fullmatch(r"\d+u64", entry.strip()) for entry in entries):
        raise OracleError("expected only unsigned integer literals in the step table")
    values = [int(entry.strip()[:-3]) for entry in entries]
    bound = re.search(r"while\s+i\s*<\s*(\d+)u64", block)
    if not bound or not re.search(r"assert\s+step\(i\)\s*==\s*expected\[i\]", block):
        raise OracleError("step test is missing the loop or its assertion")
    if len(values) != STEP_CASES:
        raise OracleError(f"step table must list {STEP_CASES} values, found {len(values)}")
    if int(bound.group(1)) != STEP_CASES:
        raise OracleError(f"step loop bound must be {STEP_CASES}, found {bound.group(1)}")
    mismatches = []
    for i, literal in enumerate(values):
        want = step(i)
        if literal != want:
            mismatches.append({"case": f"step({i})", "literal": literal, "oracle": want})
    return STEP_CASES, mismatches


def check_fold(text):
    block = test_block(text, "fold is deterministic across sizes")
    finds = re.findall(r"assert\s+fold\(([^)]*)\)\s*==\s*([^\n;]+)", block)
    cases, mismatches = {}, []
    for left, right in finds:
        left, right = left.strip(), right.strip()
        match = re.fullmatch(r"(\d+)u64", left)
        if not match:
            raise OracleError(f"unexpected fold assertion left side: fold({left})")
        n = int(match.group(1))
        literal = re.fullmatch(r"(\d+)u64", right)
        if literal:
            if n not in FOLD_NS:
                raise OracleError(f"unexpected fold case n={n}")
            if n in cases:
                raise OracleError(f"duplicate fold case n={n}")
            cases[n] = int(literal.group(1))
            want = fold(n)
            if cases[n] != want:
                mismatches.append({"case": f"fold({n})", "literal": cases[n], "oracle": want})
            continue
        self_check = re.fullmatch(r"fold\((\d+)u64\)", right)
        if self_check:
            if int(self_check.group(1)) != n:
                raise OracleError(f"fold self-check compares fold({n}) with fold({self_check.group(1)})")
            continue
        raise OracleError(f"unexpected fold assertion right side: {right}")
    missing = [n for n in FOLD_NS if n not in cases]
    if missing:
        raise OracleError("missing fold cases: " + ", ".join(f"fold({n})" for n in missing))
    return len(FOLD_NS), mismatches


def check_word32(text):
    block = test_block(text, "packed word uses little-endian byte order")
    finds = re.findall(r"assert\s+word32\(([^)]*)\)\s*==\s*(\d+)u64[ \t]*$", block, re.M)
    seen, mismatches = set(), []
    for raw_args, literal in finds:
        parts = [part.strip() for part in raw_args.split(",")]
        if len(parts) != 4 or not all(re.fullmatch(r"\d+u64", part) for part in parts):
            raise OracleError(f"unexpected word32 arguments: ({raw_args})")
        args = tuple(int(part[:-3]) for part in parts)
        if args not in WORD_CASES:
            raise OracleError(f"unexpected word32 case: word32{args}")
        if args in seen:
            raise OracleError(f"duplicate word32 case: word32{args}")
        seen.add(args)
        want = word32(*args)
        if int(literal) != want:
            mismatches.append({"case": f"word32{args}", "literal": int(literal), "oracle": want})
    missing = [args for args in WORD_CASES if args not in seen]
    if missing:
        raise OracleError("missing word32 cases: " + ", ".join(f"word32{args}" for args in missing))
    return len(WORD_CASES), mismatches


def verify(text):
    text = re.sub(r"//[^\n]*", "", text)
    counts, mismatches = {}, []
    for name, check in (("step", check_step), ("fold", check_fold), ("word32", check_word32)):
        number, bad = check(text)
        counts[name] = number
        mismatches.extend(bad)
    return {"tool": "native-oracle", "ok": not mismatches, "checks": counts,
            "total_cases": sum(counts.values()), "mismatches": mismatches}


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    cli.add_argument("tests", nargs="?", type=Path, default=DEFAULT,
                     help="Path to a native_tests.blood file or a mutated copy")
    args = cli.parse_args(argv)
    if not args.tests.is_file():
        sys.stderr.write(f"Test file not found: {args.tests}\n")
        return 2
    try:
        result = verify(args.tests.read_text(encoding="utf-8"))
    except (OSError, OracleError) as exc:
        result = {"tool": "native-oracle", "ok": False, "error": str(exc)}
        sys.stdout.write(json.dumps(result, indent=2) + "\n")
        return 1
    sys.stdout.write(json.dumps(result, indent=2) + "\n")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
