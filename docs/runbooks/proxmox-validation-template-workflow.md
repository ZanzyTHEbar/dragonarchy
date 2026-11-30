# Proxmox Validation Template Workflow

## Purpose

Use this workflow for separately authorized **disposable guests only**. See the [VM template strategy](../architecture/proxmox-vm-template-strategy.md).

## Target artifacts

Gold templates:

- `debian-14-cloud-base`
- `arch-cloud-base`

Validation templates:

- `dotfiles-debian-14-validation-template`
- `dotfiles-arch-validation-template`
- `dotfiles-arch-graphical-validation-template`

Disposable VMs:

- `dotfiles-managed-debian-*`
- `dotfiles-managed-arch-*`
- `dotfiles-graphical-arch-*`

## Phase 1: Create or refresh the gold template

Run on the Proxmox node:

```bash
./infra/packer/scripts/create-cloud-base-template.sh \
  --distro debian-14 \
  --vm-id 9100 \
  --name debian-14-cloud-base \
  --ssh-public-key-file ~/.ssh/id_ed25519.pub
```

For Arch:

```bash
./infra/packer/scripts/create-cloud-base-template.sh \
  --distro arch \
  --vm-id 9200 \
  --name arch-cloud-base \
  --ssh-public-key-file ~/.ssh/id_ed25519.pub
```

Keep the Arch validation lane aligned with the Arch gold-template firmware assumptions:

- BIOS: `seabios`
- machine type: `pc`

This phase should be rerun when the upstream cloud image is intentionally refreshed.

## Phase 2: Build the validation template with Packer

Prepare variables:

```bash
cd ~/dotfiles/infra/packer
cp local.auto.pkrvars.hcl.example local.auto.pkrvars.hcl
```

Build the Debian validation template:

```bash
./scripts/run-packer-build.sh \
  -only=debian-14-validation-template.proxmox-clone.debian_14_validation \
  -var-file=local.auto.pkrvars.hcl
```

Build the Arch validation template:

```bash
./scripts/run-packer-build.sh \
  -only=arch-validation-template.proxmox-clone.arch_validation \
  -var-file=local.auto.pkrvars.hcl
```

Build the Arch graphical validation template:

```bash
./scripts/run-packer-build.sh \
  -only=arch-graphical-validation-template.proxmox-clone.arch_graphical_validation \
  -var-file=local.auto.pkrvars.hcl
```

The wrapper is required because the repo keeps the Packer HCL split across `sources/` and `builds/`, while `packer build .` only evaluates `.pkr.hcl` files in the current working directory.

Expected result:

- the builder clones the gold template
- installs validation prerequisites
- cleans cloud-init and machine identity state
- freezes a reusable validation template artifact

### Package tiers vs what a disposable VM proves

The [package manifest contract](../architecture/package-manifest-contract.md) describes repo-native, AUR and script tiers. Packer installs only validation prerequisites, not the complete managed plan. For system convergence, supply mikefarah yq v4 on the controller and verify that the selected providers admit the guest distribution and version. An unprovided selected tier blocks apply. A plan or successful template build does not prove native package operation.

## Phase 3: Clone a disposable VM

Create a disposable Debian VM:

```bash
./infra/packer/scripts/create-disposable-validation-vm.sh \
  --template dotfiles-debian-14-validation-template \
  --vm-id 9401 \
  --name dotfiles-managed-debian-01 \
  --ssh-public-key-file ~/.ssh/id_ed25519.pub
```

Create a disposable Arch VM:

```bash
./infra/packer/scripts/create-disposable-validation-vm.sh \
  --template dotfiles-arch-validation-template \
  --vm-id 9402 \
  --name dotfiles-managed-arch-01 \
  --ssh-public-key-file ~/.ssh/id_ed25519.pub
```

Create a disposable Arch graphical VM:

```bash
./infra/packer/scripts/create-disposable-validation-vm.sh \
  --template dotfiles-arch-graphical-validation-template \
  --vm-id 9403 \
  --name dotfiles-graphical-arch-01 \
  --memory-mb 8192 \
  --cores 4 \
  --ssh-public-key-file ~/.ssh/id_ed25519.pub
```

The graphical Arch lane supplies a desktop-capable guest for managed session validation.

It is expected to drive a real tty-backed graphical Hyprland smoke, not only package installation or SSH reachability checks.

Use linked clones only for short-lived experimentation.

Use full clones for any run whose artifacts or logs you want to preserve independently.

## Phase 4: Prepare the guest and candidate

In the disposable guest, clone the repository into a fresh directory and check
out the exact candidate revision. Record the revision and guest image. Declare
an inventory host and managed user for this guest using the
[host model](../architecture/host-model.md). Do not reuse an incumbent's tuple.
Use an empty managed home and confirm Stow is absent. Configure the inventory
connection and ensure you have the prerequisites for the selected roles.

## Phase 5: Validate managed convergence

From the candidate checkout, replace `HOST` and `USER` with the declared guest
tuple:

```bash
./infra/validate-parity.sh --host HOST
./install --host HOST --user USER --dry-run
```

For authorized apply-mode proof, run `./install --host HOST --user USER` and
repeat the same command to measure convergence. Use `--user-only` if the
scenario is scoped to static user state; record that limitation. For interrupted
source recovery, use a separate disposable scenario and the [managed source
recovery procedure](../../infra/chezmoi/README.md#managed-source-recovery).
Record interruption point, recovery evidence and any state that was preserved
or refused. Do not treat a preview or a fresh run as recovery evidence.

## Evidence and stop conditions

| Lane | Evidence to record |
|---|---|
| Debian or Arch validation template | Boot, cloud-init, guest agent and validation tooling |
| Debian or Arch disposable managed guest | Selected provider admission, clean-home convergence, repeat behavior and managed interruption/recovery |
| Arch graphical guest | A tty-backed Hyprland session and observed compositor/runtime state |

Stop if the guest tuple, checkout, prerequisites, provider admission or source
ownership are unresolved. A VM cannot qualify the incumbent hardware, and
these results do not authorize a live action. See the [incumbent completion
gate](../architecture/managed-lifecycle.md#qualification-and-operating-boundary).
