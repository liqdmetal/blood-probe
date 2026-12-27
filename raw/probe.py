"""Blood Probe developer tools. Run a command with --help for details."""
import argparse
import json
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

COMMANDS = {"bisect": "isolate.py", "bench": "native_bench.py", "check": "community.py",
            "releases": "release_check.py", "triage": "triage.py"}


def diagnose(project, compiler):
    root = project.resolve()
    issues = []
    report = dict(platform=f"{platform.system()}-{platform.machine()}",
                  project=root.name, issues=issues)
    manifests = [name for name in ("workspace.blood", "package.blood") if (root / name).is_file()]
    report["manifests"] = manifests
    if not manifests:
        issues.append("Select a project directory containing workspace.blood or package.blood.")
    for name in manifests:
        try:
            source = (root / name).read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            issues.append(f"Check read access and UTF-8 encoding for {name}.")
            continue
        source = re.sub(r"//[^\n]*", "", source)
        if not re.search(r"\b" + Path(name).stem.capitalize() + r"\s*\{", source):
            issues.append(f"Check the declaration in {name}.")
        if name == "workspace.blood":
            pin = re.search(r'\btoolchain\s*:\s*"v?(\d+\.\d+\.\d+)"', source)
            if pin:
                report["toolchain"] = pin[1]
    binary = shutil.which(compiler)
    if not binary:
        issues.append("Install Blood or pass --blood with the path to an executable.")
    else:
        try:
            with tempfile.TemporaryDirectory() as tmp:
                output = subprocess.check_output([str(Path(binary).resolve()), "--version"],
                                                 text=True, cwd=tmp, timeout=10,
                                                 stderr=subprocess.DEVNULL)
            version = re.match(r"blood\s+(\d+\.\d+\.\d+)\b", output.strip())
            if not version:
                issues.append("Unexpected version output. Check that --blood points to the Blood compiler.")
            else:
                report["compiler"] = version[1]
                if report.get("toolchain", version[1]) != version[1]:
                    issues.append(f"Workspace requests {report['toolchain']}. Select that version with --blood.")
        except (OSError, subprocess.SubprocessError, UnicodeError):
            issues.append("Cannot run blood --version. Check permissions and the compiler installation.")
    report["ok"] = not issues
    return report


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in COMMANDS:
        script = Path(__file__).with_name(COMMANDS[argv[0]])
        return subprocess.call([sys.executable, script, *argv[1:]])
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("command", choices=["doctor", *COMMANDS])
    cli.add_argument("project", nargs="?", type=Path, default=Path("."))
    cli.add_argument("--blood", default="blood")
    cli.add_argument("--json", action="store_true")
    cli.add_argument("--deep", action="store_true", help="Inspect members and toolchain settings")
    args = cli.parse_args(argv)
    if args.deep:
        import doctor
        flags = ["--json"] if args.json else []
        return doctor.main([str(args.project), "--blood", shutil.which(args.blood) or args.blood, *flags])
    report = diagnose(args.project, args.blood)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("Blood Doctor", report["platform"], report.get("compiler", "unknown version"))
        print(report["project"], ", ".join(report["manifests"]) or "no manifests")
        for issue in report["issues"]:
            print("-", issue)
        if report["ok"]:
            print("PASS compiler and manifest checks")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
