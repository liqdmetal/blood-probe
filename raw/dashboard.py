"""Build the public dashboard from reviewed, versioned reports."""
import argparse
import json
from pathlib import Path

from history import complete, load
from matrix_report import change
from performance import medians
from native_bench import measurements
from triage import validate

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
OUTPUT = ROOT / "docs/index.html"


def read(name):
    return json.loads((REPORTS / name).read_text(encoding="utf-8"))


def versions(data):
    return [tool["version"].split()[1] for tool in data["tools"]]


def build_data():
    suite = read("round32/results.json")
    if sum(pkg["passed"] for pkg in suite["packages"]) != suite["passed"]:
        raise ValueError("Integrated suite totals disagree")
    matrices = []
    for folder, title in [("round33", "Blood · bundled library"),
                          ("round35", "Blood Browser · isolated packages"),
                          ("round41/gate41", "Blood · checkout library")]:
        data = read(folder + "/matrix.json")
        validate(data, folder)
        rows = []
        for row in data["packages"]:
            cells = [row[key]["passed"] if row[key]["status"] == "pass"
                     else row[key]["status"] for key in ("baseline", "candidate")]
            rows.append([row["package"], *cells, change(row)])
        rows.sort(key=lambda r: (r[3] == "same count", r[0]))
        matrices.append(dict(title=title, folder=folder, versions=versions(data), rows=rows,
                             revision=data["revision"][:7], platform=data["platform"]))
    snapshots = []
    for number in (34, 37):
        data = load(REPORTS / f"round{number}/performance.json")
        rows = []
        for row in data["packages"]:
            if not complete(row):
                raise ValueError(f"Incomplete samples in round {number}")
            rows.append(dict(name=row["package"], tests=row["baseline"][0]["passed"],
                             runs=len(row["baseline"]), wall=medians(row, "wall_ms"),
                             rss=[v / 1024 for v in medians(row, "peak_kib")]))
        snapshots.append(dict(number=number, versions=versions(data), rows=rows,
                              platform=data["platform"], revision=data["revision"][:7]))
    bench = read("round40/msgpack.json")
    rows = measurements({"ok": bench["tests"]["status"] == "pass",
                         "benchmarks": bench["benchmarks"]}, 15)
    native = []
    for row in rows:
        stats = row["stats"]
        native.append([row["name"].removeprefix("msgpack.bench_").removesuffix("_medium"),
                       round(stats["median_ns_per_iter"] / 1000, 2),
                       round(stats["p95_ns_per_iter"] / 1000, 2), stats["allocs_per_iter"]])
    community = []
    for row in read("round41/pilots.json")["components"]:
        if not row["ok"]:
            raise ValueError("Review community pilot failure before publishing")
        community.append([row["project"].split("/")[-1], row["component"],
                          f"{row['result']['passed']}/{row['expected']}"])
    version = read("round41/ecosystem.json")["projects"]["context-dot-dev/blood-browser"]["release"].lstrip("v")
    result = (REPORTS / "round41/browser.txt").read_text(encoding="utf-8").strip()
    if f"'version': '{version}'" not in result or not result.endswith("PASS Books & pens: 42"):
        raise ValueError("Check the browser fixture before updating the dashboard")
    community.append(["Blood Browser " + version, "MCP order form", "1/1"])
    return dict(total=suite["passed"], packages=len(suite["packages"]), native=native, community=community,
                compiler=suite["compiler"].split()[1],
                matrices=matrices, snapshots=snapshots)


def build():
    template = Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")
    payload = json.dumps(build_data(), ensure_ascii=True, separators=(",", ":"))
    return template.replace("/* REPORTS */", payload.replace("<", r"\u003c"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    if cli.parse_args().check:
        if OUTPUT.read_text(encoding="utf-8") != build():
            raise SystemExit("Run python3 raw/dashboard.py and commit docs/index.html")
    else:
        OUTPUT.write_bytes(build().encode("utf-8"))
