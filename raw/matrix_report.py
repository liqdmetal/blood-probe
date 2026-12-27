"""Summarize complete two-toolchain runs without combining dissimilar test sets."""
import json
from pathlib import Path
import sys


def change(row):
    a, b = row["baseline"], row["candidate"]
    if b["status"] != "pass":
        return "lost pass" if a["status"] == "pass" else "unresolved"
    if a["status"] != "pass":
        return "new pass"
    if b["passed"] < a["passed"]:
        return "fewer tests"
    return "more tests" if b["passed"] > a["passed"] else "same count"


def needs_review(rows):
    return any(change(row) in {"lost pass", "unresolved", "fewer tests"} for row in rows)


def cell(result):
    return str(result["passed"]) if result["status"] == "pass" else result["status"]


def markdown(data):
    rows = data["packages"]
    if not rows or len({r["package"] for r in rows}) != len(rows):
        raise ValueError("Empty or duplicate package list")
    library = "the checkout standard library" if data.get("std") == "checkout" else "each compiler's bundled standard library"
    title = "Blood Browser package comparison" if data.get("project") == "blood-browser" else "Blood toolchain comparison"
    lines = [f"# {title}", "",
             f"Source `{data['revision']}` on {data['platform']}.", "",
             f"Each package runs in isolation against {library}. "
             "Numbers count passing tests in fully passing packages only. "
             "A change in count calls for inspection because test identities can differ.", ""]
    if "local_xml_revision" in data:
        lines.extend([f"HTML uses a local copy of XML at `{data['local_xml_revision']}` "
                      "in the temporary workspace. This tests selected packages only.", ""])
    for key, tool in zip(("baseline", "candidate"), data["tools"]):
        passed = [row[key]["passed"] for row in rows if row[key]["status"] == "pass"]
        lines.append(f"- **{key.title()}** · {tool['version']} · {len(passed)}/{len(rows)} "
                     f"packages · {sum(passed):,} passing tests")
    lines.extend(["", "| Package | Baseline | Candidate | Result |", "|---|---:|---:|---|"])
    for row in sorted(rows, key=lambda r: (change(r) == "same count", r["package"])):
        lines.append(f"| {row['package']} | {cell(row['baseline'])} | "
                     f"{cell(row['candidate'])} | {change(row)} |")
    lines.extend(["", "[Machine-readable results and compiler hashes](matrix.json)"])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    path = Path(sys.argv[1])
    print(markdown(json.loads(path.read_text(encoding="utf-8"))), end="")
