# Ownership Review: Batches 1-5

Historical review, not current role ownership or a qualification gate:
NetBird is retired; OpenFortiVPN sources remain archived and unselected by
active hosts. Current fingerprint and resolved opt-in
contracts are in `hosts/README.md`; a safe managed fingerprint PAM owner
remains unresolved.

## Scope

This review extends the ownership-overlap check through the full implemented hot-path set before broader edge-case work and larger chezmoi cutover proceeds.

Reviewed batches:

- batch 1: `base`, `packages`, `users`
- batch 2: `sddm`
- batch 3: `hyprland`
- batch 4: `fingerprint`, `nvidia`, `amd_gpu`
- batch 5: `tlp`, `resolved`, `openfortivpn`

## Findings

No direct ownership violations were found in the implemented batch contracts.

The batch-5 split remains consistent with the earlier batch reviews:

- `tlp` stays limited to laptop power-policy system state.
- `resolved` stays limited to systemd-resolved configuration and service state.

The current full hot-path split is coherent:

- `base` owns minimal baseline state.
- `packages` owns portable package-profile installation.
- `users` owns local users and required admin-group membership.
- `sddm` owns display-manager theme and service state only.
- `hyprland` owns only the system session substrate.
- `fingerprint` owns explicitly selected device state, not PAM policy.
- `nvidia` and `amd_gpu` own driver and resume behavior.
- `tlp` owns laptop power-policy system state.
- `resolved` owns resolved configuration and service state.

## Residual risks

The remaining risks are no longer about obvious Ansible role overlap.

The current seams that still need care are:

- sudo, polkit and local-login fingerprint outcomes lack a safe managed PAM
  provider; Hyprlock's separate native fprintd path remains unqualified.
- `resolved` is selected by capability and consumes explicitly declared payloads.
- the largest remaining architecture risk is still partial ownership during Stow-to-chezmoi cutover of `$HOME`.

## Review result

The batch-1 through batch-5 contracts are acceptable to continue from.

The current architecture is ready to proceed into additional parity completion work, edge-case cleanup, and follow-on simplification.

The old host bringup catalog is not a current completion gate. Native fleet
qualification and separately authorized cutover remain open.
