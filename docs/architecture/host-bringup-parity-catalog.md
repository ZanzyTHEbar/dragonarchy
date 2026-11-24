# Host Bringup Parity Catalog

**Historical rollout snapshot, not an active catalog or checklist.** The
remaining text records earlier mappings and proposals, including archived host
paths and superseded ownership claims. Do not use it to select roles, complete
parity, or authorize bringup. NetBird has been explicitly retired. The
OpenFortiVPN role and utility sources are retained for archived reference; no
active host selects them.
The active fleet is `firedragon`, `microdragon`, `opencode-runtime`, and
`ubuntu-mobile-dev`; `dragon` and `goldendragon` are archived.

Use [host-model.md](host-model.md), the inventory and
[hosts/README.md](../../hosts/README.md) for current declarations and opt-in
contracts. Native fleet qualification remains open. No active host selects
fingerprint; safe managed PAM ownership and real-device authentication
qualification remain open. `resolved` payloads are declared in inventory, not
selected by hostname.

## Purpose

This document catalogs what remains to reach full host bringup parity after the managed-host pivot to Ansible + chezmoi.

The goal is not a vague migration summary.

The goal is a host-by-host implementation catalog of:

1. legacy source files and behaviors that still matter
2. current Ansible + chezmoi ownership and coverage
3. exact remaining parity gaps
4. a surgical checklist to reach 1:1 bringup parity

## Comparison basis

The comparison uses these facts:

- `main` has no `infra/` control plane
- `./install` is the canonical managed-host entrypoint
- `./install.sh` is deprecated and guarded for managed hosts
- host trees under `hosts/<host>/etc` and `hosts/<host>/dotfiles` are canonical payload sources consumed by Ansible roles and chezmoi manifests until fully absorbed or explicitly retained
- the current branch adds the new architecture primarily under:
  - `infra/ansible/`
  - `infra/chezmoi/`
  - `infra/packer/`

That means most parity analysis is:

- legacy shell behavior that remains as reference or recovery path
- versus inventory, roles, manifests, and validation in the current branch

## In-scope hosts

Current modeled hosts from `infra/ansible/inventory/hosts.yml`:

- `dragon`
- `firedragon`
- `goldendragon`
- `microdragon`

## Current new-architecture host mapping

### `dragon`

- groups: `arch`, `desktop`, `resolved`, `hyprland`, `sddm`, `amd_gpu`, `aio_cooler`, `netbird`, `v4l2loopback`, `power_sleep`
- host vars: `infra/ansible/inventory/host_vars/dragon.yml`
- capabilities: `aio-cooler`, `netbird`, `v4l2loopback`, `power_sleep`

### `firedragon`

- groups: `arch`, `desktop`, `laptop`, `tlp`, `asus`, `hibernation`, `resolved`, `hyprland`, `sddm`, `amd_gpu`, `netbird`
- host vars: `infra/ansible/inventory/host_vars/firedragon.yml`
- capabilities: `tlp`, `asus`, `hibernation`, `netbird`

### `goldendragon`

- groups: `arch`, `desktop`, `laptop`, `tlp`, `resolved`, `hyprland`, `sddm`, `fingerprint`, `nvidia`, `intel_gpu`, `fortinet_vpn`, `v4l2loopback`, `power_sleep`, `iwd`, `networkmanager`, `acpi_wakeup`
- host vars: `infra/ansible/inventory/host_vars/goldendragon.yml`
- capabilities: `tlp`, `fingerprint`, `fortinet_vpn`, `v4l2loopback`, `power_sleep`, `iwd`, `networkmanager`, `acpi_wakeup`

### `microdragon`

- groups: `debian`, `server`, `netbird`
- host vars: `infra/ansible/inventory/host_vars/microdragon.yml`
- capabilities: `netbird`

## Shared new-architecture ownership

Current role directories:

- `common`
- `base`
- `packages`
- `users`
- `sddm`
- `hyprland`
- `fingerprint`
- `nvidia`
- `intel_gpu`
- `amd_gpu`
- `tlp`
- `asus_laptop`
- `hibernation`
- `resolved`
- `netbird`
- `openfortivpn`
- `aio-cooler`
- `v4l2loopback`
- `power_sleep`
- `iwd`
- `networkmanager`
- `acpi_wakeup`

Current chezmoi scope is partial but now covers the first session-oriented slices plus zsh and devtool/SSH declarations:

- `infra/chezmoi/manifests/devtools-core.manifest`
- `infra/chezmoi/manifests/git-ssh.manifest`
- `infra/chezmoi/manifests/session-core.manifest`
- `infra/chezmoi/manifests/session-shell.manifest`
- `infra/chezmoi/manifests/session-zsh.manifest`

Current Packer scope is validation infrastructure, not host bringup ownership:

- `infra/packer/`

## Shared parity gaps

These gaps affect multiple hosts and must be understood before claiming 1:1 parity.

### 1. Top-level bringup path is replaced, legacy path still exists

Managed-host bringup now flows through:

- `./install`
- `infra/ansible/playbooks/site.yml`
- `infra/chezmoi/bin/chezmoi-sync`
- `chezmoi apply`

Legacy recovery/unmanaged bringup still exists under:

- `install.sh`
- `scripts/install/*`
- `hosts/<host>/setup.sh`

