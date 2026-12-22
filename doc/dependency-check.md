# Checking dependencies

Run directly with Python 3.9 or later, including in a source archive:

```sh
./tool/check-deps --offline
./tool/check-deps
```

Both commands are read-only. Neither activates the development environment,
installs anything, builds tools or edits pins. The offline check validates
the [native lock](../tool/native.lock.json) against the actual tools, matching
Odin source declarations, Linux catalog lock and
[odin-fuzz lock](../tool/odin-fuzz.lock.json). It does not certify installed
tools or downloaded bytes. Setup verifies those separately.

Keep Homebrew versions and formula revisions in the native lock. Update its
SHA-256 entries when the corresponding tools change. The launchers remain
standalone and the audit reads neither the README nor integration instructions.

## Local inputs

The same [local selection](fuzzing.md#try-local-odin-fuzz-changes-apple-silicon)
works without installing or running odin-fuzz:

```sh
./tool/check-deps --local odin-fuzz=/path/to/checkout --offline
./tool/check-deps --local odin-fuzz=/path/to/locked.tar.gz
```

The last `--local odin-fuzz=PATH` wins. CLI paths start at the invoking
directory. Ignored `.local/deps.json` paths start at the project root.
No checkout is discovered automatically. A missing or incompatible selection
fails before any network request.

Local results appear first. Checkout identity covers the actual runtime files,
including uncommitted edits, with the same SHA-256 as the launcher. A checkout
version is self-reported, not proof of a published release. An archive must
match the locked archive SHA-256. These two kinds of hashes are not comparable.

## Published inputs

The online check adds anonymous lookups using curl and Git. It resolves
GitHub's latest stable Odin and odin-fuzz release tags to commits, checks the
stable NixOS 26.11 channel and reports Homebrew stable versions and revisions.
A different revision alone does not establish which is newer. An update or
hold is informational. Lookup failures and a changed commit for the same
release tag fail the check without suppressing other results.

Keep the compiler revision matched to the parser, and LLVM and LLD matched
to the shared Odin build. Verify scanner instrumentation and coverage before
upgrading. Linux catalog changes require a Linux build preserving the LLVM
and Raylib ABI. Retain verified inputs for offline rebuilds.

The pre-commit hook runs `./tool/check-deps --offline --staged` on the Git
index. The release gate runs `./tool/check-deps --published` online before
verification and fuzzing. Neither consults local development overrides.
