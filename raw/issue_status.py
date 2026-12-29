#!/usr/bin/env python3
"""Summarise our filed issues: state, labels, time to close, oldest open.

    python3 raw/issue_status.py                      # anomalyco/blood, author liqdmetal
    python3 raw/issue_status.py --md                 # markdown report
    python3 raw/issue_status.py --json out.json      # machine-readable summary

The token is optional (GH_TOKEN); unauthenticated uses GitHub's 10/min search limit.
"""
import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API = "https://api.github.com"


def search_url(repo, author):
    q = "repo:%s is:issue author:%s" % (repo, author)
    return "%s/search/issues?q=%s&per_page=100" % (API, urllib.parse.quote(q))


def headers(token):
    h = {"Accept": "application/vnd.github+json", "User-Agent": "blood-probe-issue-status"}
    if token:
        h["Authorization"] = "Bearer " + token
    return h


def fetch(repo, author, token=None, attempts=3):
    req = urllib.request.Request(search_url(repo, author), headers=headers(token))
    last = None
    for i in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001 - retry transient HTTP failures
            last = e
            time.sleep(2 ** i)
    raise SystemExit("GitHub request failed: %s" % last)


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def median(values):
    values = sorted(values)
    if not values:
        return None
    mid = len(values) // 2
    middle = values[mid] if len(values) % 2 else (values[mid - 1] + values[mid]) / 2.0
    return round(middle, 2)


def summarise(items, now=None):
    now = now or datetime.now(timezone.utc)
    rows = []
    labels = {}
    closed_hours = []
    for item in items:
        names = [l["name"] if isinstance(l, dict) else l for l in item.get("labels", [])]
        for name in names:
            labels[name] = labels.get(name, 0) + 1
        row = {
            "number": item["number"],
            "title": item["title"],
            "state": item["state"],
            "labels": names,
            "created": item["created_at"],
            "closed": item.get("closed_at"),
        }
        if item["state"] == "closed" and item.get("closed_at"):
            row["hours_to_close"] = round(
                (when(item["closed_at"]) - when(item["created_at"])).total_seconds() / 3600.0, 2)
            closed_hours.append(row["hours_to_close"])
        if item["state"] == "open":
            row["days_open"] = int((now - when(item["created_at"])).total_seconds() // 86400)
        rows.append(row)
    rows.sort(key=lambda r: r["number"])
    open_rows = [r for r in rows if r["state"] == "open"]
    return {
        "total": len(rows),
        "open": len(open_rows),
        "closed": len(rows) - len(open_rows),
        "median_close_hours": median(closed_hours),
        "closed_under_24h": sum(1 for h in closed_hours if h < 24),
        "closed_under_48h": sum(1 for h in closed_hours if h < 48),
        "labels": dict(sorted(labels.items(), key=lambda kv: (-kv[1], kv[0]))),
        "open_issues": open_rows,
        "issues": rows,
    }


def render_markdown(summary, repo, author):
    lines = ["# Issues filed in %s by %s" % (repo, author), ""]
    lines.append("- total: %d, open: %d, closed: %d" % (
        summary["total"], summary["open"], summary["closed"]))
    if summary["median_close_hours"] is not None:
        lines.append("- median time to close: %s h; under 24 h: %d; under 48 h: %d" % (
            summary["median_close_hours"], summary["closed_under_24h"], summary["closed_under_48h"]))
    top = list(summary["labels"].items())[:8]
    if top:
        lines.append("- labels: " + ", ".join("%s %d" % (k, v) for k, v in top))
    lines.append("")
    if summary["open_issues"]:
        lines += ["| Issue | Days open | Labels | Title |", "|---:|---:|---|---|"]
        for row in summary["open_issues"]:
            title = row["title"].replace("|", "\\|")[:100]
            lines.append("| #%d | %d | %s | %s |" % (
                row["number"], row["days_open"], ", ".join(row["labels"]), title))
    else:
        lines.append("No open issues.")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--repo", default="anomalyco/blood")
    p.add_argument("--author", default="liqdmetal")
    p.add_argument("--token", default=os.environ.get("GH_TOKEN"))
    p.add_argument("--json", dest="json_path", help="write the summary JSON here")
    p.add_argument("--md", action="store_true", help="print markdown (default when no --json)")
    args = p.parse_args(argv)
    data = fetch(args.repo, args.author, args.token)
    summary = summarise(data.get("items", []))
    summary["repo"] = args.repo
    summary["author"] = args.author
    if args.json_path:
        with open(args.json_path, "w") as fh:
            json.dump(summary, fh, indent=1)
    if args.md or not args.json_path:
        print(render_markdown(summary, args.repo, args.author))
    return 0


if __name__ == "__main__":
    sys.exit(main())
