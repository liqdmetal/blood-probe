"""Measure repeated Blood package tests on Linux with GNU time."""
import argparse
import hashlib
import json
import os
import platform
import re
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

from matrix import PACKAGES, stage, verdict


def sample(binary, source, package, env, log, timeout):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        stage(source, package, root, True)
        rss = root / "peak"
        command = ["timeout", "-k", "5", str(timeout), "/usr/bin/time", "-o", str(rss),
                   "-f", "%M", str(binary), "test", "pkg/" + package]
        start = time.perf_counter_ns()
        result = subprocess.run(command, cwd=root, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT)
        elapsed = time.perf_counter_ns() - start
        log.write_bytes(result.stdout)
        row = verdict(result.returncode, result.stdout.decode(errors="replace"))
        if row["status"] == "pass":
            peak = int(rss.read_text().strip())
            if peak <= 0:
                raise ValueError("Missing peak RSS")
            row.update(wall_ms=round(elapsed / 1e6, 3), peak_kib=peak)
        return row


def comparable(row):
    runs = row["baseline"] + row["candidate"]
    return (len(row["baseline"]) == len(row["candidate"]) >= 3
            and all(r["status"] == "pass" for r in runs)
            and len({r["passed"] for r in runs}) == 1)


def medians(row, key):
    return [statistics.median(r[key] for r in row[label])
            for label in ("baseline", "candidate")]


def needs_review(row, wall_limit=None, rss_limit=None):
    if not comparable(row):
        return True
    for key, limit in (("wall_ms", wall_limit), ("peak_kib", rss_limit)):
        if limit is not None:
            a, b = medians(row, key)
            if b * 100 > a * (100 + limit):
                return True
    return False


def measurement(row, key, scale):
    a, b = [value / scale for value in medians(row, key)]
    return f"{a:.1f} | {b:.1f} | {(b/a - 1):+.1%}"


def markdown(data):
    a, b = [tool["version"] for tool in data["tools"]]
    lines = ["# Blood test performance", "", f"A = **{a}**, B = **{b}** on {data['platform']}.",
             f"Both use the checkout standard library at [{data['revision'][:7]}]"
             f"(https://github.com/liqdmetal/blood/tree/{data['revision']}).", "",
             "Medians of alternating runs. Positive changes mean more time or memory.",
             "Wall time includes loading, compilation, tests and measurement wrappers.",
             "Peak RSS is GNU time’s maximum resident set size for the command.",
             "These observations are specific to this host and run order. Small differences may be noise.",
             "", "[Raw samples and compiler hashes](performance.json) · [Method](../../raw/performance.md)", "",
             "| Package | Tests | Runs each | A ms | B ms | Change | A MiB | B MiB | Change |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in data["packages"]:
        name = row["package"]
        count = len(row["baseline"])
        if comparable(row):
            lines.append(f"| {name} | {row['baseline'][0]['passed']} | {count} | "
                         f"{measurement(row, 'wall_ms', 1)} | {measurement(row, 'peak_kib', 1024)} |")
        else:
            lines.append(f"| {name} | review | {count} | — | — | — | — | — | — |")
    lines.extend(["", "## Wall time range", "",
                  "Minimum and maximum across all comparable samples, including outliers.",
                  "", "| Package | A ms | B ms |", "|---|---:|---:|"])
    for row in data["packages"]:
        if comparable(row):
            cells = [row["package"]]
            for label in ("baseline", "candidate"):
                times = [run["wall_ms"] for run in row[label]]
                cells.append(f"{min(times):.1f}–{max(times):.1f}")
            lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("baseline", type=Path)
    cli.add_argument("candidate", type=Path)
    cli.add_argument("--revision", required=True)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--package", action="append", choices=PACKAGES)
    cli.add_argument("--runs", type=int, default=6)
    cli.add_argument("--timeout", type=int, default=180)
    cli.add_argument("--max-wall-increase", type=int, help="Allowed median wall time increase (percent)")
    cli.add_argument("--max-rss-increase", type=int, help="Allowed median peak RSS increase (percent)")
    args = cli.parse_args()
    limits = (args.max_wall_increase, args.max_rss_increase)
    if any(limit is not None and limit < 0 for limit in limits):
        cli.error("Performance limits must be nonnegative percentages")
    if platform.system() != "Linux" or not Path("/usr/bin/time").is_file():
        cli.error("Use Linux with GNU time and GNU timeout")
    if not re.fullmatch("[0-9a-f]{40}", args.revision) or args.timeout < 1 or args.runs < 3:
        cli.error("Supply a full source SHA, positive timeout and at least three runs")
    packages = args.package or PACKAGES
    if len(set(packages)) != len(packages):
        cli.error("Duplicate package")
    env = dict(os.environ, BLOOD_NO_VERDICT_CACHE="1", BLOOD_STD_STORE="0")
    env.pop("BLOOD_DB", None)
    binaries = [p.resolve(strict=True) for p in (args.baseline, args.candidate)]
    tools = [dict(version=subprocess.check_output([p, "--version"], text=True, env=env).strip(),
                  sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in binaries]
    if tools[0]["sha256"] == tools[1]["sha256"]:
        cli.error("Choose different compiler binaries")
    args.out.mkdir(parents=True, exist_ok=False)
    logs = args.out / "logs"
    logs.mkdir()
    data = dict(revision=args.revision, platform=f"Linux-{platform.machine()}", tools=tools,
                std="checkout", packages=[])
    for name in packages:
        row = dict(package=name, baseline=[], candidate=[])
        for i in range(args.runs):
            for j in ((1, 0) if i % 2 else (0, 1)):
                label = ("baseline", "candidate")[j]
                log = logs / f"{name}-{label}-{i}.log"
                row[label].append(sample(binaries[j], args.source, name, env, log, args.timeout))
        data["packages"].append(row)
        print(name, "review" if needs_review(row, *limits) else "ok", flush=True)
    (args.out / "performance.json").write_text(json.dumps(data, indent=2) + "\n")
    (args.out / "README.md").write_text(markdown(data), encoding="utf-8")
    return int(any(needs_review(row, *limits) for row in data["packages"]))


if __name__ == "__main__":
    raise SystemExit(main())
