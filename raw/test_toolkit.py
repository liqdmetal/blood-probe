import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import isolate
import native_bench
import probe

REPORTS = Path(__file__).resolve().parents[1] / "reports/round40"


class DoctorTests(unittest.TestCase):
    def test_missing_project_and_compiler(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = probe.diagnose(Path(tmp), str(Path(tmp) / "absent"))
            self.assertFalse(result["ok"])
            self.assertEqual(len(result["issues"]), 2)

    @patch("probe.shutil.which", return_value="blood")
    @patch("probe.subprocess.check_output", return_value="blood 0.0.24 (store vintage)")
    def test_toolchain_and_version_only(self, invoke, which):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "workspace.blood"
            path.write_text('Workspace { toolchain: "0.0.21" }')
            self.assertFalse(probe.diagnose(root, "blood")["ok"])
            path.write_text('// toolchain: "0.0.21"\nWorkspace { toolchain: "0.0.24" }')
            self.assertTrue(probe.diagnose(root, "blood")["ok"])
            self.assertEqual(invoke.call_args.args[0][1:], ["--version"])
            self.assertNotEqual(Path(invoke.call_args.kwargs["cwd"]), root)
            invoke.side_effect = subprocess.TimeoutExpired("blood", 10)
            self.assertFalse(probe.diagnose(root, "blood")["ok"])

    @patch("probe.subprocess.call", return_value=1)
    def test_forward_exit_status(self, call):
        self.assertEqual(probe.main(["bisect", "--help"]), 1)
        self.assertEqual(call.call_args.args[0][-1], "--help")


class BisectTests(unittest.TestCase):
    def test_binary_search_including_boundaries(self):
        for boundary in (1, 2, 31, 63, 64):
            seen = []
            def test(i):
                seen.append(i)
                return int(i) >= boundary
            self.assertEqual(isolate.find_transition(list(map(str, range(65))), test).index, boundary)
            self.assertLessEqual(len(seen), 8)
            self.assertEqual(seen[:2], ["0", "64"])
        for value in (True, False):
            with self.assertRaises(ValueError):
                isolate.find_transition(["a", "b"], lambda _: value)

    def test_recovery_and_regression(self):
        good = dict(status="pass", passed=62)
        bad = dict(status="error", picked=62, passed=43, refused=19)
        for recovery in (True, False):
            self.assertEqual(isolate.classify(good, 62, recovery), recovery)
            self.assertEqual(isolate.classify(bad, 62, recovery), not recovery)
        for row in [good, bad, dict(status="timeout"), dict(status="load error"),
                    dict(status="error", picked=61, skipped=1)]:
            with self.assertRaises(ValueError):
                isolate.classify(row, 61, True)

    def test_published_boundary(self):
        data = json.loads((REPORTS / "recovery.json").read_text())
        self.assertEqual(data["transition"], "a0b3bda3032c510e133a27a6636dea9967db1e28")
        self.assertEqual(len(data["probes"]), 5)
        checks = {r["revision"]: isolate.classify(r, 62, True) for r in data["probes"]}
        self.assertTrue(checks[data["transition"]])
        self.assertFalse(checks["529e10f2d078734694b07af1b0851c4925daae64"])

    def test_no_project_execution_without_opt_in(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
            isolate.main([".", "old", "new", "--package", "html", "--tests", "1", "--blood", "blood"])
        self.assertEqual(exc.exception.code, 2)

    def test_history_and_export_do_not_touch_worktree(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as dst:
            root = Path(tmp)
            def git(*args):
                return isolate.git(root, "-c", "user.name=Probe", "-c", "user.email=probe@example.invalid", *args)
            git("init", "-q")
            package = root / "pkg/html"
            package.mkdir(parents=True)
            path = package / "package.blood"
            commits = []
            for value in ("one", "two", "three"):
                path.write_text(value)
                git("add", "pkg")
                parents = ["-p", commits[-1]] if commits else []
                commits.append(git("commit-tree", git("write-tree"), *parents, "-m", value))
            git("update-ref", "HEAD", commits[-1])
            path.write_text("uncommitted")
            self.assertEqual(isolate.history(root, commits[0], "HEAD"), commits)
            isolate.export(root, commits[1], "html", Path(dst), False)
            self.assertEqual((Path(dst) / "pkg/html/package.blood").read_text(), "two")
            self.assertEqual(path.read_text(), "uncommitted")
            self.assertEqual(git("rev-parse", "HEAD"), commits[-1])


class NativeBenchTests(unittest.TestCase):
    def test_samples_required(self):
        data = json.loads((REPORTS / "msgpack.json").read_text())
        report = dict(ok=True, benchmarks=data["benchmarks"])
        self.assertEqual(len(native_bench.measurements(report, 15)), 7)
        with self.assertRaises(ValueError):
            native_bench.measurements(report, 16)
        report["benchmarks"][0]["batch_ns"].pop()
        with self.assertRaises(ValueError):
            native_bench.measurements(report, 15)
