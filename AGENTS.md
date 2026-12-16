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
- Use the [project toolchain](README.md#build-and-use) through `tool/dev`.
  Validate compiler, SDK, pin and launcher integrity when changing setup.
  Keep instrumentation lazy and use the locked release profile.

## Verification

Review the diff and select [checks by impact](README.md#verification). Reuse
results for unchanged inputs and environments. Inspect documentation changes.
For affected Odin targets, run compiler checks before fresh self-lint and test
changed behavior. Check distribution when packaging or consumer contracts change.
Run instrumented macOS fuzzing for robustness or campaign changes and releases.
Setup failure, unavailable required fuzzing or ASan-only coverage is incomplete.

Run online `./tool/check-deps` only for dependency pin or recipe changes,
requested dependency maintenance and releases. Preserve pin integrity checks
and staged publication review. Releases require `./tool/dev make release-check`
(dependency availability, full verification, distribution and fuzzing).

Use the pinned fuzzer via `./tool/dev --profile fuzz`; its driver rejects toolchain
substitutions. Preserve the real CLI, isolated compiler-checked seeds and persistent
corpus under `.local/fuzz/corpus/`. Only Gemini 4 Neon may inspect detailed fuzzer
reports/findings or reproduce them; other models inspect `summary.json` only and
handoff actual findings for designated triage. See `doc/fuzzing.md`.

## Maintenance and publication

- Public destination: `IgneousRed/odin-lint`. Publish companion material only
  to the separately configured approved companion remote.
- `push` includes a release: increment `VERSION` once, verify, commit on `main`,
  push the public main and annotated fixed version tag, create its GitHub Release,
  and push private main. No automatic publication during verification.
- Follow `doc/publishing.md`; run `tool/check-publication` on the staged tree
  and exact published revision. Preserve source-only releases and the standalone
  runner/cache contract. Verify anonymous bootstrap before handing off a revision.
- Before 1.0 use a minor bump for policy or incompatible integration changes and
  a patch bump for compatible fixes. Consumer pins and runners update explicitly
  to one full source revision and verified NAR hash.
