# Proxmox VM Template Strategy

## Purpose

Use Proxmox disposable guests to validate managed `./install` on Debian and Arch, including a graphical Arch session. VM evidence does not qualify incumbent hosts or physical hardware.

## Decision

Use a three-layer model:

1. gold cloud-base templates created directly from official cloud images
2. Packer-built validation templates cloned from those gold bases
3. disposable validation VMs cloned from the validation templates

## Why this is the best fit

### Official cloud images for the gold layer

Use official cloud images for Debian and Arch because they are:

- repeatable
- cloud-init native
- fast to import into Proxmox
- easier to refresh than ISO installs

For this repo, the gold layer should be:

- `debian-14-cloud-base`
- `arch-cloud-base`

Do not use CachyOS as the gold template.

The repo is Arch-first in daily use, but CachyOS is the wrong substrate for repeatable disposable validation because the important requirement here is cloud-init-backed reproducibility, not workstation flavor.

If CachyOS behavior matters, test it later as a follow-on disposable VM lane after the Arch cloud-image lane is stable.

### Packer for the validation layer

Use `proxmox-clone` for the validation-template layer because it is good at:

- cloning a prepared cloud-init-ready template
- provisioning repo-validation tooling
- freezing a reusable validation template artifact

For this repo, the validation layer should add:

- `git`
- `ansible-core`
- `jq`
- `python`
- `chezmoi`
- `qemu-guest-agent`

That makes the validation template the reproducible handoff between infrastructure and repo validation.

For graphical Arch validation, use a separate desktop-class validation template rather than mutating the headless Arch lane.

That graphical template should add:

- Hyprland session packages
- Wayland portal packages
- a virtual VGA adapter suitable for a desktop console
- guest helpers such as `spice-vdagent`
- VM-safe rendering defaults for nested graphical validation

### Disposable clones for the execution layer

The disposable VM is where the actual scenario runs:

1. clone the validation template
2. boot with cloud-init
3. check out the exact candidate revision in a fresh clone
4. declare and verify a guest-specific inventory host, user, home and source
5. validate managed convergence, repeat and interrupted-source recovery without Stow

This keeps the validation template immutable and the risky stateful work disposable.

## Boundary with existing control planes

### Packer owns

- template baking
- validation-template prerequisites
- guest baseline for disposable VM creation

### Ansible owns

- converging the real or disposable host after boot
- system-state ownership under `infra/ansible`

### Chezmoi owns

- generated user-state rendering
- manifest-owned static user state and managed source reconciliation under `infra/chezmoi`

## Builder choice

### `proxmox-clone`

Use `proxmox-clone` for:

- Debian validation template builds
- Arch validation template builds
- any workflow that starts from a prepared cloud-init gold template

### `proxmox-iso`

Do not use `proxmox-iso` for the normal Debian or Arch gold-template path.

Only use it when:

- a distro does not publish a usable cloud image
- a test requires installer-time behavior that a cloud image cannot represent

## Reproduce a candidate

Record the exact revision, image, inventory tuple and package inputs. Use a fresh checkout and empty managed home in the disposable guest. Start a new guest rather than resetting or reusing an unrelated checkout. Supply mikefarah yq v4 separately before testing system package convergence.

## Recommended lanes

### Debian 14 lane

Use for clean-home managed installation and repeat convergence on an admitted Debian-family guest. A template boot does not establish that every selected provider admits the guest distribution.

### Arch lane

Use second for:

- Hyprland/session-adjacent confidence
- Arch-specific package/runtime validation
- user-session behavior before touching live Arch hosts

### Arch graphical lane

Use after the headless Arch disposable lane is already stable.

Its job is narrower:

- prove a desktop-capable Arch validation substrate exists
- give Hyprland and session tooling a real graphical VM surface
- keep that proof isolated from the headless cloud-image lane

## Evidence boundary

Use the [disposable validation runbook](../runbooks/proxmox-validation-template-workflow.md) to record managed results. Keep template boot, guest convergence, graphical session behavior and native hardware evidence separate. Native qualification on the three incumbents requires separate authorization and the evidence in the [closure ledger](managed-lifecycle.md#qualification-and-operating-boundary).
