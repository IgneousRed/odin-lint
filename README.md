# odin-lint

Repository: [IgneousRed/odin-lint](https://github.com/IgneousRed/odin-lint).

Shared Odin linter for use across projects. It enforces the coding policies
documented in this repository. It assumes Odin compiler checks have already passed and
uses Odin's standard-library parser to analyze additional project policies. The
linter never invokes the compiler or repeats its syntax, type, vet/style, or
unused-code diagnostics. No OLS installation or third-party library is needed. Catalogs may retain
lookups without known forbidden effects; state and views remain definitions-only.

## Build and use

Requires Odin **dev-2026-12**, compiler commit `709b1cf51` (some distributions
print the shortened `709b1cf`). Locally validated on macOS arm64. Verification
runs locally; this repository has no GitHub Actions workflows. Validate other
hosts with their actual compiler and project configuration.

### Apple Silicon

Install Apple Command Line Tools with the macOS 27.2 SDK and Homebrew
`python@3.15` (3.15.3 under `/opt/homebrew`). Use Apple Git, Make and the
Apple linker. Install Homebrew `llvm` (23.1.7 revision 1), `lld` (23.1.7)
and their Z3 dependency (5.5.0). Verify those versions before setup.
From the project root, including a source archive:

```sh
./tool/odin-path
./tool/dev make check test-cli lint ODIN_FLAGS=-thread-count:1
```

Setup downloads only a missing [Odin source archive](https://codeload.github.com/odin-lang/Odin/tar.gz/709b1cf510c95f4890976aae2f57e06e2efde230),
builds a missing compiler, and verifies both the archive and the resulting tree.
It retains both under `~/.local/share/dev-pool/odin/`. To verify or rebuild
from retained sources without a download use `./tool/odin-path --offline`.
`./tool/dev` does this automatically. No other checkout or credentials are needed.

To capture the development executable's stable path:

```sh
lint_bin=$(./tool/dev make -s build ODIN_FLAGS=-thread-count:1) &&
  "$lint_bin" --version
```

Check `./tool/dev odin report` for `dev-2026-12:709b1cf` and LLVM 23.1.7.
The prebuilt upstream compiler and Homebrew Odin use different backends.
The instrumented macOS [fuzz gate](doc/fuzzing.md)
has separate prerequisites and requires `/usr/bin/sandbox-exec`. The complete
suite also checks the optional consumer Nix recipe with `nix-instantiate`
from Nix, without fetching a catalog or building a package for that test.

### Linux x86_64

Install Nix with the `nix-command` and `flakes` features available. The Linux
compatibility environment uses a direct, locked NixOS 26.11 catalog for
Odin at the same revision with LLVM 22.1.8 and Raylib 6.2. Run
`./tool/dev make check ODIN_FLAGS=-thread-count:1` to realize and check it.
The first invocation retains the compiler environment and catalog under a
versioned `.local/nix/` link. Subsequent invocations validate the selection
offline without fetching. The flake also exposes `nix develop` and a Linux package. Native Linux
execution is unverified. Obtain required instrumented coverage on macOS.

### Using the linter

For another project, follow [project integration](doc/integration.md).
The standalone runner fetches an exact public commit. Existing Nix consumers
can still use the independent package recipe with their compatible compiler.
The built linter runs without Python, Git or a package manager.

Every active lint rule always runs: source-role boundaries, local code policies,
visibility narrowing, alias section organization, declaration ordering,
FRP state boundaries, file organization, and single-use procedure inlining errors. Inlining
checks include package-private procedures, resolve stable aliases, and have
no procedure-size limit. Lint findings go to stderr as
`path(line:column): RULE: message`. Exit status is `0` for clean input, `1` for
lint findings, and `2` for usage, filesystem, or analysis errors. Analysis errors
take precedence over lint findings; unparseable source is an analysis error,
not a syntax lint.

Dependency checks retain the `catalog`, `state`, `views`, `functions`, `engine`,
`procedures`, `effects`, `ui`, `application`, and pure `migrations` responsibilities.
Resolved calls and aliases support FRP guardrails: known effects, protected-state
writes, engine/local transaction scopes and source-proved publication preconditions. Private
working copies remain writable, and published catalogs stay read-only. A catalog
type alone does not imply published storage; global catalog storage does.

This is an architecture linter. It does not check general use-after-free,
allocator resets, scratch-buffer escape or object lifetimes, and does not assume
thread arguments are exclusively transferred. `OWN003`/`OWN004` and the older
uncertainty-only `LINT003`/`LINT004` are retired; all 27 active rules run. Unknown
dependency behavior remains silent and nonblocking. See
[rules and limitations](doc/rules.md).

For another project, run its compiler checks first with the appropriate entry
point, collections, defines, and target. Then supply its root and scan paths.
All supplied source remains in the analysis. Explicit build tags and matching
`when` guards can resolve exclusive alternatives together; unresolved overlays
remain uncertainty rather than silently selecting one platform.
Paths other than `--source-root` are relative to the current working directory:

```sh
"$lint_bin" --root ../example ../example/src
"$lint_bin" --root ../example --source-root app/src/main/odin \
  --collection ui=../ui-library ../example/app/src/main/odin
```

With no scan paths, the command scans the source root. Explicit scan paths may
be files or directories. Traversal skips hidden entries, `vendor` entries, and
symlinks. Explicit symlinks and non-Odin files are errors. Empty directories are
clean. Accepted files are deduplicated by canonical path, retaining the lexically
first selected spelling for diagnostics when several aliases name the same file.
Reference analysis also reads saved project `.odin` sources under `--root` and
complete sibling packages for selected files outside the root. This supplies
consumer and imported-type evidence for narrowing, alias sections, and state provenance;
diagnostics remain limited to selected files. Hidden/vendor entries are excluded
from ordinary traversal; explicitly mapped imported packages and complete siblings
may supply analysis-only evidence, including beneath vendor.
Directory aliases are recorded for import identity while traversal skips them.
Unreadable or unparseable analysis sources, or symlinked Odin files, make analysis
fail rather than permitting incomplete use-count claims. Project-root scope does
not include consumers in other repositories.
Supply `--collection NAME=DIR` for active custom imports in the project graph,
including analysis-only consumers. These mappings are separate from the flags used for the preceding compiler check.

File organization requires one logical interface family per package, with
build-conditioned native/web fragments where their imports differ. Executable
and imported-namespace package names may differ from directory names when needed
for compiler/ABI compatibility. Ordinary public declarations stay in the interface
family. Helpers have no special
`shared.odin` convention. A visibility used by at least 60% of declarations takes
precedence over filename-based defaults; otherwise interfaces default to Public
and helpers to File. Private support for anchored interface declarations may
remain with its callers; helper relocation advice preserves dependency closure.
Default changes must preserve minority visibility. A private default cannot keep
public exports through an attribute, so mixed interfaces may require a
visibility-preserving reorganization with their private dependency closure.
An irreducible file-private support majority may retain the necessary Public
default so the rule does not demand an impossible directive change.

There are no rule enable/disable options. Sections are required for imports and
declarations, including in files without existing headers. The analyzer detects
kind-first or visibility-first layouts and defaults to kind-first when no layout
is present. See [rules and limitations](doc/rules.md) for applicability and
analysis limits.

## Verification

Run the commands below through `tool/dev`. Python tooling uses the standard library.

Select checks by impact. Inspect documentation and comment changes. Reuse
results when the relevant inputs and environment still match, including across
commits and integration. Expand coverage for shared changes or uncertain impact.

| Affected area | Checks through `./tool/dev make` |
| --- | --- |
| Odin source or tests | `lint-src` or `lint-test` runs the corresponding compiler checks and fresh self-lint. Use `lint` for both trees or cross-tree effects. Compiler-only targets are `check-src`, `check-test` and `check`. |
| Analyzer behavior | Run relevant regressions. `test-odin` runs the Odin tests and `test-cli` runs `test/test_cli.py`. |
| Runner, cache or consumer bootstrap | `test-distribution` exercises the standalone installation and CLI contract. |
| Parser recovery, memory safety, malformed inputs or campaign changes | Run the instrumented macOS [fuzz gate](doc/fuzzing.md) when affected. |
| Release | `release-check` runs the online dependency check, full `verify` and instrumented `fuzz`. The previous `precommit` name remains an alias for this full release gate. |

`make test` runs the Odin and Python suites, including distribution, package and
launcher checks. `make verify` combines `lint` and `test`. Self-lint uses the
working implementation after compiler checks. Setup or analysis failure is
incomplete verification.

Run [online dependency checks](doc/dependency-check.md) only for pin or recipe
changes, requested dependency maintenance and releases. Keep affected pin and
compatibility checks independent of update availability.

For example, check the launcher, package recipe or a single Odin regression
independently. CLI regressions need a fresh debug build.

```sh
./tool/dev python3 test/test_dev.py
./tool/dev python3 test/test_nix_package.py
./tool/dev make test-odin ODIN_FLAGS='-thread-count:1 -define:ODIN_TEST_NAMES=test.section_policies'
./tool/dev make build ODIN_FLAGS=-thread-count:1
./tool/dev env ODIN_FLAGS=-thread-count:1 python3 -m unittest discover -s test -p 'test_cli.py' -k compiler
```

Compiler checks use maximal compatible vetting on first-party packages:
`-vet -vet-tabs -vet-using-param -vet-nil-deref -vet-uninitialized
-vet-atomic-access -strict-style -warnings-as-errors`. The Makefile scopes vet
and strict style to this repository's packages. It additionally checks unused
procedures in the closed CLI packages `src,effects,state`; the public analysis
API in `functions` has test consumers. Do not apply unused-procedure checks to
attributed test entry points: this compiler incorrectly calls them unused even
under `odin test`. All other vet checks still cover those sources.

`SIMPLIFY001` says `inline NAME: one call within the package` and remains an
error contributing to exit `1`; its eligibility conditions are unchanged.

Make and standalone runner compiler invocations default to two worker threads;
Nix packages use the invocation's positive `NIX_BUILD_CORES`. Odin tests use one worker,
a fixed seed, and fail on memory-tracker errors. Tests assert correctness and
diagnostics, with no timings, throughput benchmarks, or performance thresholds.

The [single-thread verification example](doc/fuzzing.md) selects one thread per
invocation for compiler checks, package realization, fuzz targets and standalone
runner builds without changing their defaults or locked compiler paths.

See [fuzzing](doc/fuzzing.md) for LLVM setup, isolated input projects, persistent
corpus storage and the instrumented release gate.

## Project documentation

- [Project integration](doc/integration.md): pinned installation, local checks, and upgrades.
- [Publishing](doc/publishing.md): source releases, verification, and participation policy.
- [Rules and limitations](doc/rules.md): implemented checks and policy choices.
- [Release notes](doc/releases.md): fixes and diagnostic changes by version.
- [Research and implementation](doc/design.md): primary sources, state guardrails,
  and analysis boundaries.

## License and maintenance

The native launcher and publication checker carry their [MIT notice](tool/LICENSE.native).
The linter is released under the [Zero-Clause BSD license](LICENSE). You may use, copy, modify,
and distribute it for any purpose, with or without a fee. The software is provided
as is, without warranty.

This is a personal tool maintained for the author's own projects. Reproducible bug
reports and small pull requests are welcome; responses, acceptance and future
development are discretionary. Support, continued maintenance and compatibility
with future compiler releases are not promised.

Releases distribute source with fixed version tags. Consumers use full commit-SHA
pins and fixed source hashes with Nix, or the standalone runner, to build the chosen revision. See
[publishing and review policy](doc/publishing.md).

## Local storage

Native development builds and debug bundles use
`~/.local/share/dev-pool/odin-lint/checkout-<SHA-256 of absolute checkout path>/`.
Linux development builds use `.work/build/`. Temporary package
and independent-distribution staging belongs under `.work/package/`. These are
reproducible outputs, not retained release archives. The standalone consumer
runner keeps its documented `.work/odin-lint/` cache contract.

The public checkout and source export need no private or local records. Reserved
`.private/`, `.local/` and `.work/` directories are excluded from publication.
The shared compiler lives under `~/.local/share/dev-pool/odin/`. Keep the
verified tree read-only.
Only minimal synthetic/anonymized test inputs may be retained; consumer source,
identifying paths and business data do not belong in this project. See
[publishing](doc/publishing.md) for the outgoing-history and publication audit.
