"""Locate a passing-to-failing transition or recovery in trusted Blood package history."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from matrix import DEPS, PACKAGES, run


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True,
                                   stderr=subprocess.PIPE, timeout=60).strip()


def history(repo, start, end):
    first, last = [git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
                   for ref in (start, end)]
    chain = git(repo, "rev-list", "--first-parent", "--reverse", first + ".." + last).splitlines()
    if not chain or git(repo, "rev-parse", chain[0] + "^1") != first:
        raise ValueError("Start must precede end on its first-parent history")
    return [first, *chain]


def export(repo, revision, name, root, checkout_std):
    paths = ["pkg/" + pkg for pkg in [name] + DEPS.get(name, [])]
    if checkout_std:
        paths.append("std")
    archive = root / "source.zip"
    git(repo, "archive", "--format=zip", "--output=" + str(archive), revision, *paths)
    with zipfile.ZipFile(archive) as z:
        z.extractall(root)


def classify(result, expected, recovery):
    if result["status"] == "pass" and result["passed"] == expected:
        return recovery
    if (result["status"] == "error" and result.get("picked") == expected
            and (result.get("failed") or result.get("refused"))):
        return not recovery
    raise ValueError("Indeterminate result or changed test selection. Inspect the last probe.")


def find_transition(revisions, probe):
    left, right = 0, len(revisions) - 1
    if right < 1 or probe(revisions[left]) or not probe(revisions[right]):
        raise ValueError("Endpoints do not bracket the requested transition")
    while right - left > 1:
        mid = (left + right) // 2
        if probe(revisions[mid]):
            right = mid
        else:
            left = mid
    return revisions[right]


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("repo", type=Path)
    cli.add_argument("start")
    cli.add_argument("end")
    cli.add_argument("--package", choices=PACKAGES, required=True)
    cli.add_argument("--tests", type=int, required=True, help="Expected selected test count")
    cli.add_argument("--blood", type=Path, required=True)
    cli.add_argument("--timeout", type=int, default=180)
    cli.add_argument("--checkout-std", action="store_true")
    cli.add_argument("--recovery", action="store_true", help="Find the first pass after a failure")
    cli.add_argument("--run", action="store_true", help="Execute trusted package tests from history")
    args = cli.parse_args(argv)
    if not args.run or args.tests < 1 or args.timeout < 1:
        cli.error("Use --run for trusted source and supply positive test count and timeout")
    report = dict(package=args.package, expected=args.tests, probes=[],
                  direction="recovery" if args.recovery else "regression",
                  std="checkout" if args.checkout_std else "bundled")
    try:
        revisions = history(args.repo, args.start, args.end)
        report.update(start=revisions[0], end=revisions[-1], revisions=len(revisions))
        binary = args.blood.resolve(strict=True)
        env = dict(os.environ, BLOOD_NO_VERDICT_CACHE="1")
        env.pop("BLOOD_DB", None)
        env.pop("BLOOD_STD_STORE", None)
        if args.checkout_std:
            env["BLOOD_STD_STORE"] = "0"
        report["compiler"] = subprocess.check_output([binary, "--version"], env=env,
                                                      text=True, timeout=args.timeout).strip()

        def probe(revision):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                export(args.repo, revision, args.package, root, args.checkout_std)
                row = run(binary, root, args.package, env, root / "test.log", args.timeout)
                report["probes"].append(dict(revision=revision, **row))
                return classify(row, args.tests, args.recovery)

        report["transition"] = find_transition(revisions, probe)
    except (ValueError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        report["error"] = str(exc)
        print(json.dumps(report, indent=2))
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