`install.sh` is deprecated and should not run for managed hosts without explicit `DOTFILES_LEGACY_INSTALL=1` opt-in.

### 2. Duplicate package truth

**Closed for Ansible convergence:** `scripts/install/deps.manifest.toml` is canonical. The `packages` role resolves plans via `scripts/install/export-package-plan.sh` (see `docs/architecture/package-manifest-contract.md`). Role-local package lists were removed or emptied where migrated (e.g. `amd_gpu`, `nvidia`, `tlp` stacks; `roles/packages/vars/main.yml` retired).

**Remaining seams (incremental):** some roles still carry install lists for session/UI stacks (`hyprland`, `sddm`, `fingerprint`, `openfortivpn`) until those are folded into manifest-backed groups or host profiles in a later batch.

### 3. NetBird is now role-owned, but not yet parity-complete

Hosts and capability mapping now have a real `roles/netbird`.

That means:

- `dragon`
- `firedragon`
- `microdragon`

all have a canonical system owner for NetBird installation and service state.

The remaining gap is host-specific parity around surrounding behavior:

- `microdragon` routing-peer behavior must stay verified
- `firedragon` still has additional DNS integration behavior outside the basic NetBird role
- legacy host setup scripts still remain as historical/reference paths until they are retired

### 4. Chezmoi does not yet cover full host user-state

Current manifests cover the first session-oriented slices plus zsh overlays.

Remaining gaps are other non-session host dotfiles and user-state that still sits outside the current manifests.

### 5. Validation is still not a full behavioral proof

The current managed-host parity gate is:

- `infra/validate-parity.sh`

It validates inventory membership, inferred role coverage, manifest source existence, host setup deprecation, and entrypoint presence. It does not yet prove full behavioral parity for running services, pending package tiers, or all runtime-generated user state.

## Shared duplicate ownership seams

These are the repo-wide cases where the new architecture is not yet the only meaningful owner.

They matter because parity is not enough if runtime ownership is still ambiguous.

If legacy shell, Stow, or host trees can still write or source the same concern, then the pivot is incomplete even when a new role exists.

### Duplicate ownership matrix


