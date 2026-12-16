# Dependency availability

Run `./tool/dev ./tool/check-deps` for dependency changes, requested maintenance
and releases. The release target includes this report. It reads the project pins
and checks public release metadata without credentials or installing anything.
A network failure leaves the online report incomplete. Use
`./tool/dev ./tool/check-deps --offline` for local pin shape checks only.

- [Apple Silicon](../README.md#apple-silicon): the launcher locks the official
  Odin source, installed tree, Homebrew LLVM/LLD, SDK and Python version. The compiler commit is a
  parser compatibility requirement, not a floating monthly release.
- [Linux](../README.md#linux-x86_64): `flake.nix` and `flake.lock` pin NixOS/nixpkgs
  directly. The catalog must preserve the compiler revision, LLVM and Raylib ABI.
- [Instrumentation](fuzzing.md): the separate source lock selects the supported
  public CLI. Validate its compiler, scanner and coverage before upgrading.

The report compares availability, not compatibility. Setup verifies downloaded
bytes. Build and test the affected targets before changing a pin. Keep the
verified inputs after setup; cleaning builds must not require a new download.
