import json
import unittest
from pathlib import Path

import ecosystem
from matrix import PACKAGES
from pilots import PILOTS

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports/round41"


class EcosystemTests(unittest.TestCase):
    def test_changes_and_candidate_filter(self):
        def fetch(path):
            if path == ecosystem.TOPICS:
                return {"items": [dict(full_name=name, fork=False, archived=False)
                                  for name in ["a/new", "a/topic", "saboorsarem/Blood-Office"]]}
            if path == ecosystem.SEARCH:
                return {"items": [dict(full_name=name, fork=False, archived=False)
                                  for name in [*ecosystem.PROJECTS, "a/new", "a/known"]] +
                                 [dict(full_name="a/archived", fork=False, archived=True)]}
            if path.endswith("/latest"):
                return {"tag_name": "v0.0.24"} if "anomalyco" in path else None
            return [{"sha": "a" * 40, "commit": {"committer": {"date": "2026-12-26"}}}]

        before = dict(projects={name: {"head": "a" * 40} for name in ecosystem.PROJECTS},
                      candidates=["a/known"])
        before["projects"]["anomalyco/blood"]["head"] = "b" * 40
        after = ecosystem.collect(fetch, before)
        self.assertEqual(after["new_candidates"], ["a/new", "a/topic"])
        self.assertEqual([c["field"] for c in after["changes"]], ["head", "release"])
        self.assertEqual(ecosystem.collect(fetch, after)["changes"], [])

    def test_published_pilots_match_pinned_sources(self):
        rows = json.loads((ROOT / "reports/round42/pilots.json").read_text())["components"]
        self.assertEqual(len(rows), len(PILOTS))
        workflow = (ROOT / ".github/workflows/releases.yml").read_text(encoding="utf-8")
        for row, (project, rev, name, files, count) in zip(rows, PILOTS):
            self.assertEqual([row["project"], row["revision"], row["component"], row["files"]],
                             [project, rev, name, files])
            self.assertEqual(row["result"], dict(status="pass", passed=count))
            self.assertIn(rev, workflow)

    def test_fork_and_benchmark_evidence(self):
        fork = json.loads((REPORTS / "fork.json").read_text())
        self.assertEqual(set(fork["packages"]), set(PACKAGES))
        self.assertEqual(sum(r["passed"] for r in fork["packages"].values()), fork["passed"])
        self.assertEqual(fork["upstream"], json.loads((REPORTS / "ecosystem.json").read_text())
                         ["projects"]["anomalyco/blood"]["head"])
        results = json.loads((REPORTS / "benchmarks.json").read_text())
        self.assertTrue(results["ok"])
        self.assertEqual(len({b["name"] for b in results["benchmarks"]}), 7)
        for bench in results["benchmarks"]:
            self.assertEqual(len(bench["batch_ns"]), 15)
