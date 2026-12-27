"""Test reviewed, isolated community components from local Git archives."""
import argparse
import json
import os
import platform
import subprocess
import tempfile
import zipfile
from pathlib import Path

from isolate import git
from matrix import verdict

PILOTS = [
    ("bikinmotion/bloodmotion", "02ad551d276540b3244350610199d12f21780ee2",
     "kilat.geom", ["geom/geom.blood"], 2),
    ("guizmaii-opensource/blood-aws", "e5f2ad37a220b52be5961a78a44206978089747a",
     "aws.jmespath", ["aws/jmespath.blood", "aws/jmespath_tests.blood"], 11),
    ("joe307bad/blood", "1bbaa6f7c53b054c1f65882162256351fa332a46",
     "distribution", ["distribution/reference.blood"], 3),
]


def exercise(repo, compiler, spec, env):
    project, revision, name, files, expected = spec
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        archive = root / "files.zip"
        git(repo, "archive", "--format=zip", "--output=" + str(archive), revision, *files)
        package = root / "pkg" / name.split(".")[-1]
        package.mkdir(parents=True)
        (root / "workspace.blood").write_text('Workspace { members: ["pkg/**"] }\n')
        (package / "package.blood").write_text(f'Package {{ name: "{name}", caps: [] }}\n')
        with zipfile.ZipFile(archive) as z:
            for path in files:
                (package / Path(path).name).write_bytes(z.read(path))
        try:
            result = subprocess.run([compiler, "test", package.relative_to(root)], cwd=root,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    timeout=180, env=env, text=True, errors="replace")
            row = verdict(result.returncode, result.stdout)
        except subprocess.TimeoutExpired:
            row = {"status": "timeout"}
        return dict(project=project, revision=revision, component=name, expected=expected,
                    files=files, result=row, ok=row == {"status": "pass", "passed": expected})


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("bloodmotion", type=Path)
    cli.add_argument("blood_aws", type=Path)
    cli.add_argument("--distribution", type=Path, help="Local joe307bad/blood checkout")
    cli.add_argument("--blood", type=Path, required=True)
    cli.add_argument("--run", action="store_true")
    args = cli.parse_args()
    if not args.run:
        cli.error("Use --run to execute the pinned project tests")
    binary = args.blood.resolve(strict=True)
    env = dict(os.environ, BLOOD_NO_VERDICT_CACHE="1")
    for key in ("BLOOD_DB", "BLOOD_STD_STORE"):
        env.pop(key, None)
    version = subprocess.check_output([binary, "--version"], text=True, timeout=10, env=env).strip()
    repos = [args.bloodmotion, args.blood_aws]
    if args.distribution:
        repos.append(args.distribution)
    rows = [exercise(repo, binary, spec, env) for repo, spec in zip(repos, PILOTS)]
    print(json.dumps(dict(compiler=version, platform=f"{platform.system()}-{platform.machine()}",
                          components=rows), indent=2))
    return int(not all(r["ok"] for r in rows))


if __name__ == "__main__":
    raise SystemExit(main())
