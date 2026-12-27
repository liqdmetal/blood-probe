import unittest

from report import parse

SUMMARY = "ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0"
LOG = f"""blood 0.0.24
Probe plan: xml log
Checking pkg/xml
{SUMMARY}
ok: check
ok: 0 lint findings
Checking pkg/log
{SUMMARY}
ok: check
Log lint unchanged from baseline
Probe complete
"""


class ReportTests(unittest.TestCase):
    def test_totals_and_baseline(self):
        data = parse(LOG)
        self.assertEqual(data["passed"], 6)
        self.assertEqual(data["packages"][1]["lint"], "baseline unchanged")

    def test_reject_partial_or_ambiguous_runs(self):
        for original, replacement in [
            ("Probe complete", ""),
            ("xml log", "xml log html"),
            ("xml log", "xml xml"),
            ("Checking pkg/xml", "Checking pkg/log"),
            ("ok: check", ""),
            ("Log lint unchanged from baseline", ""),
            (SUMMARY, SUMMARY + "\n" + SUMMARY),
            ("passed=3", "passed=2"),
            ("skipped=0", "skipped=1"),
            ("refused=0", "refused=1"),
            ("failed=0", "failed=1"),
            ("executed=3", "executed=0"),
            ("ok listed=", "listed="),
        ]:
            with self.subTest(original=original, replacement=replacement):
                with self.assertRaises(ValueError):
                    parse(LOG.replace(original, replacement, 1))

    def test_reject_concatenated_runs(self):
        with self.assertRaises(ValueError):
            parse(LOG + LOG)


if __name__ == "__main__":
    unittest.main()
