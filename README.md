# Dragonarchy — Reproducible Host Management

Dragonarchy is an opinionated Linux host-management system. Its goal is to let users declare supported hosts, compose reliable capabilities and personalize cohesive defaults without modifying core implementation for each machine. It is not limited to the current owner's dotfiles, and does not require becoming a distribution with its own installer ISO or package repositories.

- **Ansible** for system-level state (packages, services, hardware config)
- **chezmoi** for static user configuration
- **Manifests** for declarative dotfile ownership
- **Passage** for password management; `age` and `sops` remain selected on Arch

Use `./install` to converge a declared host through Ansible and chezmoi. There is no fallback installer or built-in conversion of older installations; any work on them is manual and separately authorized. Native qualification and incumbent capability parity remain open.

Parity means preserving required behavior while removing cruft and replacing patchwork—not reproducing every legacy file or script. Cohesive desktop orchestration, including suitable Omarchy/Quickshell command and plugin mechanisms, belongs to that work. Unrelated feature expansion remains deferred. The [managed lifecycle contract and closure ledger](docs/architecture/managed-lifecycle.md) define the scope, evidence and incumbent fleet completion requirements; no native readiness or reproducible package-version claim follows from static checks alone.

## Quick Start

Clone the repository and [declare a host and its managed user](hosts/README.md#creating-or-updating-a-managed-host) in Ansible inventory. Use an empty managed home and a supported target for onboarding. The controller needs Python 3 and Ansible; the system package planner also needs mikefarah yq v4. User convergence requires chezmoi where it runs.

```bash
git clone https://github.com/ZanzyTHEbar/dragonarchy ~/dotfiles
cd ~/dotfiles
# Replace HOST and USER with the inventory host and its declared account.
./install --host HOST --user USER --dry-run
./install --host HOST --user USER --system-only --dry-run
./install --host HOST --user USER --user-only --dry-run
```

Once you have reviewed the declaration and are authorized to apply to the target, run `./install --host HOST --user USER` to converge both system and user state. A preview is not proof of native readiness or authorization to overwrite existing state.

The incumbent acceptance hosts are `firedragon`, `microdragon`, and `ubuntu-mobile-dev`. [`dev-vm`](docs/runbooks/dev-vm.md) is a separate SSH developer guest profile. [Local container targeting](docs/architecture/host-model.md#local-container-opt-in) is opt-in with no enrolled host. `dragon` and `goldendragon` are archived, not install targets.

[`babygirl`](docs/runbooks/babygirl.md) is a separate local Apple Silicon profile
for Zsh, OpenCode, Neovim, cargo-gc and git-twig.

## Architecture

This repository uses a **declarative control-plane architecture**:

| Domain | Tool | Owns |
|--------|------|------|
| **System state** | Ansible | Packages, services, kernel modules, `/etc` configs |
| **Static user state** | chezmoi | Manifest-selected dotfiles and application defaults |
| **Generated user state** | Runtime components | Generated themes, caches and mutable preferences |
| **Secrets** | Passage | Password management |

## Directory Structure

```bash
dragonarchy/
├── install             # Main entrypoint (Ansible + chezmoi)
├── packages/           # Canonical dotfile payloads (chezmoi-managed)
│   ├── zsh/            # Zsh configuration
│   ├── git/            # Git configuration
│   ├── kitty/          # Kitty terminal
│   ├── nvim/           # Neovim configuration
│   ├── ssh/            # SSH configuration
│   └── ...
├── hosts/              # Host-specific system configs and dotfile overlays
│   ├── firedragon/     # ASUS laptop
│   ├── legacy/         # Archived dragon and goldendragon payloads (retained)
│   └── ...
├── infra/
│   ├── ansible/        # System-state control plane (packages, services, hardware)
│   │   ├── roles/      # Ansible roles (base, packages, sddm, hyprland, etc.)
│   │   ├── playbooks/  # Playbooks (foundation.yml, site.yml, edge-cases.yml)
│   │   └── inventory/  # Host inventory and variables
│   ├── chezmoi/        # User-state control plane (dotfiles)
│   │   ├── manifests/  # Canonical dotfile manifest declarations
│   │   └── bin/        # Sync tooling (chezmoi-sync)
│   └── packer/         # Proxmox validation template pipeline
├── scripts/
│   ├── lib/            # Shared helpers
│   ├── install/        # Managed package manifest, exporter and update wrapper
│   ├── theme-manager/  # Theme management scripts
│   ├── utilities/      # Utility scripts
│   └── hardware/       # Hardware-specific scripts
├── secrets/            # Encrypted secrets management
└── docs/               # Architecture docs and runbooks
```

## Script Entry Points

Executable logic lives under `scripts/` (e.g., `scripts/theme-manager`, `scripts/hardware`, `scripts/utilities`).  
Packages expose those commands via relative symlinks tracked in `scripts/tools/bin-links.manifest`.  

```bash
# Inspect the manifest
cat scripts/tools/bin-links.manifest

# Create or verify links (per package or entire repo)
scripts/tools/sync-bin-links --package hyprland
scripts/tools/sync-bin-links --check
```

When adding a new command:

1. Place the executable in the appropriate `scripts/<area>/` directory and make it executable.
2. Append an entry to `scripts/tools/bin-links.manifest` with `package=`, `target=` (canonical script), and `link=` (package `.local/bin` path).
3. Run `scripts/tools/sync-bin-links --package <name>` to generate or verify the package-local symlink.

The selected chezmoi manifests determine which package-local commands are installed. Changing the link manifest alone does not add a command to a host.

## Commands

### Basic Usage

```bash
# Replace MANAGED_USER with the account declared for microdragon in your inventory.
./install --host microdragon --user MANAGED_USER --dry-run
./install --host microdragon --user MANAGED_USER --system-only --dry-run
./install --host microdragon --user MANAGED_USER --user-only --dry-run
./infra/validate-parity.sh --host microdragon  # Static coverage, not behavioral proof
```

## Package Selection

`scripts/install/deps.manifest.toml` defines package groups. The Ansible `packages` role resolves the inventory selections through `scripts/install/export-package-plan.sh`. Every selected group is required; missing AUR or script providers stop the plan before package actions. See the [package manifest contract](docs/architecture/package-manifest-contract.md).

The two desktops select `core_cli` alongside their desktop groups.
`dev-vm` adds its own developer groups; `microdragon` selects only `core_cli`.
Only `dev-vm` opts in to native Docker (`docker.io`, `docker-compose`,
`docker-buildx`). It stays headless and does not grant Docker group membership.
Developer defaults do not remove or reset personal language managers and tools.

Every managed `core_cli` selects upstream Passage 1.7.4a0 with the official
Rage 0.12.1 Linux backend, pinned by SHA-256. The installed upstream shell
program is patched to call its private backend directly, regardless of shell
environment. The pinned Rage key-generation executable is also published for
manual setup; provisioning never invokes it. Supported targets are x86_64/aarch64 Arch, CachyOS, Debian 13 and
Ubuntu 26.04 with glibc 2.35 or newer. Platform and incumbent checks precede
package actions. Existing foreign commands are not adopted; incomplete
installations or changed pins require explicit recovery. Native qualification
remains deferred. No identity, store, or existing encrypted file is managed.
On Debian 13 and Ubuntu 26.04, desktop `dev` declares distro `lazygit`; its
native package gate refuses competing commands or unverified native payloads.

## Optional app configuration

Dragonarchy does not select Zed, Typora, Xournal++ or its OpenCode integrations
on the incumbent profiles by default. Select configuration in inventory with
`host_config_opt_ins`, for example `[opencode, zed, typora, xournalpp]` on a
Hyprland host. Add `zed-ai` separately to enable AI in the managed Zed settings.
The `dev_vm_toolchain` profile implies OpenCode configuration. These choices
do not install apps or clean up an existing home. See the
[optional app configuration contract](infra/chezmoi/README.md#optional-app-configuration).

## System Validation

The read-only source coverage check validates inventory, role coverage and manifest sources:

```bash
./infra/validate-parity.sh --host firedragon
./infra/validate-parity.sh --host microdragon
./infra/validate-parity.sh --host ubuntu-mobile-dev
```

Unknown and archived hosts are rejected. Success checks static coverage only, not behavioral parity or native readiness.

## Managed updates

`./install --update` uses the current checkout to upgrade declared packages
and converge managed user state. Review the checkout and target declaration
before applying. See [managed source recovery](infra/chezmoi/README.md#managed-source-recovery)
for interrupted source transactions.

```bash
./install --update --host HOST --user USER --dry-run
./install --update --host HOST --user USER

# Installed desktop controls; these do not provision a host.
dragon-cli
dragon-cli theme
dragon-cli theme update
dragon-cli cursors
dragon-cli fonts
dragon-cli utilities
dragon-cli utilities web-apps
dragon-cli power-menu
```

Theme repository updates are separate from managed host updates.

## Centralized Logging

All scripts use a centralized logging library (`scripts/lib/logging.sh`) providing:

- Consistent color-coded output across all scripts
- Standard logging functions: `log_info`, `log_success`, `log_warning`, `log_error`, `log_step`
- Debug mode support: `DEBUG=1 ./script.sh`
- Single source of truth for all logging functionality

See [scripts/lib/README.md](scripts/lib/README.md) for usage details.

## Platforms

The inventory models Arch-family and Debian-family hosts. Exact platform and provider admission depends on the selected capabilities; see the [host model](docs/architecture/host-model.md) and [closure ledger](docs/architecture/managed-lifecycle.md).

## Proxmox Validation Templates

Use the Proxmox-backed template lane when you need a stronger disposable-machine substrate for Ansible + chezmoi validation:

```bash
cd infra/packer
./scripts/run-packer-build.sh \
  -only=debian-14-validation-template.proxmox-clone.debian_14_validation \
  -var-file=local.auto.pkrvars.hcl
```

The wrapper is required because the Packer HCL is intentionally split across `builds/` and `sources/`, while `packer build .` only loads HCL files from the working directory.

Use it for:

- Debian and Arch disposable validation VMs
- desktop-class Arch graphical validation VMs
- managed clean-home, repeat-convergence and interrupted-source validation in authorized disposable guests

Operator docs:

- [Proxmox VM template strategy](docs/architecture/proxmox-vm-template-strategy.md)
- [Disposable validation workflow](docs/runbooks/proxmox-validation-template-workflow.md)

## Docs

See [docs/](docs/) for more documentation.
