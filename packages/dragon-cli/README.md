# Dragon CLI

The managed desktop manifest delivers `dragon-cli` from
[`packages/theme-runtime/.local/bin/dragon-cli`](../theme-runtime/.local/bin/dragon-cli).
This directory does not supply a separate installation. Install the declared
managed desktop with `./install --host HOST --user USER` from the repository root.

On a managed desktop, run `dragon-cli --help` for installed actions. Theme
repository updates are separate from host updates. Display-manager selection
is [Ansible-owned](../../docs/SDDM_THEME.md), not a desktop CLI action.
