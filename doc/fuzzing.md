# Fuzzing the CLI

Run the instrumented macOS gate for changes affecting input robustness,
parser recovery, memory safety or the campaign itself, when explicitly requested,
and for every release. Use focused tests for unrelated changes. Release validation
includes the online dependency check, full `make verify` and `make fuzz`.
On other hosts, run the affected checks locally and obtain required macOS
coverage for the same inputs. A missing toolchain, failed build/discovery or
absent coverage feedback is incomplete verification.

## Setup and execution

Start with [Apple Silicon setup](../README.md#apple-silicon). The gate also
requires `/usr/bin/sandbox-exec`. Use Odin dev-2026-12 built with Homebrew
LLVM 23.1.8. The compiler, Clang and LLD must agree on the LLVM version.
Keep the optional `fuzz` profile separate from ordinary development.
Install the [0.8.1 CLI](https://github.com/IgneousRed/odin-fuzz/blob/c2bd6a8b0625e1b869c5de7d26e681f7a85f04ae/GUIDE.md)
from the exact [source lock](../tool/odin-fuzz.lock.json) and check the selected tools:

```sh
./tool/dev odin report
./tool/dev --profile fuzz setup
./tool/dev --profile fuzz odin-fuzz doctor
```

Only setup downloads a missing source archive. It retains the verified archive
and tree in `~/.local/share/dev-pool/odin-fuzz/archives/`. Use
`./tool/dev --profile fuzz setup --offline` to reuse the archive. Activation
checks the installed files against it. The CLI builds its scanner on demand
from its matching source and caches it by source and compiler digest beneath
`~/.local/share/dev-pool/odin-fuzz/scanner/`. No Python packages or sibling
checkout are required.

```sh
./tool/dev make fuzz-prepare # Materialize and compiler-check seed projects
./tool/dev make fuzz         # 60-second exploration budget, split between launches
./tool/dev make fuzz FUZZ_BUDGET=300 FUZZ_SEED=2
./tool/dev --profile fuzz python3 tool/fuzz.py --budget 60 # Direct driver
```

`FUZZ_THREADS` selects the target compiler's positive thread count (default `2`).
The direct driver accepts `--thread-count`; the selected value is forwarded to
both LLVM-IR and fallback ASan builds and retained in `verification.json`.
Automatic scanner builds receive the same selection.
Seed vetting uses `ODIN_FLAGS` independently of scanner and target builds.

`make fuzz` completes its compiler/self-lint prerequisite in the active environment
and then enters the optional profile. Use `make fuzz-run` for the campaign alone
when matching compiler and self-lint results are already available. It retains
the same seed checks, instrumentation and coverage requirements.
`make verify` and ordinary setup do not
realize the fuzzer. `make fuzz-prepare` needs only the declared compiler and may
run without the fuzzer installed. Linux retains compiler-only preparation and
obtains its required fuzz evidence from macOS.

Use the pinned [public CLI](https://github.com/IgneousRed/odin-fuzz) and its
published adoption guide. Do not substitute an ambient scanner or a different
compiler. Missing or stale inputs are setup failures.

### Try local odin-fuzz changes (Apple Silicon)

Run the CLI directly against a trusted checkout or an exact copy of the locked
source archive. Neither command downloads anything.

```sh
./tool/dev --local odin-fuzz=/path/to/checkout odin-fuzz --version
./tool/dev --local odin-fuzz=/path/to/source.tar.gz odin-fuzz doctor
```

The direct `./tool/dev odin-fuzz …` command and the [dependency audit](dependency-check.md)
read ignored `.local/deps.json`, for example `{"odin-fuzz":"../my-checkout"}` relative to
the project root. Leading `--local odin-fuzz=PATH` options resolve from the
invoking directory. The last option wins over earlier options and the file.
Missing or invalid selections fail without falling back.

Each checkout run snapshots the entry point, `tool/odin_fuzz.py`, `VERSION`,
`toolchain.lock.json` and non-hidden `src/**/*.odin` files, including uncommitted
changes. Use regular files and the project's Odin and LLVM versions. The launcher
prints the path and content SHA-256 to stderr and isolates the scanner cache by
that digest. A matching archive uses the normal verified installation and cache.
Local runs do not count as verification. The `fuzz` profile, campaign driver and
release checks always use the published pin.

## Campaign inputs and results

Each run copies the
current `src`, `VERSION` and root `odin-fuzz.json` into `.work/fuzz/target`.
`test/fuzz/*.json` stores seed projects as path-to-source mappings, materialized
under that target's `inputs/`. Each seed package passes compiler checks before
exploration. Fixture source remains data in the repository so ordinary self-lint
does not analyze deliberate violations as part of its own saved project graph.

The driver verifies that the current compiler belongs to this checkout's
selected profile before preparing the seeds. It uses a restricted environment;
ambient `PATH`, `ODIN`, `ODIN_FUZZ*`, scanner caches and compiler/tool overrides
must not substitute a tool. On Linux it checks the selected store path against
the offline evaluation of the pinned environment. Preparation alone is not
instrumented coverage.

The configuration declares a free-argument CLI launch and fixed-root launches
for aliases/callers, transaction/publication state, conditional declarations and
parser recovery, and mapped analysis-only collection imports. Explicit file
lists expose mutable source inputs. Fixed roots keep the CLI's whole-project
analysis small. Fixed argument launches preserve those roots; the free-argument
launch explores option handling separately. No alternate analysis API is used. Make propagates per-invocation `ODIN_FLAGS`
to seed checks and compiler-backed fixtures without changing the required check
flags; direct driver callers may set the same environment variable.

Persistent coverage-winning cases live in `.local/fuzz/corpus`. Unique reports,
diagnostics and self-contained reproducer bundles live under
`.work/fuzz/runs/runs/`. `verification.json` beside each safe `summary.json` records the
linter version, Git revision, hashes of the actual staged sources/configuration,
compiler and fuzzer paths, lock hash, budget, seed and process outcome.
Preserve necessary evidence and source/configuration hashes outside `.work/`.
Git HEAD alone does not identify uncommitted changes. Resolved historical runs
are not permanent archives.

The gate requires `coverage_mode=llvm_sancov`, nonzero first-party edge feedback
and successful executions for every configured launch, matched by name and path
exactly once. Confirmed findings and workspace errors fail the gate even if the
tool exits successfully. An ASan-only fallback fails this gate. The budget must
be finite and positive. Budgets bound exploration, not compilation and confirmation;
tests make no timing or throughput assertions. A clean run is bounded evidence,
not proof of semantic correctness. Source mutations may be invalid and reject
normally with exit 2; lint findings exit 1 and are also normal target behavior.

## Findings and assertions

Use internal assertions for checkable implementation assumptions, especially
summary retention, graph transformations and source-position restoration. Keep
uncertain target behavior conservative and normal invalid inputs recoverable.
Assertions must never manufacture stronger FRP policy or memory-safety claims
about analyzed programs.

The project gate reads only the safe `summary.json`. The upstream `GUIDE.md`
documents the `doctor`, `scan` and `explore` commands. Findings or setup failures
stop the gate. A summary alone does not establish the cause of a failure.

For a confirmed finding, retain the identity and inputs, reduce it into a
deterministic Odin/CLI regression, and compiler-check a semantic reproducer in
its actual configuration. Parser or input robustness failures remain distinct from wrong-policy
diagnostics. Rerun affected checks and the instrumented gate after fixes. Timeouts
and unconfirmed signals require triage; they are not confirmed bugs.

Confirm the required Odin compiler commit (`709b1cf51`/`709b1cf`) with
`./tool/dev odin version` before verification. Compiler upgrades require an
explicit compatibility update and matching instrumentation. Keep reports and
persistent corpus in the machine-local area.

## Retention

Temporary targets, discovery and generated runs remain under `.work/fuzz/`.
Before finishing a task, retain only necessary, minimal anonymized corpus and
reproducible finding evidence under `.local/fuzz/`; discard regenerable snapshots
and resolved reports. Never retain consumer source, identifying paths or business
data, including in machine-local evidence. Retained summaries
must state their source/configuration identity and actual validation limits.
