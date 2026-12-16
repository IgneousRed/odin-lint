"""Prepare and explore the current implementation through its real CLI."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import runpy
import shutil
import shlex
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".work" / "fuzz"
CORPUS = ROOT / ".local" / "fuzz" / "corpus"
STORE = Path("/nix/store")


def run(*args, **kwargs):
    return subprocess.run(list(map(str, args)), check=True, **kwargs)


def locked_setup(require_fuzzer):
    try:
        if os.environ.get("PROJECT_ROOT") != str(ROOT):
            raise ValueError("activate this checkout")
        host = (sys.platform, platform.machine().lower())
        if host == ("darwin", "arm64"):
            launcher = runpy.run_path(str(ROOT / "tool/native"))
            compiler = launcher["compiler_root"](True)
            exported = launcher["environment"]("odin", compiler, ROOT)
            if ("PROJECT_NIX_ENVIRONMENT" in os.environ or
                    any(os.environ.get(name) != exported[name] for name in
                        ("PROJECT_NATIVE_PROFILE", "PROJECT_NATIVE_ENVIRONMENT", "ODIN", "ODIN_ROOT"))):
                raise ValueError("the selected compiler does not match this checkout")
            if require_fuzzer:
                if not os.environ.get("ODIN_FUZZ"):
                    raise ValueError("activate the fuzz profile")
                tools = runpy.run_path(str(ROOT / "tool/fuzz-tools"))["package"]()
                if any(os.environ.get(name) != path for name, path in tools.items()):
                    raise ValueError("instrumented tools do not match the pinned package")
                exported.update(tools)
        elif host == ("linux", "x86_64") and not require_fuzzer:
            # Re-evaluate the exact Linux profile offline, not an ambient ODIN.
            system = "/usr/bin:/bin:/nix/var/nix/profiles/default/bin"
            clean = {k: os.environ[k] for k in ("HOME", "TMPDIR", "USER", "LANG") if k in os.environ}
            selected = subprocess.check_output(
                [str(ROOT / "tool/dev"), "--print-linux-environment"],
                env={**clean, "PATH": system}, text=True).strip()
            environment = Path(selected).resolve(strict=True)
            compiler = environment / "bin/odin"
            if (environment.parent != STORE or selected != os.environ.get("PROJECT_NIX_ENVIRONMENT")
                    or STORE not in compiler.resolve(strict=True).parents or not os.access(compiler, os.X_OK)):
                raise ValueError("invalid Linux compiler environment")
            exported = {**clean, "PATH": f"{environment}/bin:{system}", "ODIN": str(compiler),
                        "ODIN_ROOT": str(compiler.resolve().parents[1] / "share")}
        else:
            raise ValueError("no locked environment for this host and profile")
        for key in ("ODIN_FLAGS", "REVISION"):
            if key in os.environ:
                exported[key] = os.environ[key]
        return exported
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as error:
        raise SystemExit("Locked fuzz dependency setup unavailable: " + str(error)
                         + ". Use ./tool/dev make fuzz for exploration or ./tool/dev make fuzz-prepare for preparation.") from error


def source_revision(environment):
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                       text=True, stderr=subprocess.DEVNULL, env=environment).strip()
    except (OSError, subprocess.CalledProcessError):
        return environment.get("REVISION", "unknown")


def prepare(environment):
    target = WORK / "target"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    shutil.copytree(ROOT / "src", target / "src")
    for name in ("VERSION", "odin-fuzz.json"):
        shutil.copy2(ROOT / name, target / name)
    for fixture in sorted((ROOT / "test" / "fuzz").glob("*.json")):
        for relative, text in json.loads(fixture.read_text()).items():
            path = target / "inputs" / fixture.stem / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    odin = environment["ODIN"]
    flags = ["-vet", "-vet-tabs", "-vet-using-param", "-vet-nil-deref",
             "-vet-uninitialized", "-vet-atomic-access", "-strict-style",
             "-warnings-as-errors", "-no-entry-point",
             *shlex.split(environment.get("ODIN_FLAGS", "-thread-count:2"))]
    for project in sorted((target / "inputs").iterdir()):
        collections = ["-collection:fixture=" + str(project / "vendor" / "fixture")] if project.name == "collections" else []
        for directory in sorted({p.parent for p in project.rglob("*.odin")}):
            run(odin, "check", directory, *flags, *collections, env=environment)
            if project.name == "conditions":
                run(odin, "check", directory, *flags, "-define:FUZZ_BRANCH=false", env=environment)
    return target


def summary_complete(summary, expected):
    applications = summary.get("applications", [])
    identities = [(app.get("name"), app.get("path")) for app in applications]
    required = [(app["name"], app["path"]) for app in expected]
    return (summary.get("status") == "ok" and summary.get("finding_count") == 0
            and bool(required) and len(set(identities)) == len(identities)
            and set(identities) == set(required) and all(
                app.get("status") == "explored"
                and app.get("coverage_mode") == "llvm_sancov"
                and app.get("executions", 0) > 0
                and app.get("first_party_edges_hit", 0) > 0
                and app.get("workspace_errors") == 0
                and app.get("finding_count") == 0 for app in applications))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=float, default=60)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--thread-count", type=int, default=2)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    if not math.isfinite(args.budget) or args.budget <= 0:
        parser.error("--budget must be finite and greater than zero")
    if args.thread_count <= 0:
        parser.error("--thread-count must be a positive integer")
    environment = locked_setup(not args.prepare_only)
    target = prepare(environment)
    if args.prepare_only:
        return 0
    if sys.platform != "darwin":
        raise SystemExit("The required fuzz gate runs on macOS; obtain matching local macOS verification on other hosts.")
    tool = environment["ODIN_FUZZ"]
    command = [sys.executable, "-SB", tool]
    run(*command, "doctor", env=environment)
    source_hashes = {str(p.relative_to(target)): hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in sorted(target.rglob("*")) if p.is_file()}
    identity = {"version": (target / "VERSION").read_text().strip(),
                "revision": source_revision(environment),
                "odin_fuzz_executable": tool, "compiler": environment["ODIN"],
                "budget": args.budget, "seed": args.seed, "thread_count": args.thread_count,
                "fuzz_lock_sha256": hashlib.sha256((ROOT / "tool/odin-fuzz.lock.json").read_bytes()).hexdigest(),
                "driver_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "target_sha256": source_hashes}
    expected = json.loads((target / "odin-fuzz.json").read_text())["applications"]
    output = WORK / "runs"
    before = set(output.glob("runs/*/summary.json"))
    with tempfile.NamedTemporaryFile(mode="w", prefix="explore-", suffix=".log",
                                     dir=WORK, delete=False) as log:
        result = subprocess.run([*command, "explore", str(target),
                                 "--work-dir", str(output), "--corpus-dir", str(CORPUS),
                                 "--budget", str(args.budget), "--seed", str(args.seed),
                                 "--thread-count", str(args.thread_count)],
                                stdout=log, stderr=subprocess.STDOUT, env=environment)
    summaries = set(output.glob("runs/*/summary.json")) - before
    if len(summaries) != 1:
        raise SystemExit("Fuzz run did not produce exactly one safe summary; verification failed.")
    summary_path = summaries.pop()
    summary = json.loads(summary_path.read_text())
    complete = summary_complete(summary, expected)
    identity.update(process_exit=result.returncode, gate_passed=result.returncode == 0 and complete)
    summary_path.with_name("verification.json").write_text(json.dumps(identity, indent=2) + "\n")
    print("Fuzz summary:", summary_path, flush=True)
    if result.returncode:
        return result.returncode
    if not complete:
        raise SystemExit("Fuzz gate failed; inspect summary.json only and request designated detailed triage.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