| Domain                                            | Legacy owner paths                                                                                                                                     | Current new owner paths                                                                                             | Conflict type    | Canonical owner                                                                            | Remaining pivot work                                                                                                                          |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------- | ---------------- | ------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
| top-level bringup                                 | `install.sh`, `scripts/install/*`, `hosts/<host>/setup.sh`                                                                                             | `./install`, `infra/ansible/playbooks/*.yml`, `infra/chezmoi/bin/chezmoi-sync`                                      | legacy seam      | Ansible + chezmoi                                                                          | keep legacy installer guarded and finish removing stale operator docs                                                                         |
| validation gate                                   | `scripts/install/validate.sh`                                                                                                                          | `infra/validate-parity.sh`, role `validate.yml` and `verify.yml`, CI syntax checks                                  | partial overlap  | Ansible/chezmoi parity gate                                                                | extend parity validation to strict behavioral checks and pending package tiers                                                                |
| package truth                                     | `scripts/install/deps.manifest.toml`                                                                                                                   | `infra/ansible/roles/packages` (manifest plan consumer) + optional legacy role overrides                                                           | **resolved**     | **`deps.manifest.toml` + `export-package-plan.sh`**                                        | keep thinning role-local lists (`hyprland`, `sddm`, …) into manifest groups                                                                    |
| SDDM theme payload and active theme               | `packages/sddm/**`, `scripts/install/stow-system.sh`, `scripts/theme-manager/refresh-sddm`, `scripts/theme-manager/sddm-set`                           | `infra/ansible/roles/sddm/tasks/configure.yml`                                                                      | partial overlap  | Ansible `sddm` role                                                                        | stop using system Stow and theme-manager as the runtime writer for managed hosts                                                              |
| baseline polkit admin rule                        | `packages/polkit/etc/polkit-1/rules.d/49-wheel-admin.rules`                                                                                            | `infra/ansible/roles/base/tasks/configure.yml`                                                                      | partial overlap  | Ansible `base` role                                                                        | Legacy Stow still writes the wheel-only rule; managed Debian hosts declare sudo instead. Preserve the legacy caller until its operation and cutover are resolved. |
| fingerprint PAM insertion                         | archived host PAM and setup files                                                                                                                     | no managed PAM writer                                                                                               | blocked          | Ansible system policy owner still needed                                                    | implement safe explicit per-service ownership; qualify password and fingerprint authentication                                                |
| fingerprint sleep hook and Hyprlock fingerprint   | archived host sleep hook and PAM files                                                                                                                | `infra/ansible/roles/fingerprint/tasks/configure.yml`, selected Hyprlock manifest                                    | unqualified      | Ansible device role; chezmoi static Hyprlock configuration                                 | qualify the declared device, hook and native Hyprlock fingerprint and password paths                                                           |
| fingerprint watchdog                              | `hosts/goldendragon/scripts/fingerprint/*`                                                                                                             | `hosts/goldendragon/dotfiles/.local/bin/fprintd-watchdog`, `hosts/goldendragon/dotfiles/.config/systemd/user/*`, `session-shell.manifest` | partial overlap | chezmoi                                                                                    | remove obsolete script-oriented install path after real-host verification                                                                     |
| hyprlock PAM base path                            | `packages/hyprland/hyprlock.pam`, `scripts/install/setup/pam-hyprlock.sh`                                                                              | distro or existing host PAM policy                                                                                  | unqualified      | existing host/distro policy preserved                                                       | qualify ordinary password PAM without overwriting unknown policy                                                                               |
| Hyprland session packages                         | `scripts/install/install-deps.sh`, `scripts/install/deps.manifest.toml`                                                                                | `infra/ansible/roles/hyprland/*`, `infra/ansible/roles/packages/*`                                                  | partial overlap  | Ansible `hyprland` + `packages`                                                            | stop using installer package paths for Ansible-managed hosts                                                                                  |
| Hyprland user-state rendering                     | Stow of `packages/hyprland/**`, host dotfiles under `hosts/<host>/dotfiles/**`                                                                         | `infra/chezmoi/manifests/*.manifest`, `infra/chezmoi/bin/chezmoi-sync`                                              | migration seam   | chezmoi                                                                                    | finish manifest expansion and prove current sync/apply convergence                                                                            |
| theme-generated user files                        | `scripts/theme-manager/*` writes runtime state under `$HOME`                                                                                           | chezmoi manifests are beginning to own adjacent trees                                                               | migration seam   | split by concern: chezmoi for static user files, theme-manager for runtime-generated state | document every runtime-generated exception and either keep it runtime-owned or move generation into the new model                             |
| NVIDIA kernel and module state                    | `scripts/install/system-config.sh`, `hosts/goldendragon/etc/modprobe.d/*`                                                                              | `infra/ansible/roles/nvidia/*`                                                                                      | partial overlap  | Ansible `nvidia` role                                                                      | keep host tree as payload source, not runtime writer                                                                                          |
| AMD GPU kernel, module, polkit, and service state | `scripts/install/system-config.sh`, `hosts/dragon/etc/**`, `hosts/firedragon/etc/**`                                                                   | `infra/ansible/roles/amd_gpu/*`                                                                                     | partial overlap  | Ansible `amd_gpu` role                                                                     | Firedragon's explicit CoreCtrl owner is implemented in source; existing rules and Stow links require separate cutover. See `roles/amd_gpu/README.md`; native qualification remains open. |
| Intel GPU kernel and module state                 | `scripts/install/system-config.sh`                                                                                                                     | `infra/ansible/roles/intel_gpu/*`                                                                                   | resolved         | Ansible `intel_gpu` role                                                                   | validate on goldendragon hardware                                                                                                             |
| laptop power policy                               | `scripts/install/setup/power-management.sh`, host TLP config under `hosts/*/etc/tlp.d/*`                                                               | `infra/ansible/roles/tlp/*`, `infra/ansible/roles/tlp/files/hosts/*`                                                | partial overlap  | Ansible `tlp` role                                                                         | retire shell-side service toggles for managed hosts and eventually delete or archive the legacy reference copy                                |
| resolved DNS drop-ins                             | legacy host-tree DNS copies                                                                                                                            | `infra/ansible/roles/resolved/*`, `infra/ansible/roles/resolved/files/hosts/*`                                      | **resolved**     | Ansible `resolved` role                                                                    | keep DNS payloads role-local; do not reintroduce host-tree runtime sources                                                                    |
| OpenFortiVPN units and helper                     | `hosts/goldendragon/etc/systemd/system/openfortivpn*.service`, `hosts/goldendragon/dotfiles/.local/bin/avular-vpn-dns`                                 | `infra/ansible/roles/openfortivpn/*`, `infra/ansible/roles/openfortivpn/files/hosts/goldendragon/*`                 | partial overlap  | Ansible `openfortivpn` role                                                                | stop treating host files as a live source and eventually delete or archive the legacy reference copy                                          |
| NetBird capability                                | legacy host setup NetBird paths                                                                                                                        | `infra/ansible/roles/netbird/*`                                                                                     | partial overlap  | Ansible `netbird` role                                                                     | retire host setup logic and finish any host-specific DNS or routing parity that still lives outside the role                                  |
| declared system service enablement                | `scripts/install/setup/system-services.sh`, `hosts/<host>/setup.sh`                                                                                    | owning Ansible roles (`iwd`, `networkmanager`, `acpi_wakeup`, `power_sleep`, `asus_laptop`, `tlp`, `resolved`, …)    | partial overlap  | owning Ansible role                                                                        | do not port legacy opportunistic service detection; add explicit capabilities before owning generic Bluetooth, CUPS, Docker, or power-profile services |
| timezone policy                                   | `scripts/install/first-run.sh`                                                                                                                         | `infra/ansible/roles/base/tasks/configure.yml`                                                                      | partial overlap  | Ansible `base` role                                                                        | set real per-host timezone vars and stop relying on first-run mutation for managed hosts                                                      |
| secrets flow                                      | `scripts/utilities/secrets.sh`, `install.sh` secrets setup                                                                                             | no new-system replacement yet                                                                                       | migration seam   | explicit product decision required                                                         | choose out-of-band secrets, Ansible Vault, or chezmoi-backed secret rendering and document it                                                 |
| host-specific hardware and service extras         | `hosts/dragon/setup.sh`, `hosts/firedragon/setup.sh`, `hosts/goldendragon/setup.sh`, assorted `hosts/*/etc/**`                                         | only partially represented in current roles                                                                         | migration seam   | explicit role ownership, chezmoi for `$HOME` only                                          | port remaining host `/etc`, service, and hardware slices into explicit roles or mark them as intentional exceptions                           |


