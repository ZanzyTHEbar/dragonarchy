# Host-Specific Configurations

This directory contains host-specific source payloads and legacy reference material for machines modeled by the dotfiles repository.

## Runtime Source Of Truth

Managed hosts are declared in Ansible, not inferred from this directory.

Current runtime authority lives in:

- `infra/ansible/inventory/hosts.yml`
- `infra/ansible/inventory/host_vars/<host>.yml`
- `infra/ansible/inventory/group_vars/*.yml`

Use `./install --host <hostname>` for managed-host convergence. Use `./infra/validate-parity.sh --host <hostname>` for read-only parity checks.

## Directory Structure

```bash
hosts/
├── desktop/          # Generic desktop / Hyprland validation profile
├── dragon/           # AMD desktop workstation
├── firedragon/       # ASUS VivoBook AMD laptop
├── goldendragon/     # Lenovo ThinkPad P16s (Intel/NVIDIA)
├── headless/         # Generic terminal-only/headless profile
├── microdragon/      # Debian server profile
├── opencode-runtime/ # Headless OpenCode container runtime
└── shared/           # Shared host resources
```

## Creating Or Updating A Managed Host

1. Add the host to `infra/ansible/inventory/hosts.yml` under the correct platform and role groups.
2. Add `infra/ansible/inventory/host_vars/<host>/00-defaults.yml` with the declared role, platform, desktop, GPU and capabilities. Put explicit private target and managed-user selections in an ignored `90-local.yml`; do not infer them.
3. Put host-specific system payloads under `hosts/<host>/etc/` only when an Ansible role consumes them explicitly.
4. Put host-specific user payloads under `hosts/<host>/dotfiles/` only when a chezmoi manifest consumes them explicitly.
5. Validate with `ansible-inventory` and `./infra/validate-parity.sh --host <host>`.

## Legacy Reference Files

These files can remain useful for parity analysis and emergency recovery, but they are not runtime authority in the new architecture:

- `hosts/<host>/.traits`
- `hosts/<host>/.hyprland`
- `hosts/<host>/HYPRLAND`
- `hosts/<host>/setup.sh`

Do not add new behavior by teaching scripts to infer state from these files. Add explicit inventory variables, groups, role defaults, or manifest entries instead.

## Capability Model

Host variables declare identity and capabilities. Playbooks select roles
directly from those declarations; they do not create or depend on runtime
capability, GPU, desktop or display-manager groups. Role/platform inventory
groups still supply shared host defaults.

Use an explicit inventory hostname with `--limit` for a managed target.
Capability names such as `fingerprint` and `sddm` are not inventory groups
and cannot be used as group limits. A custom inventory that supplies such
groups must keep their members consistent with the host declarations.

Examples:

- `host_role: desktop`, `laptop`, or `server`
- `host_platform_family: arch` or `debian`
- `host_desktop_stack: hyprland` or `none`
- `host_gpu_stack: [amd-gpu]`, `[intel, nvidia]`, or `[]`
- `host_capabilities: [tlp, fingerprint]`
- `display_manager: sddm` or `none`

Fingerprint device support is opt-in: declare the `fingerprint` capability,
an explicit `fingerprint_usb_id` (`vvvv:pppp`) and an absolute controller-side
`fingerprint_sleep_hook_source` appropriate for that device. The operator must
review the hook for device-specific USB topology and effects; the archived
hook is not a generic template. The Arch-only package provider installs fprintd;
the role configures the declared device. Existing device rule and sleep-hook
paths must be absent or match the declared bytes and expected root ownership
and mode. Matching files are not rewritten; conflicts require explicit
resolution. This does not infer hardware compatibility or qualify the hook.

