{ pkgs, perSystem }:
pkgs.mkShellNoCC {
  packages =
    (builtins.attrValues {
      inherit (pkgs)
        # base packages
        uv
        sops
        jq
        cowsay
        attic-client
        azure-cli

        # linters and formatters
        shellcheck
        actionlint
        yamllint
        nil
        typos
        nixf-diagnose
        tombi
        ghalint
        nixfmt
        deadnix
        mdformat
        taplo
        biome
        shfmt
        yamlfmt
        pinact
        zizmor
        gh
        ;
    })
    ++ [
      perSystem.nixpkgs-pkl.pkl
      perSystem.hk.hk
    ];

  env =
    (pkgs.lib.optionalAttrs pkgs.stdenv.isLinux {
      # Python libraries often load native shared objects using dlopen(3).
      # Setting LD_LIBRARY_PATH makes the dynamic library loader aware of libraries without using RPATH for lookup.
      LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath [
        pkgs.stdenv.cc.cc
      ];
    })
    // {
      SOPS_AZURE_KEYVAULT_URLS = "https://kv-corp-sd8j.vault.azure.net/keys/sops-kv-corp-sd8j/cce212d968b94aeaa5b5752acfd6885a";
    };
  shellHook = ''
    # Undo dependency propagation by nixpkgs
    unset PYTHONPATH

    if ! command -v direnv >/dev/null 2>&1; then
      echo "direnv not installed or configured; please:"
      echo "1. install: https://direnv.net/docs/installation.html"
      echo "2. hook: https://direnv.net/docs/hook.html"
      echo "3. run `direnv allow .`"
      exit 1
    fi

    set +u
    if [ -z "$IS_IN_DIRENV" ]; then
      echo "this devshell should _only_ be invoked via direnv"
      exit 1
    fi
    set -u
  '';
}
