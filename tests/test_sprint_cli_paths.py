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
    def test_backslash_in_directory_name_does_not_establish_source_role(self):
        for directory, restricted in (("functions/worker", True),
                                      ("functions-extra", False),
                                      ("functions\\worker", False)):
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
                self.assertEqual(result.returncode, int(restricted), result.stderr)
                self.assertEqual("ARCH002:" in result.stderr, restricted, result.stderr)


if __name__ == "__main__":
    unittest.main()
