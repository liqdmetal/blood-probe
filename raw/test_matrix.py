import json
import tempfile
import unittest
from pathlib import Path

from matrix import PACKAGES, stage, verdict
from matrix_report import change, markdown, needs_review


class MatrixTests(unittest.TestCase):
    def test_exit_and_summary_must_agree(self):
        ok = "ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0"
        self.assertEqual(verdict(0, ok), {"status": "pass", "passed": 3})
        for exit_code, text in [(0, ""), (0, ok + "\n" + ok), (1, ok),
                                (0, ok.replace("refused=0", "refused=1")),
                                (0, ok.replace("passed=3", "passed=2"))]:
            self.assertNotEqual(verdict(exit_code, text)["status"], "pass")
        self.assertEqual(verdict(1, "[load] rejected x")["status"], "load error")
        self.assertEqual(verdict(124, "")["status"], "timeout")

    def test_package_gate(self):
        for a, b, label, blocked in [
            (0, 0, "unresolved", True), (3, 0, "lost pass", True),
            (3, 2, "fewer tests", True), (0, 2, "new pass", False),
            (2, 3, "more tests", False), (3, 3, "same count", False),
        ]:
            row = {key: {"status": "pass" if n else "error", "passed": n}
                   for key, n in (("baseline", a), ("candidate", b))}
            self.assertEqual(change(row), label)
            self.assertEqual(needs_review([row]), blocked)

    def test_stage_excludes_nested_manifests(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("pkg/config", "pkg/config/sub", "pkg/toml", "std"):
                path = root / folder
                path.mkdir(parents=True)
                (path / "package.blood").touch()
            dest = root / "out"
            dest.mkdir()
            stage(root, "config", dest, True)
            self.assertTrue((dest / "pkg/toml/package.blood").is_file())
            self.assertTrue((dest / "std/package.blood").is_file())
            self.assertFalse((dest / "pkg/config/sub").exists())

    def test_published_reports_are_reproducible(self):
        base = Path(__file__).resolve().parents[1] / "reports" / "round33"
        for folder in (base, base / "control33", base / "confirm33"):
            data = json.loads((folder / "matrix.json").read_text())
            if folder == base:
                self.assertEqual([r["package"] for r in data["packages"]], PACKAGES)
            self.assertEqual(markdown(data), (folder / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
