import contextlib
import io
import json
import os
import shutil
import stat
import sys
import tempfile
import time
import unittest
from pathlib import Path

import doctor

FAKE = r'''
import json, os, sys, time
here = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(here, "compiler.json"), encoding="utf-8"))
log = os.path.join(here, "calls.log")
with open(log, "a", encoding="utf-8") as handle:
    handle.write(" ".join(sys.argv[1:]) + "\n")
spec = cfg.get("version", {})
time.sleep(spec.get("sleep", 0))
sys.stdout.write(spec.get("text", ""))
sys.stdout.flush()
sys.exit(spec.get("code", 0))
'''


def make_compiler(root, text="blood 0.0.24\n", code=0, sleep=0):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    fake = root / "fake.py"
    fake.write_text(FAKE, encoding="utf-8")
    (root / "compiler.json").write_text(
        json.dumps({"version": {"text": text, "code": code, "sleep": sleep}}),
        encoding="utf-8")
    if os.name == "nt":
        shim = root / "blood.cmd"
        shim.write_bytes(f'@echo off\r\n"{sys.executable}" "{fake}" %*\r\n'.encode())
    else:
        shim = root / "blood"
        shim.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{fake}" "$@"\n')
        shim.chmod(shim.stat().st_mode | stat.S_IXUSR)
    return shim


def run_cli(*args, env=None):
    old = os.environ.copy()
    if env is not None:
        for key in ("BLOOD_TOOLCHAIN",):
            os.environ.pop(key, None)
        os.environ.update(env)
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = doctor.main([str(arg) for arg in args])
    finally:
        os.environ.clear()
        os.environ.update(old)
    return code, out.getvalue(), err.getvalue()


class DoctorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.project = self.tmp / "project"
        self.project.mkdir()

    def write(self, relative, text):
        path = self.project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def report(self, blood=None, project=None, *extra, env=None):
        blood = blood or make_compiler(self.tmp / "compiler")
        code, text, err = run_cli(project or self.project, "--blood", blood, "--json", *extra, env=env)
        return code, json.loads(text), err

    def check(self, data, cid):
        rows = [row for row in data["checks"] if row["id"] == cid]
        self.assertEqual(len(rows), 1, [row["id"] for row in data["checks"]])
        return rows[0]

    def healthy_workspace(self, pin="0.0.24"):
        workspace = 'Workspace {\n    members: ["app", "pkg/*", "."]\n'
        if pin is not None:
            workspace += f'    toolchain: "{pin}"\n'
        workspace += "}\n"
        self.write("workspace.blood", workspace)
        self.write("package.blood", 'Package { name: "rootapp" }\n')
        self.write("app/package.blood", 'Package {\n    name: "app"\n    entry: "app.main"\n}\n')
        self.write("pkg/liba/package.blood", 'Package { name: "liba", caps: [] }\n')

    def test_healthy_workspace_passes(self):
        self.healthy_workspace()
        code, data, err = self.report()
        self.assertEqual(code, 0, err + json.dumps(data))
        self.assertTrue(data["ok"])
        self.assertEqual(data["tool"], "blood-doctor")
        self.assertEqual(data["version"], "0.0.24")
        self.assertEqual(data["summary"], {"pass": len(data["checks"]), "warn": 0, "fail": 0})
        self.assertEqual(self.check(data, "toolchain")["status"], "pass")
        self.assertEqual(self.check(data, "manifests.members")["status"], "pass")
        self.assertEqual(data["advice"], [])
        paths = [row["path"] for row in data["manifests"]]
        self.assertEqual(paths, ["workspace.blood", "package.blood",
                                 "app/package.blood", "pkg/liba/package.blood"])
        self.assertEqual([row["kind"] for row in data["manifests"]],
                         ["workspace", "package", "package", "package"])
        self.assertEqual(data["manifests"][2]["name"], "app")
        self.assertEqual(data["manifests"][3]["name"], "liba")

    def test_only_version_is_run_and_project_is_untouched(self):
        self.healthy_workspace()
        before = sorted((p.relative_to(self.project).as_posix(), p.read_bytes())
                        for p in self.project.rglob("*") if p.is_file())
        blood = make_compiler(self.tmp / "compiler")
        code, data, _ = self.report(blood)
        self.assertEqual(code, 0)
        after = sorted((p.relative_to(self.project).as_posix(), p.read_bytes())
                       for p in self.project.rglob("*") if p.is_file())
        self.assertEqual(before, after)
        calls = (Path(blood).parent / "calls.log").read_text(encoding="utf-8")
        self.assertEqual(calls, "--version\n")

    def test_toolchain_mismatch_is_actionable(self):
        self.healthy_workspace(pin="0.0.24")
        blood = make_compiler(self.tmp / "compiler", text="blood 0.0.23\n")
        code, data, err = self.report(blood)
        self.assertEqual(code, 1, err)
        self.assertFalse(data["ok"])
        row = self.check(data, "toolchain")
        self.assertEqual(row["status"], "fail")
        self.assertIn("0.0.24", row["detail"])
        self.assertIn("0.0.23", row["detail"])
        self.assertIn("blood toolchain install 0.0.24", row["advice"])
        self.assertIn("BLOOD_TOOLCHAIN=local", row["advice"])
        self.assertIn(row["advice"], data["advice"])

    def test_package_only_project_without_pin_warns(self):
        self.write("package.blood", 'Package { name: "solo", version: "1.2.3" }\n')
        code, data, err = self.report()
        self.assertEqual(code, 0, err + json.dumps(data))
        self.assertTrue(data["ok"])
        row = self.check(data, "toolchain")
        self.assertEqual(row["status"], "warn")
        self.assertIn("blood toolchain use", row["advice"])
        self.assertEqual(data["summary"]["warn"], 1)
        self.assertEqual(data["manifests"][0]["name"], "solo")

    def test_package_pin_used_without_workspace(self):
        self.write("package.blood",
                   'Package {\n    name: "solo"\n    toolchain: "0.0.24"\n}\n')
        code, data, _ = self.report()
        self.assertEqual(code, 0)
        row = self.check(data, "toolchain")
        self.assertEqual(row["status"], "pass")
        self.assertIn("package.blood", row["detail"])

    def test_package_pin_ignored_in_workspace(self):
        self.write("workspace.blood", 'Workspace { members: ["."] }\n')
        self.write("package.blood",
                   'Package { name: "root", toolchain: "0.0.24" }\n')
        code, data, err = self.report()
        self.assertEqual(code, 0, err + json.dumps(data))
        self.assertEqual(self.check(data, "toolchain.package")["status"], "warn")
        self.assertEqual(self.check(data, "toolchain")["status"], "warn")
        self.assertTrue(data["ok"])
        self.assertEqual(data["summary"]["fail"], 0)

    def test_bad_pin_format_fails(self):
        self.healthy_workspace(pin="v0.0.24")
        code, data, _ = self.report()
        self.assertEqual(code, 1)
        row = self.check(data, "toolchain")
        self.assertEqual(row["status"], "fail")
        self.assertIn("without a leading v", row["advice"])

    def test_toolchain_env_override_is_reported(self):
        self.healthy_workspace(pin="0.0.24")
        code, data, _ = self.report(env={"BLOOD_TOOLCHAIN": "local"})
        self.assertEqual(code, 0)
        self.assertEqual(self.check(data, "toolchain.env")["status"], "warn")
        code, data, _ = self.report(env={"BLOOD_TOOLCHAIN": "0.0.23"})
        self.assertEqual(code, 0)
        self.assertEqual(self.check(data, "toolchain.env")["status"], "warn")
        code, data, _ = self.report(env={"BLOOD_TOOLCHAIN": "0.0.24"})
        self.assertEqual(code, 0)
        self.assertEqual(self.check(data, "toolchain.env")["status"], "pass")

    def test_compiler_failures(self):
        self.healthy_workspace()
        code, data, _ = self.report(self.tmp / "missing-blood")
        self.assertEqual(code, 1)
        self.assertEqual(self.check(data, "compiler")["status"], "fail")
        self.assertIn("--blood", self.check(data, "compiler")["advice"])
        self.assertIsNone(data["version"])

        code, data, _ = self.report(make_compiler(self.tmp / "c1", text="boom\n", code=3))
        self.assertEqual(code, 1)
        self.assertIn("exited with code 3", self.check(data, "compiler")["detail"])

        code, data, _ = self.report(make_compiler(self.tmp / "c2", text="no version here\n"))
        self.assertEqual(code, 1)
        self.assertEqual(self.check(data, "compiler")["status"], "fail")
        self.assertIn("Cannot read a Blood version", self.check(data, "compiler")["detail"])

        code, data, _ = self.report(self.tmp)
        self.assertEqual(code, 1)
        self.assertIn("not a file", self.check(data, "compiler")["detail"])

    def test_compiler_timeout(self):
        self.healthy_workspace()
        blood = make_compiler(self.tmp / "slow", sleep=5)
        start = time.monotonic()
        code, data, _ = self.report(blood, None, "--timeout", "1")
        self.assertLess(time.monotonic() - start, 4)
        self.assertEqual(code, 1)
        row = self.check(data, "compiler")
        self.assertEqual(row["status"], "fail")
        self.assertIn("did not finish within 1 s", row["detail"])
        self.assertEqual(data["timeout"], 1)

    def test_missing_project_and_manifest(self):
        code, data, _ = self.report(self.tmp / "compiler" / "blood.cmd", self.tmp / "absent")
        self.assertEqual(code, 1)
        self.assertEqual(self.check(data, "project")["status"], "fail")
        self.assertEqual(data["manifests"], [])

        code, data, _ = self.report(None, self.project)
        self.assertEqual(code, 1)
        row = self.check(data, "manifests")
        self.assertEqual(row["status"], "fail")
        self.assertIn("No workspace.blood or package.blood", row["detail"])
        self.assertIn("blood new", row["advice"])

        file_path = self.tmp / "plain.txt"
        file_path.write_text("x", encoding="utf-8")
        code, data, _ = self.report(None, file_path)
        self.assertEqual(code, 1)
        self.assertIn("not a folder", self.check(data, "project")["detail"])

    def test_workspace_member_problems(self):
        self.write("workspace.blood",
                   'Workspace { members: ["app", "missing", "pkg/*", "tools", "../outside"] }\n')
        self.write("app/package.blood", 'Package { name: "app" }\n')
        self.write("pkg/empty/.keep", "")
        self.write("tools/.keep", "")
        code, data, _ = self.report()
        self.assertEqual(code, 1)
        row = self.check(data, "manifests.members")
        self.assertEqual(row["status"], "fail")
        self.assertIn("missing", row["detail"])
        self.assertIn("matched no packages", row["detail"])
        self.assertIn("no package.blood", row["detail"])
        self.assertIn("member folder has no package.blood: 'tools'", row["detail"])
        self.assertIn("relative", row["detail"])

    def test_member_glob_matches_packages(self):
        self.write("workspace.blood", 'Workspace { members: ["pkg/**"] }\n')
        self.write("pkg/one/package.blood", 'Package { name: "one" }\n')
        self.write("pkg/nested/two/package.blood", 'Package { name: "two" }\n')
        code, data, err = self.report()
        self.assertEqual(code, 0, err + json.dumps(data))
        names = [row["name"] for row in data["manifests"] if row["kind"] == "package"]
        self.assertEqual(names, ["two", "one"])

    def test_bad_manifests(self):
        cases = [
            ("workspace.blood", "Workspace { }\n", "manifest.workspace", "members is required"),
            ("workspace.blood", "Workspace { members: [] }\n", "manifest.workspace", "at least one"),
            ("workspace.blood", 'Workspace { members: ["."]\n', "manifest.workspace", "unbalanced"),
            ("workspace.blood", 'Workspace { members: ["." ] }\n', "manifest.package", None),
        ]
        for name, text, cid, needle in cases[:3]:
            shutil.rmtree(self.project)
            self.project.mkdir()
            self.write(name, text)
            code, data, _ = self.report()
            self.assertEqual(code, 1, text)
            row = self.check(data, cid)
            self.assertEqual(row["status"], "fail")
            self.assertIn(needle, row["detail"])
            self.assertTrue(row["advice"])

        for text, needle in (
                ('Package { }\n', "name is required"),
                ('Package { name: "1bad" }\n', "invalid package name"),
                ('Package { name: "ok"\n', "unbalanced"),
                ('Package { name: "ok" ', "unbalanced"),
                ('Package { name: "ok\\" }\n', "unterminated string"),
                ("Workspace { members: ['.'] }\n", "missing Package"),
        ):
            shutil.rmtree(self.project)
            self.project.mkdir()
            self.write("package.blood", text)
            code, data, _ = self.report()
            self.assertEqual(code, 1, text)
            row = self.check(data, "manifest.package")
            self.assertEqual(row["status"], "fail")
            self.assertIn(needle, row["detail"], text)
            self.assertTrue(row["advice"])

    def test_bad_member_package_is_reported(self):
        self.write("workspace.blood", 'Workspace { members: ["app"] }\n')
        self.write("app/package.blood", 'Package { name: "app"\n')
        code, data, _ = self.report()
        self.assertEqual(code, 1)
        row = self.check(data, "manifests.members")
        self.assertIn("app/package.blood", row["detail"])
        self.assertIn("unbalanced", row["detail"])

    def test_invalid_utf8_and_large_manifest(self):
        self.project.joinpath("package.blood").write_bytes(b'Package { name: "\xff" }\n')
        code, data, _ = self.report()
        self.assertEqual(code, 1)
        self.assertIn("not valid UTF-8", self.check(data, "manifest.package")["detail"])

        shutil.rmtree(self.project)
        self.project.mkdir()
        self.write("package.blood", "Package { name: \"big\" }\n" + "// x\n" * 400_000)
        code, data, _ = self.report()
        self.assertEqual(code, 1)
        self.assertIn("larger than", self.check(data, "manifest.package")["detail"])

    def test_comments_and_nested_fields(self):
        self.write("workspace.blood",
                   '/// doc comment with Package { broken\n'
                   'Workspace {\n'
                   '    members: ["pkg/*"] // inline comment\n'
                   '    grants: [Grant { via: ["liba", "x"], caps: [.Fs] }]\n'
                   '    toolchain: "0.0.24" // pin\n'
                   '}\n')
        self.write("pkg/liba/package.blood",
                   'Package {\n'
                   '    name: "liba"\n'
                   '    deps: [Dep { name: "other", source: .Blood }]\n'
                   '    test_caps: []\n'
                   '}\n')
        code, data, err = self.report()
        self.assertEqual(code, 0, err + json.dumps(data))
        self.assertEqual(self.check(data, "toolchain")["status"], "pass")
        self.assertEqual(data["manifests"][0]["members"], ["pkg/*"])
        self.assertEqual(data["manifests"][1]["name"], "liba")

    def test_text_output(self):
        self.healthy_workspace(pin="0.0.24")
        blood = make_compiler(self.tmp / "compiler")
        code, text, err = run_cli(self.project, "--blood", blood)
        self.assertEqual(code, 0, err)
        self.assertIn("Blood Doctor", text)
        self.assertIn("[PASS] compiler:", text)
        self.assertIn("[PASS] toolchain:", text)
        self.assertIn("Result: ok", text)

        code, text, _ = run_cli(self.project, "--blood", make_compiler(self.tmp / "old", "blood 0.0.23\n"))
        self.assertEqual(code, 1)
        self.assertIn("[FAIL] toolchain:", text)
        self.assertIn("Advice:", text)
        self.assertIn("problems found", text)

    def test_bad_timeout_is_usage_error(self):
        blood = make_compiler(self.tmp / "compiler")
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as raised:
            doctor.main([str(self.project), "--blood", str(blood), "--timeout", "0"])
        self.assertEqual(raised.exception.code, 2)

    def test_native_fixture_manifest_parses(self):
        upstream = Path(__file__).resolve().parent / "native"
        code, data, err = self.report(make_compiler(self.tmp / "c", "blood 0.0.23\n"), upstream,
                                      "--timeout", "10")
        self.assertEqual(code, 0, err + json.dumps(data))
        self.assertEqual(self.check(data, "compiler")["status"], "pass")
        self.assertEqual(self.check(data, "manifests.members")["status"], "pass",
                         self.check(data, "manifests.members")["detail"])
        workspace = data["manifests"][0]
        self.assertEqual(workspace["kind"], "workspace")
        self.assertIn("pkg/**", workspace["members"])


if __name__ == "__main__":
    unittest.main()
