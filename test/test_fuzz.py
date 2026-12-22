"""Checks for the project-owned fuzz gate; odin-fuzz remains a CLI dependency."""

import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


PROJECT = Path(__file__).resolve().parents[1]
DRIVER = runpy.run_path(str(PROJECT / "tool" / "fuzz.py"))


class LocalFuzzerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "tool").mkdir()
        for name in ("local-fuzz", "fuzz-tools", "odin-fuzz.lock.json", "odin-path"):
            shutil.copyfile(PROJECT / "tool" / name, self.root / "tool" / name)
        self.source = self.root / "local source"
        (self.source / "tool").mkdir(parents=True)
        (self.source / "src").mkdir()
        (self.source / "src/main.odin").write_text("package main\n")
        (self.source / "VERSION").write_text("fixture")
        (self.source / "tool/odin_fuzz.py").write_text("")
        compiler = runpy.run_path(str(PROJECT / "tool/odin-path"))
        (self.source / "toolchain.lock.json").write_text(json.dumps({"odin": {
            "commit": compiler["REV"], "sha256": compiler["SOURCE"], "llvm_major": "23"}}))
        (self.source / "odin-fuzz").write_text(
            'import os, pathlib, sys\n'
            'root = pathlib.Path(__file__).parent\n'
            'print(os.environ["ODIN_FUZZ_SCANNER_CACHE"], sys.argv[1:])\n'
            'print(sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()))\n')

    def invoke(self, *args, success=True):
        result = subprocess.run([sys.executable, "-IB", "tool/local-fuzz", str(self.source), *args],
                                cwd=self.root, env={"HOME": str(self.root)}, text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        if not success:
            self.assertIn("Local odin-fuzz unavailable", result.stderr)
            self.assertFalse(result.stdout)
        return result

    def test_local_snapshot_selection_and_cache_identity(self):
        (self.root / ".local").mkdir()
        (self.root / ".local/deps.json").write_text('{"odin-fuzz": "local source"}')
        first = self.invoke("odin-fuzz", "--version")
        self.assertIn("local-scanner/" + first.stderr.split("sha256=")[1].strip(), first.stdout)
        self.assertIn("['--version']", first.stdout)
        (self.source / "src/.private").mkdir()
        (self.source / "src/.private/skip.odin").write_text("not public")
        (self.source / "tool/extra.py").write_text("not runtime")
        self.assertEqual(first.stdout, self.invoke("odin-fuzz", "--version").stdout)
        (self.root / ".local/deps.json").write_text('{"odin-fuzz": "missing"}')
        self.invoke("odin-fuzz", success=False)
        args = ("--local", "odin-fuzz=missing", "--local", "odin-fuzz=.", "odin-fuzz", "--version")
        self.assertEqual(first.stdout, self.invoke(*args).stdout)
        (self.source / "src/new.odin").write_text("package main\n")
        added = self.invoke(*args)
        self.assertIn("src/new.odin", added.stdout)
        self.assertNotEqual(first.stderr.split("sha256=")[1], added.stderr.split("sha256=")[1])
        (self.source / "tool/odin_fuzz.py").write_text("# edited\n")
        self.assertNotEqual(added.stdout, self.invoke(*args).stdout)

    def test_invalid_overrides_never_run_a_command(self):
        local = ("--local", f"odin-fuzz={self.source}")
        self.invoke(*local, "make", "release-check", success=False)
        self.invoke("--local", "other=.", "odin-fuzz", success=False)
        self.invoke(*local, "odin-fuzz", "doctor", "--odin=/other", success=False)
        self.invoke("--local", "odin-fuzz=VERSION", "odin-fuzz", success=False)
        link = self.source / "src/linked.odin"
        link.symlink_to("main.odin")
        self.invoke(*local, "odin-fuzz", success=False)
        link.unlink()
        (self.source / "toolchain.lock.json").write_text('{"odin": {}}')
        self.invoke(*local, "odin-fuzz", success=False)

    def test_offline_audit_reads_the_live_payload_without_running_or_staging_it(self):
        for name in ("tool/check-deps", "tool/native", "tool/check-publication", "tool/native.lock.json",
                     "flake.nix", "flake.lock"):
            shutil.copyfile(PROJECT / name, self.root / name)
        (self.root / ".local").mkdir()
        config = self.root / ".local/deps.json"
        config.write_text('{"odin-fuzz":"local source"}')

        def audit(*options):
            result = subprocess.run([sys.executable, "-IB", "../tool/check-deps", "--offline", *options],
                                    cwd=self.source, env={"PATH": "", "HOME": str(self.root)},
                                    text=True, capture_output=True, check=True)
            return result.stdout.splitlines()[0]

        first = audit()
        self.assertTrue(first.startswith("Local odin-fuzz checkout"))
        self.assertIn(self.invoke("odin-fuzz").stderr.split("sha256=")[1].strip(), first)
        config.write_text('{"odin-fuzz":"missing"}')
        args = ("--local", "odin-fuzz=missing", "--local", "odin-fuzz=.")
        self.assertEqual(first, audit(*args))
        (self.source / "src/main.odin").write_text("package main // working edit\n")
        self.assertNotEqual(first, audit(*args))
        (self.source / "odin-fuzz").write_text('raise SystemExit("must not run")')
        audit(*args)
        self.assertTrue(audit("--published").startswith("Pinned Odin"))
        self.assertEqual(list((self.root / ".local").iterdir()), [config])


def application(name):
    return {"name": name, "path": "src", "status": "explored",
            "coverage_mode": "llvm_sancov", "executions": 2,
            "first_party_edges_hit": 3, "workspace_errors": 0, "finding_count": 0}


class FuzzGateTests(unittest.TestCase):
    def test_preparation_preserves_checks_with_per_invocation_compiler_flags(self):
        prepare = DRIVER["prepare"]
        with tempfile.TemporaryDirectory(dir=PROJECT / ".work") as temporary:
            root = Path(temporary)
            (root / "src").mkdir()
            (root / "src/main.odin").write_text("package src\n")
            (root / "test/fuzz").mkdir(parents=True)
            (root / "test/fuzz/example.json").write_text(json.dumps({"src/main.odin": "package src\n"}))
            for name in ("VERSION", "odin-fuzz.json"):
                (root / name).write_text("{}\n")
            with mock.patch.dict(prepare.__globals__, ROOT=root, WORK=root / "work", run=mock.Mock()) as namespace:
                prepare({"ODIN": "/locked/odin", "ODIN_FLAGS": "-thread-count:1"})
                command = namespace["run"].call_args.args
                self.assertEqual(command[:2], ("/locked/odin", "check"))
                self.assertIn("-thread-count:1", command)
                self.assertIn("-vet-uninitialized", command)
                self.assertIn("-strict-style", command)
                self.assertIn("-warnings-as-errors", command)

    def test_make_activates_fuzz_profile_after_lint(self):
        result = subprocess.run(
            [shutil.which("make"), "--no-print-directory", "-n", "fuzz",
             "PYTHON=inert-python", "REVISION=" + "a" * 40,
             "FUZZ_THREADS=1"],
            cwd=PROJECT, env=os.environ,
            text=True, capture_output=True, check=True)
        flags = os.environ.get("ODIN_FLAGS", "-thread-count:2")
        activation = f'./tool/dev --profile fuzz env ODIN_FLAGS="{flags}" inert-python tool/fuzz.py'
        self.assertIn(activation, result.stdout)
        self.assertIn("--thread-count 1", result.stdout)
        self.assertLess(result.stdout.index('/odin-lint" --root . src test'),
                        result.stdout.index(activation))

    def test_every_configured_launch_must_be_present_once(self):
        expected = [{"name": name, "path": "src"} for name in ("cli", "aliases")]
        summary = {"status": "ok", "finding_count": 0, "applications": [application("aliases"), application("cli")]}
        self.assertTrue(DRIVER["summary_complete"](summary, expected))
        for names in (("cli",), ("cli", "cli"), ("cli", "other"), ("cli", "aliases", "other")):
            with self.subTest(names=names):
                self.assertFalse(DRIVER["summary_complete"](
                    {"status": "ok", "finding_count": 0, "applications": [application(name) for name in names]}, expected))
        summary["applications"][0]["path"] = "other"
        self.assertFalse(DRIVER["summary_complete"](summary, expected))
        self.assertFalse(DRIVER["summary_complete"]({"status": "ok", "finding_count": 0, "applications": []}, []))

    def test_findings_or_incomplete_feedback_fail_the_gate(self):
        expected = [{"name": "cli", "path": "src"}]
        for field, value in (("status", "findings"), ("finding_count", 1)):
            summary = {"status": "ok", "finding_count": 0, "applications": [application("cli")]}
            summary[field] = value
            self.assertFalse(DRIVER["summary_complete"](summary, expected))
        for field, value in (("status", "build_failed"), ("coverage_mode", "asan"),
                             ("executions", 0), ("first_party_edges_hit", 0),
                             ("workspace_errors", 1), ("finding_count", 1)):
            with self.subTest(field=field, value=value):
                app = application("cli")
                app[field] = value
                self.assertFalse(DRIVER["summary_complete"]({"status": "ok", "finding_count": 0, "applications": [app]}, expected))
                del app[field]
                self.assertFalse(DRIVER["summary_complete"]({"status": "ok", "finding_count": 0, "applications": [app]}, expected))

    def test_invalid_budgets_fail_before_preparation(self):
        main = DRIVER["main"]
        for budget in ("0", "-1", "nan", "inf"):
            with self.subTest(budget=budget), \
                 mock.patch.object(sys, "argv", ["fuzz.py", "--budget", budget]), \
                 mock.patch.dict(main.__globals__, prepare=mock.Mock()) as namespace, \
                 mock.patch("sys.stderr"):
                with self.assertRaises(SystemExit) as caught:
                    main()
                self.assertEqual(caught.exception.code, 2)
                namespace["prepare"].assert_not_called()

    def test_invalid_thread_counts_fail_before_dependency_setup(self):
        main = DRIVER["main"]
        for value in ("0", "-1", "nan", "1.5"):
            with self.subTest(value=value), \
                 mock.patch.object(sys, "argv", ["fuzz.py", "--thread-count", value]), \
                 mock.patch.dict(main.__globals__, locked_setup=mock.Mock()) as namespace, \
                 mock.patch("sys.stderr"):
                with self.assertRaises(SystemExit) as caught:
                    main()
                self.assertEqual(caught.exception.code, 2)
                namespace["locked_setup"].assert_not_called()

    def test_verification_records_snapshot_and_process_outcome(self):
        main = DRIVER["main"]
        with tempfile.TemporaryDirectory(dir=PROJECT / ".work") as temporary:
            root = Path(temporary)
            target = root / "target"
            target.mkdir()
            (target / "VERSION").write_text("0.7.4\n", encoding="utf-8")
            (root / "VERSION").write_text("different live version\n", encoding="utf-8")
            expected = [{"name": "cli", "path": "src"}]
            (target / "odin-fuzz.json").write_text(json.dumps({"applications": expected}), encoding="utf-8")
            (root / "tool").mkdir()
            (root / "tool/odin-fuzz.lock.json").write_text("{}\n", encoding="utf-8")
            summary_path = root / "runs" / "runs" / "test" / "summary.json"
            app = application("cli")

            def execute(command, **kwargs):
                if "explore" in command:
                    self.assertEqual(command[:3], [sys.executable, "-SB", kwargs["env"]["ODIN_FUZZ"]])
                    self.assertEqual(command[command.index("--corpus-dir") + 1], str(root / ".local/fuzz/corpus"))
                    self.assertEqual(command[command.index("--thread-count") + 1], "1")
                    summary_path.parent.mkdir(parents=True, exist_ok=True)
                    summary_path.write_text(json.dumps({"status": "ok", "finding_count": 0, "applications": [app]}), encoding="utf-8")
                    return subprocess.CompletedProcess(command, process_exit)
                return subprocess.CompletedProcess(command, 0)

            for process_exit, finding in ((0, False), (1, False), (0, True)):
                with self.subTest(process_exit=process_exit, finding=finding):
                    if summary_path.exists():
                        summary_path.unlink()
                    app = application("cli")
                    if finding:
                        app["finding_count"] = 1
                    with mock.patch.object(sys, "argv", ["fuzz.py", "--thread-count", "1"]), \
                         mock.patch.object(sys, "platform", "darwin"), \
                         mock.patch.dict(main.__globals__, ROOT=root, WORK=root, CORPUS=root / ".local/fuzz/corpus",
                                         prepare=lambda _environment: target, run=mock.Mock(),
                                         locked_setup=lambda _required: {
                                             "ODIN": str(root / "tool/odin"),
                                             "ODIN_FUZZ": str(root / "tool" / "odin-fuzz")}), \
                         mock.patch("subprocess.run", side_effect=execute), \
                         mock.patch("subprocess.check_output", return_value="a" * 40 + "\n"), \
                         mock.patch("builtins.print"):
                        if finding:
                            with self.assertRaisesRegex(SystemExit, "Fuzz gate failed"):
                                main()
                        else:
                            self.assertEqual(main(), process_exit)
                    identity = json.loads(summary_path.with_name("verification.json").read_text())
                    self.assertEqual(identity["gate_passed"], process_exit == 0 and not finding)
                    self.assertEqual(identity["process_exit"], process_exit)
                    self.assertEqual(identity["thread_count"], 1)
                    self.assertEqual(identity["version"], "0.7.4")
                    self.assertEqual(identity["revision"], "a" * 40)
                    self.assertEqual(identity["target_sha256"]["VERSION"],
                                     hashlib.sha256((target / "VERSION").read_bytes()).hexdigest())


class LockedDependencyTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=PROJECT / ".work")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "source archive with spaces"
        (self.root / "tool").mkdir(parents=True)
        self.compiler = self.root / "compiler"
        self.setup = DRIVER["locked_setup"]
        self.launcher = runpy.run_path(str(PROJECT / "tool/native"))
        self.launcher["compiler_root"] = mock.Mock(return_value=self.compiler)
        injected = {name: "/ambient" for name in
                    ("PATH", "CC", "ODIN_FUZZ", "ODIN_FUZZ_SCANNER", "ODIN_FUZZ_EXTRA",
                     "ODIN_FUZZ_SCANNER_CACHE", "LLVM_SYMBOLIZER_PATH")}
        for patch in (mock.patch.dict(self.setup.__globals__, ROOT=self.root),
                      mock.patch.object(sys, "platform", "darwin"),
                      mock.patch("platform.machine", return_value="arm64"),
                      mock.patch("runpy.run_path", return_value=self.launcher),
                      mock.patch.dict(os.environ, {
                          **injected, "HOME": str(self.root), "PROJECT_ROOT": str(self.root),
                          "PROJECT_NATIVE_PROFILE": "odin", "PROJECT_NATIVE_ENVIRONMENT": str(self.compiler),
                          "ODIN": str(self.compiler / "odin"), "ODIN_ROOT": str(self.compiler),
                      }, clear=True)):
            patch.start()
            self.addCleanup(patch.stop)

    def test_prepare_only_revalidates_compiler_without_fuzzer_or_ambient_overrides(self):
        environment = self.setup(False)
        self.launcher["compiler_root"].assert_called_once_with(True)
        self.assertEqual(environment["ODIN"], str(self.compiler / "odin"))
        self.assertEqual(environment["ODIN_ROOT"], str(self.compiler))
        self.assertNotIn("/ambient", environment["PATH"])
        for name in ("ODIN_FUZZ", "ODIN_FUZZ_SCANNER", "ODIN_FUZZ_SCANNER_CACHE",
                     "ODIN_FUZZ_EXTRA", "CC", "LLVM_SYMBOLIZER_PATH"):
            self.assertNotIn(name, environment)

    def test_mismatched_profile_refuses_before_preparation(self):
        for name in ("PROJECT_ROOT", "ODIN", "ODIN_ROOT", "PROJECT_NATIVE_PROFILE",
                     "PROJECT_NATIVE_ENVIRONMENT", "PROJECT_NIX_ENVIRONMENT"):
            with self.subTest(name=name), mock.patch.dict(os.environ, {name: "/other"}), \
                 mock.patch.object(sys, "argv", ["fuzz.py", "--prepare-only"]), \
                 mock.patch.dict(DRIVER["main"].__globals__, prepare=mock.Mock()) as namespace:
                with self.assertRaisesRegex(SystemExit, "Locked fuzz dependency setup unavailable"):
                    DRIVER["main"]()
                namespace["prepare"].assert_not_called()

    def test_tampered_compiler_or_changed_selection_fails_closed(self):
        self.launcher["compiler_root"].return_value = self.root / "new-compiler"
        with self.assertRaisesRegex(SystemExit, "does not match"):
            self.setup(False)
        self.launcher["compiler_root"].side_effect = ValueError("tree integrity failure")
        with self.assertRaisesRegex(SystemExit, "tree integrity"):
            self.setup(False)

    def test_exploration_rechecks_active_package_and_scanner_selection(self):
        tools = {"ODIN_FUZZ": "/pinned/odin-fuzz", "ODIN_FUZZ_SCANNER_CACHE": "/scanner",
                 "ODIN_FUZZ_LLVM_BIN": "/llvm", "ODIN_FUZZ_LLD_BIN": "/lld"}
        self.launcher["package"] = mock.Mock(return_value=tools)
        with self.assertRaisesRegex(SystemExit, "do not match"):
            self.setup(True)
        with mock.patch.dict(os.environ, tools):
            env = self.setup(True)
            self.assertTrue(tools.items() <= env.items())
            self.assertNotIn("ODIN_FUZZ_SCANNER", env)
            self.assertNotIn("ODIN_FUZZ_EXTRA", env)
            for name in tools:
                with self.subTest(name=name), mock.patch.dict(os.environ, {name: "/ambient"}):
                    with self.assertRaisesRegex(SystemExit, "do not match"):
                        self.setup(True)

    def test_direct_archive_driver_refuses_without_locked_setup(self):
        driver = self.root / "tool" / "fuzz.py"
        driver.write_bytes((PROJECT / "tool" / "fuzz.py").read_bytes())
        result = subprocess.run([sys.executable, "-I", str(driver), "--prepare-only"],
                                env={}, cwd=self.root, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Locked fuzz dependency setup unavailable", result.stderr)
        self.assertFalse((self.root / ".work" / "fuzz" / "target").exists())


if __name__ == "__main__":
    unittest.main()
