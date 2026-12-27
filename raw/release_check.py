"""Compare two already installed Blood compilers using raw/matrix.py.

The caller supplies explicit local paths to a trusted source checkout and
two compiler binaries. This helper checks the inputs, runs raw/matrix.py
in a new output directory and prints one JSON summary of the comparison.
It never downloads, installs or schedules anything, and it edits no
workflow. Standard library only.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from matrix import BROWSER_DEPS, PACKAGES
from matrix_report import change, needs_review

SHA = re.compile(r"[0-9a-f]{40}")


def error(message):
    return {"tool": "release-check", "ok": False, "error": message}


def tail(text, limit=5, chars=1000):
    lines = [line for line in (text or "").splitlines() if line.strip()]
    return "\n".join(lines[-limit:])[:chars]


def prepare(args):
    if not args.source.is_dir():
        return None, f"Source directory not found: {args.source}"
    resolved = []
    for label, value in (("baseline", args.baseline), ("candidate", args.candidate)):
        try:
            path = value.resolve(strict=True)
        except OSError:
            return None, f"{label.capitalize()} compiler not found: {value}"
        if not path.is_file():
            return None, f"{label.capitalize()} compiler is not a file: {value}"
        resolved.append(path)
    if hashlib.sha256(resolved[0].read_bytes()).hexdigest() == \
            hashlib.sha256(resolved[1].read_bytes()).hexdigest():
        return None, "Choose different compiler binaries"
    if not SHA.fullmatch(args.revision or ""):
        return None, "Revision must be a full 40-character lowercase hex SHA"
    if args.timeout < 1:
        return None, "Timeout must be a positive integer"
    if args.out.exists():
        return None, f"Output directory already exists: {args.out}"
    browser = args.project == "blood-browser"
    packages = list(BROWSER_DEPS) if browser else PACKAGES
    if browser and args.checkout_std:
        return None, "Blood Browser uses each compiler's bundled standard library"
    if args.package:
        if not set(args.package).issubset(packages):
            return None, f"Packages for {args.project}: {', '.join(packages)}"
        if len(set(args.package)) != len(args.package):
            return None, "Duplicate package"
    matrix_script = Path(__file__).with_name("matrix.py")
    if not matrix_script.is_file():
        return None, f"matrix.py not found next to release_check.py: {matrix_script}"
    args.source = args.source.resolve()
    args.baseline, args.candidate = resolved
    return matrix_script, None


def command(args, matrix_script):
    argv = [sys.executable, str(matrix_script), str(args.source), str(args.baseline),
            str(args.candidate), "--revision", args.revision, "--out", str(args.out),
            "--timeout", str(args.timeout), "--project", args.project]
    for name in args.package or []:
        argv.extend(["--package", name])
    if args.checkout_std:
        argv.append("--checkout-std")
    return argv


def summarize(data, out, code):
    rows = data["packages"]
    if not rows:
        raise ValueError("Empty package list")
    counts = {}
    for row in rows:
        label = change(row)
        counts[label] = counts.get(label, 0) + 1
    passed = {label: sum(row[label]["passed"] for row in rows if row[label]["status"] == "pass")
              for label in ("baseline", "candidate")}
    return {
        "tool": "release-check",
        "ok": code == 0 and not needs_review(rows),
        "project": data["project"],
        "revision": data["revision"],
        "platform": data["platform"],
        "std": data["std"],
        "tools": data["tools"],
        "matrix_exit": code,
        "packages": [{"package": row["package"], "baseline": row["baseline"],
                      "candidate": row["candidate"], "change": change(row)} for row in rows],
        "changes": counts,
        "needs_review": [row["package"] for row in rows if needs_review([row])],
        "passing_tests": passed,
        "report": str(out / "README.md"),
        "matrix": str(out / "matrix.json"),
    }


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    cli.add_argument("source", type=Path, help="Trusted local Blood source checkout")
    cli.add_argument("baseline", type=Path, help="Installed baseline Blood compiler binary")
    cli.add_argument("candidate", type=Path, help="Installed candidate Blood compiler binary")
    cli.add_argument("--revision", required=True, help="Full 40-character source SHA")
    cli.add_argument("--out", type=Path, required=True, help="New directory for matrix.py output")
    cli.add_argument("--timeout", type=int, default=180,
                     help="Seconds allowed per package run (default 180)")
    cli.add_argument("--project", choices=["blood", "blood-browser"], default="blood")
    cli.add_argument("--package", action="append",
                     help="Repeat to select packages from the chosen project")
    cli.add_argument("--checkout-std", action="store_true",
                     help="Use the source checkout standard library")
    cli.add_argument("--summary", type=Path, help="Also write the JSON summary to this file")
    args = cli.parse_args(argv)
    if args.summary and (args.summary.exists() or args.summary.resolve() in {
            args.out.resolve(), (args.out / "matrix.json").resolve(), (args.out / "README.md").resolve()}):
        print(json.dumps(error("Choose a new summary file separate from the matrix reports")))
        return 2
    matrix_script, problem = prepare(args)
    if problem:
        result, code = error(problem), 2
    else:
        run = subprocess.run(command(args, matrix_script), stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True, errors="replace")
        matrix_json = args.out / "matrix.json"
        if matrix_json.is_file():
            try:
                data = json.loads(matrix_json.read_text(encoding="utf-8"))
                result = summarize(data, args.out, run.returncode)
            except (OSError, ValueError, KeyError, TypeError) as exc:
                result = error(f"Invalid matrix.json: {exc}")
                result["matrix_exit"] = run.returncode
                code = 1
            else:
                code = 0 if result["ok"] else 1
        else:
            result = error(f"matrix.py failed with exit {run.returncode}: "
                           f"{tail(run.stderr) or tail(run.stdout)}")
            result["matrix_exit"] = run.returncode
            code = 1
    text = json.dumps(result, indent=2) + "\n"
    if args.summary is not None and not problem:
        try:
            args.summary.parent.mkdir(parents=True, exist_ok=True)
            with args.summary.open("x", encoding="utf-8") as output:
                output.write(text)
        except OSError as exc:
            sys.stderr.write(f"Cannot write summary: {exc}\n")
            code = max(code, 1)
    sys.stdout.write(text)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