### Canonical-owner decisions already implied by the new architecture

These should now be treated as policy:

- Ansible is the canonical owner of system packages.
- Ansible is the canonical owner of `/etc`.
- Ansible is the canonical owner of system services and service enablement.
- chezmoi is the canonical owner of static user-state under `$HOME`.
- host trees under `hosts/<host>/etc/` and `hosts/<host>/dotfiles/` are canonical payload sources when referenced by Ansible roles or chezmoi manifests; they are not runtime writers.
- host setup scripts are not the long-term runtime owner of any feature that already has an Ansible role or chezmoi manifest.

### Canonical-owner decisions that still need explicit resolution

These still need a hard decision before the repo can claim a full pivot:

- whether fingerprint watchdog is system-owned by Ansible or user-owned by chezmoi
- whether PipeWire host audio drop-ins are system-owned by Ansible or intentionally left outside the parity target
- whether `battery-status` and similar host helper binaries are chezmoi-owned user state or intentionally retired
- whether generic desktop service enablement for Bluetooth, CUPS, Docker, and non-TLP `power-profiles-daemon` should become explicit inventory capabilities
- whether user systemd enablement from `scripts/install/setup/user-services.sh` becomes chezmoi-owned user state or remains runtime/user-session setup outside Ansible
- whether secure boot, NetBird, AIO cooler, ASUS laptop behavior, and other host-specific capabilities become first-class roles or remain documented exceptions
- whether secrets stay outside the new control plane or become a first-class part of it

## Pivot plan to reach 100% ownership clarity

The repo is not fully pivoted while unreferenced legacy host-tree payloads or shell writers remain ambiguous.

The repo is fully pivoted only when:

1. a concern has one canonical runtime owner
2. the implementation source lives under that owner's declared payload model (`infra/ansible`, `infra/chezmoi`, or an explicitly referenced `hosts/<host>` payload)
3. unreferenced legacy host paths are demoted to reference-only or deleted
4. parity validation proves the new owner without calling the legacy path

No real-host validation or bringup is allowed before that standard is met for the relevant host and its required capabilities.

### Required pivot stages

#### Stage 1. Stop dual writers

- stop `install.sh`, `scripts/install/*`, and `hosts/<host>/setup.sh` from mutating any path already claimed by an Ansible role
- stop system Stow from owning `sddm`, `polkit`, or any other `/etc` concern that now belongs to Ansible
- stop Stow from owning any `$HOME` subtree once it has been cut over to chezmoi on a managed host

Current progress:

- `install.sh` now supports explicit control-plane gating through `DOTFILES_SYSTEM_OWNER=ansible` and `DOTFILES_USER_OWNER=chezmoi`
- the legacy system writers now skip when `DOTFILES_SYSTEM_OWNER=ansible`: system Stow, host `setup.sh`, legacy SDDM theme writes, `scripts/install/system-config.sh`, and setup-orchestration power/service scripts
- the legacy user writers now skip when `DOTFILES_USER_OWNER=chezmoi`: package Stow, host-dotfile Stow, and the Hyprland restow path inside `scripts/install/setup/user-services.sh`
- this is an execution gate, not full retirement yet: the legacy sources still exist and broader parity validation still needs to prove the managed path without fallback

#### Stage 2. Stop sourcing runtime files from legacy host trees

- move role-managed file payloads out of `hosts/<host>/etc/**` and into role `files/` or `templates/`
- move role-managed helper binaries out of `hosts/<host>/dotfiles/**` when they are actually system-owned artifacts
- keep legacy files only as migration references until the role-local source exists

Current progress:

- `resolved`, `v4l2loopback`, `iwd`, and `networkmanager` now source their Batch-2/3 managed payloads from role-local `files/` paths
- `fingerprint`, `tlp`, `openfortivpn`, `nvidia`, `amd_gpu`, `power_sleep`, and `acpi_wakeup` have explicit Ansible runtime owners, but still source some managed payloads from legacy host trees
- moving the remaining role-owned payloads into role-local `files/` or `templates/` remains required before calling those concerns fully pivoted under the definition below

Batch-9 progress:

- explicit Ansible runtime owner exists for the firedragon ASUS laptop edge stack via `roles/asus_laptop`
- some ASUS laptop payloads are role-local; the NetworkManager dispatcher, lid/sleep drop-ins, system-sleep hooks, and AX210 udev rule still need a later payload-source pivot

Batch-11 progress:

- completed for firedragon hibernation and resume plumbing via `roles/hibernation`
- retired the direct dependency on `hosts/firedragon/enable-sleep-hibernate.sh` by moving swap, resume, mkinitcpio, and Limine state under explicit Ansible ownership

Batch-12 progress:

- retired `hosts/firedragon/fix-acpi-boot.sh` because ASUS ACPI boot parameters are already owned by `roles/asus_laptop`
- retired `hosts/firedragon/fix-lid-close-freeze.sh` because its mutation surface is now split across `roles/amd_gpu`, `roles/asus_laptop`, `roles/tlp`, and `roles/hibernation`
- ported `hosts/firedragon/verify-suspend-fix.sh` into the disposable validation lane as `tests/vm/proxmox-validation/firedragon-suspend-verify.sh`

