{
  description = "Odin Lint x86_64 Linux compatibility environment";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/58ac2f0e900fb9d4929b18f4e4c5864aeabeb978";

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
      llvmPackages = pkgs.llvmPackages_22;
      inherit (pkgs) lib;
      # Preserve Odin's Linux bindings as well as the parser/compiler revision.
      raylibStatic = (pkgs.raylib.override { sharedLib = false; }).overrideAttrs (old: {
        cmakeFlags = builtins.filter (f: !(lib.hasPrefix "-DUSE_EXTERNAL_GLFW=" f)) old.cmakeFlags
          ++ [ "-DUSE_EXTERNAL_GLFW=OFF" ];
      });
      odin = assert pkgs.odin.version == "dev-2026-11a" && pkgs.raylib.version == "6.2"
        && llvmPackages.llvm.version == "22.1.8";
        (pkgs.odin.override { inherit llvmPackages; }).overrideAttrs (old: {
          version = "dev-2026-12";
          src = pkgs.fetchurl {
            name = "Odin-709b1cf510c95f4890976aae2f57e06e2efde230.tar.gz";
            url = "https://codeload.github.com/odin-lang/Odin/tar.gz/709b1cf510c95f4890976aae2f57e06e2efde230";
            sha256 = "c8a856c67d07dbc7990b965fa6cf39b9843a3af1883db466da9dfeffd2ae562f";
          };
          # The catalog's Darwin linker patch targets November source and
          # doesn't apply to December. This environment builds only for Linux.
          patches = builtins.filter (p:
            !(lib.hasSuffix "system-raylib.patch" (toString p)
              || lib.hasSuffix "darwin-remove-impure-links.patch" (toString p))) old.patches;
          postPatch = old.postPatch + ''
            substituteInPlace build_odin.sh \
              --replace-fail 'GIT_DATE=$(date +"%Y-%m")' 'GIT_DATE=2026-12
            CPPFLAGS="$CPPFLAGS -DGIT_SHA=\"709b1cf51\""'
          '';
          postInstall = (if (old.postInstall or null) == null then "" else old.postInstall) + ''
            rm -rf $out/share/vendor/raylib/linux $out/share/vendor/raylib/linux-arm64
            mkdir -p $out/share/vendor/raylib/linux
            ln -s ${raylibStatic}/lib/libraylib.a $out/share/vendor/raylib/linux/libraylib.a
            ln -s ${lib.getLib pkgs.raylib}/lib/libraylib.so $out/share/vendor/raylib/linux/libraylib.so.620
          '';
        });
      tools = [ odin pkgs.python315 pkgs.git pkgs.gnumake llvmPackages.clang llvmPackages.llvm ];
      environment = pkgs.buildEnv {
        name = "odin-lint-dev-environment";
        paths = tools;
        pathsToLink = [ "/bin" ];
        # Keep the exact catalog available for subsequent offline evaluation.
        postBuild = "ln -s ${nixpkgs.outPath} $out/catalog";
      };
      binary = pkgs.callPackage ./nix/package.nix {
        inherit odin;
        src = self;
        revision = self.rev or "unknown";
        development = !(self ? rev);
      };
    in {
      packages.${system} = {
        default = binary;
        odin-lint = binary;
        dev-environment = environment;
      };
      devShells.${system}.default = pkgs.mkShellNoCC {
        packages = tools;
        PROJECT_NIX_ENVIRONMENT = toString environment;
        ODIN = "${odin}/bin/odin";
        ODIN_ROOT = "${odin}/share";
        PYTHON = "${pkgs.python315}/bin/python3";
      };
    };
}
