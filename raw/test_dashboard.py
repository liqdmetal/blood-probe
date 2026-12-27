import unittest

import dashboard
from release_pair import select


def release(version, **extra):
    return dict(tag_name="v" + version, draft=False, prerelease=False, assets=[
        {"name": f"blood-{version}-linux-x86_64.tar.gz", "digest": "sha256:" + "b" * 64}
    ]) | extra


class DashboardTests(unittest.TestCase):
    def test_published_site_is_current(self):
        self.assertEqual(dashboard.OUTPUT.read_text(encoding="utf-8"), dashboard.build())

    def test_independent_suites(self):
        data = dashboard.build_data()
        self.assertIn(["joe307bad/blood", "distribution", "3/3"], data["community"])
        self.assertIn(["Blood Browser 0.1.5", "MCP order form", "1/1"], data["community"])
        self.assertEqual((data["total"], data["packages"]), (1150, 26))
        self.assertEqual([len(m["rows"]) for m in data["matrices"]], [26, 5, 6])
        self.assertEqual([len(s["rows"]) for s in data["snapshots"]], [6, 2])
        self.assertIn(["rational", "error", "error", "unresolved"], data["matrices"][0]["rows"])
        self.assertEqual(sum(r[2] for r in data["matrices"][1]["rows"]), 316)

    def test_stable_release_order(self):
        pair = select([release("0.0.10"), release("0.0.8"), release("0.0.9"),
                       release("1.0.0", draft=True), release("2.0.0", prerelease=True),
                       release("3.0.0-rc.1")])
        self.assertEqual((pair["old"], pair["new"]), ("v0.0.9", "v0.0.10"))
        self.assertEqual(pair["new_sha"], "b" * 64)
        self.assertTrue(pair["new_url"].endswith("/v0.0.10/blood-0.0.10-linux-x86_64.tar.gz"))

    def test_missing_or_ambiguous_assets_stop_comparison(self):
        first = release("0.0.23")
        latest = release("0.0.24")
        with self.assertRaises(ValueError):
            select([first])
        for assets in ([], latest["assets"] * 2,
                       [dict(latest["assets"][0], digest=None)],
                       [dict(latest["assets"][0], digest="sha256:123")]):
            with self.assertRaises(ValueError):
                select([first, latest | {"assets": assets}])