#### Stage 3. Close capability gaps

- finish real-host parity verification for the `netbird` role
- add explicit owners for secure boot and remaining laptop/runtime PM surfaces if they are part of parity
- decide and implement ownership for fingerprint watchdog and other still-unowned host behavior

Current progress:

- `asus_laptop` is now the explicit Ansible owner of the firedragon NetworkManager dispatcher, lid/sleep policy, system-sleep hooks, and AX210 Bluetooth udev behavior
- `hibernation` is now the explicit Ansible owner of firedragon swap, resume, mkinitcpio, and Limine hibernate plumbing
- the old firedragon ACPI and lid-close repair mutators are now retired in favor of explicit role ownership plus disposable-lane validation
- `iwd`, `networkmanager`, `acpi_wakeup`, and `power_sleep` now own their declared Batch-3 service enablement for goldendragon
- remaining capability gaps still include secure boot, fingerprint watchdog, generic desktop services, and user helper ownership decisions such as `kbd-backlight`

#### Stage 4. Finish chezmoi expansion

- expand manifests beyond the current session slice
- absorb host zsh overlays and other host-specific user-state under chezmoi
- keep runtime-generated files explicitly excluded until their owner changes

Current progress:

- default chezmoi builds now include `session-zsh.manifest` alongside `session-core.manifest` and `session-shell.manifest`
- the default cutover target now covers `.zshrc`, `.zshenv`, `.config/zsh/**`, and host zsh overlays/functions
- runtime-generated theme files remain explicitly excluded; zsh currently has no additional generated-file carve-outs beyond the existing Stow cutover model

#### Stage 5. Replace legacy validation with parity validation

- express host expectations from inventory and capabilities, not from `.traits` or shell heuristics
- add a new-system parity gate that proves host bringup without `hosts/<host>/setup.sh`
- require that any claimed parity-complete host passes only through Ansible + chezmoi paths

Gate policy:

- do not validate against any real host until the host catalog is complete and the relevant host is marked parity-complete
- do not attempt any real-host bringup until the parity-complete state has also been proven on the disposable VM lanes
- disposable Debian, Arch, and graphical validation are prerequisites, not substitutes for parity completion

### Practical definition of a full pivot

Do not call a concern fully pivoted until all of the following are true:

1. the canonical owner is explicitly documented
2. there is no second runtime writer for the same path or behavior
3. the new owner no longer sources its payload from a legacy host tree
4. validation proves the new owner in practice
5. the legacy path is either deleted or explicitly documented as reference-only

Until all five are true for a host, that host remains blocked from real-host validation and bringup.

## Host Catalog

## `dragon`

### Legacy host sources on `main`

Host-specific sources:

- `hosts/dragon/.traits`
- `hosts/dragon/.hyprland`
- `hosts/dragon/README.md`
- `hosts/dragon/docs/AMD_WORKSTATION.md`
- `hosts/dragon/setup.sh`
- `hosts/dragon/verify-workstation.sh`
- `hosts/dragon/dynamic_led.py`
- `hosts/dragon/dynamic_led.service`
- `hosts/dragon/liquidctl-dragon.service`
- `hosts/dragon/etc/systemd/logind.conf.d/dragon-power.conf`
- `hosts/dragon/etc/systemd/sleep.conf.d/dragon-sleep.conf`
- `hosts/dragon/etc/systemd/system-sleep/liquidctl-suspend.sh`
- `hosts/dragon/etc/polkit-1/rules.d/90-corectrl.rules`
- `hosts/dragon/etc/modprobe.d/amdgpu-dragon.conf`
- `hosts/dragon/pipewire/20-stereo-audient.conf`
- `hosts/dragon/pipewire/90-audient-defaults.conf`
- `hosts/dragon/pipewire/README.md`
- `hosts/dragon/dotfiles/.config/zsh/hosts/dragon.zsh`
- `hosts/dragon/dotfiles/.config/zsh/functions/dragon.zsh`

Related legacy shared sources:

- `scripts/install/deps.manifest.toml`
- `scripts/utilities/audio-setup.sh`
- `scripts/install/validate.sh`

### Current new-architecture mapping

Inventory and host vars:

- `infra/ansible/inventory/hosts.yml`
- `infra/ansible/inventory/host_vars/dragon.yml`

Roles currently applied to `dragon`:

- `common`
- `base`
- `packages`
- `users`
- `sddm`
- `hyprland`
- `amd_gpu`
- `aio-cooler`
- `resolved`
- `netbird`
- `v4l2loopback`
- `power_sleep`

Chezmoi:

- no committed `dragon`-specific generated tree
- host zsh overlays are now covered by `session-zsh.manifest`

### Already covered or strongly represented

- resolved DNS via `roles/resolved` and role-local `roles/resolved/files/hosts/dragon/`
- AMD GPU core role coverage via `roles/amd_gpu`
- CoreCtrl polkit rule copied from legacy root by `roles/amd_gpu`
- AIO cooler role retains historical service and resume-hook sources, but
  selection is blocked until a device-specific owner and cooling policy are admitted.
