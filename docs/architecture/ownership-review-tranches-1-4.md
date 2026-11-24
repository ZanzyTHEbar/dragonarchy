# Ownership Review: Batches 1-4

Historical review: the fingerprint PAM ownership claim below is superseded by
the current opt-in contract in `hosts/README.md`.

## Scope

This review checks the first four hot-path batches for ownership overlap before broader user-state migration expands.

Reviewed batches:

- batch 1: `base`, `packages`, `users`
- batch 2: `sddm`
- batch 3: `hyprland`
- batch 4: `fingerprint`, `nvidia`, `amd_gpu`

## Findings

No direct ownership violations were found in the implemented batch contracts.

The current split is consistent:

- `base` remains limited to minimal host baseline state.
- `packages` remains limited to portable package-profile ownership.
- `users` remains limited to local account and default group ownership.
- `sddm` owns display-manager theme and service state only.
- `hyprland` owns only system session-substrate packages and validation.
- `fingerprint` owns selected device state; it no longer edits PAM files.
- `nvidia` and `amd_gpu` own driver, module, and GPU resume behavior only.

## Residual risks

The current architecture is clean, but these seams still need attention:

- A safe managed fingerprint PAM implementation remains unresolved; sudo,
  polkit and local-login fingerprint outcomes are unsupported and fail closed.
- `amd_gpu` owns GPU-tool polkit rules when present. Future non-GPU polkit policy must not drift into the GPU roles.
- `hyprland` still references user-session files and scripts that are not yet chezmoi-owned. This is not a role overlap, but it is still a migration gap.

## Review result

The batch-1 through batch-4 contracts are acceptable to continue from.

The next architectural risk is no longer role overlap inside Ansible.

The next architectural risk is partial ownership between legacy Stow-managed `$HOME` content and future chezmoi-managed `$HOME` content during cutover.
