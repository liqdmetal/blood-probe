import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import history


def sample(wall, rss=1024 * 10, count=4, status="pass"):
    row = {"status": status}
    if status == "pass":
        row["passed"] = count
        row["wall_ms"] = wall
        row["peak_kib"] = rss
    return row


def pkg(name="html", baseline=(10, 11, 12), candidate=(11, 12, 13), count=4):
    return {"package": name,
            "baseline": [sample(w, count=count) for w in baseline],
            "candidate": [sample(w, count=count) for w in candidate]}


def snapshot(platform="Linux-x86_64", revision="a" * 40, std="checkout",
             tools=("blood old", "blood new"), packages=None):
    return {"revision": revision, "platform": platform, "std": std,
            "tools": [{"version": tools[0], "sha256": "1" * 64},
                      {"version": tools[1], "sha256": "2" * 64}],
            "packages": [pkg()] if packages is None else packages}


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.counter = 0

    def write(self, data, name=None, raw=None):
        self.counter += 1
        folder = self.tmp / (name or f"s{self.counter}")
        folder.mkdir(parents=True)
        path = folder / "performance.json"
        if raw is not None:
            path.write_text(raw, encoding="utf-8")
        else:
            path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def run_cli(self, *paths):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = history.main([str(p) for p in paths])
        return code, out.getvalue(), err.getvalue()

    def test_groups_by_platform_revision_and_std(self):
        same1 = self.write(snapshot(), "same1")
        same2 = self.write(snapshot(tools=("blood old", "blood newer")), "same2")
        other_platform = self.write(snapshot(platform="Windows-x86_64"), "win")
        other_revision = self.write(snapshot(revision="b" * 40), "rev")
        other_std = self.write(snapshot(std="bundled"), "bundled")
        code, text, err = self.run_cli(same1, same2, other_platform, other_revision, other_std)
        self.assertEqual(code, 0, err)
        headings = [line for line in text.splitlines() if line.startswith("## ")]
        self.assertEqual(headings, [
            "## Linux-x86_64 · `" + "a" * 40 + "` · checkout standard library",
            "## Windows-x86_64 · `" + "a" * 40 + "` · checkout standard library",
            "## Linux-x86_64 · `" + "b" * 40 + "` · checkout standard library",
            "## Linux-x86_64 · `" + "a" * 40 + "` · bundled standard library",
        ])
        first, rest = text.split("## Windows-x86_64", 1)
        self.assertIn("- **same1**", first)
        self.assertIn("- **same2**", first)
        self.assertEqual(first.count("| same1 | 4 | 3 |"), 1)
        self.assertEqual(first.count("| same2 | 4 | 3 |"), 1)
        self.assertNotIn("| win |", first)
        self.assertNotIn("| rev |", first)
        self.assertNotIn("| bundled |", first)
        self.assertIn("| win | 4 | 3 |", rest)

    def test_rejects_incomplete_samples(self):
        good = pkg("html")
        timeout = pkg("xml")
        timeout["candidate"][1] = {"status": "timeout"}
        short = pkg("config")
        short["candidate"].pop()
        mismatch = pkg("log")
        mismatch["baseline"][2]["passed"] = 3
        missing = pkg("toml")
        del missing["candidate"][0]["wall_ms"]
        zero = pkg("rational")
        zero["baseline"][0]["peak_kib"] = 0
        path = self.write(snapshot(packages=[good, timeout, short, mismatch, missing, zero]))
        code, text, err = self.run_cli(path)
        self.assertEqual(code, 1, err)
        self.assertIn("### html", text)
        for name in ("xml", "config", "log", "toml", "rational"):
            self.assertNotIn(f"### {name}", text)
            self.assertRegex(text, rf"- s1 · {name}\n")
        self.assertIn("## Rejected samples", text)

    def test_rejects_invalid_counts_and_protects_input(self):
        for count in (0, -1, True, "4"):
            path = self.write(snapshot(packages=[pkg(count=count)]))
            self.assertEqual(self.run_cli(path)[0], 1)
        original = path.read_bytes()
        self.assertEqual(self.run_cli(path, "--out", path)[0], 2)
        self.assertEqual(path.read_bytes(), original)

    def test_published_history(self):
        reports = Path(__file__).resolve().parents[1] / "reports"
        current = reports / "round37"
        code, text, err = self.run_cli(reports / "round34/performance.json",
                                       current / "performance.json")
        self.assertEqual(code, 0, err)
        self.assertEqual(text, (current / "history.md").read_text(encoding="utf-8"))

    def test_medians_and_changes(self):
        data = snapshot(packages=[
            {"package": "html",
             "baseline": [sample(10, 1024 * 100) for _ in range(3)],
             "candidate": [sample(11, 1024 * 110) for _ in range(3)]}])
        path = self.write(data)
        code, text, err = self.run_cli(path)
        self.assertEqual(code, 0, err)
        self.assertIn("| s1 | 4 | 3 | 10.0 | 11.0 | +10.0% | 100.0 | 110.0 | +10.0% |", text)

    def test_published_round34_snapshot(self):
        base = Path(__file__).resolve().parents[1] / "reports" / "round34"
        code, text, err = self.run_cli(base / "performance.json")
        self.assertEqual(code, 0, err)
        self.assertIn("### html", text)
        self.assertIn("| 139 | 6 | 2338.6 | 2657.4 | +13.6% | 993.4 | 1012.3 | +1.9% |", text)
        for name in ("html", "xml", "config", "log", "rational", "toml"):
            self.assertIn(f"### {name}", text)
        self.assertIn("A: blood 0.0.23", text)

    def test_out_file_matches_stdout(self):
        path = self.write(snapshot())
        out = self.tmp / "out" / "history.md"
        stdout, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(err):
            code = history.main([str(path), "--out", str(out)])
        self.assertEqual(code, 0, err.getvalue())
        self.assertEqual(out.read_text(encoding="utf-8"), stdout.getvalue())

    def test_invalid_snapshot_is_usage_error(self):
        bad_revision = snapshot(revision="abc")
        duplicate = snapshot(packages=[pkg("html"), pkg("html")])
        bad_std = snapshot(std="system")
        bad_tools = snapshot()
        bad_tools["tools"] = [{"version": "only one"}]
        empty = snapshot(packages=[])
        missing = snapshot()
        del missing["platform"]
        cases = [self.write(bad_revision), self.write(duplicate), self.write(bad_std),
                 self.write(bad_tools), self.write(empty), self.write(missing),
                 self.write(None, raw="not json")]
        for path in cases:
            out_file = self.tmp / "never.md"
            code, text, err = self.run_cli(path)
            self.assertEqual(code, 2, path)
            self.assertEqual(text, "")
            self.assertTrue(err.strip(), path)
            self.assertFalse(out_file.exists())

    def test_no_snapshots_is_usage_error(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as raised:
            history.main([])
        self.assertEqual(raised.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
