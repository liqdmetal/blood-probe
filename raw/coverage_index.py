"""Build an offline Markdown coverage index from explicit matrix.json snapshots.

Reads one or more matrix.json files made by matrix.py and prints package pass
coverage per project, compiler, standard library mode and source revision.
Each snapshot stays separate. Coverage counts fully passing packages. Test
counts appear as recorded in one snapshot and are never added across snapshots.
This tool reads JSON only: no compiler, no network, no test run.
Standard library only.
"""
import argparse
import sys
from pathlib import Path

from triage import ReportError, escape, label_for, load

REPORTS = Path(__file__).resolve().parents[1] / "reports"


def cell(result):
    status = result["status"]
    passed = result.get("passed")
    if status == "pass":
        return f"pass ({passed})"
    if "picked" in result:
        return f"{status} ({passed}/{result['picked']})"
    if isinstance(passed, int) and not isinstance(passed, bool):
        return f"{status} ({passed})"
    return status


def snapshot_section(label, data):
    rows = data["packages"]
    total = len(rows)
    baseline = sum(1 for row in rows if row["baseline"]["status"] == "pass")
    candidate = sum(1 for row in rows if row["candidate"]["status"] == "pass")
    old, new = (tool["version"] for tool in data["tools"])
    lines = [f"### {escape(label)} · `{data['revision']}` · {escape(data['platform'])} · "
             f"{data['std']} standard library", "",
             f"- Baseline compiler: {escape(old)}", f"- Candidate compiler: {escape(new)}",
             f"- Package coverage: baseline {baseline}/{total} packages · "
             f"candidate {candidate}/{total} packages", "",
             "| Package | Baseline | Candidate |",
             "|---|---:|---:|"]
    for row in rows:
        lines.append(f"| {row['package']} | {cell(row['baseline'])} | {cell(row['candidate'])} |")
    lines.append("")
    return lines


def render(snapshots):
    lines = ["# Blood package coverage index", "",
             "Coverage counts fully passing packages within each snapshot. "
             "Parentheses show passing tests or, for partial results, passes over selected tests. "
             "Snapshots overlap and should be read separately.", ""]
    groups, order = {}, []
    for label, data in snapshots:
        project = data.get("project", "blood")
        if project not in groups:
            groups[project] = []
            order.append(project)
        groups[project].append((label, data))
    for project in order:
        lines.extend([f"## {project}", ""])
        for label, data in groups[project]:
            lines.extend(snapshot_section(label, data))
    return "\n".join(lines).rstrip("\n") + "\n"


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    cli.add_argument("snapshots", nargs="*", type=Path, metavar="matrix.json",
                     help="Explicit matrix.json snapshots, in display order")
    cli.add_argument("--out", type=Path, help="Also write the Markdown index to this file")
    cli.add_argument("--published", action="store_true", help="Index all matrix files under reports/round*")
    args = cli.parse_args(argv)
    if args.published and args.snapshots:
        cli.error("Choose --published or explicit matrix paths")
    if args.published:
        args.snapshots = sorted(REPORTS.glob("round*/**/matrix.json"))
    if not args.snapshots:
        cli.error("No matrix snapshots selected")
    if args.out and args.out.resolve() in {path.resolve() for path in args.snapshots}:
        sys.stderr.write("Index output cannot replace a snapshot\n")
        return 2
    snapshots, used = [], set()
    for path in args.snapshots:
        try:
            data = load(path)
        except ReportError as exc:
            sys.stderr.write(f"{exc}\n")
            return 2
        label = label_for(path, used)
        if args.published:
            label = f"[{label}]({path.relative_to(REPORTS).as_posix()})"
        snapshots.append((label, data))
    text = render(snapshots)
    if args.out is not None:
        try:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("w", encoding="utf-8", newline="\n") as output:
                output.write(text)
        except OSError as exc:
            sys.stderr.write(f"Cannot write index: {exc}\n")
            return 2
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
