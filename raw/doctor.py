"""Read-only Blood Doctor for one project folder.

Checks the Blood compiler binary with a timeout, reads workspace or package
manifests, and compares the toolchain pin with the installed version. It runs
only `<blood> --version`, reads text files, and never runs project code or
writes files. Standard library only.
"""
import argparse
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

MANIFEST_LIMIT = 1_000_000
NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*(\.[A-Za-z_][A-Za-z0-9_-]*)*")
VERSION = re.compile(r"\d+\.\d+\.\d+")
BLOOD_VERSION = re.compile(r"^blood\s+v?(\d+\.\d+\.\d+)\b", re.I)


class ManifestError(ValueError):
    pass


def check(cid, status, detail, advice=None):
    row = {"id": cid, "status": status, "detail": detail}
    if advice:
        row["advice"] = advice
    return row


def first_line(text):
    for line in (text or "").splitlines():
        if line.strip():
            return line.strip()
    return ""


def tail(text, limit=5, chars=500):
    lines = [line for line in (text or "").splitlines() if line.strip()]
    return "\n".join(lines[-limit:])[:chars]


def strip_comments(text):
    out, i, n = [], 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == '"':
                    j += 1
                    break
                j += 1
            else:
                raise ManifestError("unterminated string literal")
            out.append(text[i:j])
            i = j
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def check_braces(text):
    depth, i, n = 0, 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            i += 1
            while i < n:
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == '"':
                    i += 1
                    break
                i += 1
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                raise ManifestError("unexpected '}'")
        i += 1
    if depth != 0:
        raise ManifestError("unbalanced braces")


def extract_block(text, keyword):
    match = re.search(r"\b" + keyword + r"\s*\{", text)
    if not match:
        return None
    start, depth, i, n = match.end() - 1, 0, match.end() - 1, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            i += 1
            while i < n:
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == '"':
                    i += 1
                    break
                i += 1
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1:i]
        i += 1
    raise ManifestError("unbalanced braces")


def top_level(text):
    """Return block text with nested { ... } groups blanked out."""
    out, depth, i, n = [], 0, 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == '"':
                    j += 1
                    break
                j += 1
            out.append(text[i:j] if depth == 0 else " ")
            i = j
        elif ch == "{":
            depth += 1
            out.append(" ")
            i += 1
        elif ch == "}":
            depth -= 1
            out.append(" ")
            i += 1
        else:
            out.append(ch if depth == 0 else " ")
            i += 1
    return "".join(out)


def strings_in(text):
    return re.findall(r'"((?:[^"\\]|\\.)*)"', text)


def string_field(text, key):
    match = re.search(r"\b" + key + r"\s*:\s*\"((?:[^\"\\]|\\.)*)\"", text)
    if not match:
        return None
    return match.group(1).replace('\\"', '"').replace("\\\\", "\\")


def parse_workspace(text):
    inner = extract_block(text, "Workspace")
    if inner is None:
        raise ManifestError("missing Workspace { ... } block")
    top = top_level(inner)
    match = re.search(r"\bmembers\s*:\s*\[([^\]]*)\]", top)
    if not match:
        raise ManifestError("members is required")
    members = strings_in(match.group(1))
    if not members:
        raise ManifestError("members must list at least one path")
    toolchain = string_field(top, "toolchain")
    return {"kind": "workspace", "members": members, "toolchain": toolchain}


def parse_package(text):
    inner = extract_block(text, "Package")
    if inner is None:
        raise ManifestError("missing Package { ... } block")
    top = top_level(inner)
    name = string_field(top, "name")
    if name is None or not name:
        raise ManifestError("name is required")
    if len(name) > 128 or not NAME.fullmatch(name):
        raise ManifestError(f"invalid package name: {name!r}")
    toolchain = string_field(top, "toolchain")
    return {"kind": "package", "name": name, "toolchain": toolchain}


