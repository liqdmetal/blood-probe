#!/usr/bin/env python3
"""bproto vs protoc 37.1 on apps/bproto/testdata: descriptor-set path == source path,
exported .proto recompiles with protoc, checked-in generated tree is clean."""
import os, pathlib, shutil, subprocess, sys, filecmp

BPROTO = "/home/a3090/blood-build/tools/bproto"
PROTOC = "/home/a3090/blood-build/ref/protoc/bin/protoc"
SRC = pathlib.Path("/home/a3090/blood-build/src/apps/bproto")
TD = SRC / "testdata"
GEN = SRC / "generated"
W = pathlib.Path("/tmp/bproto-probe")
if W.exists():
    shutil.rmtree(W)
W.mkdir()


def run(cmd, cwd=None):
    return subprocess.run(cmd, capture_output=True, cwd=cwd)


protos = sorted(str(p.relative_to(TD)) for p in TD.rglob("*.proto"))
print("testdata protos:", protos)

# 1) protoc compiles all testdata schemas
r = run([PROTOC, f"-I{TD}", f"--descriptor_set_out={W/'all.desc'}", "--include_imports"] + protos)
print("protoc compile testdata: rc", r.returncode, r.stderr.decode()[:300])

# 2) bproto source generate == checked-in generated tree
gen_src = W / "gen-src"
r = run([BPROTO, "generate", "--proto-path", str(TD), "--out", str(gen_src), "--grpc"] + protos)
print("bproto generate (source): rc", r.returncode, r.stderr.decode()[:300])


def diff_tree(a: pathlib.Path, b: pathlib.Path):
    fa = sorted(str(p.relative_to(a)) for p in a.rglob("*") if p.is_file())
    fb = sorted(str(p.relative_to(b)) for p in b.rglob("*") if p.is_file())
    only_a = sorted(set(fa) - set(fb))
    only_b = sorted(set(fb) - set(fa))
    diff = [f for f in set(fa) & set(fb) if (a / f).read_bytes() != (b / f).read_bytes()]
    return only_a, only_b, sorted(diff)


oa, ob, df = diff_tree(gen_src, GEN)
print(f"generate(source) vs checked-in generated/: only-src={len(oa)} only-gen={len(ob)} byte-diff={len(df)} {df[:8]}")
print("  only-src:", oa[:8])
print("  only-gen:", ob[:8])

# 3) descriptor-set generate == source generate
gen_desc = W / "gen-desc"
r = run([BPROTO, "generate", "--out", str(gen_desc), "--grpc", "--descriptor-set", str(W / "all.desc")])
print("bproto generate (descriptor-set): rc", r.returncode, r.stderr.decode()[:300])
oa, ob, df = diff_tree(gen_src, gen_desc)
print(f"generate(source) vs generate(descriptor-set): only-src={len(oa)} only-desc={len(ob)} byte-diff={len(df)} {df[:8]}")

# 4) check on both trees
r = run([BPROTO, "check", "--proto-path", str(TD), "--out", str(gen_src), "--grpc"] + protos)
print("bproto check (source tree): rc", r.returncode, r.stderr.decode()[:200], r.stdout.decode()[:200])
r = run([BPROTO, "check", "--out", str(gen_desc), "--grpc", "--descriptor-set", str(W / "all.desc")])
print("bproto check (desc tree): rc", r.returncode, r.stderr.decode()[:200])

# 5) export .proto and recompile with protoc
exp = W / "exported"
r = run([BPROTO, "export", "--proto-path", str(TD), "--out", str(exp)] + protos)
print("bproto export: rc", r.returncode, r.stderr.decode()[:300])
exp_protos = sorted(str(p.relative_to(exp)) for p in exp.rglob("*.proto"))
print("exported protos:", exp_protos)
if exp_protos:
    r = run([PROTOC, f"-I{exp}", f"--descriptor_set_out={W/'exp.desc'}", "--include_imports"] + exp_protos)
    print("protoc compile exported: rc", r.returncode, r.stderr.decode()[:500])

# 6) export --check on the exported tree
expo = W / "exported2"
r1 = run([BPROTO, "export", "--proto-path", str(TD), "--out", str(expo)] + protos)
r2 = run([BPROTO, "export", "--proto-path", str(TD), "--out", str(expo), "--check"] + protos)
print("export --check after export: rc", r2.returncode, r2.stderr.decode()[:200])

# 7) protoc descriptor set -> bproto export -> protoc compile again (round trip)
expd = W / "exp-from-desc"
r = run([BPROTO, "export", "--out", str(expd), "--descriptor-set", str(W / "all.desc")])
print("bproto export from descriptor-set: rc", r.returncode, r.stderr.decode()[:200])
if r.returncode == 0:
    ps = sorted(str(p.relative_to(expd)) for p in expd.rglob("*.proto"))
    print("  exported from desc:", ps)
    r = run([PROTOC, f"-I{expd}", f"--descriptor_set_out={W/'exp2.desc'}", "--include_imports"] + ps)
    print("  protoc compile exported-from-desc: rc", r.returncode, r.stderr.decode()[:300])

# 8) invalid proto: both should reject
bad = W / "bad.proto"
bad.write_text('syntax = "proto3";\nmessage M { string a = 1; string b = 1; }\n')
r1 = run([PROTOC, f"-I{W}", "--descriptor_set_out=/dev/null", "bad.proto"])
r2 = run([BPROTO, "generate", "--proto-path", str(W), "--out", str(W / "gen-bad"), "bad.proto"])
print("invalid (dup field no): protoc rc", r1.returncode, "bproto rc", r2.returncode,
      "| bproto err:", r2.stderr.decode()[:160].replace("\n", " "))

# 9) proto3 optional / editions 2024
p2 = W / "opt.proto"
p2.write_text('syntax = "proto3";\nmessage O { optional int32 a = 1; }\n')
r1 = run([PROTOC, f"-I{W}", f"--descriptor_set_out={W/'opt.desc'}", "opt.proto"])
r2 = run([BPROTO, "generate", "--proto-path", str(W), "--out", str(W / "gen-opt"), "opt.proto"])
r3 = run([BPROTO, "generate", "--proto-path", str(W), "--out", str(W / "gen-opt-d"), "--descriptor-set", str(W / "opt.desc")])
print("proto3 optional: protoc", r1.returncode, "bproto src", r2.returncode, "bproto desc", r3.returncode,
      r2.stderr.decode()[:120], r3.stderr.decode()[:120])
