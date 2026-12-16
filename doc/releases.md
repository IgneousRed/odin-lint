# Release notes

## 0.9.0 — 2026-12-16

Apple Silicon development now uses a project-owned launcher, the hash-verified
Odin dev-2026-12 source built with Homebrew LLVM 23.1.7 and the Apple linker.
The runner and consumer package require compiler revision `709b1cf` or
`709b1cf51`. Upgrade the source, compiler and runner or recipe together.
Metadata parsing now uses the compiler library’s error result and its corrected
octal escape handling. Unaliased imports use the directory name as written,
including symlink names. This can restore diagnostics for references the previous
resolver missed; architecture checks still use the canonical target.

The Linux x86_64 compatibility environment pins its public catalog directly
and retains LLVM 22.1.8. Setup, verification and publication no longer require
a separate shared tooling repository. Instrumentation uses the standalone
odin-fuzz 0.8.0 CLI. See [setup](../README.md#build-and-use)
for changed prerequisites and [fuzzing](fuzzing.md) for the instrumented profile.

The standalone runner now preserves pinned sources for offline rebuilds after
cleaning binaries. Its executable key format, the CLI and all 27 rules are unchanged.
Local checks can run by impact. Release validation still includes distribution
checks and instrumented macOS coverage.

## 0.8.2 — 2026-12-12

Fixes false `ARCH008` findings for POSIX directory names containing a literal
backslash. Import discovery and policy analysis now share one saved snapshot of
each file. A malformed source produces a single parse error and still exits
with status 2.

The linter computes strongly connected components once for each of the call
and declaration graphs. The cycle exemptions for `SIMPLIFY001` and `FLOW001`
and all 27 rule policies are unchanged.

The standalone runner can fetch its pinned commit when Git defaults to SHA-256
repositories. The shared launcher now keeps active and retained environment
roots under `.local/nix` across scratch cleanup. The maintenance commands use
the former shared toolchain 0.2.3. Odin dev-2026-11a and the native package recipe are unchanged.

## 0.8.1 — 2026-12-08

Updates the exact shared dependency pins to the former shared toolchain 0.2.1 and the optional
`odin-fuzz` 0.7.1. Launcher bytes, lint implementation, all 27 rules and CLI
contracts are unchanged. This light rollout runs dependency availability and
staged/revision publication checks only; full self-analysis, correctness,
fuzzing and compiled bootstrap verification are intentionally omitted.

## 0.8.0 — 2026-12-08

Adopts the former shared toolchain 0.2.0 and `odin-fuzz` 0.7.0. Shared publication and dependency
checks replace copied maintenance implementations; the fuzzer package recipe is
imported from its exact public source rather than copied into this project.

Setup and maintenance paths move from `scripts/` to `tool/`; documentation and
tests move to `doc/` and `test/`. Use `./tool/dev` and obtain the standalone runner
from `tool/run-odin-lint.py` at the same full revision as its lock. The runner's
CLI, compiler flags and cache identity remain compatible. Legacy installed
runners continue working at their existing pins. The former `lib.dependencyCheck`
interface and copied-checker APIs are retired in favor of shared commands.

Publishes minimal portable project instructions in `AGENTS.md`, removes their
private duplicate, and preserves personal planning only in the private companion.
Git author/committer email is inherited from global configuration.

Fixes Boolean-comparison transaction outcome tracking, literal-backslash POSIX
path classification and standalone bootstrap Git-storage isolation, with
compiler-backed regressions. All 27 rules and intended lint policy remain intact.

## 0.7.8 — 2026-11-29

Adopts version 0.1.1 of the former shared toolchain instead of keeping
duplicate platform recipes. The catalog follows that input, preserving the
reviewed Odin compiler, SDK and platform compatibility boundaries. Updates the
optional fuzzer to odin-fuzz 0.6.0 with its canonical unpatched package recipe.
Git uses the shared catalog's cached package rather than bootstrapping a
separate Rust/LLVM toolchain for that setup dependency.
Compiler checks, self-lint, distribution checks and the macOS coverage fuzz gate
remain required. Lint policy, all 27 rules and native CLI behavior are unchanged.

Records launcher provenance in the source export without adding a runtime
dependency on the lock or owner checkout. Bare launcher invocation enters the
selected environment; stale-stage cleanup retains roots of live orphan commands
and uncertain legacy stages. Private agent instructions never enter the Nix
source snapshot. Offline byte/mode checks replace duplicated generic launcher
fixtures while retaining consumer-specific capture and source/privacy checks.

Forwards the fuzzer's supported
positive target compiler thread count through `FUZZ_THREADS` or the direct
driver's `--thread-count`. Verification records retain the selected count.

The standalone runner accepts `ODIN_LINT_THREAD_COUNT` for positive per-invocation
selection. Its default remains two threads, with all other compiler flags and
checks unchanged. Cache identity includes the actual selected flag; the default
retains its existing key while other counts cannot reuse incompatible entries.
The canonical Nix recipe uses its already-validated `NIX_BUILD_CORES` for the
build as well as both compiler checks, preserving every other compiler flag.
The required Odin compiler, lint policy and native CLI are unchanged. Existing
release tags and consumer pins remain fixed until an explicit source upgrade.

## 0.7.7 — 2026-11-25

Publishes a fresh source snapshot without prior ancestry or historical release
tags. Agent instructions remain private and are excluded from public commits
and source exports; public setup and documentation are self-contained.

Updates the optional pinned fuzzer to odin-fuzz 0.4.0 using its canonical Nix
recipe without a compatibility patch. Lazy setup and dependency provenance
checks remain unchanged. Lint policy and CLI behavior are unchanged; all 27
active rules retain their documented applicability.

The required Odin compiler remains dev-2026-11a (`9a6991685`). Source revision:
the commit referenced by the fixed `v0.7.7` release tag. Consumers adopt this
release through an explicit update of their same-commit runner and full-SHA lock.

Removes the remaining GitHub Actions verification workflow and its setup
instructions. Compiler checks, self-lint, tests, distribution checks and macOS
fuzzing remain required local verification.

## 0.7.6 — 2026-11-23

Hosted CI is now optional and manually triggered. Pushes, pull requests and
schedules no longer start it, and hosted results do not gate commits or releases.
Local precommit verification remains required.

macOS CI now installs Homebrew Odin to match the locally validated compiler
distribution. Both CI jobs verify the required compiler commit before running
checks, and macOS fuzzing selects LLVM tools from the reported compiler backend.
Ubuntu retains its checksum-pinned official archive. A newer Homebrew compiler
requires an explicit compatibility upgrade rather than silently changing the pin.

Lint policy and CLI behavior are unchanged; all 27 active rules retain their
documented applicability. The required Odin compiler remains dev-2026-11a
(`9a6991685`). Source revision: the commit referenced by the fixed `v0.7.6` release
tag. Consumers adopt this release through an explicit update of their same-commit
runner and full-SHA lock.

## 0.7.5 — 2026-11-23

Fixes analysis of empty and whitespace-only Odin files. They no longer create
phantom packages or diagnostics without valid source positions. Packages with
real declarations still require their interface, and comment-only source without
a package remains an analysis error. All 27 active rules retain their documented
applicability.

Adds assertions for retained summary shapes, parser recovery offsets and final
diagnostic provenance. Checkable implementation assumptions are asserted at their
owning boundaries; invalid input and uncertain target behavior remain recoverable.

Adds pinned odin-fuzz exploration through the real CLI, isolated compiler-checked
seed projects, persistent corpus storage and a required `make precommit` gate.
macOS CI requires instrumented coverage feedback for all five launches and retains
reports and corpus artifacts. Weekly scheduled runs use a longer exploration
budget. Fuzzing found the empty-file defect fixed in this release.

The required Odin compiler remains dev-2026-11a (`9a6991685`). Source revision:
the commit referenced by the fixed `v0.7.5` release tag; `--version` reports its
full SHA when built through Make or the pinned runner. Consumers adopt this
release through an explicit update of their same-commit runner and full-SHA lock.

## 0.7.4 — 2026-11-22

Fixes inference of callbacks and protected references through contextual record
initializers, multiple known factory targets, and mixed global/formal returns.
Arguments, return operands and compound-literal elements retain their evaluated
values when later expressions mutate their source. Aliased helper calls preserve
the order of reads, writes and callback invocations.

Conditional and deferred execution retains transaction state, configuration
correlation and cleanup order. Returned references reflect completed deferred
writes. Known recursive calls no longer seed provisional returned values before
normal completion is established; unknown external alternatives remain
nonblocking. These corrections can reveal missed `ARCH007` and `OWN001` findings
and remove false callback-effect and `OWN002` transaction findings. All 27 active
rules retain their documented applicability.

Preserves finite nested-container paths and the destination slot of forwarded
pointer assignments, avoiding spurious whole-owner stores and repeated inference
growth. Path matching avoids temporary string allocations, and transient caches
and retained immutable graphs use less memory. Read histories keep source
positions directly, removing a cache back-reference that amplified self-analysis.
Protection queries reuse results within a merge, and switch checkpoints release
superseded summaries while preserving all surviving state. Condition branches
reuse incoming state instead of duplicating both continuations.

Parser recovery preserves multiline attributes, grouped expressions and array
bounds while retaining original diagnostic positions. The bootstrap runner
reports symlink-loop and excessively nested lock JSON failures as setup status
2, including on older Python runtimes.

Adds optional shared executable storage through `ODIN_LINT_CACHE`, preserving
the project-local default. Cache identity includes the compiler executable and
build flags; concurrent builds publish complete binaries without replacing an
existing entry. Each consumer retains its own reviewed runner and exact pin.

The required Odin compiler remains dev-2026-11a (`9a6991685`). Source revision:
the commit referenced by the fixed `v0.7.4` release tag; `--version` reports its
full SHA when built through Make or the pinned runner. Consumers adopt this
release through an explicit update of their same-commit runner and full-SHA lock.

## 0.7.3 — 2026-11-20

Reduces inference memory and repeated analysis by releasing procedure/store
scratch promptly, sharing immutable field records and revisiting procedures
whose input summaries changed. Store replay skips unrelated alias graphs and
retains unchanged snapshots. Builds enable speed optimization while retaining
debug information and bounds checks; the runner pays the compilation cost once
per cached revision.

Fixes positional record initializers with grouped field declarations such as
`left, right: Leaf`. Each field now retains its callbacks and protected references
through copies and helper returns. This can reveal previously missed `ARCH007`
callback effects and `OWN001` writes through protected references. All 27 active
rules retain their documented applicability; unknown callbacks remain nonblocking.

The required Odin compiler remains dev-2026-11a (`9a6991685`). Source revision:
the commit referenced by the fixed `v0.7.3` release tag; `--version` reports its
full SHA when built through Make or the pinned runner. Consumers adopt this
release through an explicit update of their same-commit runner and full-SHA lock.

## 0.7.2 — 2026-11-14

Clarifies maintainer participation, review and source release policies, and
reflows the project instructions without changing their wording. Linter rules,
diagnostics, CLI behavior and integration are unchanged.

The required Odin compiler remains dev-2026-11a (`9a6991685`). Source revision:
the commit referenced by the fixed `v0.7.2` release tag; `--version` reports its
full SHA when built through Make or the pinned runner.

## 0.7.1 — 2026-11-12

OWN005 now identifies the publication procedure, the failed assertion expression,
its required truth value and its original source location. Equivalent repeated
preconditions remain one requirement. Rule applicability and exit statuses are
unchanged.

The source is licensed under 0BSD and provided as is. Private consumer audit
narratives, machine-specific setup details and earlier release narratives have
been removed from the public source. Python tooling uses the standard library
without an unverified minor-version minimum. The required Odin compiler remains
dev-2026-11a (`9a6991685`).

Future release and verification records identify their linter version and source
revision. No earlier consumer verification result is claimed for this version.