def read_manifest(path, relative):
    try:
        with path.open("rb") as stream:
            raw = stream.read(MANIFEST_LIMIT + 1)
    except OSError as exc:
        raise ManifestError(f"cannot read {relative}: {exc}") from None
    if len(raw) > MANIFEST_LIMIT:
        raise ManifestError(f"{relative} is larger than {MANIFEST_LIMIT} bytes")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ManifestError(f"{relative} is not valid UTF-8: {exc}") from None
    try:
        stripped = strip_comments(text)
        check_braces(stripped)
    except ManifestError as exc:
        raise ManifestError(f"{relative}: {exc}") from None
    if path.name == "workspace.blood":
        return parse_workspace(stripped)
    return parse_package(stripped)


def expand_member(root, pattern):
    parts = Path(pattern).parts
    if (not pattern or pattern.startswith(("/", "\\")) or "\\" in pattern
            or re.match(r"^[A-Za-z]:", pattern) or ".." in parts):
        raise ManifestError(f"member path must be relative and stay in the project: {pattern!r}")
    if "*" in pattern:
        try:
            found = sorted(p for p in root.glob(pattern)
                           if p.is_dir() and (p / "package.blood").is_file())
        except (ValueError, OSError) as exc:
            raise ManifestError(f"bad member pattern {pattern!r}: {exc}") from None
        if not found:
            raise ManifestError(f"member pattern matched no packages: {pattern!r}")
        return found
    candidate = root / pattern
    if not candidate.exists():
        raise ManifestError(f"member folder not found: {pattern!r}")
    if not candidate.is_dir():
        raise ManifestError(f"member is not a folder: {pattern!r}")
    if not (candidate / "package.blood").is_file():
        raise ManifestError(f"member folder has no package.blood: {pattern!r}")
    return [candidate]


def relative_label(root, path):
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def inspect_manifests(root, checks, manifests):
    workspace_path = root / "workspace.blood"
    package_path = root / "package.blood"
    workspace = package = None
    if not workspace_path.is_file() and not package_path.is_file():
        checks.append(check(
            "manifests", "fail",
            f"No workspace.blood or package.blood in {root}",
            "Add a manifest with `blood new <path>` or create package.blood with a Package { name: ... } block."))
        return None, None, set()
    if workspace_path.is_file():
        try:
            workspace = read_manifest(workspace_path, "workspace.blood")
        except ManifestError as exc:
            checks.append(check("manifest.workspace", "fail", str(exc),
                                "Fix workspace.blood: it needs a Workspace { members: [...] } block with balanced braces."))
        else:
            manifests.append({"path": "workspace.blood", "kind": "workspace",
                              "members": workspace["members"],
                              "toolchain": workspace["toolchain"]})
    if package_path.is_file():
        try:
            package = read_manifest(package_path, "package.blood")
        except ManifestError as exc:
            checks.append(check("manifest.package", "fail", str(exc),
                                "Fix package.blood: it needs a Package { name: ... } block with a valid name."))
        else:
            manifests.append({"path": "package.blood", "kind": "package",
                              "name": package["name"],
                              "toolchain": package["toolchain"]})
    seen = {relative_label(root, p) for p in (workspace_path, package_path) if p.is_file()}
    if workspace is not None:
        problems = []
        for pattern in workspace["members"]:
            try:
                folders = expand_member(root, pattern)
            except ManifestError as exc:
                problems.append(str(exc))
                continue
            for folder in folders:
                manifest = folder / "package.blood"
                label = relative_label(root, manifest)
                if label in seen:
                    continue
                seen.add(label)
                if not manifest.is_file():
                    problems.append(f"member {relative_label(root, folder) or '.'} has no package.blood")
                    continue
                try:
                    info = read_manifest(manifest, label)
                except ManifestError as exc:
                    problems.append(str(exc))
                    continue
                manifests.append({"path": label, "kind": "package", "name": info["name"],
                                  "toolchain": info["toolchain"]})
        if problems:
            checks.append(check(
                "manifests.members", "fail", "; ".join(problems),
                "Create the missing package.blood files, fix the member patterns in workspace.blood, or remove unused members."))
        else:
            checks.append(check(
                "manifests.members", "pass",
                f"All {len(workspace['members'])} workspace member patterns resolve to packages"))
    if workspace is None and package is None:
        return workspace, package, seen
    if not any(row["status"] == "fail" for row in checks):
        found = [m["path"] for m in manifests]
        checks.append(check("manifests", "pass", "Manifests found: " + ", ".join(found)))
    return workspace, package, seen


