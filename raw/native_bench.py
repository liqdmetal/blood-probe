"""Test and benchmark MessagePack from a trusted Blood Git revision."""
import argparse
import json
import math
import os
import platform
import subprocess
import tempfile
from pathlib import Path

from isolate import export, git
from matrix import stage, verdict

CASES = ("doc_decode", "doc_get", "doc_iter", "dom_decode", "stream_decode",
         "stream_encode", "validate")


def measurements(data, samples):
    if data.get("ok") is not True:
        raise ValueError("Blood benchmark failed")
    results = {}
    for row in data["benchmarks"]:
        name = row["name"]
        stats = row["stats"]
        if name in results or stats["samples"] != samples or len(row["batch_ns"]) != samples:
            raise ValueError("Duplicate benchmark or incomplete samples")
        values = [stats[k] for k in ("median_ns_per_iter", "p95_ns_per_iter")]
        if not all(type(n) in (int, float) and math.isfinite(n) and n > 0 for n in values):
            raise ValueError("Invalid timing")
        results[name] = row
    if set(results) != {f"msgpack.bench_{case}_medium" for case in CASES}:
        raise ValueError("Expected the seven medium MessagePack benchmarks")
    return list(results.values())


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("repo", type=Path)
    cli.add_argument("revision")
    cli.add_argument("--blood", required=True, type=Path)
    cli.add_argument("--run", action="store_true")
    cli.add_argument("--samples", type=int, default=15)
    args = cli.parse_args()
    if not args.run or args.samples < 5:
        cli.error("Use --run for trusted sources and at least five samples")
    binary = args.blood.resolve(strict=True)
    revision = git(args.repo, "rev-parse", "--verify", "--end-of-options", args.revision + "^{commit}")
    env = dict(os.environ, BLOOD_NO_VERDICT_CACHE="1")
    for key in ("BLOOD_STD_STORE", "BLOOD_DB"):
        env.pop(key, None)
    with tempfile.TemporaryDirectory() as src, tempfile.TemporaryDirectory() as work:
        export(args.repo, revision, "msgpack", Path(src), False)
        stage(Path(src), "msgpack", Path(work))
        def execute(*params):
            return subprocess.run([binary, *params], cwd=work, env=env, text=True,
                                  stdout=subprocess.PIPE, timeout=300, check=True).stdout
        compiler = execute("--version").strip()
        tests = verdict(0, execute("test", "pkg/msgpack"))
        if tests["status"] != "pass":
            cli.error("Package tests did not pass cleanly")
        params = ["bench", "--samples", str(args.samples), "--min-ms", "100",
                  "--warmup-ms", "100", "--json", "pkg/msgpack"]
        rows = measurements(json.loads(execute(*params)), args.samples)
        print(json.dumps(dict(compiler=compiler, revision=revision, tests=tests,
                              platform=f"{platform.system()}-{platform.machine()}",
                              command=params, benchmarks=rows), indent=2))


if __name__ == "__main__":
    main()
