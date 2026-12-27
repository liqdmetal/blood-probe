import contextlib
import io
import json
import os
import shutil
import stat
import sys
import tempfile
import time
import unittest
from pathlib import Path

import community

FAKE = r'''
import json, os, sys, time
here = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(here, "compiler.json"), encoding="utf-8"))
args = sys.argv[1:]
mode = "version" if args and args[0] == "--version" else (args[0] if args else "")
with open(os.path.join(here, "calls.jsonl"), "a", encoding="utf-8") as log:
    log.write(json.dumps({"args": args, "cwd": os.getcwd()}) + "\n")
spec = cfg.get(mode, {"code": 2, "text": "unknown command\n"})
if spec.get("pid_file"):
    open(os.path.join(here, spec["pid_file"]), "w", encoding="utf-8").write(str(os.getpid()))
if spec.get("sleep"):
    time.sleep(spec["sleep"])
sys.stdout.write(spec.get("text", ""))
sys.stdout.flush()
sys.exit(spec.get("code", 0))
'''


def make_compiler(root, config):
    root = Path(root)
    (root / "fake.py").write_text(FAKE, encoding="utf-8")
    (root / "compiler.json").write_text(json.dumps(config), encoding="utf-8")
    if os.name == "nt":
        shim = root / "blood.cmd"
        shim.write_bytes(f'@echo off\r\n"{sys.executable}" "{root / "fake.py"}" %*\r\n'.encode())
    else:
        shim = root / "blood"
        shim.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{root / "fake.py"}" "$@"\n')
        shim.chmod(shim.stat().st_mode | stat.S_IXUSR)
    return shim


def run_cli(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = community.main([str(arg) for arg in args])
    return code, json.loads(out.getvalue())


def calls(root):
    path = Path(root) / "calls.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


class CommunityRunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.project = self.tmp / "project"
        self.project.mkdir()

    def compiler(self, **overrides):
        config = {
            "version": {"code": 0, "text": "blood 0.0.24\n"},
            "check": {"code": 0, "text": "ok\n"},
            "test": {"code": 0, "text": "ok listed=4 picked=4 executed=4 passed=4 "
                                       "failed=0 skipped=0 refused=0\n"},
        }
        for key, value in overrides.items():
            config[key] = value
        return make_compiler(self.tmp, config)

    def test_refuses_to_run_without_opt_in(self):
        shim = self.compiler()
        code, data = run_cli(self.project, "--blood", shim)
        self.assertEqual(code, 2)
        self.assertFalse(data["ok"])
        self.assertFalse(data["opt_in"])
        self.assertIn("--run", data["error"])
        self.assertEqual(calls(self.tmp), [])

    def test_passes_and_parses_summary(self):
        shim = self.compiler()
        out = self.tmp / "out" / "summary.json"
        code, data = run_cli(self.project, "--blood", shim, "--run", "--out", out)
        self.assertEqual(code, 0)
        self.assertTrue(data["ok"])
        self.assertEqual(data["compiler"]["version"], "blood 0.0.24")
        names = [row["name"] for row in data["commands"]]
        self.assertEqual(names, ["check", "test"])
        test_row = data["commands"][1]
        self.assertEqual(test_row["status"], "pass")
        self.assertEqual(test_row["summary"]["passed"], 4)
        self.assertFalse(test_row["timed_out"])
        self.assertIn("duration_ms", test_row)
        self.assertEqual(json.loads(out.read_text(encoding="utf-8")), data)
        seen = calls(self.tmp)
        self.assertEqual([row["args"][0] for row in seen], ["--version", "check", "test"])
        self.assertEqual(Path(seen[1]["cwd"]).resolve(), self.project.resolve())

    def test_failing_test_reports_fail(self):
        shim = self.compiler(test={"code": 1, "text": "listed=2 picked=2 executed=2 "
                                                      "passed=1 failed=1 skipped=0 refused=0\n"})
        code, data = run_cli(self.project, "--blood", shim, "--run")
        self.assertEqual(code, 1)
        self.assertFalse(data["ok"])
        test_row = data["commands"][1]
        self.assertEqual(test_row["status"], "fail")
        self.assertEqual(test_row["exit_code"], 1)
        self.assertEqual(test_row["summary"]["failed"], 1)

    def test_zero_exit_with_failed_summary_is_rejected(self):
        shim = self.compiler(test={"code": 0, "text": "listed=2 picked=2 executed=2 "
                                                      "passed=1 failed=1 skipped=0 refused=0\n"})
        code, data = run_cli(self.project, "--blood", shim, "--run")
        self.assertEqual(code, 1)
        test_row = data["commands"][1]
        self.assertEqual(test_row["status"], "fail")
        self.assertIn("disagree", test_row["error"])

    def test_missing_or_duplicate_summary_fails_closed(self):
        line = "ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0\n"
        for text in ("", "ok\n", line * 2, line.replace("picked=1", "picked=0")):
            shim = self.compiler(test={"text": text})
            code, data = run_cli(self.project, "--blood", shim, "--run")
            self.assertEqual(code, 1)
            self.assertFalse(data["ok"])

    def test_timeout_is_reported(self):
        shim = self.compiler(test={"code": 0, "text": "late\n", "sleep": 30,
                                   "pid_file": "child.pid"})
        start = time.monotonic()
        code, data = run_cli(self.project, "--blood", shim, "--run", "--timeout", "2")
        elapsed = time.monotonic() - start
        self.assertEqual(code, 1)
        self.assertFalse(data["ok"])
        test_row = data["commands"][1]
        self.assertEqual(test_row["status"], "timeout")
        self.assertTrue(test_row["timed_out"])
        self.assertIsNone(test_row["exit_code"])
        self.assertLess(elapsed, 10)
        pid_file = self.tmp / "child.pid"
        self.assertTrue(pid_file.exists())

    def test_version_failure_stops_before_project_commands(self):
        shim = self.compiler(version={"code": 1, "text": "not blood\n"})
        code, data = run_cli(self.project, "--blood", shim, "--run")
        self.assertEqual(code, 1)
        self.assertFalse(data["ok"])
        self.assertEqual([row["name"] for row in data["commands"]], ["version"])
        self.assertEqual([row["args"][0] for row in calls(self.tmp)], ["--version"])

    def test_missing_project_or_compiler_is_usage_error(self):
        shim = self.compiler()
        code, data = run_cli(self.tmp / "absent", "--blood", shim, "--run")
        self.assertEqual(code, 2)
        self.assertIn("not found", data["error"])
        code, data = run_cli(self.project, "--blood", self.tmp / "absent", "--run")
        self.assertEqual(code, 2)
        self.assertIn("compiler not found", data["error"].lower())
        code, data = run_cli(self.project, "--blood", shim, "--run", "--timeout", "0")
        self.assertEqual(code, 2)
        self.assertIn("Timeout", data["error"])
        for invalid in ("inf", "nan"):
            code, data = run_cli(self.project, "--blood", shim, "--run", "--timeout", invalid)
            self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