def check_project(root, checks):
    if not root.exists():
        checks.append(check("project", "fail", f"Project folder not found: {root}",
                            "Check the PROJECT argument or clone the project first."))
        return False
    if not root.is_dir():
        checks.append(check("project", "fail", f"Project path is not a folder: {root}",
                            "Pass the project folder, not a file."))
        return False
    checks.append(check("project", "pass", f"Project folder found: {root}"))
    return True


def kill_tree(proc):
    if os.name == "nt":
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        except (OSError, subprocess.SubprocessError):
            pass
    else:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except OSError:
            pass
    try:
        proc.kill()
    except OSError:
        pass


def run_version(binary, timeout, cwd):
    extra = {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)} \
        if os.name == "nt" else {"start_new_session": True}
    proc = subprocess.Popen([str(binary), "--version"], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, errors="replace", cwd=cwd, **extra)
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        kill_tree(proc)
        try:
            proc.communicate(timeout=5)
        except (subprocess.TimeoutExpired, OSError):
            pass
        raise
    return proc.returncode, stdout, stderr


def probe_compiler(binary, timeout):
    if not binary.exists():
        return None, check("compiler", "fail", f"Blood compiler not found: {binary}",
                           "Pass the compiler path with --blood or install Blood and put it on PATH.")
    if not binary.is_file():
        return None, check("compiler", "fail", f"Blood compiler path is not a file: {binary}",
                           "Pass the path of the blood binary or launcher script.")
    try:
        with tempfile.TemporaryDirectory() as cwd:
            returncode, stdout, stderr = run_version(binary.resolve(), timeout, cwd)
    except subprocess.TimeoutExpired:
        return None, check("compiler", "fail",
                           f"`{binary} --version` did not finish within {timeout} s",
                           "Check that the compiler starts from a shell, or raise --timeout.")
    except OSError as exc:
        return None, check("compiler", "fail", f"Cannot run `{binary} --version`: {exc}",
                           "Check the file permissions and that the binary matches this platform.")
    if returncode != 0:
        detail = tail(stderr) or tail(stdout)
        return None, check("compiler", "fail",
                           f"`{binary} --version` exited with code {returncode}: {detail}",
                           "Fix the compiler installation; the binary must print its version and exit 0.")
    line = first_line(stdout) or first_line(stderr)
    match = BLOOD_VERSION.search(line)
    if not match:
        return None, check("compiler", "fail",
                           f"Cannot read a Blood version from `{binary} --version`: {line or 'empty output'}",
                           "Run `<compiler> --version` by hand and make sure it prints a version like `blood 0.0.24`.")
    version = match.group(1)
    return version, check("compiler", "pass",
                          f"Installed compiler reports Blood {version} ({binary})")


