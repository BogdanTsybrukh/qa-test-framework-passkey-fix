{
  description = "E2E + API Test Automation Framework with Playwright";

  nixConfig = {
    substituters = [
      "https://cache.nixos.org"
      "https://nix-community.cachix.org"
      "https://nix-cache-dev.corp.tooling.opaque-int.com/opaque"
    ];
    trusted-public-keys = [
      "cache.nixos.org-1:6NCHdD59X431o0gWypbMrAURkbJ16ZPMQFGspcDShjY="
      "nix-community.cachix.org-1:mB9FSh9qf2dCimDSUo8Zy7bkq5CX+/rkCWyvRCYg3Fs="
      "opaque:VxHSDCiWBdYUnyYHsZ7BPLfx4TnYgwYBRgG4pyzGUEc="
    ];
    netrc-file = ./nix/netrc;
  };

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    blueprint = {
      url = "github:numtide/blueprint/main";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    hk = {
      url = "git+https://github.com/jdx/hk?ref=refs/tags/v1.38.0";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    nixpkgs-pkl.url = "git+https://github.com/NixOS/nixpkgs?ref=refs/pull/494791/head&shallow=1";
  };

  outputs =
    inputs:
    inputs.blueprint {
      inherit inputs;
      prefix = "nix/";
    };
}
