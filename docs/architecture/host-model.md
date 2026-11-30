# Host Model

## Source of truth

Managed provisioning uses Ansible inventory plus host variables as its runtime
source of truth.

The rule is:

- host variables define host identity and declared capabilities
- inventory groups identify platform family and host role
- playbooks select optional roles from declared capabilities, GPU stack, desktop stack, or display manager
- manually assigned role-selector groups must not contradict those declarations

## Inventory groups

The active inventory models these group axes:

- distro family: `arch`, `debian`
- form factor / role: `desktop`, `laptop`, `server`
Optional role-selector groups are checked against metadata if manually assigned;
the active inventory does not need them to select roles.

## Metadata-to-group contract

The inventory is not allowed to drift away from host metadata.

The current contract is:

- `host_role` must match one of `desktop`, `laptop`, or `server`
- `host_platform_family` must match one of `arch` or `debian`
- a manually assigned `hyprland` or `sddm` group must agree with
  `host_desktop_stack` or `display_manager`, respectively
- `host_gpu_stack` entries correspond to optional selector groups:
  - `amd-gpu` -> `amd_gpu`
  - `intel` -> `intel_gpu`
  - `nvidia` -> `nvidia`
- these `host_capabilities` entries correspond to optional selector groups:
  - `tlp` -> `tlp`
  - `fingerprint` -> `fingerprint`
  - `resolved` -> `resolved`
  - `asus` -> `asus`
  - `hibernation` -> `hibernation`
  - `aio-cooler` -> `aio_cooler`
  - `v4l2loopback` -> `v4l2loopback`
  - `power_sleep` -> `power_sleep`
  - `iwd` -> `iwd`
  - `networkmanager` -> `networkmanager`
  - `acpi_wakeup` -> `acpi_wakeup`
  - `nfs_client` -> `nfs_client`

Other capability tokens may select behavior without a corresponding group.

## Required host variables

Every managed host must define:

- `host_role`
- `host_platform_family`
- `host_desktop_stack`
- `host_gpu_stack`
- `host_capabilities`

## Current host mapping

### `firedragon`

- role: `laptop`
- platform family: `arch`
- desktop stack: `hyprland`
- gpu stack: `amd-gpu`
- capabilities: `battery`, `bluetooth`, `bluetooth_ui`, `brightness_control`,
  `resolved`, `tlp`, `asus`, `laptop_hardware_tools`, `acpi_call`,
  `amd_microcode`, `amd_gpu_tools`

### `microdragon`

- role: `server`
- platform family: `debian`
- desktop stack: `none`
- gpu stack: none
- capabilities: none

### `ubuntu-mobile-dev`

- role: `desktop`
- platform family: `debian`
- desktop stack: `hyprland`
- gpu stack: none
- capabilities: `power_profiles`, `bluetooth_ui`, `brightness_control`

### `dev-vm`

- role: `server`
- platform family: `debian` (Ubuntu 26.04 Server amd64 target)
- desktop stack, GPU stack, and optional capabilities: none
- connection: SSH, with a private endpoint and managed account
- package groups: `core_cli`, `dev`

See the [developer VM runbook](../runbooks/dev-vm.md). This separate inventory
profile does not change the three incumbent hosts' acceptance gates.

`dragon` and `goldendragon` are archived under `hosts/legacy/`, not active
inventory hosts. See [hosts/README.md](../../hosts/README.md) for opt-in
contracts and the inventory host variables for the authoritative declarations.

The `desktop` and `server` inventory groups describe roles, not fallback
targets. Select an explicit inventory host and its declared managed user with
`./install --host HOST --user USER`. An undeclared host is not installable.
The retired fixture names `desktop` and `headless` remain reserved as host
names, including case variants and DNS names with those short names. New
inventory names must not reuse an incumbent's short name or alias its
payload directory.

## Local container opt-in

Container targeting is an inventory opt-in, not a hostname or a fallback.
No container host is currently enrolled, and this contract does not establish
container acceptance. A container target must declare the following tuple:

| Inventory field | Required value |
| --- | --- |
| `target_profile` | `container` |
| `target_connection`, `platform_connection_mode`, `ansible_connection` | `local` |
| `platform_local_connection_policy`, `platform_container_policy` | `required` |
| `platform_remote_connection_policy` | `forbidden` |
| `platform_container_identity` | `declared-local-container` |

The selected managed account must be unique, and its home and chezmoi source
must match the inventory target home and source. The home cannot be `/` or
`/root`; the source must be `<target_home>/.local/share/chezmoi`. Controller-home
use and generic platform fallback are forbidden, and unsupported combinations
are rejected. Container updates require execution inside a detected container.
A container declaration alone does not select boot, host time management or
desktop activation.

## Host payloads

Only explicit consumers make files under `hosts/` active: Ansible roles
select system payloads and chezmoi manifests select static user payloads.
Archived directories and historical trait files are not inventory inputs.
