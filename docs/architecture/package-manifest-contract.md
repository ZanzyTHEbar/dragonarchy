# Package manifest contract (Ansible ↔ `deps.manifest.toml`)

## Goal

`scripts/install/deps.manifest.toml` is the **only** canonical definition of package groups, manager channels, and host/feature gates.

Ansible inventory describes **host identity and capabilities**; the **packages** role resolves **which manifest groups apply** and installs **repo-native** packages (`pacman` / `apt`) from a **resolved plan** produced by `scripts/install/export-package-plan.sh`.

AUR (`paru`), vendor tarballs, and `script`-channel installs remain **required when selected**. They are not silently folded into native package actions; selected requirements without implemented providers fail closed.

## Resolution inputs

| Input | Source | Notes |
|-------|--------|--------|
| **platform** | `host_platform_family` | `arch` → manifest `arch`; `debian` → manifest `debian`. |
| **host** | `inventory_hostname` | Matches `requires_hosts` / `exclude_hosts` and `host_*` groups. |
| **features** | Derived in Ansible | Desktop, display manager, declared capabilities and the AMD GPU selection feed manifest `requires_features`. |
| **groups** | `host_profile_packages` plus derived selections | Profiles name manifest group keys. The role derives hardware, GPU, NFS, Docker and display-manager groups from inventory declarations; those groups must not be duplicated in profiles. |

Declare package groups explicitly in inventory. The role adds groups for selected capabilities; there is no separate bundle or package installer.

`dev` is an explicit package group, not a desktop or laptop default.
`firedragon` and `ubuntu-mobile-dev` retain `hyprland_session` and its required
desktop and capture dependencies without the broad developer toolchain.
`microdragon` retains only `core_cli`; `dev-vm` retains `core_cli`, `dev` and
`dev_vm_toolchain`, and opts in to Docker. Debian `eza`, `lazygit` and `git-delta` remain in `dev`, not
the core or desktop session. Static configuration and available commands are
separate selection concerns. GUI, creative and font catalog entries are
optional; selecting an unprovided requirement still blocks package actions.

## Package tiers

| Tier | Manifest managers | Disposable / minimal validation | Ansible `packages` role (default) |
|------|--------------------|----------------------------------|-------------------------------------|
| **repo-native** | `pacman`, `apt` | Safe to assert on clean Arch/Debian images with default repos enabled | Installs these packages |
| **AUR** | `paru` | Requires AUR helper / build tooling; separate gate | Unprovided selected entries in `pending.paru` block |
| **vendor / script** | `script` | May download binaries or run installers; separate gate | Selected entries require implemented providers or block |

The packages role exposes pending-tier policy knobs:

- `packages_pending_paru_policy: fail`
- `packages_pending_script_policy: fail`

Managed convergence requires `fail` and rejects `report`: selected unprovided AUR or script tiers
stop before package actions. Concrete script providers are dispatched by the
packages role.

The exporter requires an already-installed mikefarah yq v4 and decodes the
manifest once. It never downloads a parser. Offline checks are not native
provisioning evidence.

## Capability-backed groups

`core_cli` does not select the Kitty graphical terminal or Arch's `feh`
viewer. Both are retained in the Arch `hyprland_session`; the Debian
`hyprland_session` retains Kitty. Headless package selection does not remove
previously installed packages or prune user configuration. The separate
`devtools-desktop.manifest` supplies Kitty configuration on selected Hyprland
hosts. Both native core groups select `kitty-terminfo` for
remote `xterm-kitty` sessions without selecting the GUI terminal. Existing
`xterm-kitty` entries in the native `/usr/share/terminfo/{x,78}` candidate
paths must pass ownership checks before package changes; personal home
terminfo is not managed. Debian's exact binary file list and maintainer-script
effects remain unqualified, as does native terminal behavior.

Active laptop, AMD GPU, microcode, fingerprint and power stacks use neutral
manifest groups selected by explicit capabilities or GPU metadata. Playbooks
select roles directly from the same declarations. Host-specific
configuration payload paths remain host inventory data; their contents are not
generalized. The opt-in Arch `hardware_v4l2loopback` group selects the native
Extra DKMS source; explicit matching installed headers, firmware policy and
ownership preflight are mandatory. It does not automatically load the module.
Intel/NVIDIA GPU and AIO selections currently fail before package mutation
because their device-specific provider and payload contracts are not admitted.
`bluetooth` selects `bluetooth_service` (BlueZ and explicit service policy);
`bluetooth_ui` selects `desktop_bluetooth_support` (manager, BlueZ and Debian
PipeWire Bluetooth integration); `brightness_control` selects
`desktop_brightness_support` (brightnessctl and Debian brightness-udev).
Support capabilities do not assert hardware or select the Bluetooth service
role action. The generic Hyprland groups no longer imply those packages.
Native package scripts and service presets for UI-only installations remain
unqualified.

`docker` selects `native_docker` on supported native systemd targets: declared
Hyprland desktops/laptops or headless Ubuntu 26.04 servers over SSH.
The group must not appear in `host_profile_packages`. Its native provider is
exactly `docker` (Arch) or `docker.io` (Debian-family), plus `docker-compose` and
`docker-buildx`. The package gate rejects missing components, alternate
providers or another group introducing these package requirements. Explicit
service activation follows only the capability, not package presence.
Opting out does not stop or disable services or remove installed packages,
configuration or data. See the [system service contract](../../infra/ansible/roles/system_services/README.md)
for supported release facts and incumbent safety checks.

Archived host payloads are not package selections. A package plan is not
authorization to update a host or replace an existing owner.

## Provenance

Every export includes `manifest` path, `platform`, `host`, `feature_csv`, `groups`, and per-entry `manager`, `group`, `tier`, and `packages`. Operators and CI can diff plans without re-running Ansible.

## Related files

- Canonical manifest: `scripts/install/deps.manifest.toml`
- Resolution helpers: `scripts/lib/manifest-toml.sh`
- Plan export: `scripts/install/export-package-plan.sh`
- Plan resolver: `scripts/install/resolve-package-plan.py`
- Ansible: `infra/ansible/roles/packages/`
