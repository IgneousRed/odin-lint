#!/usr/bin/env python3
"""Offline vendored-launcher contract and odin-lint-only integration checks.

The pinned nix-project-dev owner runs the common launcher suite. These checks
need neither its checkout nor Git, and retain this consumer's stronger input
exclusions and retained-capture contract.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

PROJECT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT / 'scripts'
LAUNCHERS = ('scripts/dev', 'scripts/environment-exec.py')
LOCK = 'nix-project-dev.lock.json'


class VendoredLauncherTests(unittest.TestCase):
    def assert_launcher(self, root):
        lock = root / LOCK
        self.assertFalse(lock.is_symlink())
        self.assertTrue(lock.is_file())
        metadata = json.loads(lock.read_text())
        self.assertEqual(set(metadata), {'source', 'version', 'revision', 'sha256'})
        self.assertEqual(metadata['source'], 'nix-project-dev')
        self.assertRegex(metadata['version'], r'^[0-9]+[.][0-9]+[.][0-9]+$')
        self.assertRegex(metadata['revision'], r'^[0-9a-f]{40}$')
        self.assertEqual(set(metadata['sha256']), set(LAUNCHERS))
        self.assertFalse((root / 'scripts').is_symlink())
        for name in LAUNCHERS:
            path = root / name
            self.assertRegex(metadata['sha256'][name], r'^[0-9a-f]{64}$')
            self.assertFalse(path.is_symlink(), name)
            self.assertTrue(path.is_file(), name)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o755, name)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), metadata['sha256'][name], name)

    def test_vendored_bytes_and_modes_match_tracked_lock_offline(self):
        self.assert_launcher(PROJECT)

    def test_contract_rejects_content_and_mode_drift(self):
        with tempfile.TemporaryDirectory(prefix='launcher-lock-') as temporary:
            root = Path(temporary)
            (root / 'scripts').mkdir()
            shutil.copy2(PROJECT / LOCK, root / LOCK)
            for name in LAUNCHERS:
                shutil.copy2(PROJECT / name, root / name)
            self.assert_launcher(root)
            for name in LAUNCHERS:
                path = root / name
                original = path.read_bytes()
                with self.subTest(path=name, drift='content'):
                    path.write_bytes(original + b'\n# synthetic drift\n')
                    with self.assertRaises(AssertionError):
                        self.assert_launcher(root)
                    path.write_bytes(original)
                with self.subTest(path=name, drift='mode'):
                    path.chmod(0o644)
                    with self.assertRaises(AssertionError):
                        self.assert_launcher(root)
                    path.chmod(0o755)


class ConsumerLauncherTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='odin-lint-launcher-')
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        self.project = self.directory / 'source archive with spaces'
        (self.project / 'scripts').mkdir(parents=True)
        (self.project / 'nix').mkdir()
        (self.project / 'code').mkdir()
        (self.project / 'code/input.txt').write_text('synthetic input\n')
        for name in ('dev', 'environment-exec.py', 'retain-nix-environment'):
            shutil.copy2(SCRIPTS / name, self.project / 'scripts' / name)
        (self.project / 'flake.nix').write_text('{}\n')
        (self.project / 'flake.lock').write_text('{}\n')
        (self.project / 'nix/source-files').write_text('code\n')
        self.environment = self.directory / 'immutable environment'
        (self.environment / 'share').mkdir(parents=True)
        (self.environment / 'share/project-environment.json').write_text('{}\n')
        self.tools = self.directory / 'host tools without python'
        self.tools.mkdir()
        for name in ('dirname', 'basename', 'mkdir', 'mktemp', 'find', 'cp', 'rm', 'ln'):
            (self.tools / name).symlink_to(shutil.which(name))
        self.nix_arguments = self.directory / 'unexpected nix invocation'
        nix = self.tools / 'nix'
        nix.write_text('#!/bin/sh\nprintf called > "$TEST_NIX_ARGUMENTS"\nexit 99\n')
        nix.chmod(0o755)
        self.store_arguments = self.directory / 'nix-store arguments'
        store = self.tools / 'nix-store'
        store.write_text('''#!/bin/sh
set -eu
printf '%s\\n' "$@" > "$TEST_NIX_STORE_ARGUMENTS"
[ "$1" = --add-root ]
ln -s "$5" "$2"
''')
        store.chmod(0o755)
        self.exported = os.environ | {
            'PATH': str(self.tools), 'PROJECT_NIX_ENVIRONMENT': str(self.environment),
            'TEST_NIX_ARGUMENTS': str(self.nix_arguments),
            'TEST_NIX_STORE_ARGUMENTS': str(self.store_arguments),
        }

    def test_nested_reserved_directories_and_instruction_inputs_fail_before_nix(self):
        for name in ('.private', '.local', '.work', '.vendor', 'AGENTS.md'):
            with self.subTest(name=name):
                path = self.project / 'code' / name
                if name == 'AGENTS.md':
                    path.write_text('synthetic private instructions\n')
                else:
                    path.mkdir()
                    (path / 'input.txt').write_text('synthetic private input\n')
                for entry in ('code', 'code/' + name):
                    with self.subTest(entry=entry):
                        (self.project / 'nix/source-files').write_text(entry + '\n')
                        result = subprocess.run(
                            [str(self.project / 'scripts/dev'), '--eval', 'packages.fixture.version', '--raw'],
                            cwd=self.directory, env=self.exported, text=True, capture_output=True, timeout=10)
                        self.assertEqual(result.returncode, 2, result.stderr)
                        self.assertFalse(self.nix_arguments.exists())
                        self.assertEqual(list((self.project / '.work/nix').glob('stage.*')), [])
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()

    def test_declared_shell_overrides_ambient_shell_and_preserves_stdin_and_markers(self):
        shell = self.directory / 'locked shell'
        shell.write_text('#!/bin/sh\nset -eu\nIFS= read -r line\n'
                         'printf "%s\\n" "$PROJECT_ROOT" "$PROJECT_NIX_ENVIRONMENT" "$LOCKED_TOOL" "$line"\n')
        shell.chmod(0o755)
        (self.environment / 'share/project-environment.json').write_text(json.dumps({
            'schema': 1, 'variables': {'SHELL': str(shell), 'LOCKED_TOOL': '/nix/store/locked tool'},
            'unset': []}))
        result = subprocess.run(
            [sys.executable, '-I', str(self.project / 'scripts/environment-exec.py'),
             str(self.project), str(self.environment), str(self.tools / 'nix')],
            cwd=self.directory, env=self.exported | {'SHELL': '/does-not-exist'},
            input='kept stdin\n', text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(),
                         [str(self.project), str(self.environment), '/nix/store/locked tool', 'kept stdin'])

    def test_new_capture_registers_indirect_root_without_replacing_existing_root(self):
        capture = self.directory / 'new capture'
        capture.mkdir()
        link = capture / 'nix-environment'
        command = [str(self.project / 'scripts/retain-nix-environment'), str(link)]
        result = subprocess.run(command, env=self.exported, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(link.resolve(), self.environment)
        self.assertEqual(self.store_arguments.read_text().splitlines(),
                         ['--add-root', str(link), '--indirect', '--realise', str(self.environment)])
        original_arguments = self.store_arguments.read_bytes()
        result = subprocess.run(command, env=self.exported, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(link.resolve(), self.environment)
        self.assertEqual(self.store_arguments.read_bytes(), original_arguments)


if __name__ == '__main__':
    unittest.main()
