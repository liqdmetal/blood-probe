import unittest
from datetime import datetime, timezone

from issue_status import median, render_markdown, summarise, when


def item(number, state, created, closed=None, labels=(), title="t"):
    d = {"number": number, "title": title, "state": state, "labels": [{"name": n} for n in labels],
         "created_at": created}
    if closed:
        d["closed_at"] = closed
    return d


class IssueStatusTests(unittest.TestCase):
    def test_median_even_and_odd(self):
        self.assertEqual(median([3, 1, 2]), 2.0)
        self.assertEqual(median([1, 2, 3, 4]), 2.5)
        self.assertIsNone(median([]))

    def test_summarise_counts_states_and_hours(self):
        now = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)
        items = [
            item(1, "closed", "2026-12-28T00:00:00Z", "2026-12-28T00:30:00Z", ["bug"]),
            item(2, "closed", "2026-12-27T00:00:00Z", "2026-12-29T00:00:00Z", ["bug", "perf"]),
            item(3, "open", "2026-12-27T12:00:00Z", None, ["enhancement"]),
        ]
        s = summarise(items, now=now)
        self.assertEqual((s["total"], s["open"], s["closed"]), (3, 1, 2))
        self.assertEqual(s["median_close_hours"], 24.25)
        self.assertEqual(s["closed_under_24h"], 1)
        self.assertEqual(s["closed_under_48h"], 1)
        self.assertEqual(s["labels"]["bug"], 2)
        self.assertEqual(s["open_issues"][0]["number"], 3)
        self.assertEqual(s["open_issues"][0]["days_open"], 2)

    def test_markdown_lists_open_rows_and_escapes_pipes(self):
        s = summarise([item(5, "open", "2026-12-29T00:00:00Z", None, ["bug"], "a | b")])
        md = render_markdown(s, "anomalyco/blood", "liqdmetal")
        self.assertIn("| #5 |", md)
        self.assertIn("a \\| b", md)
        self.assertIn("No open issues", render_markdown(summarise([]), "r", "a"))


if __name__ == "__main__":
    unittest.main()
