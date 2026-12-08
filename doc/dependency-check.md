# Dependency availability checks

`nix-deps` supplies the shared `check-deps` command through the selected Nix
environment. Run it before every commit:

```sh
./tool/dev check-deps
# Equivalent project-root convenience wrapper:
./tool/check-deps
```

It reads exact GitHub revisions and NAR hashes from `flake.lock` and reports
upstream availability without changing pins. `--offline` validates the locked
input shape without network access; it is not an upstream availability result.
Network errors leave the online check incomplete.

Availability is not compatibility certification. Shared native/compiler updates
belong to `nix-deps`; consumers follow its catalog and compare actual derivation
and output identities before realization. The optional fuzzer source is pinned
separately in `nix/odin-fuzz-source.nix` and must be reviewed explicitly when it is
upgraded. The flake-input checker does not certify that separate payload pin.

The command reuses the selected locked Python and Git. The project no longer
vendors a checker or exports the former `lib.dependencyCheck`/runtime update
manifest. Fresh setup realizes the reviewed environment using the normal
`tool/dev` entrypoint; there is no ambient Python or sibling-checkout dependency.
