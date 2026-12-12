"""Compiler-backed checks for host path boundaries in CLI role detection."""

import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

from test_cli import BINARY, PROJECT, section


class CliPathTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=PROJECT / ".work")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    @unittest.skipUnless(os.name == "posix", "backslash is a filename character on POSIX")
    def test_host_separators_define_roles_and_worker_boundaries(self):
        for directory, rule in (("functions/worker", "ARCH002"),
                                ("functions-extra", None),
                                ("functions\\worker", None),
                                ("effects/network/worker", "ARCH008"),
                                ("effects/network-extra/worker", None),
                                ("effects/network\\worker", None)):
            with self.subTest(directory=directory):
                package = self.root / "src" / directory
                package.mkdir(parents=True)
                source = package / "main.odin"
                source.write_text(
                    "package main\n" + section("Imports", "Odin")
                    + 'import "core:os"\n' + section("Procedures", "Public")
                    + 'main :: proc() {_ = os.exists("unused")}\n', encoding="utf-8",
                )
                checked = subprocess.run(
                    [os.environ.get("ODIN", "odin"), "check", str(package),
                     *shlex.split(os.environ.get("ODIN_FLAGS", "-thread-count:1")),
                     "-vet", "-vet-tabs", "-vet-using-param", "-vet-nil-deref",
                     "-vet-uninitialized", "-vet-atomic-access", "-strict-style",
                     "-warnings-as-errors", "-vet-unused-procedures", "-vet-packages:main"],
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(checked.returncode, 0, checked.stderr)
                result = subprocess.run(
                    [str(BINARY), "--root", str(self.root), str(source)],
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(result.returncode, int(rule is not None), result.stderr)
                if rule:
                    self.assertIn(rule + ":", result.stderr)


if __name__ == "__main__":
    unittest.main()
