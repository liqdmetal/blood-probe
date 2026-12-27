"""Validate a completed check-packages log and render portable JSON and Markdown."""
import argparse
import json
import re
from pathlib import Path

SUMMARY = re.compile(
    r"ok listed=\d+ picked=(\d+) executed=(\d+) passed=(\d+) "
    r"failed=(\d+) skipped=(\d+) refused=(\d+)"
)


def parse(log):
    lines = log.splitlines()
    if not lines or lines[-1] != "Probe complete":
        raise ValueError("Missing completion marker. Inspect the runner log.")
    versions = [line for line in lines if line.startswith("blood ")]
    plans = [line.split()[2:] for line in lines if line.startswith("Probe plan: ")]
    if len(versions) != 1 or len(plans) != 1 or lines.count("Probe complete") != 1:
        raise ValueError("Expected a single run with one version and package plan")
    plan = plans[0]
    if not plan or len(set(plan)) != len(plan) or not all(
        re.fullmatch(r"[a-z][a-z0-9_]*", name) for name in plan
    ):
        raise ValueError("Invalid or duplicate package names")
    starts = [i for i, line in enumerate(lines) if line.startswith("Checking pkg/")]
    if [lines[i] for i in starts] != ["Checking pkg/" + name for name in plan]:
        raise ValueError("Package sequence differs from the runner plan")
    rows = []
    for name, start, end in zip(plan, starts, starts[1:] + [len(lines)]):
        block = lines[start + 1:end]
        results = [line for line in block if line.startswith(("ok listed=", "listed="))]
        match = SUMMARY.fullmatch(results[0]) if len(results) == 1 else None
        if not match or block.count("ok: check") != 1:
            raise ValueError(f"{name}: missing or ambiguous test/check verdict")
        picked, executed, passed, failed, skipped, refused = map(int, match.groups())
        if not (picked == executed == passed > 0) or failed or skipped or refused:
            raise ValueError(f"{name}: incomplete tests or non-passing cases")
        lint = "passed"
        if name == "log":
            if "Log lint unchanged from baseline" not in block:
                raise ValueError("Missing log lint baseline comparison")
            lint = "baseline unchanged"
        rows.append(dict(package=name, passed=passed, lint=lint))
    return dict(compiler=versions[0], passed=sum(row["passed"] for row in rows), packages=rows)


def markdown(report):
    rows = report["packages"]
    lines = [
        "# Blood Probe package results", "",
        f"**{report['passed']:,} tests passed across {len(rows)} packages.**", "",
        f"Blood source revision `{report['revision']}`",
        "", f"Compiler `{report['compiler']}`",
        "", f"Platform `{report['platform']}`", "",
        "Counts include the package tests and generated probes. Every package passed "
        "`blood check`. Lint success allows advice. For log, the runner compares "
        "diagnostics and exit status with its pre-test baseline.", "",
        "| Package | Tests passed | Lint |", "|---|---:|---|",
    ]
    for row in sorted(rows, key=lambda item: item["package"]):
        lines.append(f"| {row['package']} | {row['passed']} | {row['lint']} |")
    return "\n".join(lines) + "\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("log", type=Path)
    cli.add_argument("--revision", required=True, help="Full Blood source commit at run time")
    cli.add_argument("--platform", required=True, help="Runner OS and architecture")
    cli.add_argument("--out", type=Path, required=True, help="New report directory")
    args = cli.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.revision):
        cli.error("Expected a full lowercase Git SHA")
    try:
        report = parse(args.log.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
    report.update(revision=args.revision, platform=args.platform)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (args.out / "README.md").write_text(markdown(report), encoding="utf-8")


if __name__ == "__main__":
    main()
