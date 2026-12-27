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
# CSS tests call html.parse even though the runtime manifest omits html.
BROWSER_DEPS = {"base": [], "dom": ["base"], "unorm": [],
                "html": ["base", "dom", "xml"], "css": ["base", "dom", "html", "xml"]}
XML_REVISION = "37743b769c9addf5c6ed0357caede6d6e8979992"
XML_DIGEST = "d1441523c039082d6bc2a33c897cb41d742b82db920cfff59157702aa93289cc"


def check_browser_xml(src):
    lock = (src / "package.lock").read_text(encoding="utf-8")
    entries = re.findall(r"LockedDep\s*\{([^{}]*)\}", lock)
    xml = [entry for entry in entries if 'name: "xml"' in entry]
    if len(xml) != 1 or f'commit: "{XML_REVISION}"' not in xml[0]:
        raise ValueError("Unexpected Blood Browser XML lock entry")
    root = src / "pkg/xml"
    digest = hashlib.sha256()
    for name in sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()):
        digest.update(name.encode() + b"\0")
        digest.update(hashlib.sha256((root / name).read_bytes()).digest())
    if digest.hexdigest() != XML_DIGEST:
        raise ValueError(f"Stage pkg/xml from Blood {XML_REVISION} using git archive")


def stage(src, name, work, checkout_std=False, browser=False):
    deps = BROWSER_DEPS if browser else DEPS
    (work / "workspace.blood").write_text('Workspace { members: ["pkg/**"] }\n')
    if checkout_std:
        shutil.copytree(src / "std", work / "std")
        (work / "workspace.blood").write_text('Workspace { members: ["std", "pkg/**"] }\n')
    for package in [name] + deps.get(name, []):
        source = src / "pkg" / package
        dest = work / "pkg" / package
        # Nested manifests are independent packages, e.g. math/tex and log/otlp.
        def ignore(folder, entries):
            return [e for e in entries if (Path(folder) / e / "package.blood").is_file()]
        shutil.copytree(source, dest, ignore=ignore)
        if browser and package == "html":
            manifest = dest / "package.blood"
            text = manifest.read_text(encoding="utf-8")
            external = 'Dep { name: "xml", source: .Blood }'
            if text.count(external) != 1:
                raise ValueError("Unexpected Blood Browser HTML dependency declaration")
            manifest.write_text(text.replace(external, 'Dep { name: "xml" }'), encoding="utf-8")


def verdict(status, text):
    lines = [line for line in text.splitlines() if line.startswith(("ok listed=", "listed="))]
    # Failed commands omit the "ok" prefix. Parse their counts for diagnostics only.
    if status and len(lines) == 1 and lines[0].startswith("listed="):
        lines[0] = "ok " + lines[0]
    match = SUMMARY.fullmatch(lines[0]) if len(lines) == 1 else None
    if status == 0 and match:
        picked, executed, passed, failed, skipped, refused = map(int, match.groups())
        if picked == executed == passed > 0 and not (failed or skipped or refused):
            return {"status": "pass", "passed": passed}
    if status == 124:
        return {"status": "timeout"}
    if status and "[load] rejected" in text:
        return {"status": "load error"}
    result = {"status": "error" if status else "invalid summary"}
    if status and match:
        picked, executed, passed, failed, skipped, refused = map(int, match.groups())
        if picked == executed + skipped + refused and executed == passed + failed and (failed or skipped or refused):
            result.update(picked=picked, passed=passed, failed=failed, skipped=skipped, refused=refused)
    return result


def run(binary, src, name, env, log, timeout, browser=False):
    with tempfile.TemporaryDirectory() as tmp:
        stage(src, name, Path(tmp), env.get("BLOOD_STD_STORE") == "0", browser)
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
    cli.add_argument("--project", choices=["blood", "blood-browser"], default="blood")
    cli.add_argument("--package", action="append", choices=PACKAGES + list(BROWSER_DEPS),
                     help="Repeat to select packages from the chosen project")
    cli.add_argument("--checkout-std", action="store_true", help="Use the source checkout standard library")
    args = cli.parse_args()
    browser = args.project == "blood-browser"
    packages = list(BROWSER_DEPS) if browser else PACKAGES
    if browser and args.checkout_std:
        cli.error("Blood Browser uses each compiler's bundled standard library")
    if args.package and not set(args.package).issubset(packages):
        cli.error(f"Packages for {args.project}: {', '.join(packages)}")
    if args.package and len(set(args.package)) != len(args.package):
        cli.error("Duplicate package")
    if not re.fullmatch("[0-9a-f]{40}", args.revision) or args.timeout < 1:
        cli.error("Supply a full source SHA and positive timeout")
    uses_xml = browser and bool({"html", "css"}.intersection(args.package or packages))
    if uses_xml:
        check_browser_xml(args.source)
    env = dict(os.environ, BLOOD_NO_VERDICT_CACHE="1")
    for key in ("BLOOD_DB", "BLOOD_STD_STORE"):
        env.pop(key, None)
    if args.checkout_std:
        env['BLOOD_STD_STORE'] = '0'
    binaries = [path.resolve(strict=True) for path in (args.baseline, args.candidate)]
    tools = []
    for binary in binaries:
        version = subprocess.check_output([binary, "--version"], env=env, text=True,
                                          timeout=args.timeout).strip()
        tools.append(dict(version=version, sha256=hashlib.sha256(binary.read_bytes()).hexdigest()))
    if tools[0]["sha256"] == tools[1]["sha256"]:
        cli.error("Choose different compiler binaries")
    args.out.mkdir(parents=True, exist_ok=False)
    logs = args.out / "logs"
    logs.mkdir()
    rows = []
    for name in args.package or packages:
        row = {"package": name}
        for label, binary in zip(("baseline", "candidate"), binaries):
            log = logs / f"{name}-{label}.log"
            row[label] = run(binary, args.source, name, env, log, args.timeout, browser)
            print(name, label, row[label], flush=True)
        rows.append(row)
    report = dict(project=args.project, revision=args.revision, platform=f"{platform.system()}-{platform.machine()}",
                  std="checkout" if args.checkout_std else "bundled", tools=tools, packages=rows)
    if uses_xml:
        report["local_xml_revision"] = XML_REVISION
    (args.out / "matrix.json").write_text(json.dumps(report, indent=2) + "\n")
    (args.out / "README.md").write_text(markdown(report), encoding="utf-8")
    return int(needs_review(rows))


if __name__ == "__main__":
    raise SystemExit(main())
