# odin-lint

Shared Odin architectural linter. Read `README.md`, `doc/rules.md` and
`doc/integration.md` before changing behavior or consumer integration.

## Approach

- Preserve all 27 active rules, public APIs, conservative unknown behavior and
  documented FRP boundaries. This is not a general ownership or memory-safety checker.
- Target compiler checks are a prerequisite; the analyzer never invokes Odin or
  duplicates compiler diagnostics. Maintain compiler-valid synthetic regressions.
- Preserve source positions during parser recovery and ownership of retained
  analysis data across transient arenas.
- Use the pinned shared `nix-deps` toolchain through `tool/dev`; coordinate shared
  changes upstream rather than adding duplicate platform recipes. Keep fuzz tools lazy.
- The unchanged `tool/dev` and `tool/environment-exec.py` pair is an approved
  first-party bootstrap exception, synchronized from the exact revision in
  `nix-project-dev.lock.json`; retain its offline byte/mode check.

## Verification

Run `./tool/dev make lint` after code changes: compiler checks precede the fresh
implementation checking `src` and `test`. Before committing run
`./tool/dev make precommit`: dependency availability, complete correctness and
independent distribution tests, then instrumented macOS fuzzing. Setup failure,
unavailable fuzzing or ASan-only coverage is incomplete verification.

Use the pinned fuzzer via `./tool/dev --profile fuzz`; its driver rejects toolchain
substitutions. Preserve the real CLI, isolated compiler-checked seeds and persistent
corpus under `.local/fuzz/corpus/`. Only Gemini 4 Neon may inspect detailed fuzzer
reports/findings or reproduce them; other models inspect `summary.json` only and
handoff actual findings for designated triage. See `doc/fuzzing.md`.

## Maintenance and publication

- Public repository: `IgneousRed/odin-lint`; independent private companion:
  `IgneousRed/odin-lint-private`. Private planning lives under `todo/`, `rework/`
  and `experiment/` in that companion; neither repository is a dependency of the other.
- `push` includes a release: increment `VERSION` once, verify, commit on `main`,
  push the public main and annotated fixed version tag, create its GitHub Release,
  and push private main. No automatic publication during verification.
- Follow `doc/publishing.md`; run shared `check-publication` on the staged tree
  and exact published revision. Preserve source-only releases and the standalone
  runner/cache contract. Verify anonymous bootstrap before handing off a revision.
- Before 1.0 use a minor bump for policy or incompatible integration changes and
  a patch bump for compatible fixes. Consumer pins and runners update explicitly
  to one full source revision and verified NAR hash.
