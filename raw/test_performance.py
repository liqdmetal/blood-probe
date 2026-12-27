import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from subprocess import CompletedProcess

from performance import comparable, markdown, measurement, needs_review, sample


def row():
    def run(n):
        return dict(status="pass", passed=4, wall_ms=n, peak_kib=1024*n)
    return dict(package="html", baseline=[run(n) for n in (9, 10, 999)],
                candidate=[run(n) for n in (12, 2, 11)])


class PerformanceTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform.startswith("linux") and Path("/usr/bin/time").exists()
                         and shutil.which("timeout"), "requires GNU time and timeout")
    def test_cli_with_count_loss(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pkg/html").mkdir(parents=True)
            (root / "std").mkdir()
            for name, count in (("before", 4), ("after", 3)):
                binary = root / name
                binary.write_text(
                    "#!/bin/sh\n"
                    f'if [ "$1" = --version ]; then echo {name}; exit 0; fi\n'
                    'test -d std && test -d "$2" && test "$BLOOD_STD_STORE" = 0 || exit 1\n'
                    f"echo ok listed=0 picked={count} executed={count} passed={count} "
                    "failed=0 skipped=0 refused=0\n")
                binary.chmod(0o755)
            result = subprocess.run(
                [sys.executable, Path(__file__).with_name("performance.py").resolve(),
                 ".", "before", "after", "--package", "html", "--runs", "3",
                 "--revision", "a" * 40, "--out", "snapshot"],
                cwd=root, text=True, capture_output=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("html review", result.stdout)
            report = json.loads((root / "snapshot/performance.json").read_text())
            entry = report["packages"][0]
            self.assertEqual(entry["baseline"][0]["passed"], 4)
            self.assertEqual(entry["candidate"][0]["passed"], 3)
            self.assertIn("| html | review |", markdown(report))

    def test_opt_in_limits_allow_exact_boundary(self):
        self.assertFalse(needs_review(row()))
        self.assertFalse(needs_review(row(), 10, 10))
        self.assertTrue(needs_review(row(), wall_limit=9))
        self.assertTrue(needs_review(row(), rss_limit=9))
        data = row()
        data["baseline"].pop()
        self.assertTrue(needs_review(data))

    def test_median_resists_outlier(self):
        self.assertTrue(comparable(row()))
        for metric, scale in [("wall_ms", 1), ("peak_kib", 1024)]:
            self.assertEqual(measurement(row(), metric, scale), "10.0 | 11.0 | +10.0%")

    def test_reject_incomparable_samples(self):
        for bad in (dict(status="timeout"), dict(status="pass", passed=2)):
            data = row()
            data["candidate"][1] = bad
            self.assertFalse(comparable(data))
        data = row()
        data["baseline"].pop()
        self.assertFalse(comparable(data))
        data["candidate"].pop()
        self.assertFalse(comparable(data))

    @patch("performance.stage")
    @patch("performance.subprocess.run")
    def test_timeout_keeps_log_without_memory_measurement(self, run, stage):
        run.return_value = CompletedProcess([], 124, b"partial")
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "out"
            self.assertEqual(sample("blood", ".", "html", {}, log, 1), {"status": "timeout"})
            self.assertEqual(log.read_bytes(), b"partial")

    def test_published_snapshot(self):
        base = Path(__file__).resolve().parents[1] / "reports" / "round34"
        data = json.loads((base / "performance.json").read_text())
        self.assertEqual([r["package"] for r in data["packages"]],
                         ["html", "xml", "config", "log", "rational", "toml"])
        for entry in data["packages"]:
            self.assertEqual(len(entry["baseline"]), 6)
            self.assertTrue(comparable(entry))
        self.assertEqual(markdown(data), (base / "README.md").read_text(encoding="utf-8"))
