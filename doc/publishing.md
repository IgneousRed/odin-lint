# Publishing and releases

Source repository: [IgneousRed/odin-lint](https://github.com/IgneousRed/odin-lint).
The native launcher and publication checker use the [MIT license](../tool/LICENSE.native).
The linter is released under the [Zero-Clause BSD license](../LICENSE): unrestricted
use, copying, modification and redistribution, with or without a fee, as is and
without warranty.

Select [checks by impact](../README.md#verification)
for ordinary changes. Reuse matching evidence and verify new interactions after integration.

Releases distribute source with fixed version tags and full commit-SHA pins.
Consumers build their chosen revision with the canonical Nix package or the
standalone runner and documented Odin compiler. Prebuilt binaries, installers
and a Marketplace action are outside the current distribution scope.

## Publishing

Publish only portable source, tests, reviewed build recipes and documentation.

Enable the pre-commit and pre-push hooks with `git config core.hooksPath .githooks`.
They check the index and exact outgoing revisions respectively.
Run only missing checks manually with Python 3.9 or later and Git.
Replace `HEAD` with the outgoing revision if different:

```sh
./tool/check-deps --offline --staged
./tool/check-publication --staged
./tool/check-publication --revision HEAD
```

The staged check inspects indexed bytes, not unrelated ignored/untracked files.
The revision check scans the full history of the specified commit or tag.
Use a full checkout. Review outgoing changes manually too: the checks cannot
identify every possible disclosure. The pre-push hook permits only explicitly approved main/release
refs to the public destination; never mirror-push local recovery refs.
When existing content is reclassified to lower visibility, identify affected
owned history/tags, source archives and pinned consumers before coordinated
sanitation. Do not claim erasure of host caches, forks or other clones.

Review the publication diff. Run the online [dependency report](dependency-check.md)
only for dependency changes, requested dependency maintenance and release preparation.
Report available updates without silently changing the locks. Network or
unsupported-source errors leave that check incomplete. The full suite includes an
independent consumer installation with a local Git transport fixture. It does
not prove that the GitHub URL is available.

Publish locally verified source on `main`. Run the documented consumer bootstrap
against the real GitHub repository from a fresh project without GitHub credentials
and confirm the reported SHA before distributing the revision. Verification is
local; there is no GitHub Actions workflow or hosted-check release prerequisite.

## Local toolchain and verification

Follow [setup](../README.md#build-and-use) from a clean checkout. Confirm
`./tool/dev odin version` and `./tool/dev odin report` before verifying. Run
the offline launcher tests when changing compiler provisioning. Verify release
inputs from a clean export with public downloads, including the separate
[fuzzing setup](fuzzing.md), and audit outgoing links and release notes.

Update the compiler pin, compatibility docs and fixture checks together. The exact
pin reflects parser and boundary-model compatibility. Validate a new host or
compiler with its actual targets, collections and defines before claiming support.
Every release requires the online dependency report, compiler checks, freshly built
self-lint, the full Odin/CLI/distribution suite and instrumented macOS fuzzing.

Each consuming project retains its own compiler entry points, collections,
defines and targets, then calls its pinned native package or standalone runner.
Neither local verification nor the linter requires a separate project checkout.

## Release identity and compatibility

`VERSION` identifies the source version. Before 1.0, increment the minor version
for added rules, policy changes or incompatible CLI/integration changes, and the
patch version for fixes that preserve documented policy. Fixes can change
findings; describe diagnostic changes in release notes. Leave updates to each
consumer's explicit commit-pin change.

For a release, update `VERSION`, document changes and the supported toolchain,
run `./tool/dev make release-check`, commit, and validate the public consumer bootstrap for that
commit. Tag that locally verified commit as `vVERSION` and publish its notes.
Keep public release tags fixed.
Consumers resolve the release to a full SHA and record that immutable pin.
`--version` prints the version and embedded source revision; the runner always
stamps the fetched SHA. The Nix package requires and embeds the exact payload SHA;
its local development output uses `unknown` when a clean source revision is not
available. Direct compiler builds report `unknown` unless
`ODIN_LINT_REVISION` is supplied; Make stamps Git HEAD or accepts `REVISION` for
source archives.

New release, verification and audit records identify the linter version and
source revision, configurations and outcomes.

No automatic release, repository creation or push occurs during verification.