Hyprlock fingerprint unlock is a **separate** opt-in: on a Hyprland host with
the `fingerprint` capability set `hyprlock_fingerprint: true`. Otherwise the
password-only Hyprlock configuration is selected. Its built-in fprintd
authentication runs alongside ordinary PAM, which remains enabled; neither
selection writes `/etc/pam.d/hyprlock` or any other PAM file. Frozen older
fingerprint selections must be rebuilt from explicit inventory. A nonempty
`fingerprint_pam_services` list, or the obsolete fingerprint PAM source and
target overrides, is rejected before managed package changes: sudo, polkit and
local-login fingerprint policy has no safe managed provider yet. SDDM and
pre-existing foreign policies are not edited, but inherited PAM includes may
still affect them. The [Arch fprint guidance](https://wiki.archlinux.org/title/Fprint)
warns of fingerprint hijacking for sudo and polkit. These retained outcomes,
password fallback, enrollment, unlock, suspend/resume and existing PAM policy
require separately authorized real-device qualification; do not treat a file
check as authentication proof. No active host selects fingerprint, and Debian
has no fingerprint package provider.

The current Arch laptop package plan separately opts into `asus`,
`laptop_hardware_tools`, `acpi_call`, `amd_microcode`, `amd_gpu_tools`,
`tlp`, and the `amd-gpu` stack.
These are independent selections, not automatic consequences of being a
laptop. `power_profiles` selects PPD instead of TLP/asusd; conflicting owners
are rejected. `libinput_gestures` is an optional AUR requirement, not selected
by any active host and not yet backed by a managed AUR provider. `nfs_client`
requires its own explicit provider and mount declarations. Capability-derived
package groups must not also be named in `host_profile_packages`. The
`resolved` capability selects the systemd-resolved role and requires a nonempty
`resolved_managed_paths` list of explicit absolute controller-side `src`,
`dest` under `/etc/systemd/resolved.conf.d/`, and quoted `mode` entries.
Firedragon declares its existing role-local DNS payload in host inventory.
Managed provisioning rejects unknown capability names before base provisioning;
a new capability needs a concrete package or role owner rather than an ignored
feature string.

`bluetooth` selects BlueZ and the system Bluetooth service policy;
`bluetooth_ui` separately selects the desktop manager, BlueZ and, on Debian,
the PipeWire Bluetooth plugin. The latter does not declare an adapter or
ask the desktop-services role to enable or start Bluetooth.
`brightness_control` selects brightnessctl and, on Debian, brightness-udev;
it does not assert that a controllable backlight exists. Firedragon selects
all three; ubuntu-mobile-dev selects only the two desktop support capabilities.
The server and container select none. Native package maintainer scripts and
presets may independently affect service state; UI-only installation is not
yet qualified as preventing such effects.

The Intel and NVIDIA roles are not yet admitted for managed provisioning:
selecting either GPU stack fails before package actions until the target's
generation, driver, kernel and payload owner are established. The AIO role
likewise fails early: its existing service payload is device-specific and has
no admitted generic cooling-policy owner. These are not active-host selections.

`v4l2loopback` selects Arch Extra's native `v4l2loopback-dkms` on supported
Arch-family x86_64 hosts. Inventory must also declare
`platform_boot_firmware: bios` or `uefi`, `platform_secure_boot: disabled`,
and `v4l2loopback_header_package` as the
already-installed package owning headers for the running kernel. Preflight
checks the native candidate, firmware state, package owner, exact kernel
release and existing options before package changes. It does not install a
boot-time module-load declaration or load a device. Existing personal/system
module-load declarations are not removed. Secure Boot signing, other
platforms and native qualification remain open; a kernel upgrade may require
reboot and renewed header admission before convergence can finish.

## Payload Ownership

System payloads:

- Must be copied, templated, enabled, or validated by an Ansible role.
- Must not rely on `hosts/<host>/setup.sh` as the active owner.

User payloads:

- Must be referenced by `infra/chezmoi/manifests/*.manifest`.
- Are synced through `infra/chezmoi/bin/chezmoi-sync` and applied by chezmoi.

Runtime-generated files:

- Must stay out of manifests unless ownership is explicitly changed.
- Examples include theme-manager outputs, caches, clipboard history, and systemd user `*.target.wants` symlinks.

## Verification

```bash
ansible-inventory -i infra/ansible/inventory/hosts.yml --host <hostname>
./infra/validate-parity.sh --host <hostname>
```

For syntax-only Ansible validation:

```bash
cd infra/ansible
ansible-playbook -i inventory/hosts.yml playbooks/foundation.yml --syntax-check
ansible-playbook -i inventory/hosts.yml playbooks/site.yml --syntax-check
```

## Troubleshooting

If a managed host receives the wrong behavior, inspect these first:

1. Inventory group membership in `infra/ansible/inventory/hosts.yml`.
2. Host variables in `infra/ansible/inventory/host_vars/<host>.yml`.
3. Role defaults and validation for the role that should own the behavior.
4. Chezmoi manifests if the issue is user state.

Only use legacy host setup scripts for historical diagnosis or explicit recovery work.
