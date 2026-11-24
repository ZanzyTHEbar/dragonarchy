# Package manifest contract (Ansible ↔ `deps.manifest.toml`)

## Goal

`scripts/install/deps.manifest.toml` is the **only** canonical definition of package groups, manager channels, and host/feature gates.

Ansible inventory describes **host identity and capabilities**; the **packages** role resolves **which manifest groups apply** and installs **repo-native** packages (`pacman` / `apt`) from a **resolved plan** produced by `scripts/install/export-package-plan.sh`.

AUR (`paru`), vendor tarballs, and `script`-channel installs remain **explicit tiers**: they appear in the exported plan for inspection and optional follow-up; they are not silently folded into `ansible.builtin.package` with a pacman backend.

## Resolution inputs

| Input | Source | Notes |
|-------|--------|--------|
| **platform** | `host_platform_family` | `arch` → manifest `arch`; `debian` → manifest `debian`. |
| **host** | `inventory_hostname` | Matches `requires_hosts` / `exclude_hosts` and `host_*` groups. |
| **features** | Derived in Ansible | Desktop, display manager, declared capabilities and the AMD GPU selection feed manifest `requires_features`. |
| **groups** | `host_profile_packages` plus derived selections | Profiles name manifest group keys. The role derives hardware, GPU, NFS and display-manager groups from inventory declarations; those groups must not be duplicated in profiles. |

Bundles (`[bundles.*]` in the manifest) are used by `install-deps.sh --bundle`; Ansible convergence uses **explicit group lists** per host so inventory stays explicit. You can still align a host’s list with a bundle’s group set when desired.

## Package tiers

| Tier | Manifest managers | Disposable / minimal validation | Ansible `packages` role (default) |
|------|--------------------|----------------------------------|-------------------------------------|
| **repo-native** | `pacman`, `apt` | Safe to assert on clean Arch/Debian images with default repos enabled | Installs these packages |
| **AUR** | `paru` | Requires AUR helper / build tooling; separate gate | Exposed in plan as `pending.paru`; not installed by default |
| **vendor / script** | `script` | May download binaries or run installers; separate gate | Exposed as `pending.script` |

The packages role exposes pending-tier policy knobs:

- `packages_pending_paru_policy: report|fail`
- `packages_pending_script_policy: report|fail`

Managed convergence requires `fail`: selected unprovided AUR or script tiers
stop before package actions. Concrete script providers are dispatched by the
packages role.

## Capability-backed groups

`core_cli` does not select the Kitty graphical terminal or Arch's `feh`
viewer. Both are retained in the Arch `hyprland_session`; the Debian
`hyprland_session` retains Kitty. Headless package selection does not remove
previously installed packages or prune user configuration. Existing Kitty
configuration remains in the shared user manifest pending a separate
user-data-safe migration. Both native core groups select `kitty-terminfo` for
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
Archived host groups remain unchanged. The legacy package path is
temporarily blocked for canonical managed hosts because its bundle/pkgsolve
selection cannot express all inventory-derived groups. Retiring that legacy
entrypoint and its callers, or establishing one safe owner for its selection,
remains open; the refusal is not a completed retirement.

## Provenance

Every export includes `manifest` path, `platform`, `host`, `feature_csv`, `groups`, and per-entry `manager`, `group`, `tier`, and `packages`. Operators and CI can diff plans without re-running Ansible.

## Related files

- Canonical manifest: `scripts/install/deps.manifest.toml`
- Resolution helpers: `scripts/lib/manifest-toml.sh`
- Plan export: `scripts/install/export-package-plan.sh`
- Legacy installer (still uses same manifest): `scripts/install/install-deps.sh`
- Ansible: `infra/ansible/roles/packages/`
