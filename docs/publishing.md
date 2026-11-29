# Publishing and releases

Source repository: [IgneousRed/odin-lint](https://github.com/IgneousRed/odin-lint).
The code is released under the [Zero-Clause BSD license](../LICENSE): unrestricted
use, copying, modification and redistribution, with or without a fee, as is and
without warranty.

Compiler checks, self-lint and
the full Odin/CLI suite, including independent distribution tests, remain required
for code changes.

Releases distribute source with fixed version tags and full commit-SHA pins.
Consumers build their chosen revision with the canonical Nix package or the
standalone runner and documented Odin compiler. Prebuilt binaries, installers
and a Marketplace action are outside the current distribution scope.

## Publishing

Publish only the self-contained source, tests and project documentation.
Audit complete outgoing ancestry, owned published refs and blob contents, not only the
final tree or newly uploaded range. Run
`./scripts/dev python3 scripts/publication-guard.py` before pushing; the tracked
pre-push hook checks complete ancestry against the approved destination and path
whitelist. Review content for consumer data manually as well: path and file-type
checks cannot establish anonymity or detect every partial copy. Unknown paths
require review before extending the whitelist.
Never mirror-push or publish local recovery refs. Check the impact on tagged
archives and pinned consumers before replacing previously published source.
Removing a ref does not erase cached objects, forks or other clones.

Run `./scripts/dev make precommit` and review the publication diff. Before every
commit, run the read-only `./scripts/check-deps` update report; `precommit` runs
this first. Report available updates without silently changing the locks. Network
or unsupported-source errors leave that check incomplete. The full suite includes an
independent consumer installation with a local Git transport fixture. It does
not prove that the GitHub URL is available.

Publish locally verified source on `main`. Run the documented consumer bootstrap
against the real GitHub repository from a fresh project without GitHub credentials
and confirm the reported SHA before distributing the revision. Verification is
local; there is no GitHub Actions workflow or hosted-check release prerequisite.

## Local toolchain and verification

### Vendored launcher maintenance

`scripts/dev` and `scripts/environment-exec.py` are unmodified vendored files
from `nix-deps`, using the logical source name `nix-project-dev`.
`nix-project-dev.lock.json` records their source version,
exact commit and SHA-256 digests. Keep the lock in source exports alongside the
executables. Activation reads neither this lock nor the owner repository; each
project still owns its Nix recipes, profiles and source allowlist.

Keep both launchers synchronized with the pinned source.
`./scripts/dev python3 scripts/test-dev.py` checks
their bytes and executable modes against the tracked lock offline, without Git
or the owner checkout. It also retains this project's capture-root contract and
stronger private-input and declared-shell checks; generic launcher behavior is
covered by the pinned owner's common suite.

### Compiler and project checks

Use the Odin dev-2026-11a compiler commit `9a6991685`/`9a69916` documented in
README. Use the locked environment through `scripts/dev`, which supplies the
compiler from the pinned `nix-deps` input, with LLVM 23.1.6 on Apple Silicon
macOS and the separate LLVM 22 recipe on Linux. Native Linux builds are
unverified. Confirm the selected compiler with `./scripts/dev odin version` and
`./scripts/dev odin report`; see
[fuzzing setup](fuzzing.md). Python tooling uses the standard library without an
arbitrary minor-version support floor.

Update the compiler pin, compatibility docs and fixture checks together. The exact
pin reflects parser and boundary-model compatibility. Validate a new host or
compiler with its actual targets, collections and defines before claiming support.
Compiler checks, freshly built self-lint, the Odin/CLI/distribution suite and
macOS fuzzing remain local verification requirements through `./scripts/dev make precommit`.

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
run `./scripts/dev make precommit`, commit, and validate the public consumer bootstrap for that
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
