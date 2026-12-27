"""Draft Markdown issue reports from matrix.json comparison results.

Reads one or more matrix.json files made by raw/matrix.py and prints a
short issue draft for each package with a lost pass or fewer tests. Each
draft gives compiler versions, source revision, platform, test counts and
statuses only. It contains no raw logs. This tool does not post anything.
Standard library only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from matrix_report import change

SHA = re.compile(r"[0-9a-f]{40}")
RISK = {"lost pass", "fewer tests"}


class ReportError(ValueError):
    pass


def validate_result(result, label):
    if not isinstance(result, dict):
        raise ReportError(f"{label}: package results must be JSON objects")
    status = result.get("status")
    if status not in ("pass", "error", "load error", "timeout", "invalid summary"):
        raise ReportError(f"{label}: unknown result status")
    passed = result.get("passed")
    if status == "pass":
        if type(passed) is not int or passed <= 0:
            raise ReportError(f"{label}: passing result needs a positive test count")
    elif passed is not None and (isinstance(passed, bool) or not isinstance(passed, int)
                                 or passed < 0):
        raise ReportError(f"{label}: test count must be a nonnegative integer")
    if "picked" in result:
        counts = [result.get(key) for key in ("passed", "failed", "skipped", "refused", "picked")]
        if any(type(n) is not int or n < 0 for n in counts) or sum(counts[:-1]) != counts[-1]:
            raise ReportError(f"{label}: inconsistent partial test counts")


def validate(data, label):
    if not isinstance(data, dict):
        raise ReportError(f"{label}: matrix report must be a JSON object")
    if data.get("project", "blood") not in ("blood", "blood-browser") or data.get("std") not in ("checkout", "bundled"):
        raise ReportError(f"{label}: unknown project or standard library mode")
    revision = data.get("revision")
    if not isinstance(revision, str) or not SHA.fullmatch(revision):
        raise ReportError(f"{label}: revision must be a full 40-character lowercase hex SHA")
    platform = data.get("platform")
    if not isinstance(platform, str) or not platform.strip():
        raise ReportError(f"{label}: platform must be a non-empty string")
    tools = data.get("tools")
    if not isinstance(tools, list) or len(tools) != 2 or not all(
            isinstance(tool, dict) and isinstance(tool.get("version"), str)
            and tool["version"].strip() for tool in tools):
        raise ReportError(f"{label}: tools must list baseline and candidate compiler versions")
    packages = data.get("packages")
    if not isinstance(packages, list) or not packages:
        raise ReportError(f"{label}: packages must be a non-empty list")
    seen = set()
    for row in packages:
        name = row.get("package") if isinstance(row, dict) else None
        if not isinstance(name, str) or not re.fullmatch("[a-z][a-z0-9_]*", name) or name in seen:
            raise ReportError(f"{label}: invalid or duplicate package name")
        seen.add(name)
        validate_result(row.get("baseline"), f"{label}: {name} baseline")
        validate_result(row.get("candidate"), f"{label}: {name} candidate")
    return data


def load(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ReportError(f"{path}: cannot read report: {exc}") from None
    return validate(data, str(path))


def label_for(path, used):
    path = Path(path)
    base = path.parent.name if path.name == "matrix.json" else path.name
    base = base or path.name or "report"
    label, number = base, 2
    while label in used:
        label = f"{base} ({number})"
        number += 1
    used.add(label)
    return label


def escape(text):
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def result_line(result):
    status = result["status"]
    passed = result.get("passed")
    if status == "pass":
        return f"pass, {passed} passing tests"
    if "picked" in result:
        return (f"{status}, {passed}/{result['picked']} passed, {result['failed']} failed, "
                f"{result['skipped']} skipped, {result['refused']} refused")
    if isinstance(passed, int) and not isinstance(passed, bool):
        return f"{status}, {passed} passing tests"
    return f"{status}, no passing test count"


def draft(report, row, label):
    kind = change(row)
    a, b = (tool["version"] for tool in report["tools"])
    base, cand = row["baseline"], row["candidate"]
    if kind == "lost pass":
        summary = (f"`{row['package']}` passed on the baseline compiler ({base['passed']} tests) "
                   f"but the candidate result is `{cand['status']}`.")
    else:
        summary = (f"`{row['package']}` has fewer passing tests on the candidate: "
                   f"{cand['passed']} vs {base['passed']} on the baseline.")
    lines = [f"## {escape(row['package'])} — {kind}", "", summary, "",
             f"- Package: `{escape(row['package'])}`",
             f"- Change: {kind}",
             f"- Baseline compiler: {escape(a)}",
             f"- Candidate compiler: {escape(b)}",
             f"- Source revision: `{report['revision']}`",
             f"- Platform: {escape(report['platform'])}",
             f"- Project: {escape(report.get('project', 'blood'))}",
             f"- Standard library: {escape(report.get('std', 'bundled'))}",
             f"- Baseline result: {result_line(base)}",
             f"- Candidate result: {result_line(cand)}",
             f"- Matrix report: {escape(label)}", ""]
    options = "--checkout-std " if report["std"] == "checkout" else ""
    if report.get("project") == "blood-browser":
        options += "--project blood-browser "
    lines.extend(["Set SRC to the prepared source above, OLD and NEW to the two compiler paths, "
                  "and OUT to a fresh output directory. Run from the Blood Probe root.", "",
                  "```sh", 'python3 raw/matrix.py "$SRC" "$OLD" "$NEW" '
                  f'--revision {report["revision"]} {options}--package {row["package"]} --out "$OUT"',
                  "```", ""])
    return lines


def render(reports):
    lines = ["# Blood issue drafts", "",
             "One draft per package with a lost pass or fewer tests. "
             "Review before sharing. This command omits raw logs and posts nothing.", ""]
    count = 0
    for label, data in reports:
        for row in data["packages"]:
            if change(row) in RISK:
                lines.extend(draft(data, row, label))
                count += 1
    if not count:
        lines.extend(["No previously passing package failed or ran fewer tests. "
                      "Packages failing on both compilers require separate review.", ""])
    return "\n".join(lines).rstrip("\n") + "\n", count


def verify_fix(before, after):
    """Check the same package selection and compiler binaries on two source revisions."""
    for key in ("platform", "std", "local_xml_revision"):
        if before.get(key) != after.get(key):
            raise ReportError(f"Cannot compare different {key} values")
    if before.get("project", "blood") != after.get("project", "blood"):
        raise ReportError("Cannot compare different projects")
    for old, new in zip(before["tools"], after["tools"]):
        digest = old.get("sha256")
        if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest) or new.get("sha256") != digest:
            raise ReportError("Expected the same compiler hashes in the same order")
    patched = {row["package"]: row for row in after["packages"]}
    if set(patched) != {row["package"] for row in before["packages"]}:
        raise ReportError("Package selections differ")
    if not any(change(row) in RISK for row in before["packages"]):
        raise ReportError("No lost passes or reduced test counts to verify")
    lines = ["# Blood fix verification", "",
             f"Original `{before['revision']}`", "", f"Follow-up `{after['revision']}`", "",
             f"{escape(before['platform'])} with the {before['std']} standard library. "
             "Both runs used the same compiler binaries in the same order.", "",
             "| Package | Original baseline | Original candidate | Follow-up baseline | Follow-up candidate | Result |",
             "|---|---:|---:|---:|---:|---|"]
    failures = 0
    for row in before["packages"]:
        name = row["package"]
        runs = [item[side] for item in (row, patched[name]) for side in ("baseline", "candidate")]
        floor = max((run["passed"] for run in runs[:2] if run["status"] == "pass"), default=1)
        ok = all(run["status"] == "pass" and run["passed"] >= floor for run in runs[2:])
        ok = ok and runs[3].get("passed", 0) >= runs[2].get("passed", 0)
        failures += int(not ok)
        cells = [str(run["passed"]) if run["status"] == "pass" else result_line(run) for run in runs]
        verdict = ("restored" if change(row) in RISK else "pass") if ok else "review"
        lines.append("| " + " | ".join([name, *cells, verdict]) + " |")
    lines.extend(["", "A number alone means all selected tests passed. Matching counts cannot establish test identity."])
    return "\n".join(lines) + "\n", failures


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    cli.add_argument("reports", nargs="+", type=Path, metavar="matrix.json",
                     help="Explicit matrix.json comparison reports")
    cli.add_argument("--out", type=Path, help="Also write the Markdown drafts to this file")
    cli.add_argument("--verify-fix", type=Path, help="Compare one original matrix with a follow-up matrix")
    args = cli.parse_args(argv)
    if args.verify_fix and len(args.reports) != 1:
        cli.error("--verify-fix needs one original report")
    inputs = args.reports + ([args.verify_fix] if args.verify_fix else [])
    if args.out and args.out.resolve() in {p.resolve() for p in inputs}:
        sys.stderr.write("Output cannot replace an input report\n")
        return 2
    reports, used = [], set()
    for path in args.reports:
        try:
            data = load(path)
        except ReportError as exc:
            sys.stderr.write(f"{exc}\n")
            return 2
        reports.append((label_for(path, used), data))
    try:
        text, count = (verify_fix(reports[0][1], load(args.verify_fix))
                       if args.verify_fix else render(reports))
    except ReportError as exc:
        sys.stderr.write(f"{exc}\n")
        return 2
    code = 1 if count else 0
    if args.out is not None:
        try:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("w", encoding="utf-8", newline="\n") as output:
                output.write(text)
        except OSError as exc:
            sys.stderr.write(f"Cannot write drafts: {exc}\n")
            code = 2
    sys.stdout.write(text)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
