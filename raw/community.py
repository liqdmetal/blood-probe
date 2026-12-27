"""Opt-in compatibility runner for a trusted local Blood project.

Runs the Blood compiler's `check` and `test` commands on one project
directory with a timeout, then prints a single JSON summary. Running a
project's tests executes code from that project, so the runner does
nothing until the caller passes --run. Standard library only.
"""
import argparse
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

SUMMARY = re.compile(
    r"(?:ok )?listed=\d+ picked=(\d+) executed=(\d+) passed=(\d+) "
    r"failed=(\d+) skipped=(\d+) refused=(\d+)"
)
COMMANDS = ("check", "test")


def find_compiler(value):
    if value == "":
        return None
    if os.sep in value or (os.altsep and os.altsep in value) or Path(value).exists():
        path = Path(value)
        return str(path.resolve()) if path.is_file() else None
    found = shutil.which(value)
    return str(Path(found).resolve()) if found else None


def last_lines(text, limit=5, chars=1000):
    lines = [line for line in text.splitlines() if line.strip()]
    return "\n".join(lines[-limit:])[:chars]


def kill_tree(proc):
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    try:
        proc.kill()
    except OSError:
        pass


def run_command(argv, cwd, env, timeout):
    start = time.perf_counter()
    extra = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {}
    proc = subprocess.Popen(argv, cwd=cwd, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, start_new_session=os.name != "nt",
                            **extra)
    timed_out = False
    try:
        data, _ = proc.communicate(timeout=timeout)
        code = proc.returncode
    except subprocess.TimeoutExpired:
        timed_out = True
        code = None
        kill_tree(proc)
        try:
            data, _ = proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            data = b""
    text = (data or b"").decode("utf-8", errors="replace")
    if timed_out:
        status = "timeout"
    else:
        status = "pass" if code == 0 else "fail"
    row = {"status": status, "exit_code": code, "timed_out": timed_out,
           "duration_ms": round((time.perf_counter() - start) * 1000, 1),
           "tail": last_lines(text)}
    return row, text


def test_summary(text):
    lines = [line for line in text.splitlines() if line.startswith(("ok listed=", "listed="))]
    match = SUMMARY.fullmatch(lines[0]) if len(lines) == 1 else None
    if not match:
        return None
    picked, executed, passed, failed, skipped, refused = map(int, match.groups())
    return {"picked": picked, "executed": executed, "passed": passed,
            "failed": failed, "skipped": skipped, "refused": refused}


def error(message):
    return {"tool": "community-compat", "ok": False, "error": message}


def summarize(args):
    project = Path(args.project)
    if not project.is_dir():
        return error(f"Project directory not found: {args.project}"), 2
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        return error("Timeout must be a positive number of seconds"), 2
    resolved = str(project.resolve())
    if not args.run:
        return {"tool": "community-compat", "ok": False, "opt_in": False,
                "error": "Refusing to run project code. Pass --run to opt in.",
                "commands": list(COMMANDS)}, 2
    compiler = find_compiler(args.blood)
    if compiler is None:
        return error(f"Blood compiler not found: {args.blood}"), 2
    env = dict(os.environ, BLOOD_NO_VERDICT_CACHE="1")
    version_row, version_text = run_command([compiler, "--version"], resolved, env, args.timeout)
    lines = [line for line in version_text.splitlines() if line.strip()]
    version = lines[-1].strip() if lines and version_row["status"] == "pass" else None
    result = {"tool": "community-compat", "ok": False, "opt_in": True,
              "project": project.resolve().name,
              "compiler": {"version": version,
                           "status": version_row["status"]},
              "timeout_seconds": args.timeout, "commands": []}
    if version_row["status"] != "pass":
        result["commands"].append({"name": "version", **version_row})
        return result, 1
    ok = True
    for name in COMMANDS:
        row, text = run_command([compiler, name, resolved], resolved, env, args.timeout)
        entry = {"name": name, **row}
        if name == "test":
            parsed = test_summary(text)
            entry["summary"] = parsed
            if entry["status"] == "pass" and parsed is None:
                entry["status"] = "fail"
                entry["error"] = "Missing or ambiguous test summary"
            elif entry["status"] == "pass" and not (
                    parsed["picked"] == parsed["executed"] == parsed["passed"] > 0
                    and not (parsed["failed"] or parsed["skipped"] or parsed["refused"])):
                entry["status"] = "fail"
                entry["error"] = "Exit status and test summary disagree"
        result["commands"].append(entry)
        if entry["status"] != "pass":
            ok = False
    result["ok"] = ok
    return result, 0 if ok else 1


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    cli.add_argument("project", help="Path to the trusted local Blood project")
    cli.add_argument("--blood", default="blood",
                     help="Blood compiler binary (name on PATH or path)")
    cli.add_argument("--run", action="store_true",
                     help="Opt in to running the project's tests, which executes its code")
    cli.add_argument("--timeout", type=float, default=120.0,
                     help="Seconds allowed for each compiler command (default 120)")
    cli.add_argument("--out", type=Path, help="Also write the JSON summary to this file")
    args = cli.parse_args(argv)
    try:
        result, code = summarize(args)
    except OSError as exc:
        result, code = error(f"Cannot start compiler: {exc.strerror}"), 2
    text = json.dumps(result, indent=2) + "\n"
    if args.out is not None:
        try:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
        except OSError as exc:
            sys.stderr.write(f"Cannot write summary: {exc}\n")
            code = max(code, 1)
    sys.stdout.write(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
