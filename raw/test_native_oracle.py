import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import native_oracle

SOURCE = Path(__file__).resolve().parent / "native" / "pkg" / "nativecheck" / "native_tests.blood"


class NativeOracleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.text = SOURCE.read_text(encoding="utf-8")

    def run_cli(self, path=None):
        out, err = io.StringIO(), io.StringIO()
        argv = [] if path is None else [str(path)]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = native_oracle.main(argv)
        return code, out.getvalue(), err.getvalue()

    def mutated(self, old, new, count=1):
        self.assertIn(old, self.text)
        path = self.tmp / f"case{len(list(self.tmp.iterdir()))}.blood"
        path.write_text(self.text.replace(old, new, count), encoding="utf-8")
        return path

    def test_repository_workload_passes(self):
        code, out, err = self.run_cli(SOURCE)
        self.assertEqual(code, 0, err + out)
        data = json.loads(out)
        self.assertTrue(data["ok"])
        self.assertEqual(data["checks"], {"step": 12, "fold": 7, "word32": 3})
        self.assertEqual(data["total_cases"], 22)
        self.assertEqual(data["mismatches"], [])

    def test_mutated_literals_fail(self):
        cases = [
            ("12345u64, 1103527590u64", "12346u64, 1103527590u64", "step(0)", 12346, 12345),
            ("fold(1000u64) == 511872598u64", "fold(1000u64) == 511872599u64",
             "fold(1000)", 511872599, 511872598),
            ("word32(1u64, 2u64, 3u64, 4u64) == 67305985u64",
             "word32(1u64, 2u64, 3u64, 4u64) == 67305986u64",
             "word32(1, 2, 3, 4)", 67305986, 67305985),
        ]
        for old, new, case, literal, want in cases:
            path = self.mutated(old, new)
            code, out, _ = self.run_cli(path)
            self.assertEqual(code, 1, case)
            data = json.loads(out)
            self.assertFalse(data["ok"], case)
            self.assertEqual(data["mismatches"],
                             [{"case": case, "literal": literal, "oracle": want}], case)

    def test_missing_cases_are_rejected(self):
        line_fold = "    assert fold(100u64) == 1350780434u64\n"
        line_word = "    assert word32(0u64, 0u64, 0u64, 0u64) == 0u64\n"
        step_row = "        12345u64, 1103527590u64, 59559187u64, 1163074432u64,\n"
        cases = [
            ("12345u64, 1103527590u64", "-12345u64, 1103527590u64", "unsigned integer literals"),
            ("== 67305985u64", "== 67305985u64 + 1u64", "missing word32 cases"),
            (line_fold, "", "missing fold cases: fold(100)"),
            (line_word, "", "missing word32 cases: word32(0, 0, 0, 0)"),
            (step_row, "        12345u64, 1103527590u64,\n", "step table must list 12"),
            ("linear step matches the reference table", "linear step table", "exactly one test block"),
        ]
        for old, new, needle in cases:
            path = self.mutated(old, new)
            code, out, _ = self.run_cli(path)
            self.assertEqual(code, 1, needle)
            data = json.loads(out)
            self.assertFalse(data["ok"], needle)
            self.assertNotIn("mismatches", data)
            self.assertIn(needle, data["error"])

    def test_duplicate_and_unexpected_cases_are_rejected(self):
        fold_line = "    assert fold(1u64) == 12345u64\n"
        word_line = "    assert word32(1u64, 2u64, 3u64, 4u64) == 67305985u64\n"
        cases = [
            (fold_line, fold_line * 2, "duplicate fold case n=1"),
            (word_line, word_line * 2, "duplicate word32 case: word32(1, 2, 3, 4)"),
            (fold_line, fold_line + "    assert fold(4u64) == 1u64\n", "unexpected fold case n=4"),
            (word_line, word_line + "    assert word32(0u64, 0u64, 0u64, 1u64) == 1u64\n",
             "unexpected word32 case: word32(0, 0, 0, 1)"),
            ("while i < 12u64", "while i < 11u64", "step loop bound must be 12"),
            ("fold(1000u64) == fold(1000u64)", "fold(1000u64) == fold(10u64)",
             "self-check compares fold(1000) with fold(10)"),
        ]
        for old, new, needle in cases:
            path = self.mutated(old, new)
            code, out, _ = self.run_cli(path)
            self.assertEqual(code, 1, needle)
            data = json.loads(out)
            self.assertFalse(data["ok"], needle)
            self.assertIn(needle, data["error"])

    def test_missing_file_is_usage_error(self):
        code, out, err = self.run_cli(self.tmp / "absent.blood")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("not found", err)


if __name__ == "__main__":
    unittest.main()
