"""Build an offline performance history in Markdown from explicit snapshots.

Reads one or more performance.json files made by performance.py, groups
them by platform, source revision and standard library mode, and prints
median tables. Snapshots never mix across groups. A package entry with
missing, failed or mismatched samples is rejected and listed instead of
used. This tool reads JSON only: no compiler, no network, no test run.
Standard library only.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

from performance import comparable, measurement

SHA = re.compile(r"[0-9a-f]{40}")
STD_MODES = ("checkout", "bundled")


class SnapshotError(ValueError):
    pass


def validate(data, label):
    if not isinstance(data, dict):
        raise SnapshotError(f"{label}: snapshot must be a JSON object")
    revision = data.get("revision")
    if not isinstance(revision, str) or not SHA.fullmatch(revision):
        raise SnapshotError(f"{label}: revision must be a full 40-character lowercase hex SHA")
    platform = data.get("platform")
    if not isinstance(platform, str) or not platform.strip():
        raise SnapshotError(f"{label}: platform must be a non-empty string")
    std = data.get("std")
    if std not in STD_MODES:
        raise SnapshotError(f"{label}: std must be one of {', '.join(STD_MODES)}")
    tools = data.get("tools")
    if not isinstance(tools, list) or len(tools) != 2 or not all(
            isinstance(tool, dict) and isinstance(tool.get("version"), str)
            and tool["version"].strip() for tool in tools):
        raise SnapshotError(f"{label}: tools must list baseline and candidate compiler versions")
    packages = data.get("packages")
    if not isinstance(packages, list) or not packages:
        raise SnapshotError(f"{label}: packages must be a non-empty list")
    seen = set()
    for row in packages:
        name = row.get("package") if isinstance(row, dict) else None
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise SnapshotError(f"{label}: package names must be unique non-empty strings")
        seen.add(name)
    return data


def load(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SnapshotError(f"{path}: cannot read snapshot: {exc}") from None
    return validate(data, str(path))


def complete(row):
    for side in ("baseline", "candidate"):
        if not isinstance(row.get(side), list):
            return False
        for sample in row[side]:
            if (not isinstance(sample, dict) or type(sample.get("passed")) is not int
                    or sample["passed"] <= 0):
                return False
    try:
        if not comparable(row):
            return False
    except (KeyError, TypeError):
        return False
    for label in ("baseline", "candidate"):
        for run in row[label]:
            for key in ("wall_ms", "peak_kib"):
                value = run.get(key)
                if (isinstance(value, bool) or not isinstance(value, (int, float))
                        or not math.isfinite(value) or value <= 0):
                    return False
    return True


def label_for(path, used):
    path = Path(path)
    base = path.parent.name if path.name == "performance.json" else path.name
    base = base or path.name or "snapshot"
    label, number = base, 2
    while label in used:
        label = f"{base} ({number})"
        number += 1
    used.add(label)
    return label


def escape(text):
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def render(snapshots):
    groups, order = {}, []
    for label, data in snapshots:
        key = (data["platform"], data["revision"], data["std"])
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append((label, data))
    lines = ["# Blood performance history", "",
             "Snapshots are grouped by platform, source revision and standard library mode. "
             "Snapshots in different groups are never compared. "
             "Values are medians of the recorded samples. Changes compare B against A within each row. "
             "Host load and CPU allocation can vary between snapshots. "
             "Positive change means more time or memory. "
             "Incomplete samples are rejected.", ""]
    rejected = []
    for platform, revision, std in order:
        lines.extend([f"## {escape(platform)} · `{revision}` · {std} standard library", ""])
        members = groups[(platform, revision, std)]
        for label, data in members:
            a, b = (tool["version"] for tool in data["tools"])
            lines.append(f"- **{escape(label)}** — A: {escape(a)}; B: {escape(b)}")
        lines.append("")
        names = []
        for _, data in members:
            for row in data["packages"]:
                if row["package"] not in names:
                    names.append(row["package"])
        for name in names:
            rows = []
            for label, data in members:
                row = next((r for r in data["packages"] if r["package"] == name), None)
                if row is None:
                    continue
                if not complete(row):
                    rejected.append((label, name))
                    continue
                rows.append((label, row))
            if not rows:
                continue
            lines.extend([f"### {escape(name)}", "",
                          "| Snapshot | Tests | Runs each | A ms | B ms | Change | A MiB | B MiB | Change |",
                          "|---|---:|---:|---:|---:|---:|---:|---:|---:|"])
            for label, row in rows:
                lines.append(f"| {escape(label)} | {row['baseline'][0]['passed']} | "
                             f"{len(row['baseline'])} | {measurement(row, 'wall_ms', 1)} | "
                             f"{measurement(row, 'peak_kib', 1024)} |")
            lines.append("")
    text = "\n".join(lines).rstrip("\n") + "\n"
    if rejected:
        text += ("\n## Rejected samples\n\n"
                 "These package entries have incomplete, failed or mismatched samples "
                 "and are left out of the tables.\n\n")
        for label, name in rejected:
            text += f"- {escape(label)} · {escape(name)}\n"
    return text, rejected


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    cli.add_argument("snapshots", nargs="+", type=Path, metavar="performance.json",
                     help="Explicit performance.json snapshot files, in display order")
    cli.add_argument("--out", type=Path, help="Also write the Markdown history to this file")
    args = cli.parse_args(argv)
    if args.out and args.out.resolve() in {path.resolve() for path in args.snapshots}:
        sys.stderr.write("History output cannot replace a snapshot\n")
        return 2
    snapshots, used = [], set()
    for path in args.snapshots:
        try:
            data = load(path)
        except SnapshotError as exc:
            sys.stderr.write(f"{exc}\n")
            return 2
        snapshots.append((label_for(path, used), data))
    text, rejected = render(snapshots)
    code = 1 if rejected else 0
    if args.out is not None:
        try:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("w", encoding="utf-8", newline="\n") as output:
                output.write(text)
        except OSError as exc:
            sys.stderr.write(f"Cannot write history: {exc}\n")
            code = 1
    sys.stdout.write(text)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