- Optional v4l2loopback now selects the Arch Extra DKMS package and role-local
  module options under explicit kernel/firmware preflight; automatic module
  loading is not selected and native qualification remains open.
- `etc/systemd/logind.conf.d/dragon-power.conf` via `roles/power_sleep`
- `etc/systemd/sleep.conf.d/dragon-sleep.conf` via `roles/power_sleep`
- desktop user account and admin group via `roles/users`
- desktop session substrate via `roles/sddm` and `roles/hyprland`

### Missing or only partially represented

- PipeWire host audio drop-ins under `hosts/dragon/pipewire/`
- live NetBird convergence proof on `dragon`
- generic desktop service enablement from `system-services.sh` still needs explicit capability decisions for Bluetooth, CUPS, Docker, and `power-profiles-daemon`

### `dragon` parity checklist

- decide whether PipeWire host audio stays script-owned or moves to chezmoi
- verify the `netbird` role against real Dragon behavior; legacy setup now skips NetBird
- decide whether generic desktop services become explicit role-owned capabilities for `dragon`

## `firedragon`

### Legacy host sources on `main`

Host-specific sources:

- `hosts/firedragon/.traits`
- `hosts/firedragon/.hyprland`
- `hosts/firedragon/README.md`
- `hosts/firedragon/setup.sh`
- `hosts/firedragon/enable-sleep-hibernate.sh` (retired by `roles/hibernation`)
- `hosts/firedragon/fix-acpi-boot.sh` (retired stub; boot parameters owned by `roles/asus_laptop`)
- `hosts/firedragon/fix-lid-close-freeze.sh` (retired stub; behavior split across Ansible roles)
- `hosts/firedragon/verify-suspend-fix.sh` (compatibility shim to disposable validation probe)
- `hosts/firedragon/dotfiles/.config/zsh/hosts/firedragon.zsh`
- `hosts/firedragon/dotfiles/.config/zsh/functions/firedragon.zsh`
- `hosts/firedragon/etc/limine-entry-tool.d/10-amdgpu.conf`
- `hosts/firedragon/etc/modprobe.d/amdgpu.conf`
- `hosts/firedragon/etc/NetworkManager/dispatcher.d/50-home-dns`
- `hosts/firedragon/etc/systemd/logind.conf.d/10-firedragon-lid.conf`
- `hosts/firedragon/etc/systemd/sleep.conf.d/10-firedragon-sleep.conf`
- `hosts/firedragon/etc/systemd/system/amdgpu-console-restore.service`
- `hosts/firedragon/etc/systemd/system/amdgpu-resume.service`
- `hosts/firedragon/etc/systemd/system/amdgpu-suspend.service`
- `hosts/firedragon/etc/systemd/system-sleep/98-ax210-bt-recover.sh`
- `hosts/firedragon/etc/systemd/system-sleep/99-runtime-pm.sh`
- `hosts/firedragon/etc/tlp.d/01-firedragon.conf`
- `hosts/firedragon/etc/udev/rules.d/99-intel-ax210-btusb-power.rules`
- `hosts/firedragon/docs/ADVANCED_GESTURES.md`
- `hosts/firedragon/docs/ASUS_VIVOBOOK_FEATURES.md`
- `hosts/firedragon/docs/GESTURES_QUICKSTART.md`
- `hosts/firedragon/docs/LID_CLOSE_FREEZE_FIX.md`
- `hosts/firedragon/docs/LIMINE_SETUP.md`
- `hosts/firedragon/docs/SUSPEND_RESUME_COMPLETE_FIX.md`

Related legacy shared sources:

- `scripts/install/deps.manifest.toml`
- `scripts/install/validate.sh`
- `packages/hyprland/.config/hypr/config/gestures.conf`

### Current new-architecture mapping

Inventory and host vars:

- `infra/ansible/inventory/hosts.yml`
- `infra/ansible/inventory/host_vars/firedragon.yml`

Roles currently applied to `firedragon`:

- `common`
- `base`
- `packages`
- `users`
- `sddm`
- `hyprland`
- `amd_gpu`
- `tlp`
- `asus_laptop`
- `hibernation`
- `resolved`
- `netbird`

Chezmoi:

- no committed `firedragon`-specific generated tree
- host zsh overlays are now covered by `session-zsh.manifest`

### Already covered or strongly represented

- `etc/tlp.d/01-firedragon.conf` via `roles/tlp`
- `etc/modprobe.d/amdgpu.conf` via `roles/amd_gpu`
- `etc/systemd/system/amdgpu-*.service` via `roles/amd_gpu`
- `etc/limine-entry-tool.d/10-amdgpu.conf` via `roles/amd_gpu`
- `etc/NetworkManager/dispatcher.d/50-home-dns` via `roles/asus_laptop`
- `etc/systemd/logind.conf.d/10-firedragon-lid.conf` via `roles/asus_laptop`
- `etc/systemd/sleep.conf.d/10-firedragon-sleep.conf` via `roles/asus_laptop`
- `etc/systemd/system-sleep/98-ax210-bt-recover.sh` via `roles/asus_laptop`
- `etc/systemd/system-sleep/99-runtime-pm.sh` via `roles/asus_laptop`
- `etc/udev/rules.d/99-intel-ax210-btusb-power.rules` via `roles/asus_laptop`
- `etc/modprobe.d/asus-vivobook.conf` via `roles/asus_laptop`
- `etc/modules-load.d/asus.conf` via `roles/asus_laptop`
- `etc/udev/rules.d/90-asus-kbd-backlight.rules` via `roles/asus_laptop`
- ASUS ACPI kernel parameters via `roles/asus_laptop`
- firedragon laptop package inputs via manifest-backed `roles/packages`; optional legacy extras still need disposition
- ASUS platform services via `roles/asus_laptop`
- hibernation and swap/resume plumbing from `enable-sleep-hibernate.sh` via `roles/hibernation`
- `etc/systemd/resolved.conf.d/dns.conf` via `roles/resolved` and role-local `roles/resolved/files/hosts/firedragon/`
- NetBird installation and service ownership via `roles/netbird`
- Hyprland and SDDM session substrate via `roles/hyprland` and `roles/sddm`

