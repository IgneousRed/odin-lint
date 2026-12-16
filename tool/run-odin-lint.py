#!/usr/bin/env python3
"""Fetch/build a locked GitHub revision, then forward arguments and exit status."""

import errno
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile

BUILD_FLAGS = ("-debug", "-o:speed", "-thread-count:2")


def main():
    if len(sys.argv) < 2:
        print("usage: run-odin-lint.py LOCK_FILE [LINTER_ARGUMENT ...]", file=sys.stderr)
        return 2
    try:
        lock_path = Path(sys.argv[1]).resolve()
    except RuntimeError as error:  # Older pathlib versions use this for symlink loops.
        raise ValueError(f"cannot resolve lock file: {error}") from error
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except RecursionError as error:
        raise ValueError("lock file JSON nesting is too deep") from error
    repository, revision = lock["repository"], lock["revision"]
    if not isinstance(repository, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9][A-Za-z0-9_.-]*", repository):
        raise ValueError("repository must be a GitHub OWNER/REPO")
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("revision must be a full lowercase 40-character commit SHA")
    build_flags = BUILD_FLAGS
    thread_count = os.environ.get("ODIN_LINT_THREAD_COUNT")
    if thread_count is not None:
        if not re.fullmatch(r"[1-9][0-9]*", thread_count):
            raise ValueError("ODIN_LINT_THREAD_COUNT must be a positive integer without leading zeros")
        build_flags = (*(flag for flag in BUILD_FLAGS if not flag.startswith("-thread-count:")),
                       "-thread-count:" + thread_count)
    odin = shutil.which(os.environ.get("ODIN", "odin"))
    if odin is None:
        raise ValueError("Odin is required; install the documented version or set ODIN to its executable")
    odin = str(Path(odin).resolve())
    compiler = subprocess.check_output([odin, "version"], text=True).strip()
    if not re.search(r"(?:^|\s)version\s+[^\s:]+:709b1cf(?:51)?$", compiler):
        raise ValueError("Odin dev-2026-12 compiler 709b1cf51 (or 709b1cf) is required; found " + compiler)
    compiler_hash = hashlib.sha256()
    with open(odin, "rb") as executable:
        for chunk in iter(lambda: executable.read(1024 * 1024), b""):
            compiler_hash.update(chunk)
    identity = "\n".join((repository, revision, compiler, compiler_hash.hexdigest(),
                          sys.platform, platform.machine(), *build_flags))
    key = hashlib.sha256(identity.encode()).hexdigest()
    cache_root = os.environ.get("ODIN_LINT_CACHE")
    cache = Path(cache_root) if cache_root else lock_path.parent / ".work" / "odin-lint"
    if cache_root and not cache.is_absolute():
        raise ValueError("ODIN_LINT_CACHE must be an absolute directory path")
    cache.mkdir(parents=True, exist_ok=True)
    binary = cache / (key + (".exe" if os.name == "nt" else ""))
    if not binary.is_file():
        print(f"Building odin-lint from {repository}@{revision}", file=sys.stderr)
        # Private temporary sources never enter the consumer's project graph.
        # Only a successful build is atomically published into the cache.
        with tempfile.TemporaryDirectory(prefix="build-", dir=cache) as temporary:
            source = Path(temporary) / "source"
            # Hooks may export the consumer's repository paths. Keep fetching
            # and checkout private without losing transport/auth configuration.
            git_environment = os.environ.copy()
            for variable in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
                             "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
                             "GIT_SHALLOW_FILE", "GIT_NAMESPACE", "GIT_PREFIX", "GIT_GRAFT_FILE"):
                git_environment.pop(variable, None)
            # The lock names a 40-digit SHA-1 object even when the consumer
            # initializes its own repositories with SHA-256.
            git_environment["GIT_DEFAULT_HASH"] = "sha1"
            # Retain a shallow object database, not mutable checkout files or
            # compiler outputs. A build uses a new work tree and private index.
            inputs = Path.home() / ".local/share/dev-pool/odin-lint/sources"
            inputs.mkdir(mode=0o700, parents=True, exist_ok=True)
            database = inputs / hashlib.sha256(f"{repository}@{revision}".encode()).hexdigest()

            def git(directory, *args):
                return subprocess.run(["git", "--git-dir", str(directory), *args],
                                      check=True, stdout=subprocess.PIPE,
                                      env=git_environment).stdout

            if not database.exists():
                with tempfile.TemporaryDirectory(dir=inputs) as stage:
                    candidate = Path(stage) / "objects.git"
                    subprocess.run(["git", "init", "--bare", "--quiet", str(candidate)],
                                   check=True, stdout=sys.stderr, env=git_environment)
                    git(candidate, "fetch", "--quiet", "--depth=1", "--no-tags", "--",
                        f"https://github.com/{repository}.git", revision + ":refs/heads/pinned")
                    if git(candidate, "rev-parse", "refs/heads/pinned").decode().strip() != revision:
                        raise ValueError("fetched revision does not match the lock")
                    try:
                        candidate.rename(database)
                    except OSError as error:
                        if error.errno not in (errno.EEXIST, errno.ENOTEMPTY):
                            raise
            if database.is_symlink() or not database.is_dir():
                raise ValueError("invalid retained source directory")
            if git(database, "rev-parse", "refs/heads/pinned").decode().strip() != revision:
                raise ValueError("retained revision does not match the lock")
            git(database, "fsck", "--no-dangling", revision)
            source.mkdir()
            git_environment["GIT_INDEX_FILE"] = str(Path(temporary) / "index")
            git(database, "--work-tree", str(source), "checkout", "--quiet", revision, "--", ".")
            built = Path(temporary) / binary.name
            subprocess.run([odin, "build", "src", *build_flags,
                            f"-define:ODIN_LINT_REVISION={revision}", f"-out:{built}"],
                           cwd=source, check=True, stdout=sys.stderr)
            try:
                # Same-filesystem linking publishes the complete binary without
                # replacing a concurrent winner or an executable already in use.
                os.link(built, binary)
            except FileExistsError:
                pass
    status = subprocess.run([str(binary), *sys.argv[2:]]).returncode
    if status < 0:
        print(f"odin-lint analysis failed: analyzer terminated by signal {-status}", file=sys.stderr)
        return 2
    if status not in (0, 1, 2):
        print(f"odin-lint analysis failed: analyzer exited with unexpected status {status}", file=sys.stderr)
        return 2
    return status


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        print(f"odin-lint setup failed: {error}", file=sys.stderr)
        sys.exit(2)
