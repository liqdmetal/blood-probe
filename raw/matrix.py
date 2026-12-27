"""Run package tests individually against two Blood release toolchains."""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from report import SUMMARY
from matrix_report import markdown, needs_review

PACKAGES = """arrow bitmap blas cache cbor color config decimal fuzzy graph html log
math metrics motion msgpack noise pool ratelimit rational semver sketch timeline toml
trie xml""".split()
DEPS = {"arrow": ["lz4"], "config": ["toml"], "ratelimit": ["verify"]}


def stage(src, name, work, checkout_std=False):
    (work / "workspace.blood").write_text('Workspace { members: ["pkg/**"] }\n')
    if checkout_std:
        shutil.copytree(src / "std", work / "std")
        (work / "workspace.blood").write_text('Workspace { members: ["std", "pkg/**"] }\n')
    for package in [name] + DEPS.get(name, []):
        source = src / "pkg" / package
        dest = work / "pkg" / package
        # Nested manifests are independent packages, e.g. math/tex and log/otlp.
        def ignore(folder, entries):
            return [e for e in entries if (Path(folder) / e / "package.blood").is_file()]
        shutil.copytree(source, dest, ignore=ignore)


def verdict(status, text):
    lines = [line for line in text.splitlines() if line.startswith(("ok listed=", "listed="))]
    match = SUMMARY.fullmatch(lines[0]) if len(lines) == 1 else None
    if status == 0 and match:
        picked, executed, passed, failed, skipped, refused = map(int, match.groups())
        if picked == executed == passed > 0 and not (failed or skipped or refused):
            return {"status": "pass", "passed": passed}
    if status == 124:
        return {"status": "timeout"}
    if status and "[load] rejected" in text:
        return {"status": "load error"}
    return {"status": "error" if status else "invalid summary"}


def run(binary, src, name, env, log, timeout):
    with tempfile.TemporaryDirectory() as tmp:
        stage(src, name, Path(tmp), env.get("BLOOD_STD_STORE") == "0")
        try:
            result = subprocess.run([binary, "test", "pkg/" + name], cwd=tmp, env=env,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    timeout=timeout)
            code, data = result.returncode, result.stdout
        except subprocess.TimeoutExpired as exc:
            code, data = 124, exc.stdout or b""
        log.write_bytes(data)
        return verdict(code, data.decode("utf-8", errors="replace"))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("baseline", type=Path)
    cli.add_argument("candidate", type=Path)
    cli.add_argument("--revision", required=True)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--timeout", type=int, default=180)
    cli.add_argument("--package", action="append", choices=PACKAGES, help="Repeat to select packages")
    cli.add_argument("--checkout-std", action="store_true", help="Use the source checkout standard library")
    args = cli.parse_args()
    if args.package and len(set(args.package)) != len(args.package):
        cli.error("Duplicate package")
    if not re.fullmatch("[0-9a-f]{40}", args.revision) or args.timeout < 1:
        cli.error("Supply a full source SHA and positive timeout")
    env = dict(os.environ, BLOOD_NO_VERDICT_CACHE="1")
    for key in ("BLOOD_DB", "BLOOD_STD_STORE"):
        env.pop(key, None)
    if args.checkout_std:
        env['BLOOD_STD_STORE'] = '0'
    binaries = [path.resolve(strict=True) for path in (args.baseline, args.candidate)]
    tools = []
    for binary in binaries:
        version = subprocess.check_output([binary, "--version"], env=env, text=True).strip()
        tools.append(dict(version=version, sha256=hashlib.sha256(binary.read_bytes()).hexdigest()))
    if tools[0]["sha256"] == tools[1]["sha256"]:
        cli.error("Choose different compiler binaries")
    args.out.mkdir(parents=True, exist_ok=False)
    logs = args.out / "logs"
    logs.mkdir()
    rows = []
    for name in args.package or PACKAGES:
        row = {"package": name}
        for label, binary in zip(("baseline", "candidate"), binaries):
            log = logs / f"{name}-{label}.log"
            row[label] = run(binary, args.source, name, env, log, args.timeout)
            print(name, label, row[label], flush=True)
        rows.append(row)
    report = dict(revision=args.revision, platform=f"{platform.system()}-{platform.machine()}",
                  std="checkout" if args.checkout_std else "bundled", tools=tools, packages=rows)
    (args.out / "matrix.json").write_text(json.dumps(report, indent=2) + "\n")
    (args.out / "README.md").write_text(markdown(report), encoding="utf-8")
    return int(needs_review(rows))


if __name__ == "__main__":
    raise SystemExit(main())
