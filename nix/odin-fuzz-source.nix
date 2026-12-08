# Canonical full-public source declaration for published odin-fuzz 0.7.1.
{ fetchFromGitHub }:
let
  owner = "IgneousRed";
  repo = "odin-fuzz";
  version = "0.7.1";
  rev = "3dcac262fd40b90ff08cc287472c6eab8d379311";
  hash = "sha256-uWXzgrc3Ihq5oGeDHxE81Lh7LSPrTJKbHYcmclvgkP4=";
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