### Missing or only partially represented

- NetBird DNS integration behavior beyond the dispatcher/resolved edge stack
- generic CUPS and Docker service enablement from `system-services.sh` still needs explicit capability decisions
- user `kbd-backlight` helper still lives outside chezmoi and explicit user-state ownership

### `firedragon` parity checklist

- keep `roles/packages`, `roles/amd_gpu`, and `roles/asus_laptop` aligned with the firedragon package contract
- preserve firedragon DNS integration behavior around NetBird while retiring the legacy installer path
- keep the retired ACPI repair stubs reference-only while validating the Ansible-owned behavior through the disposable firedragon probe
- decide whether generic desktop services become explicit role-owned capabilities for `firedragon`
- decide whether `kbd-backlight` becomes chezmoi-owned user state or is intentionally retired

## `goldendragon`

### Legacy host sources on `main`

Host-specific sources:

- `hosts/goldendragon/.hyprland`
- `hosts/goldendragon/.traits`
- `hosts/goldendragon/.local/bin/fprintd-watchdog`
- `hosts/goldendragon/setup.sh`
- `hosts/goldendragon/docs/FINGERPRINT.md`
- `hosts/goldendragon/docs/SECURE_BOOT.md`
- `hosts/goldendragon/docs/SHUTDOWN_REBOOT_ISSUE.md`
- `hosts/goldendragon/dotfiles/.config/waybar-hosts/goldendragon/vpn-enabled`
- `hosts/goldendragon/dotfiles/.config/zsh/functions/goldendragon.zsh`
- `hosts/goldendragon/dotfiles/.config/zsh/hosts/goldendragon.zsh`
- `hosts/goldendragon/dotfiles/.local/bin/avular-vpn-dns`
- `hosts/goldendragon/etc/acpi/disable-wakeup.sh`
- `hosts/goldendragon/etc/modprobe.d/nvidia.conf`
- `hosts/goldendragon/etc/modprobe.d/nvidia-drm.conf`
- `hosts/goldendragon/etc/pam.d/hyprlock`
- `hosts/goldendragon/etc/pam.d/polkit-1`
- `hosts/goldendragon/etc/systemd/logind.conf.d/10-goldendragon-lid.conf`
- `hosts/goldendragon/etc/systemd/sleep.conf.d/10-goldendragon-sleep.conf`
- `hosts/goldendragon/etc/systemd/system/disable-acpi-wakeup.service`
- `hosts/goldendragon/etc/systemd/system/openfortivpn-cleanup.service`
- `hosts/goldendragon/etc/systemd/system/openfortivpn.service`
- `hosts/goldendragon/etc/systemd/system-sleep/99-fprintd-reset.sh`
- `hosts/goldendragon/etc/systemd/user/fprintd-watchdog.service`
- `hosts/goldendragon/etc/systemd/user/fprintd-watchdog.timer`
- `hosts/goldendragon/etc/tlp.d/01-goldendragon.conf`
- `hosts/goldendragon/etc/udev/rules.d/99-fingerprint-no-autosuspend.rules`
- `hosts/goldendragon/scripts/diagnostics/diagnose-both-issues.sh`
- `hosts/goldendragon/scripts/diagnostics/verify-nvidia.sh`
- `hosts/goldendragon/scripts/fingerprint/install-fprintd-watchdog.sh`
- `hosts/goldendragon/scripts/fingerprint/restart-fprintd.sh`
- `hosts/goldendragon/scripts/secure-boot/setup-secure-boot.sh`

### Current new-architecture mapping

Inventory and host vars:

- `infra/ansible/inventory/hosts.yml`
- `infra/ansible/inventory/host_vars/goldendragon.yml`

Roles currently applied to `goldendragon`:

- `common`
- `base`
- `packages`
- `users`
- `sddm`
- `hyprland`
- `fingerprint`
- `nvidia`
- `tlp`
- `resolved`
- `intel_gpu`
- `openfortivpn`
- `v4l2loopback`
- `power_sleep`
- `iwd`
- `networkmanager`
- `acpi_wakeup`

Chezmoi:

- current manifests can include `hosts/goldendragon/dotfiles/.config/waybar-hosts/goldendragon/`
- host zsh overlays are now covered by `session-zsh.manifest`

### Already covered or strongly represented

