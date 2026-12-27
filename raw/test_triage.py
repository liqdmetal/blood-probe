import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import triage


def result(status="pass", passed=None):
    row = {"status": status}
    if passed is not None:
        row["passed"] = passed
    return row


def pkg(name, baseline, candidate):
    return {"package": name, "baseline": baseline, "candidate": candidate}


def report(packages, platform="Linux-x86_64", revision="a" * 40,
           tools=("blood 0.0.23 (old)", "blood 0.0.24 (new)"), project="blood", std="bundled"):
    return {"project": project, "revision": revision, "platform": platform,
            "std": std, "tools": [{"version": tools[0], "sha256": "1" * 64},
                                  {"version": tools[1], "sha256": "2" * 64}],
            "packages": packages}


class TriageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.counter = 0

    def write(self, data, name=None, raw=None):
        self.counter += 1
        folder = self.tmp / (name or f"r{self.counter}")
        folder.mkdir(parents=True)
        path = folder / "matrix.json"
        if raw is not None:
            path.write_text(raw, encoding="utf-8")
        else:
            path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def run_cli(self, *paths):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = triage.main([str(p) for p in paths])
        return code, out.getvalue(), err.getvalue()

    def test_drafts_only_lost_pass_and_fewer_tests(self):
        data = report([
            pkg("html", result("pass", 139), result("pass", 138)),
            pkg("xml", result("pass", 23), result("error")),
            pkg("config", result("pass", 62), result("pass", 63)),
            pkg("log", result("pass", 68), result("pass", 68)),
            pkg("toml", result("error"), result("error")),
            pkg("math", result("error"), result("pass", 10)),
        ])
        path = self.write(data, "snap")
        code, text, err = self.run_cli(path)
        self.assertEqual(code, 1, err)
        headings = [line for line in text.splitlines() if line.startswith("## ")]
        self.assertEqual(headings, ["## html — fewer tests", "## xml — lost pass"])
        for name in ("config", "log", "toml", "math"):
            self.assertNotIn(f"## {name}", text)
        self.assertIn("- Baseline compiler: blood 0.0.23 (old)", text)
        self.assertIn("- Candidate compiler: blood 0.0.24 (new)", text)
        self.assertIn("- Source revision: `" + "a" * 40 + "`", text)
        self.assertIn("- Platform: Linux-x86_64", text)
        self.assertIn("- Baseline result: pass, 139 passing tests", text)
        self.assertIn("- Candidate result: pass, 138 passing tests", text)
        self.assertIn("- Baseline result: pass, 23 passing tests", text)
        self.assertIn("- Candidate result: error, no passing test count", text)
        self.assertIn("138 vs 139", text)
        self.assertNotIn("tail", text.lower())
        self.assertNotIn("traceback", text.lower())

    def test_clean_report_exits_zero(self):
        data = report([pkg("html", result("pass", 139), result("pass", 139)),
                       pkg("config", result("pass", 62), result("pass", 63))])
        path = self.write(data)
        code, text, err = self.run_cli(path)
        self.assertEqual(code, 0, err)
        self.assertIn("No previously passing package failed", text)

    def test_multiple_reports_keep_own_metadata(self):
        first = self.write(report([pkg("html", result("pass", 139), result("pass", 138))],
                                  platform="Linux-x86_64", revision="a" * 40), "linux")
        second = self.write(report([pkg("html", result("pass", 139), result("error"))],
                                   platform="Windows-x86_64", revision="b" * 40,
                                   project="blood-browser", std="checkout"), "win")
        code, text, err = self.run_cli(first, second)
        self.assertEqual(code, 1, err)
        self.assertEqual(text.count("## html — "), 2)
        self.assertIn("- Platform: Linux-x86_64", text)
        self.assertIn("- Platform: Windows-x86_64", text)
        self.assertIn("- Source revision: `" + "a" * 40 + "`", text)
        self.assertIn("- Source revision: `" + "b" * 40 + "`", text)
        self.assertIn("- Project: blood-browser", text)
        self.assertIn("- Standard library: checkout", text)
        self.assertIn("- Matrix report: linux", text)
        self.assertIn("- Matrix report: win", text)

    def test_out_file_matches_stdout(self):
        path = self.write(report([pkg("xml", result("pass", 23), result("error"))]))
        out = self.tmp / "drafts" / "issues.md"
        stdout, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(err):
            code = triage.main([str(path), "--out", str(out)])
        self.assertEqual(code, 1, err.getvalue())
        self.assertEqual(out.read_text(encoding="utf-8"), stdout.getvalue())

    def test_published_round33_report(self):
        base = Path(__file__).resolve().parents[1] / "reports" / "round33" / "control33"
        code, text, err = self.run_cli(base / "matrix.json")
        self.assertEqual(code, 1, err)
        self.assertIn("--checkout-std --package config", text)

    def test_replay_published_fix(self):
        base = Path(__file__).resolve().parents[1] / "reports/round38"
        original = base / "original38/matrix.json"
        patched = base / "patched38/matrix.json"
        for args, expected, filename in [([], 1, "draft.md"), (["--verify-fix", patched], 0, "verified.md")]:
            code, text, err = self.run_cli(original, *args)
            self.assertEqual(code, expected, err)
            self.assertEqual(text, (base / filename).read_text(encoding="utf-8"))

    def test_recovery_requires_both_compilers_and_matching_context(self):
        before = self.write(report([pkg("config", result("pass", 62), result("error"))]))
        for baseline, candidate in [(61, 61), (62, 61), (61, 62), (64, 63)]:
            after = self.write(report([pkg("config", result("pass", baseline), result("pass", candidate))]))
            code, text, err = self.run_cli(before, "--verify-fix", after)
            self.assertEqual(code, 1, err)
            self.assertIn("| review |", text)
        for key, value in [("platform", "Windows"), ("std", "checkout"), ("project", "blood-browser")]:
            data = report([pkg("config", result("pass", 62), result("pass", 62))])
            data[key] = value
            self.assertEqual(self.run_cli(before, "--verify-fix", self.write(data))[0], 2)
        data = report([pkg("config", result("pass", 62), result("pass", 62))])
        data["tools"].reverse()
        self.assertEqual(self.run_cli(before, "--verify-fix", self.write(data))[0], 2)
        self.assertEqual(self.run_cli(before, "--out", before)[0], 2)

    def test_invalid_report_is_usage_error(self):
        bad_revision = report([pkg("html", result("pass", 1), result("pass", 1))],
                              revision="abc")
        duplicate = report([pkg("html", result("pass", 1), result("pass", 1)),
                            pkg("html", result("pass", 1), result("pass", 1))])
        empty = report([])
        bad_tools = report([pkg("html", result("pass", 1), result("pass", 1))])
        bad_tools["tools"] = [{"version": "only one"}]
        bad_row = report([{"package": "html", "baseline": result("pass", 1)}])
        bad_count = report([pkg("html", result("pass", 1), result("pass", "many"))])
        missing_platform = report([pkg("html", result("pass", 1), result("pass", 1))])
        del missing_platform["platform"]
        cases = [self.write(bad_revision), self.write(duplicate), self.write(empty),
                 self.write(bad_tools), self.write(bad_row), self.write(bad_count),
                 self.write(missing_platform), self.write(None, raw="not json")]
        for path in cases:
            code, text, err = self.run_cli(path)
            self.assertEqual(code, 2, path)
            self.assertEqual(text, "")
            self.assertTrue(err.strip(), path)

    def test_no_reports_is_usage_error(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as raised:
            triage.main([])
        self.assertEqual(raised.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
