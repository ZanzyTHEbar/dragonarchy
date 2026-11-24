# Ansible Role Contract

Every role in `infra/ansible/roles` must follow the same contract.

## Required properties

- explicit ownership
- explicit distro support
- explicit variables
- explicit validation
- no fallback logic
- no hidden side effects

## Required layout

```text
roles/<role>/
  defaults/main.yml
  tasks/main.yml
  handlers/main.yml
  meta/main.yml
```

Additional files like `templates/`, `files/`, `vars/`, and split task files are added only when the role actually needs them.

## Role rules

1. A role must own a clear concern.
2. A role must fail if required inputs are missing.
3. A role must not silently continue on unsupported platforms.
4. A role must not edit files or manage services that belong to another role.
5. A role must validate the state it is responsible for.

## Current role set

The current control plane contains:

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
- `aio-cooler`
- `v4l2loopback`
- `power_sleep`
- `iwd`
- `networkmanager`
- `acpi_wakeup`

## Package ownership

The `packages` role does not author package lists. It runs `scripts/install/export-package-plan.sh` against `scripts/install/deps.manifest.toml` using inventory (`host_profile_packages`, host name, features). Repo-native installs use `pacman`/`apt`; selected `paru` and `script` tiers block managed completion. Host-specific opt-in groups that inventory does not select are not part of the required plan. See `docs/architecture/package-manifest-contract.md`.

### Debian Git libsecret provider boundary

The selected Debian `core_cli` helper has a fresh-install-only source path.
Publication creates a root-controlled anchor beside the canonical Git helper
and links the two names to the same inode without replacing either. A legacy
marker, helper, license directory, build cache, or incomplete anchor is not
adoption authority and is refused for separate reconciliation. The helper
license is retained inside the new anchor. A failed build or publication may
leave its dedicated build account, workspace, or incomplete anchor; preserve
them for inspection rather than removing them automatically.

Even a complete anchored helper does **not** authorize a repeat managed
package transaction or Debian upgrade: both currently refuse before package
actions until native-package collision and recovery policy is established.
This includes `microdragon`, `opencode-runtime`, and `ubuntu-mobile-dev`;
Arch's native Git helper is unchanged. The build assumes trusted root, stable
mounts and account lookup, and no concurrent process using the dedicated build
UID. This source implementation has not been runtime or crash qualified.

## Service ownership

Service enablement belongs to the role that owns the service contract. Roles must not recreate legacy `system-services.sh` behavior by enabling units opportunistically just because they are installed.

Examples:

- `iwd` owns `iwd.service` for hosts declaring the `iwd` capability.
- `networkmanager` owns `NetworkManager.service` for hosts declaring the `networkmanager` capability.
- `acpi_wakeup` owns `disable-acpi-wakeup.service` for hosts declaring the `acpi_wakeup` capability.
- `power_sleep` owns declared power-adjacent platform services such as `acpid.service` and `thermald.service` only when listed for a host.

Roles that manage network service configuration must document whether config changes are applied immediately. `iwd` deliberately avoids automatic restarts because restarting Wi-Fi can drop remote convergence; apply its config changes with a controlled restart or reboot.

## Foundation role

`common` remains the foundation role.

Its purpose is to:

- validate the shared architecture contract
- validate core host metadata
- expose a deterministic host summary

It still does not install packages or manage services directly.

The hot-path roles build on top of that contract rather than replacing it.
