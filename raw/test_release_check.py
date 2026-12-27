import contextlib
import io
import json
import os
import shutil
import stat
import sys
import tempfile
import unittest
from pathlib import Path

import release_check

FAKE = r'''
import json, os, sys
here = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(here, "compiler.json"), encoding="utf-8"))
args = sys.argv[1:]
mode = "version" if args and args[0] == "--version" else (args[0] if args else "")
spec = cfg.get(mode, {"code": 2, "text": "unknown command\n"})
sys.stdout.write(spec.get("text", ""))
sys.stdout.flush()
sys.exit(spec.get("code", 0))
'''


def make_compiler(root, version, passed, version_code=0, test_code=0, failed=0):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    (root / "fake.py").write_text(FAKE, encoding="utf-8")
    config = {
        "version": {"code": version_code, "text": f"{version}\n"},
        "test": {"code": test_code, "text": f"ok listed=0 picked={passed} executed={passed} "
                                           f"passed={passed} failed={failed} skipped=0 refused=0\n"},
    }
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
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = release_check.main([str(arg) for arg in args])
    return code, json.loads(out.getvalue()), err.getvalue()


class ReleaseCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.source = self.tmp / "source"
        (self.source / "pkg" / "html").mkdir(parents=True)
        (self.source / "pkg" / "html" / "package.blood").write_text(
            'Package { name: "html" }\n', encoding="utf-8")
        self.out = self.tmp / "out"

    def args(self, before=5, after=6, version_code=0, test_code=0, failed=0):
        baseline = make_compiler(self.tmp / "before", "blood before", before)
        candidate = make_compiler(self.tmp / "after", "blood after", after,
                                  version_code, test_code, failed)
        return [self.source, baseline, candidate, "--revision", "a" * 40,
                "--out", self.out, "--package", "html"]

    def test_passes_and_summarizes_matrix_result(self):
        summary = self.tmp / "summary.json"
        code, data, err = run_cli(*self.args(), "--summary", summary)
        self.assertEqual(code, 0, err + json.dumps(data))
        self.assertTrue(data["ok"])
        self.assertEqual(data["tool"], "release-check")
        self.assertEqual(data["matrix_exit"], 0)
        self.assertEqual(data["changes"], {"more tests": 1})
        self.assertEqual(data["needs_review"], [])
        self.assertEqual(data["passing_tests"], {"baseline": 5, "candidate": 6})
        self.assertEqual([tool["version"] for tool in data["tools"]],
                         ["blood before", "blood after"])
        row = data["packages"][0]
        self.assertEqual(row["package"], "html")
        self.assertEqual(row["change"], "more tests")
        self.assertEqual(row["baseline"], {"status": "pass", "passed": 5})
        self.assertEqual(row["candidate"], {"status": "pass", "passed": 6})
        self.assertTrue((self.out / "matrix.json").is_file())
        self.assertTrue((self.out / "README.md").is_file())
        self.assertEqual(data["report"], str(self.out / "README.md"))
        self.assertEqual(json.loads(summary.read_text(encoding="utf-8")), data)

    def test_fewer_tests_needs_review(self):
        code, data, err = run_cli(*self.args(after=3))
        self.assertEqual(code, 1, err)
        self.assertFalse(data["ok"])
        self.assertEqual(data["matrix_exit"], 1)
        self.assertEqual(data["changes"], {"fewer tests": 1})
        self.assertEqual(data["needs_review"], ["html"])
        self.assertEqual(data["packages"][0]["change"], "fewer tests")

    def test_failing_candidate_loses_pass(self):
        code, data, err = run_cli(*self.args(after=5, test_code=1, failed=1))
        self.assertEqual(code, 1, err)
        self.assertFalse(data["ok"])
        self.assertEqual(data["changes"], {"lost pass": 1})
        self.assertEqual(data["needs_review"], ["html"])
        self.assertEqual(data["packages"][0]["candidate"]["status"], "error")
        self.assertEqual(data["passing_tests"], {"baseline": 5, "candidate": 0})

    def test_usage_errors_do_not_run_matrix(self):
        base = self.args()
        source, before, after = base[0], base[1], base[2]
        cases = [
            ([self.tmp / "absent", before, after, "--revision", "a" * 40, "--out", self.out],
             "Source directory not found"),
            ([source, self.tmp / "absent", after, "--revision", "a" * 40, "--out", self.out],
             "not found"),
            ([source, before, before, "--revision", "a" * 40, "--out", self.out],
             "different compiler"),
            ([source, before, after, "--revision", "abc", "--out", self.out],
             "Revision"),
            ([source, before, after, "--revision", "a" * 40, "--out", self.out,
              "--timeout", "0"], "Timeout"),
            ([source, before, after, "--revision", "a" * 40, "--out", self.out,
              "--package", "html", "--package", "html"], "Duplicate"),
            ([source, before, after, "--revision", "a" * 40, "--out", self.out,
              "--package", "notapackage"], "Packages"),
            ([source, before, after, "--revision", "a" * 40, "--out", self.out,
              "--project", "blood-browser", "--checkout-std"], "bundled"),
        ]
        for argv, needle in cases:
            code, data, _ = run_cli(*argv)
            self.assertEqual(code, 2, argv)
            self.assertFalse(data["ok"])
            self.assertIn(needle, data["error"], argv)
            self.assertFalse(self.out.exists(), argv)

    def test_existing_output_directory_is_usage_error(self):
        self.out.mkdir()
        code, data, _ = run_cli(*self.args())
        self.assertEqual(code, 2)
        self.assertIn("already exists", data["error"])
        self.assertEqual(list(self.out.iterdir()), [])

    def test_summary_must_not_replace_other_files(self):
        args = self.args()
        for path in (self.out / "matrix.json", self.out / "README.md", args[1]):
            code, data, _ = run_cli(*args, "--summary", path)
            self.assertEqual(code, 2)
            self.assertFalse(data["ok"])
            self.assertFalse(self.out.exists())

    def test_published_summaries(self):
        base = Path(__file__).resolve().parents[1] / "reports/round37"
        for folder, code in (("gate37", 0), ("bundled37", 1)):
            data = json.loads((base / folder / "matrix.json").read_text())
            summary = json.loads((base / folder / "summary.json").read_text())
            expected = release_check.summarize(data, Path(folder), code)
            for key in ("report", "matrix"):
                expected[key] = Path(expected[key]).as_posix()
            self.assertEqual(summary, expected)

    def test_matrix_failure_is_reported(self):
        code, data, _ = run_cli(*self.args(version_code=1))
        self.assertEqual(code, 1)
        self.assertFalse(data["ok"])
        self.assertEqual(data["matrix_exit"], 1)
        self.assertIn("matrix.py failed", data["error"])
        self.assertFalse((self.out / "matrix.json").exists())


if __name__ == "__main__":
    unittest.main()
