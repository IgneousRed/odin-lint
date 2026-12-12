{
  description = "Locked local tools and source-independent odin-lint package";

  inputs = {
    nix-deps.url = "github:IgneousRed/nix-deps/008499df770f25474e93888ac34eb1ce02e77929";
    nixpkgs.follows = "nix-deps/nixpkgs";
  };

  outputs = { self, nix-deps, nixpkgs }:
    let
      systems = [ "aarch64-darwin" "x86_64-linux" ];
      forSystems = nixpkgs.lib.genAttrs systems;
      environment = system: withFuzzer:
        assert !withFuzzer || system == "aarch64-darwin";
        let
          pkgs = nix-deps.lib.pkgs.${system};
          toolchain = nix-deps.lib.toolchain.${system};
          python = toolchain.python;
          fuzzSource = pkgs.callPackage ./nix/odin-fuzz-source.nix { };
          # Evaluate upstream recipe code without import-from-derivation, while
          # retaining the canonical payload derivation and exact package reuse.
          fuzzRecipeTree = builtins.fetchTree {
            type = "github";
            inherit (fuzzSource) owner repo rev;
            narHash = fuzzSource.hash;
          };
          fuzzer = pkgs.callPackage (fuzzRecipeTree.outPath + "/nix/package.nix") ({
            inherit (toolchain) odin llvmPackages;
            inherit (fuzzSource) src version;
            patches = [ ];
          } // pkgs.lib.optionalAttrs (system == "aarch64-darwin") {
            python3 = python;
          });
          tools = [
            toolchain.odin
            nix-deps.packages.${system}.check-publication
            nix-deps.packages.${system}.check-deps
            pkgs.gnumake
            (toolchain.git or pkgs.git)
            python
            toolchain.llvmPackages.clang
            toolchain.llvmPackages.llvm
          ] ++ pkgs.lib.optionals withFuzzer [ fuzzer ];
          variables = {
            ODIN = "${toolchain.odin}/bin/odin";
            ODIN_ROOT = "${toolchain.odin}/share";
            PYTHON = "${python}/bin/python3";
            PYTHONDONTWRITEBYTECODE = "1";
            PYTHONNOUSERSITE = "1";
          } // pkgs.lib.optionalAttrs withFuzzer {
            ODIN_FUZZ = "${fuzzer}/bin/odin-fuzz";
          };
          unset = [ "PYTHONHOME" "PYTHONPATH" "VIRTUAL_ENV"
            "ODIN_FUZZ_SCANNER" "ODIN_FUZZ_SCANNER_CACHE" ]
            ++ pkgs.lib.optionals (!withFuzzer) [ "ODIN_FUZZ" ];
          manifest = pkgs.writeTextDir "share/project-environment.json" (builtins.toJSON {
            schema = 1;
            inherit variables unset;
          });
          package = pkgs.buildEnv {
            name = "odin-lint-${if withFuzzer then "fuzz" else "dev"}-environment";
            paths = tools ++ [ manifest ];
            pathsToLink = [ "/bin" ];
            postBuild = ''
              mkdir -p "$out/share"
              ln -s ${manifest}/share/project-environment.json "$out/share/project-environment.json"
            '';
          };
        in
        { inherit pkgs toolchain python tools variables unset package; };
    in
    {
      # Lazy component identities for portable native-unit verification/reuse.
      lib.nativeToolchain = forSystems (system: (environment system false).toolchain);

      packages = forSystems (system:
        let
          inherit (environment system false) pkgs toolchain package;
          binary = pkgs.callPackage ./nix/package.nix ({
            odin = toolchain.odin;
            src = self;
            revision = self.rev or "unknown";
            development = !(self ? rev);
          } // pkgs.lib.optionalAttrs (system == "aarch64-darwin") {
            stdenv = toolchain.llvmPackages.stdenv;
          });
        in
        {
          default = binary;
          odin-lint = binary;
          dev-environment = package;
        } // pkgs.lib.optionalAttrs (system == "aarch64-darwin") {
          fuzz-environment = (environment system true).package;
        });

      devShells = forSystems (system:
        let
          inherit (environment system false) pkgs variables unset package;
        in
        {
          default = pkgs.mkShellNoCC (variables // {
            packages = [ package ];
            PROJECT_NIX_ENVIRONMENT = toString package;
            shellHook = "unset " + pkgs.lib.concatStringsSep " " unset;
          });
        } // pkgs.lib.optionalAttrs (system == "aarch64-darwin") {
          fuzz = let selected = environment system true; in
            pkgs.mkShellNoCC (selected.variables // {
              packages = [ selected.package ];
              PROJECT_NIX_ENVIRONMENT = toString selected.package;
              shellHook = "unset " + pkgs.lib.concatStringsSep " " selected.unset;
            });
        });
    };
}
