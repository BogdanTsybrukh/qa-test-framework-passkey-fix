{ flake, system }:
let
  inherit (flake.devShells.${system}) default playwright;
in
default.overrideAttrs (old: {
  env = old.env // {
    inherit (playwright)
      PLAYWRIGHT_BROWSERS_PATH
      PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS
      ;
  };
})
