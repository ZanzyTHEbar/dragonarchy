# Host Model

## Source of truth

The new architecture uses Ansible inventory plus host variables as the only runtime source of truth.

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
NetBird is retired. OpenFortiVPN sources remain for archived reference; no
active host selects that role.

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

### `opencode-runtime`

- role: `server`
- platform family: `debian`
- desktop stack: `none`
- gpu stack: none
- capabilities: none
- connection: local container/runtime profile

### `ubuntu-mobile-dev`

- role: `desktop`
- platform family: `debian`
- desktop stack: `hyprland`
- gpu stack: none
- capabilities: `power_profiles`, `bluetooth_ui`, `brightness_control`

`dragon` and `goldendragon` are archived under `hosts/legacy/`, not active
inventory hosts. See [hosts/README.md](../../hosts/README.md) for opt-in
contracts and the inventory host variables for the authoritative declarations.

## Legacy data sources

These remain reference material only:

- `hosts/<host>/.traits`
- `hosts/<host>/setup.sh`
- `hosts/<host>/etc/`
- `hosts/<host>/dotfiles/`

They must not become the runtime source of truth in the new architecture.
