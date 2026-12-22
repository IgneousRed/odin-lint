"""Offline contracts for the project-owned compiler bootstrap."""

import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


PROJECT = Path(__file__).resolve().parents[1]
NATIVE = runpy.run_path(str(PROJECT / "tool/native"))


class LauncherTests(unittest.TestCase):
    def test_commit_audits_index_not_worktree_or_local_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("tool/check-deps", "tool/native", "tool/odin-path", "tool/check-publication",
                         "tool/native.lock.json", "tool/odin-fuzz.lock.json", "flake.nix", "flake.lock"):
                (root / name).parent.mkdir(exist_ok=True)
                shutil.copy2(PROJECT / name, root / name)
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
            subprocess.run(["git", "init", "-q", "--template="], cwd=root, env=env, check=True)
            env["GIT_INDEX_FILE"] = str(root / ".git/alternate")
            subprocess.run(["git", "add", "."], cwd=root, env=env, check=True)
            (root / ".local").mkdir()
            (root / ".local/deps.json").write_text("invalid")
            command = [sys.executable, "-IB", "tool/check-deps", "--offline", "--staged"]
            subprocess.run(["git", "update-index", "--chmod=-x", "tool/odin-path"], cwd=root, env=env, check=True)
            result = subprocess.run(command, cwd=root, env=env, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"tool/odin-path", result.stderr)
            subprocess.run(["git", "update-index", "--chmod=+x", "tool/odin-path"], cwd=root, env=env, check=True)
            pins = json.loads((root / "tool/native.lock.json").read_bytes())
            pins["homebrew"]["llvm"]["revision"] = -1
            for name, invalid in (("tool/odin-fuzz.lock.json", b"{}"),
                                  ("tool/native.lock.json", json.dumps(pins).encode()),
                                  ("tool/odin-path", b"changed launcher")):
                with self.subTest(name=name):
                    path = root / name
                    good = path.read_bytes()
                    path.write_bytes(invalid)
                    subprocess.run(command, cwd=root, env=env, check=True, capture_output=True)
                    subprocess.run(["git", "add", name], cwd=root, env=env, check=True)
                    path.write_bytes(good)
                    result = subprocess.run(command, cwd=root, env=env, capture_output=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(b"Dependency check incomplete", result.stderr)
                    subprocess.run(["git", "add", name], cwd=root, env=env, check=True)

    def test_public_tool_modes_and_checksums(self):
        hashes = json.loads((PROJECT / "tool/native.lock.json").read_bytes())["sha256"]
        for name in ("tool/dev", "tool/odin-path", "tool/native", "tool/check-publication", "tool/check-deps"):
            path = PROJECT / name
            self.assertFalse(path.is_symlink())
            self.assertTrue(path.is_file())
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o755)
            if name in ("tool/odin-path", "tool/native", "tool/check-publication"):
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), hashes[name])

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
