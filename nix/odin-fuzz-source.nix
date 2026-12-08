# Canonical full-public source declaration for published odin-fuzz 0.7.0.
{ fetchFromGitHub }:
let
  owner = "IgneousRed";
  repo = "odin-fuzz";
  version = "0.7.0";
  rev = "c76c31cda00c32c5bc3a5b39a79408be718c163f";
  hash = "sha256-8f78ME9fy8gLd98Rym55Se1DjmYLMLdzHZyZo9ieXJI=";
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
