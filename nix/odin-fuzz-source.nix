# Canonical full-public source declaration for published odin-fuzz 0.6.0.
{ fetchFromGitHub }:
let
  owner = "IgneousRed";
  repo = "odin-fuzz";
  version = "0.6.0";
  rev = "33fa44ac484609ca5ae831fbc05a74c5e99ead35";
  hash = "sha256-yRPDca+KYpRKN1NpjQliBISXwwB/nyj/Q7Xr5F5LoLE=";
in
{
  inherit
    owner
    repo
    version
    rev
    hash
    ;
  src = fetchFromGitHub {
    inherit
      owner
      repo
      rev
      hash
      ;
  };
}
