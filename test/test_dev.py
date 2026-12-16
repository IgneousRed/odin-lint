"""Offline contracts for the project-owned compiler bootstrap."""

import hashlib
import os
from pathlib import Path
import runpy
import stat
import tempfile
import unittest
from unittest import mock


PROJECT = Path(__file__).resolve().parents[1]
NATIVE = runpy.run_path(str(PROJECT / "tool/native"))


class LauncherTests(unittest.TestCase):
    def test_public_tool_modes_and_checksums(self):
        doc = (PROJECT / "doc/integration.md").read_text()
        for name in ("tool/dev", "tool/odin-path", "tool/native", "tool/check-publication", "tool/check-deps"):
            path = PROJECT / name
            self.assertFalse(path.is_symlink())
            self.assertTrue(path.is_file())
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o755)
            if name in ("tool/odin-path", "tool/native", "tool/check-publication"):
                self.assertIn(hashlib.sha256(path.read_bytes()).hexdigest(), doc)

    def test_offline_setup_refuses_missing_corrupt_and_substituted_inputs(self):
        bootstrap = runpy.run_path(str(PROJECT / "tool/odin-path"))
        with tempfile.TemporaryDirectory() as tmp, mock.patch("subprocess.run") as fetch:
            root = Path(tmp)
            archive = root / "source.tar.gz"
            source = bootstrap["source"]
            with mock.patch.dict(source.__globals__, ARCHIVE=archive):
                with self.assertRaisesRegex(ValueError, "missing"):
                    source(True)
                archive.write_bytes(b"corrupt")
                with self.assertRaisesRegex(ValueError, "invalid Odin archive"):
                    source(True)
            fetch.assert_not_called()
            archive.unlink()
            binary = root / "odin"
            binary.write_bytes(b"fixture")
            binary.chmod(0o755)
            tree = hashlib.sha256(b"odin\0" + hashlib.sha256(b"fixture").digest()).hexdigest()
            verify = bootstrap["verify"]
            with mock.patch.dict(verify.__globals__, TREE=tree):
                verify(root)
                binary.chmod(0o644)
                with self.assertRaises(ValueError):
                    verify(root)
                binary.chmod(0o755)
                binary.write_bytes(b"other")
                with self.assertRaises(ValueError):
                    verify(root)
                binary.unlink()
                binary.symlink_to(archive)
                with self.assertRaisesRegex(ValueError, "regular file"):
                    verify(root)

    def test_native_environment_excludes_ambient_tools_and_preserves_index_only_for_tools(self):
        with mock.patch.dict(os.environ, {"HOME": "/fixture", "GIT_INDEX_FILE": "/index", "ODIN": "/other",
                                         "PROJECT_NIX_ENVIRONMENT": "/other", "ODIN_FUZZ": "/other",
                                         "PYTHONPATH": "/other", "PATH": "/other"}, clear=True):
            env = NATIVE["environment"]("odin", Path("/compiler"), PROJECT)
            self.assertEqual(env["ODIN"], "/compiler/odin")
            self.assertEqual(env["ODIN_ROOT"], "/compiler")
            self.assertEqual(env["PROJECT_ROOT"], str(PROJECT))
            for key in ("PROJECT_NIX_ENVIRONMENT", "GIT_INDEX_FILE", "ODIN_FUZZ", "PYTHONPATH"):
                self.assertNotIn(key, env)
            self.assertNotIn("/other", env["PATH"])
            self.assertEqual(NATIVE["environment"]("tools", {}, PROJECT)["GIT_INDEX_FILE"], "/index")


if __name__ == "__main__":
    unittest.main()
