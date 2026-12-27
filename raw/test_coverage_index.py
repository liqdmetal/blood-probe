import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import coverage_index


def result(status="pass", passed=None, **extra):
    row = {"status": status}
    if passed is not None:
        row["passed"] = passed
    row.update(extra)
    return row


def pkg(name, baseline, candidate):
    return {"package": name, "baseline": baseline, "candidate": candidate}


def report(packages, platform="Linux-x86_64", revision="a" * 40,
           tools=("blood 0.0.23 (old)", "blood 0.0.24 (new)"), project="blood", std="bundled"):
    data = {"revision": revision, "platform": platform, "std": std,
            "tools": [{"version": tools[0], "sha256": "1" * 64},
                      {"version": tools[1], "sha256": "2" * 64}],
            "packages": packages}
    if project is not None:
        data["project"] = project
    return data


class CoverageIndexTests(unittest.TestCase):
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

    def run_cli(self, *paths, extra=()):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = coverage_index.main([str(p) for p in paths] + [str(x) for x in extra])
        return code, out.getvalue(), err.getvalue()

    def test_projects_and_snapshots_stay_separate(self):
        first = self.write(report(
            [pkg("html", result("pass", 139), result("pass", 139)),
             pkg("xml", result("pass", 23), result("error"))],
            revision="a" * 40, std="bundled"), "first")
        second = self.write(report(
            [pkg("html", result("pass", 100), result("pass", 101))],
            revision="b" * 40, std="checkout"), "second")
        browser = self.write(report(
            [pkg("css", result("pass", 266), result("pass", 266)),
             pkg("base", result("pass", 3), result("pass", 3))],
            project="blood-browser", platform="Windows-x86_64", std="bundled"), "browser")
        code, text, err = self.run_cli(first, second, browser)
        self.assertEqual(code, 0, err)
        self.assertEqual(text.count("## blood\n"), 1)
        self.assertEqual(text.count("## blood-browser\n"), 1)
        self.assertLess(text.index("## blood\n"), text.index("## blood-browser\n"))
        sections = text.split("### ")[1:]
        self.assertEqual(len(sections), 3)
        self.assertTrue(sections[0].startswith("first · `" + "a" * 40 + "` · Linux-x86_64 · bundled"))
        self.assertTrue(sections[1].startswith("second · `" + "b" * 40 + "` · Linux-x86_64 · checkout"))
        self.assertTrue(sections[2].startswith("browser · `" + "a" * 40 + "` · Windows-x86_64 · bundled"))
        self.assertIn("- Package coverage: baseline 2/2 packages · candidate 1/2 packages", sections[0])
        self.assertIn("| html | pass (139) | pass (139) |", sections[0])
        self.assertIn("| xml | pass (23) | error |", sections[0])
        self.assertIn("- Package coverage: baseline 2/2 packages · candidate 2/2 packages", sections[2])
        self.assertIn("| css | pass (266) | pass (266) |", sections[2])
        self.assertIn("- Baseline compiler: blood 0.0.23 (old)\n- Candidate compiler: blood 0.0.24 (new)", sections[0])
        # Test counts are never summed: 139 + 100 = 239 must not appear.
        self.assertNotIn("239", text)
        self.assertNotIn("338", text)

    def test_cells_show_partial_counts_and_statuses(self):
        data = report([
            pkg("config", result("pass", 62), result("error", passed=43, picked=62,
                                                      failed=0, skipped=0, refused=19)),
            pkg("log", result("timeout"), result("pass", 68)),
            pkg("html", result("load error"), result("invalid summary")),
            pkg("math", result("error", passed=5), result("error", passed=0)),
        ])
        code, text, err = self.run_cli(self.write(data))
        self.assertEqual(code, 0, err)
        self.assertIn("| config | pass (62) | error (43/62) |", text)
        self.assertIn("| log | timeout | pass (68) |", text)
        self.assertIn("| html | load error | invalid summary |", text)
        self.assertIn("| math | error (5) | error (0) |", text)
        self.assertIn("- Package coverage: baseline 1/4 packages · candidate 1/4 packages", text)

    def test_missing_project_defaults_to_blood(self):
        data = report([pkg("html", result("pass", 1), result("pass", 1))], project=None)
        self.assertNotIn("project", data)
        code, text, err = self.run_cli(self.write(data))
        self.assertEqual(code, 0, err)
        self.assertIn("## blood\n", text)
        self.assertNotIn("blood-browser", text)

    def test_escapes_pipes_and_newlines_in_labels(self):
        data = report([pkg("html", result("pass", 1), result("pass", 1))],
                      platform="Linux|x86_64\nfast", tools=("old|tool", "new\ntool"))
        path = self.write(data)
        code, text, err = self.run_cli(path)
        self.assertEqual(code, 0, err)
        self.assertIn("- Baseline compiler: old\\|tool\n- Candidate compiler: new tool", text)
        self.assertIn("Linux\\|x86_64 fast", text)
        escaped = coverage_index.render([("bad|name", data)])
        self.assertIn("### bad\\|name · ", escaped)

    def test_duplicate_labels_get_numbered(self):
        used = set()
        base = Path("x") / "same" / "matrix.json"
        self.assertEqual(coverage_index.label_for(base, used), "same")
        self.assertEqual(coverage_index.label_for(Path("y") / "same" / "matrix.json", used), "same (2)")
        self.assertEqual(coverage_index.label_for(Path("other.json"), used), "other.json")

    def test_published_snapshots(self):
        base = Path(__file__).resolve().parents[1] / "reports"
        browser = base / "round35" / "matrix.json"
        blood = base / "round37" / "bundled37" / "matrix.json"
        code, text, err = self.run_cli(browser, blood)
        self.assertEqual(code, 0, err)
        self.assertLess(text.index("## blood-browser\n"), text.index("## blood\n"))
        self.assertIn("- Package coverage: baseline 5/5 packages · candidate 5/5 packages", text)
        self.assertIn("| css | pass (266) | pass (266) |", text)
        self.assertIn("| base | pass (3) | pass (3) |", text)
        self.assertIn("### bundled37 · `f41f0892ae35ed200cbb8bbc991033278bd949d3` · Linux-x86_64 · bundled", text)
        self.assertIn("- Package coverage: baseline 0/1 packages · candidate 0/1 packages", text)
        self.assertIn("| rational | error | error |", text)
        self.assertIn("| dom | pass (10) | pass (10) |", text)

    def test_published_index_is_current(self):
        code, text, err = self.run_cli("--published")
        self.assertEqual(code, 0, err)
        self.assertEqual(text, (coverage_index.REPORTS / "coverage.md").read_text(encoding="utf-8"))
        self.assertIn("baseline 23/26 packages", text)
        self.assertIn("error (43/62)", text)

    def test_out_file_matches_stdout_and_does_not_replace_input(self):
        path = self.write(report([pkg("xml", result("pass", 23), result("error"))]))
        out = self.tmp / "index" / "coverage.md"
        code, text, err = self.run_cli(path, extra=("--out", out))
        self.assertEqual(code, 0, err)
        self.assertEqual(out.read_text(encoding="utf-8"), text)
        before = path.read_text(encoding="utf-8")
        code, stdout, err = self.run_cli(path, extra=("--out", path))
        self.assertEqual(code, 2)
        self.assertEqual(stdout, "")
        self.assertTrue(err.strip())
        self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_invalid_reports_are_usage_errors(self):
        cases = [
            report([pkg("html", result("pass", 1), result("pass", 1))], std="other"),
            report([pkg("html", result("pass", 1), result("pass", 1))], project="other"),
            report([pkg("html", result("pass", 1), result("pass", 1))], revision="abc"),
            report([pkg("html", result("pass", 1), result("pass", 1))], platform=" "),
            report([]),
            report([pkg("html", result("pass", 1), result("pass", 1)),
                    pkg("html", result("pass", 1), result("pass", 1))]),
            report([pkg("Bad", result("pass", 1), result("pass", 1))]),
            report([pkg("html", result("pass", 0), result("pass", 1))]),
            report([pkg("html", result("pass", True), result("pass", 1))]),
            report([pkg("html", result("pass", 1), result("unknown"))]),
            report([pkg("html", result("error", passed=-1), result("pass", 1))]),
            report([pkg("html", result("pass", 1), result("error", passed=1, picked=5,
                                                          failed=1, skipped=0, refused=0))]),
            {"revision": "a" * 40, "platform": "x", "std": "bundled",
             "tools": [{"version": "only one"}],
             "packages": [pkg("html", result("pass", 1), result("pass", 1))]},
            {"revision": "a" * 40, "platform": "x", "std": "bundled",
             "tools": [{"version": "a"}, {"version": "b"}],
             "packages": [{"package": "html", "baseline": result("pass", 1)}]},
        ]
        paths = [self.write(data) for data in cases]
        paths.append(self.write(None, raw="not json"))
        missing_project = report([pkg("html", result("pass", 1), result("pass", 1))])
        del missing_project["std"]
        paths.append(self.write(missing_project))
        paths.append(self.tmp / "missing" / "matrix.json")
        for path in paths:
            code, stdout, err = self.run_cli(path)
            self.assertEqual(code, 2, path)
            self.assertEqual(stdout, "", path)
            self.assertTrue(err.strip(), path)

    def test_no_snapshots_is_usage_error(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as raised:
            coverage_index.main([])
        self.assertEqual(raised.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