- `etc/tlp.d/01-goldendragon.conf` via `roles/tlp`
- `etc/systemd/resolved.conf.d/dns.conf` via `roles/resolved` and role-local `roles/resolved/files/hosts/goldendragon/`
- `etc/modprobe.d/nvidia.conf` and `nvidia-drm.conf` via `roles/nvidia`
- `nvidia-drm.modeset=1` kernel parameter via `roles/nvidia`
- fingerprint udev and PAM behavior via `roles/fingerprint`
- `etc/pam.d/hyprlock` via `roles/fingerprint`
- OpenFortiVPN service units and `/usr/local/bin/avular-vpn-dns` via `roles/openfortivpn`
- `etc/modprobe.d/v4l2loopback.conf` via role-local `roles/v4l2loopback/files/`
- The former role-local boot-time v4l2loopback module-load file is no longer
  selected automatically. Existing target files are not removed.
- `v4l2loopback-dkms` is selected from Arch Extra for an explicit capability,
  subject to native kernel/headers and firmware preflight; qualification remains open.
- `etc/systemd/logind.conf.d/10-goldendragon-lid.conf` via `roles/power_sleep`
- `etc/systemd/sleep.conf.d/10-goldendragon-sleep.conf` via `roles/power_sleep`
- `acpid.service` and `thermald.service` via `roles/power_sleep`
- `etc/iwd/main.conf` via role-local `roles/iwd/files/hosts/goldendragon/`
- `iwd.service` via `roles/iwd`
- `etc/NetworkManager/conf.d/10-unmanage-wlan0.conf` via role-local `roles/networkmanager/files/hosts/goldendragon/`
- `NetworkManager.service` via `roles/networkmanager`
- `etc/acpi/disable-wakeup.sh` via `roles/acpi_wakeup`
- `etc/systemd/system/disable-acpi-wakeup.service` via `roles/acpi_wakeup`
- `disable-acpi-wakeup.service` enablement via `roles/acpi_wakeup`
- ACPI wakeup resume reapply via `roles/acpi_wakeup`
- goldendragon laptop package parity from `setup_goldendragon_packages()` via manifest-backed `roles/packages`
- desktop session substrate via `roles/sddm` and `roles/hyprland`

### Missing or only partially represented

- user `fprintd-watchdog` timer/service/binary
- `~/.local/bin/battery-status` behavior created by legacy `setup.sh`
- exact Waybar VPN marker lifecycle for `vpn-enabled`
- secure-boot bringup path is still script-oriented and currently path-fragile
- generic Bluetooth, CUPS, Docker, and non-TLP `power-profiles-daemon` service enablement from `system-services.sh` still needs explicit capability decisions

### `goldendragon` parity checklist

- add fingerprint watchdog ownership to the new architecture
- decide where `battery-status` lives in the new model
- add explicit management or validation for the Waybar VPN marker
- fix the secure-boot script entrypoint so it matches the actual repo path
- decide whether generic desktop services become explicit role-owned capabilities for `goldendragon`

## `microdragon`

### Legacy host sources on `main`

Host-specific sources:

- `hosts/microdragon/setup.sh`

Related legacy shared sources:

- `scripts/lib/install-state.sh`
- `install.sh`

There are no tracked legacy host files for:

- `hosts/microdragon/.traits`
- `hosts/microdragon/etc/`
- `hosts/microdragon/dotfiles/`

### Current new-architecture mapping

Inventory and host vars:

- `infra/ansible/inventory/hosts.yml`
- `infra/ansible/inventory/host_vars/microdragon.yml`

Roles currently applied to `microdragon`:

- `common`
- `base`
- `packages`
- `users`
- `netbird`

Chezmoi:

- no host dotfiles source exists
- no current chezmoi slice targets `microdragon`

### Already covered or strongly represented

- Debian server identity via inventory and host vars
- base user management via `roles/users`
- baseline package/profile bringup via `roles/packages`
- non-Hyprland server posture via inventory grouping

### Missing or only partially represented

- NetBird parity verification on Debian beyond the new role contract
- any host-specific user-state
- legacy Debian setup mismatch has been superseded by the Ansible `netbird` role, but still needs real-host proof

### `microdragon` parity checklist

- verify the new `netbird` role against real Debian behavior on `microdragon`
- keep legacy setup's NetBird skip until the setup script is fully retired
- decide whether `microdragon` should gain a `.traits` file and/or host dotfiles source

## Cross-host implementation checklist

This is the minimum shared backlog to achieve true 1:1 parity claims.

- reconcile package truth between `scripts/install/deps.manifest.toml` and `infra/ansible/roles/packages/vars/main.yml`
- expand chezmoi manifests beyond the current session slices for remaining host-specific user state outside zsh
- stop legacy shell and Stow paths from writing concerns already claimed by Ansible or chezmoi
- finish moving remaining role-owned file sources out of `hosts/<host>/etc/` and into role-local `files/` or `templates/`
- decide which remaining `hosts/<host>/setup.sh` responsibilities are intentionally staying legacy and which must be ported now
- port unmanaged host `/etc` overlays into explicit role ownership where parity is required
- add parity-oriented validation that proves full host bringup through the new architecture, not only syntax and VM slice tests

## Practical parity rule

Do not call any host 1:1 parity-complete until all three are true:

1. every host-specific file still required for bringup has a declared new owner
2. every host capability in inventory is backed by executable automation or an explicit documented exception
3. the host can be brought up end-to-end without relying on `hosts/<host>/setup.sh` for still-required behavior