def check_toolchain(version, workspace, package, checks, env):
    pin = None
    source = None
    if workspace is not None:
        pin = workspace.get("toolchain")
        source = "workspace.blood"
        if package is not None and package.get("toolchain"):
            checks.append(check(
                "toolchain.package", "warn",
                f"package.blood pins toolchain {package['toolchain']} but workspace.blood exists",
                "Move the pin to workspace.blood and remove it from package.blood; Blood ignores the package pin in a workspace."))
    elif package is not None:
        pin = package.get("toolchain")
        source = "package.blood"
    if workspace is None and package is None:
        return
    override = env.get("BLOOD_TOOLCHAIN")
    if pin is None:
        checks.append(check(
            "toolchain", "warn", "No toolchain pin found in workspace.blood or package.blood",
            "Pin a compiler for reproducible builds: run `blood toolchain use X.Y.Z` in the project root."))
        return
    if not isinstance(pin, str) or not VERSION.fullmatch(pin):
        checks.append(check(
            "toolchain", "fail", f"{source} has an invalid toolchain pin: {pin!r}",
            "Write the pin as X.Y.Z without a leading v, for example toolchain: \"0.0.24\"."))
        return
    if version is None:
        checks.append(check(
            "toolchain", "warn", f"{source} pins Blood {pin} but the installed version is unknown",
            "Fix the compiler check first, then confirm the pin matches the compiler you use."))
        return
    if version != pin:
        checks.append(check(
            "toolchain", "fail",
            f"{source} pins Blood {pin} but the compiler reports {version}",
            f"Install or switch to the pinned compiler: `blood toolchain install {pin}`, "
            f"`blood toolchain use {pin}`, or run with BLOOD_TOOLCHAIN=local to ignore the pin."))
        return
    checks.append(check("toolchain", "pass", f"{source} pin {pin} matches the installed compiler"))
    if override is not None:
        if override == pin:
            checks.append(check("toolchain.env", "pass", f"BLOOD_TOOLCHAIN={override} selects the pinned version"))
        elif override == "local":
            checks.append(check(
                "toolchain.env", "warn", "BLOOD_TOOLCHAIN=local ignores the toolchain pin",
                "Unset BLOOD_TOOLCHAIN if you want Blood to use the workspace pin."))
        else:
            checks.append(check(
                "toolchain.env", "warn",
                f"BLOOD_TOOLCHAIN={override} overrides the pinned version {pin}",
                "Unset BLOOD_TOOLCHAIN or set it to the pinned version."))


def diagnose(project, blood, timeout=10, env=None):
    """Return the doctor report dict for one project and compiler path."""
    if env is None:
        env = os.environ
    project = Path(project)
    blood = Path(blood)
    checks, manifests = [], []
    ok_project = check_project(project, checks)
    version, compiler_check = probe_compiler(blood, timeout)
    checks.append(compiler_check)
    workspace = package = None
    if ok_project:
        workspace, package, _ = inspect_manifests(project, checks, manifests)
        check_toolchain(version, workspace, package, checks, env)
    summary = {name: sum(1 for row in checks if row["status"] == name)
               for name in ("pass", "warn", "fail")}
    advice = []
    for row in checks:
        if row.get("advice") and row["advice"] not in advice:
            advice.append(row["advice"])
    return {
        "tool": "blood-doctor",
        "ok": summary["fail"] == 0,
        "project": str(project),
        "blood": str(blood),
        "version": version,
        "timeout": timeout,
        "checks": checks,
        "manifests": manifests,
        "summary": summary,
        "advice": advice,
    }


def render(report):
    lines = ["Blood Doctor", f"Project: {report['project']}",
             f"Compiler: {report['blood']}",
             f"Version: {report['version'] or 'unknown'}", ""]
    for row in report["checks"]:
        lines.append(f"[{row['status'].upper()}] {row['id']}: {row['detail']}")
    if report["advice"]:
        lines.extend(["", "Advice:"])
        lines.extend(f"- {item}" for item in report["advice"])
    lines.extend(["", f"Result: {'ok' if report['ok'] else 'problems found'} "
                      f"({report['summary']['fail']} fail, {report['summary']['warn']} warn)"])
    return "\n".join(lines) + "\n"


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    cli.add_argument("project", type=Path, help="Blood project folder to inspect")
    cli.add_argument("--blood", required=True, type=Path, help="Path to the Blood compiler binary")
    cli.add_argument("--timeout", type=int, default=10,
                     help="Seconds allowed for `<blood> --version` (default 10)")
    cli.add_argument("--json", action="store_true", help="Print the report as JSON")
    args = cli.parse_args(argv)
    if args.timeout < 1:
        cli.error("Timeout must be a positive integer")
    report = diagnose(args.project, args.blood, args.timeout)
    if args.json:
        sys.stdout.write(json.dumps(report, indent=2) + "\n")
    else:
        sys.stdout.write(render(report))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
