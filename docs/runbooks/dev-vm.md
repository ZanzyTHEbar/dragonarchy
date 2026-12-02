# Developer VM profile

[`dev-vm`](../../infra/ansible/inventory/hosts.yml) is Dragonarchy's canonical
post-bootstrap profile for an Ubuntu 26.04 Server amd64 developer guest over
SSH. Use the standard `./install --host dev-vm` entrypoint with a privately
declared `ubuntu` account; no inventory override is needed. It does not replace the
`ubuntu-mobile-dev` desktop profile or change the three incumbent profiles.

Ansible owns the baseline system policy, the selected account and the
`core_cli`, `dev` and `dev_vm_toolchain` package groups. The shared `dev`
group still supplies GCC/G++, Make, Go and Rust/Cargo from apt, plus the
existing pinned Node LTS (with npm/npx), fnm and dua. The guest-only group
adds Clang/LLVM tools, CMake, Ninja, GDB, Autotools, ccache, zip and the
Ubuntu package `openjdk-17-jdk-headless`. These apt packages track Ubuntu
26.04; `universe` must be enabled. It also supplies the [checksum-pinned
Bun 1.4.2 Linux x64 baseline release][bun] (requires SSE4.2), the
operator-run Android SDK installer and an isolated [Rustup 1.29.3][rustup]
driver. Provisioning does not run the SDK installer or install a Rust
toolchain.

Chezmoi selects the existing headless Zsh, Git/SSH and developer configs.
The inventory's `host_config_opt_ins: [opencode-v2]` selects the
[OpenCode V2 configuration and workflow package](../../packages/opencode-v2/README.md).
The `ubuntu` account installs and updates the tools independently; see the
package README and [user-tool setup below](#install-and-update-user-tools).
This profile does not provision EAS CLI, Android Studio, an emulator,
a system image or KVM; it is not full parity with the mobile VM.

The profile selects no desktop session, printing, Bluetooth, power or hardware
activation, and leaves Dragonarchy's guest time and firewall management off.
The existing base role writes a polkit admin rule for the `sudo` group. VM
creation, SSH bootstrap, networking, passthrough and data migration remain
outside this profile.

## Docker

`dev-vm` opts in to Ubuntu's `docker.io`, `docker-compose` (Compose v2) and
`docker-buildx`. A full managed install enables the vendor `docker.socket`
and enables/starts `docker.service`; it adds no user to the root-equivalent
`docker` group. Use `sudo docker ...`, `sudo docker compose ...` and
`sudo docker buildx ...`. The daemon API uses the native Unix socket; Docker's
default bridge, NAT and forwarding still apply. Published ports can bypass
UFW rules; bind to loopback explicitly when access should be local only.

Install and update both check the native systemd target, selected packages,
existing providers, unit overrides and `daemon.json` before package actions.
Use a separately approved full install to enroll missing Docker packages or
converge service enablement; `--update` only upgrades installed native packages
and their maintainer hooks can restart Docker. Removing the capability does
not stop Docker or remove packages, configuration or data. See the
[system service contract](../../infra/ansible/roles/system_services/README.md#docker-approved-native-defaults)
for safety and recovery boundaries.

## Preview from the controller

From the repository root, with `DOTFILES_INVENTORY` unset, inspect membership
and playbook syntax offline:

```bash
inventory="$PWD/infra/ansible/inventory/hosts.yml"
ansible-inventory -i "$inventory" --graph
ANSIBLE_CONFIG="$PWD/infra/ansible/ansible.cfg" \
  ansible-playbook -i "$inventory" infra/ansible/playbooks/site.yml --syntax-check
```

For a target-bound plan, create the ignored
`infra/ansible/inventory/host_vars/dev-vm/90-local.yml` on the controller.
Replace every placeholder below. Declare the existing SSH login separately
from the managed `ubuntu` account (UID and GID 1000), even if they are the
same. Its home is `/home/ubuntu`. Select supplementary groups
explicitly; use `[]` if none are needed. Keep SSH identity selection in local
SSH configuration or the agent and don't put private keys or tokens in the
inventory. Review the guest's host key through your normal SSH trust process
before any future connection.

```yaml
ansible_host: "<guest-address-or-ssh-alias>"
ansible_user: "<ssh-login>"
target_home: "/home/ubuntu"
target_source: "/home/ubuntu/.local/share/chezmoi"
managed_users:
  - name: "ubuntu"
    home: "/home/ubuntu"
    chezmoi_source: "/home/ubuntu/.local/share/chezmoi"
    shell: /usr/bin/zsh
    groups: []
```

```bash
./install --host dev-vm --user ubuntu --update --dry-run
```

This exact combination resolves the inventory tuple and prints the update
outline without connecting to the guest. It does not enumerate pinned tools,
simulate packages or show a chezmoi diff. Plain `--dry-run` with system tasks
**does contact the guest** and runs Ansible checks. The pinned provider roles
inspect local ownership on the guest in check mode but do not download or
publish releases. Do not use that mode for offline preview.

Before any separately approved apply, complete the definitive guest storage
bootstrap. Full install and update refuse unprovisioned or mismatched storage
before package actions. Verify the SSH login, sudo and guest
prerequisites (including Python with python-apt and chezmoi for user state),
the controller's [Ansible collection](../../infra/ansible/requirements.yml)
and mikefarah yq v4, and review incumbent package and home ownership.
Inventory and plan checks do not qualify install, repeat convergence,
recovery, or working tools on the guest.

## Optional manual Quiet Orbit on VM103

This is a manual console session, not a desktop role or a boot option. Use the
separately approved revision on clean `main` and obtain authorization for each
VM action before connecting, applying, or opening the console. Keep
`host_desktop_stack: none`, `host_role: server`, `host_platform_family: debian`,
and `display_manager: none`. Keep SSH and the existing user manager and
OpenCode service in place. The VM-only source opt-in uses the same ignored
`90-local.yml` as above:

```yaml
host_config_opt_ins: [opencode-v2, quiet-orbit]
quiet_orbit_expected_machine_id: "<VM103 machine ID verified independently of this Ansible connection>"
keyboard_layouts:
  - layout: "<explicit layout from VM103's installed XKB symbols>"
    variant: ""
```

Quote the 32 lowercase hexadecimal digits, and declare one to four actual
layout/variant pairs. Use an empty variant for a group's default. The role
checks the target's `/usr/share/X11/xkb/symbols`; it never derives a group from
the controller or the guest's console keymap.

1. For VM103's existing enrollment from #11, preserve the protected marker
   and US keyboard pair. **Do not rerun enrollment for this follow-up.**
   A separately authorized *initial enrollment* uses the commands below
   after verifying the SSH identity and installed XKB symbols. Check mode
   contacts the guest and validates the same inputs. A clean stage plans a
   change; a matching protected pair reports no change. Any future user-source
   update is separate and must be applied with the desktop inactive.

   ```bash
   infra/ansible/run-playbook.sh playbooks/quiet-orbit-enrollment.yml --limit dev-vm --check
   infra/ansible/run-playbook.sh playbooks/quiet-orbit-enrollment.yml --limit dev-vm
   ./install --host dev-vm --user ubuntu --user-only
   ```

   The root stage verifies the native Ubuntu 26.04 Resolute amd64 guest, the
   `ubuntu` account (UID 1000, `/home/ubuntu`), and the independently supplied
   machine ID. It creates root:root `0644` `keyboard.lua` and then
   `quiet-orbit-machine-id` under `/etc/dragonarchy`. It refuses an incomplete,
   differing, or unsafe existing pair. An exact pair permits a no-op only.
   Preserve both paths and any `.quiet-orbit-*` staging directory for review
   after a failed or interrupted apply. A failed marker publication rolls back
   the newly linked keyboard only while its staged inode, permissions and
   bytes still match.
2. Before rendering, verify the approved
   [Walker provider's structural CSS](../../infra/ansible/roles/packages/tasks/launcher.yml)
   is installed at `/usr/local/share/dragon-launcher/walker-2.17.2.css` as a
   readable, nonempty regular file. The user stage supplies `~/.config/dragon/`
   theme inputs, `~/.config/hypr/defaults/*.lua`, and the helpers under
   `~/.local/libexec/dragon/theme-manager/`. As `ubuntu` on VM103, run the
   installed offline generator with no arguments:

   ```bash
   env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu LANG=C.UTF-8 \
     PATH=/usr/bin:/bin XDG_CONFIG_HOME=/home/ubuntu/.config \
     /home/ubuntu/.local/bin/theme-bootstrap
   ```

   Exit 0 prepares `~/.config/hypr/colors-theme.lua`, initializes missing
   `hypr/local/{monitor,keyboard,cursor,user,host}.lua`, and publishes
   `quiet-orbit/palette.plm` and Walker's generated CSS within `~/.config`.
   The no-argument command runs without a display or user bus; the headless
   user apply skips desktop post-hooks. On exit 1, keep any reported recovery
   state and resolve the input or ownership conflict before launching.
3. Before seat0, verify the already approved passive prerequisites: the
   package-owned Hyprland 0.57.2 and Ubuntu UWSM `0.25.2+ds-1`, Linux
   `SO_PEERPIDFD`, a logind user runtime and bus, the managed Workspace
   Indicator binary/config, Clipse/`wl-paste`/`wl-clip-persist`, `swaybg`,
   Kitty, and the fixed Hokum, Elephant 2.22.1 and Walker 2.17.2 providers
   (including the approved 15 Elephant plugins and structural CSS). See the
   [provider contracts](../../infra/ansible/roles/packages/README.md).
   No substitute provider, package action or service enablement is part of
   the manual launch. `nmtui` and Pavucontrol are UI actions, not core scene
   dependencies. Wlogout and WOB may be present but are not requested.

   Verify the held patched Pleamar 0.7.31 executable, its ABI libraries
   against the approved build receipt, and both installed scene entrypoints
   with the real generated `palette.plm` from step 2. Run only these read-only
   commands as the authorized account; they do not open a display or use a
   user bus. Use the reviewed executable path, not whichever `pleamar`
   happens to be on `PATH`.

   ```bash
   (
     set -eu
     binary=/usr/local/bin/pleamar
     test -x "$binary"
     printf '%s  %s\n' b8cc7ad3b406c48f51f52f23344bd0f7927157fcbe520ddfc53d7ee2ba62acc7 "$binary" |
       sha256sum --check
     env -i HOME=/home/ubuntu PATH=/usr/bin:/bin LANG=C.UTF-8 "$binary" --version
     env -i HOME=/home/ubuntu PATH=/usr/bin:/bin LANG=C.UTF-8 "$binary" --check \
       /home/ubuntu/.config/quiet-orbit/orbit-core.plm
     env -i HOME=/home/ubuntu PATH=/usr/bin:/bin LANG=C.UTF-8 "$binary" --check \
       /home/ubuntu/.config/quiet-orbit/orbit.plm
   )
   ```

   Require exit 0 for each command and `pleamar 0.7.31` from `--version`.
   Preserve and report mismatches; do not rebuild or publish a substitute
   during this check. `--check` compiles the scene and imports. It does not
   run its Luau, open a layer surface, or qualify display, input, or graphics.
4. Review the effective user activation graph without starting units:

   ```bash
   systemctl --user --no-pager show graphical-session-pre.target graphical-session.target \
     xdg-desktop-autostart.target fumon.service background-graphical.slice xdg-user-dirs.service \
     --property=Wants,Requires,Requisite,PartOf,Slice,FragmentPath,DropInPaths,NeedDaemonReload,ActiveState,Job,UnitFileState
   ```

   The two reviewed Ubuntu package defaults, if present, must have their
   exact protected enablement links under `/etc/systemd/user` and unmodified
   vendor definitions, executables and dependency graphs:

   - UWSM `0.25.2+ds-1`: `graphical-session.target.wants/fumon.service`.
     Fumon monitors the local user manager and sends failure notifications.
     It must be idle before launch, queued behind the graphical target
     before display publication, and running in its packaged
     `background-graphical.slice` when ownership is confirmed. Review any
     failed user units and notification activation providers before the
     trial; the monitor starts before the owned Hokum request. The launcher
     records the monitor invocation and will not take over a replacement.
   - `xdg-user-dirs` `0.19-1`:
     `graphical-session-pre.target.wants/xdg-user-dirs.service`. The existing
     oneshot refreshes standard user-folder preferences before graphical
     startup and must finish before the display is published. Review
     `~/.config/user-dirs.dirs`, the effective update preferences and folder
     paths read-only before authorizing a trial. UWSM can run the updater
     inline when its unit is disabled; the launcher refuses that fallback
     or an executable redirected on `PATH`. It never enables the oneshot.

   UWSM's `-t` suppresses tweak drop-ins, **not XDG autostart**. The guard
   refuses all other unreviewed activation edges, hooks, generators,
   overrides and effective XDG autostarts. The vendor updater desktop
   entry's `X-systemd-skip=true` prevents a separate generated start;
   the managed Debian `Hidden=true` entries remain inert. Do not mask,
   disable, reload, or adopt anything as a workaround; report the exact
   edge or input. `uwsm start -U run` may reload its generated runtime
   definitions. Dragonarchy adds no reload or bulk environment import;
   only the two verified Wayland identity values are published to let
   UWSM's wait service settle.
5. Only after separately authorized preflight, open VM103's Proxmox console
   and authenticate manually as `ubuntu` on the active local `seat0` login
   VT. Run `~/.local/bin/dragonarchy-desktop status` for the inactive baseline,
   then `~/.local/bin/dragonarchy-desktop enable` in the foreground. Do not
   start a second compositor or run `dragon-desktop-session start` from SSH.
   `owned` identifies the UWSM invocation, not the health of its workers.
   Check `journalctl --user -b -t dragon-desktop-session` for startup refusal
   or request completion. Verify real display/input, workspaces, theme and
   wallpaper, clipboard, Hokum, Elephant → Walker, and the core Quiet Orbit
   scene. Mixer/audio, network, Bluetooth, tray, idle/lock, brightness,
   battery and power/thermal controls are unavailable in this mode. It starts
   no audio session, keyring/GCR, polkit agent, idle worker, battery schedule
   or applets (including automount and input-method applets).
6. To roll back the **running** session, use **Super+Ctrl+Alt+M** on the owned
   compositor or `~/.local/bin/dragonarchy-desktop disable` from an authorized,
   authenticated `ubuntu` SSH login on VM103. SSH is for status and owned
   stop, not launch. Verify the console returns, `status` reports `inactive`,
   and SSH and unrelated services remain available. An admitted Fumon scope
   drains with UWSM's graphical slice; Dragonarchy never stops it by name.
   Record exact exits,
   provider digests and observations. On ambiguous ownership or a lost
   reply, preserve the journal, `/run/user/1000/dragonarchy-desktop/` and
   `/run/user/1000/dragon-desktop-startup.json`; don't retry startup, stop
   shared units, or fall back to the workstation startup. Any managed-source
   rollback is a separate approved operation with the display drained; keep
   the existing root enrollment and personal files.

The follow-up has source, offline fixture and controller-parser evidence
only. No VM source or service has been changed by that evidence, and no
native render or console session is qualified.

## How install and update handle pinned tools

A full install checks the complete `dev_vm_toolchain` selection and provider
ownership before base provisioning, then installs the managed tools after
native packages and before user state. `./install --host dev-vm --user ubuntu
--update` checks that same selection before upgrading
installed apt packages, then reconciles the Rust driver and native cache
tooling before chezmoi. This requires the existing
managed Git helper enrollment.
Use full install to enroll missing apt packages (including Docker), Bun or the Android SDK
installer; update does not install or refresh those. `--user-only` does not
run package providers.

[`dev_vm_rust` role][rust-role] pins the official Linux x86-64 `rustup-init`
executable by the published SHA-256 and installs it as `rustup`. Repeat runs
verify installed bytes. Conflicting providers and unsafe paths for the
managed system tools still require explicit review.

## Install and update user tools

Run these steps as `ubuntu`, without `sudo`. Choose one installation method
per tool and use that same method for upgrades. Before writing, check that
the destination directories are yours and writable and that any existing
command entry belongs to the installation you intend to update. Preserve
unknown files and symlinks, including dangling links.

- **[OpenCode V2][opencode]:** use the upstream installer for both install
  and upgrade. It writes `~/.opencode/bin/opencode` and replaces any
  `opencode2`, `opencode2.exe` or `opencode2.cmd` entry there even with
  `--no-modify-path`. If any of those entries belongs to another installation
  or is a custom shim, resolve the conflict before using the installer.

  ```bash
  curl -fsSL https://opencode.ai/v2/install | bash -s -- --no-modify-path
  ```

  The managed configuration uses [V2's default `update: "notify"`][opencode-updates].
  Install updates explicitly. For a running user-owned background service,
  wait until it is idle, then manually restart it using the new binary
  (`"$HOME/.opencode/bin/opencode" service restart`). A CLI version check
  reports the file on disk; check `opencode service status` separately for
  the running service. A config reload does not activate a new executable.
  If a service manager launches OpenCode, verify its executable path and
  use that manager's approved activation procedure instead.
- **[Workmux][workmux]:** use the upstream installer with an explicit
  user-owned directory for install and upgrade. Confirm `~/.local/bin` is
  writable by `ubuntu` first; the installer otherwise attempts `sudo`.
  The installer verifies the release checksum and replaces `workmux` in
  that directory.

  ```bash
  mkdir -p "$HOME/.local/bin" &&
    test -O "$HOME/.local/bin" && test -w "$HOME/.local/bin" &&
    curl -fsSL https://raw.githubusercontent.com/raine/workmux/main/scripts/install.sh |
      WORKMUX_INSTALL_DIR="$HOME/.local/bin" bash
  ```

- **[Git Twig][twig]:** the guest's Node/npm can install the upstream
  package under `~/.local`, exposing `~/.local/bin/git-twig`. Run the same
  command to upgrade. Git 2.40 or newer is required.

  ```bash
  npm install --global --prefix "$HOME/.local" git-twig@latest
  ```

- **[Cargo-GC][cargo-gc]:** use the verified upstream release archive below
  and put `cargo-gc` in `~/.local/bin`. To upgrade, repeat with the desired
  release. Upstream also supports building from source with Rust 1.89 or
  newer: `cargo install --root "$HOME/.local" --git https://github.com/leostera/cargo-gc --locked`.
  If you chose the source install, repeat it with `--force` to update.
  The crates.io package named `cargo-gc` is unrelated.

For a manual release install on Ubuntu amd64, download the archive and
checksum file from the **same release** into a fresh private directory.
Twig and Cargo-GC include the release tag in the filename; use the actual
filename listed on the selected release page.

| Upstream releases | Linux amd64 archive | Check before extraction |
|---|---|---|
| [Workmux][workmux-releases] | `workmux-linux-amd64.tar.gz` | `sha256sum -c workmux-linux-amd64.sha256` |
| [Git Twig][twig-releases] | `git-twig-v0.6.0-x86_64-unknown-linux-gnu.tar.gz` (example) | `sha256sum -c --ignore-missing SHA256SUMS` |
| [Cargo-GC][cargo-gc-releases] | `cargo-gc-v0.1-x86_64-unknown-linux-gnu.tar.gz` (example) | `sha256sum -c --ignore-missing SHA256SUMS` |

Make sure the selected archive reports `OK`. Extract it there with
`tar -xzf` and install the executable with mode `0755` in `~/.local/bin`
(for example, `install -m 0755 ./cargo-gc "$HOME/.local/bin/cargo-gc"` after
creating the directory). On upgrade, replace only the known user copy.
Ansible does not fetch or update these tools, and agents should not upgrade
them without the user's approval.

### PATH and command checks

The V2 activation record adds `~/.opencode/bin` in managed `.zshenv`; the
interactive profile adds `~/.local/bin`. The record leaves the old V1 shell
flags, attach and completion functions, and Neovim specs inactive even if
their files remain. From a fresh login, check which command copy wins.
If needed, put the user directories first in your personal login startup
(for example `~/.zprofile` for Zsh). Use the same export explicitly for
non-login, noninteractive jobs or SSH commands that don't inherit that PATH:

```bash
export PATH="$HOME/.local/bin:$HOME/.opencode/bin:$PATH"
```

Start a fresh shell or clear its command cache (`hash -r`) after a path
change. Compare the selected commands and their versions to the upstream
release or package you installed:

```bash
type -a opencode workmux git-twig cargo-gc
"$HOME/.opencode/bin/opencode" --version
"$HOME/.local/bin/workmux" --version
"$HOME/.local/bin/git-twig" --version
"$HOME/.local/bin/cargo-gc" --version
opencode --version
workmux --version
git --version
git twig --version
cargo --version
cargo gc --version
```

Git looks for `git-twig` on `PATH` and can prefer its Git exec directory
(`git --exec-path`). Cargo looks for `cargo-gc` and can search
`${CARGO_HOME:-$HOME/.cargo}/bin` before `PATH` when that Cargo bin directory
is missing from `PATH`. Check those directories, any Git or Cargo aliases
and earlier PATH entries if the versions differ or multiple copies are
present. If you also use Rustup, keep `~/.local/bin` visible to the chosen
Cargo, including when using the isolated Rust driver's alternate
`CARGO_HOME`. Verify `cargo gc --version` in the same environment as your
builds; no collection is needed for the version check.

### Transition an existing VM103

1. Install the user copies alongside the old system links. Verify ownership,
   resolved paths and versions in a fresh `ubuntu` login and in the job or
   service environment that will use them. Check for callers with hard-coded
   `/usr/local/bin` paths before retiring those links.
2. Confirm who owns any running OpenCode service, its executable and its
   startup command. Before separately approving activation, verify that it
   is idle, its owners have accounted for sessions and jobs, and the
   effective update mode is `notify`. An older managed config may still
   enable automatic updates until the revised config is applied. The binary
   installation and system-link retirement do not restart the service.

   Review the [configuration handoff](#opencode-v2-configuration-handoff)
   before the first V2-profile apply.
3. Before any privileged cleanup, verify each candidate is still a
   root-owned symlink to the exact old path below. Check the payload's
   root ownership, `.dragonarchy-owner` marker and executable against
   Dragonarchy's installed revision. Preserve anything that differs or
   whose ownership is uncertain.

   | Old symlink | Expected target |
   |---|---|
   | `/usr/local/bin/opencode` | `/opt/dragonarchy-dev-vm-agent-tools-2.4.1-0.1.276/opencode` |
   | `/usr/local/bin/workmux` | `/opt/dragonarchy-dev-vm-agent-tools-2.4.1-0.1.276/workmux` |
   | `/usr/local/bin/git-twig` | `/opt/dragonarchy-dev-vm-twig-0.6.0/git-twig` |
   | `/usr/local/bin/cargo-gc` | `/opt/dragonarchy-dev-vm-cargo-gc-0.1/cargo-gc` |

4. Ensure future Dragonarchy runs use a revision without the old provider.
   With separate approval, have the operator archive only those verified
   links so they can be restored if needed, then repeat the command checks.
   Leave the `/opt` payloads for rollback. Dragonarchy leaves all old
   artifacts in place; this transition does not move OpenCode sessions or
   credentials, Workmux worktrees or state, or Cargo caches.

### OpenCode V2 configuration handoff

The V2 opt-in owns the global `~/.config/opencode/opencode.json`, the
curated definitions in `agents/`, `commands/` and `skills/`, and
`~/.opencode/bin/{oc2-worker,oc2-mcp}`. Guarded apply publishes the server
file as a relative link to `.dragonarchy-opencode-v2/opencode.json`.
Later applies verify the link and its receipt before updating the private
payload. `cli.json`, `service.json`, the OpenCode binary, credentials and
runtime data stay with their existing owners. Use project configuration
for project overrides and keep provider credentials user-owned.

On an incumbent home, the publisher refuses any existing `opencode.json`
without its receipt, and refuses an `opencode.jsonc` alongside it. Before
reconciling, arrange a separately approved handoff with the owner and
quiesce OpenCode clients and service. Verify the old regular server file's
identity, ownership, path and metadata against the prior source and journal.
Under the source and BoltDB locks, archive the verified old file and leave
the public slot vacant. Review any shadow file or unknown owner separately.
Release the locks before normal `--user-only` convergence; keep the BoltDB.

Source reconciliation prunes only verified journal-owned entries. It does
not remove home files that V2 can still discover: `agent/`, `command/`,
`skills/`, and `AGENTS.md`. The new IDs are distinct from the committed
[V1 catalog](../../packages/opencode/.config/opencode). Before starting V2,
review which old definitions remain (for example `/build`, `/start`, and
`ask`), and check skill directory IDs against your personal and project
definitions. Archive only the exact obsolete files the owner has reviewed.
A differing selected definition or helper blocks apply. V2 may
also read the old `tui.json` once when creating `cli.json`. Removing the
opt-in stops management and disables the activation record; it leaves the
published file and other home files in place.

## Use Twig manually

`git twig new --help` checks that the `new` command is available without
creating or moving a worktree.
Twig creates ordinary linked Git worktrees that share Git metadata. It is
not a sandbox or security boundary. Use it only for manually managed
worktrees; Workmux remains the only lifecycle manager for worker worktrees.
Provisioning doesn't install lifecycle hooks, change coordinator settings,
or inject Twig instructions into agents.

On Linux, native copy-on-write (CoW) requires the source checkout (or chosen
donor), destination and Git metadata to be on the same Btrfs or
reflink-enabled XFS filesystem. Don't assume CoW on ext4 or `/mnt/common`
via virtiofs. On unsupported layouts or requests, Twig uses stock Git.
A successful checkout alone doesn't demonstrate CoW; for an authorized
manual creation, `TWIG_TRACE=1` reports which path Twig used.

## Select a project toolchain on the guest

Go uses Ubuntu's `golang-go`; there is no second system Go installation. Use
`GOTOOLCHAIN=local dragonarchy-cache go version` to inspect the bundled toolchain
without downloading anything. In a trusted project, `GOTOOLCHAIN=auto dragonarchy-cache go version`
lets Go honor the `go` and `toolchain` directives in `go.mod` or `go.work`.
It may fetch a verified toolchain through the configured Go module proxy
and checksum database, writing to the guarded module cache. See [Go Toolchains][go].

The shared system Node stays the default. In a shell initialized for fnm,
use this for projects that require [Node 22.23.2][node22]:

```bash
# For a shell without the managed Zsh init, first activate fnm for that shell:
# eval "$(fnm env --shell bash)"     # Bash
# eval "$(fnm env --shell zsh)"      # Zsh
fnm install 22.23.2
fnm use 22.23.2
node --version
npm --version
corepack --version
```

`fnm install` downloads into user-owned state; no system Node or global fnm
default changes. The official Node 22 distribution includes Corepack; the
cache command supplies its own version for the shared Node 26. This profile
does not enable Corepack shims or install global pnpm, Yarn or TypeScript.
Use the project's locked TypeScript dependency. Do not run project
package-manager commands as root.

## Native developer caches

Ansible installs `/usr/local/bin/dragonarchy-cache` on full installs and normal
updates, not `--user-only`. It changes no login defaults, PATH, credentials or
project configuration. Use the wrapper explicitly from an interactive shell,
CI job or agent command. It validates the root-owned `/etc/dev-vm-storage.json`
and calls `/usr/local/bin/dev-vm-storage-check` as `ubuntu` before directing
tools to `/workspaces/.dev-cache`. A missing, redirected or
mismatched mount is an error, not a reason to write to the OS disk. Coordinate
maintenance with running jobs; validation isn't an unmount interlock.

Cache directories are private to `ubuntu` and are intended for one trusted
account and its jobs. Don't use the same account or its cache for untrusted
builds. Private dependency contents can remain in caches. No external cache
service, cache of whole worktrees, or global build-output directory is used.

```bash
dragonarchy-cache pnpm                # pinned, frozen-lockfile install
dragonarchy-cache pnpm --offline      # both pnpm itself and deps must be cached
dragonarchy-cache bun install
dragonarchy-cache go test ./...
dragonarchy-cache cargo gc build --locked
dragonarchy-cache ccache gcc -c source.c -o source.o
dragonarchy-cache ccache --show-stats
dragonarchy-cache uv sync             # optional: uv must already be on PATH
```

- **pnpm:** Start at the checkout/workspace root under `/workspaces`, with a
  regular `package.json` and `pnpm-lock.yaml`, and an exact pnpm 9 or 10
  `packageManager` version (an optional Corepack integrity suffix is
  honored). The profile installs checksum-pinned [Corepack 0.36.0][corepack],
  whose published Node range includes the shared Node 26 and the Node 22 pin
  above. No `latest` selection, shims or `package.json` edits. Use `--ignore-scripts` when needed;
  only run reviewed projects. The wrapper sets an absolute native store and
  metadata path, enforces `package-import-method=clone`, disables the shared
  virtual store on pnpm 10 and keeps `node_modules` and `.pnpm` per checkout.
  It does not cache post-install build artifacts or change registry/auth
  configuration. The reflink probe refuses filesystems that cannot clone
  from the approved cache mount. Start with fresh, per-checkout `node_modules`;
  for an incumbent tree, review pnpm's normal reinstall behavior first.
  pnpm 11.29.0 was observed falling back to copying with `clone`; neither
  pnpm 11 nor the changed pnpm 12 CLI is admitted by this strict wrapper.
- **Bun, Go and uv:** The wrapper supplies native cache variables
  `BUN_INSTALL_CACHE_DIR`, `GOMODCACHE`/`GOCACHE` and optional
  `UV_CACHE_DIR` for the subprocess only. Nonempty environment overrides are
  preserved; do not use a different cache destination by accident. The wrapper's
  Go variables supersede saved cache paths from `go env -w`; it doesn't set
  `GOPATH`, `GOBIN` or change executable/output locations. Use Bun's
  `--backend=copyfile` if you're modifying installed dependency files.
- **ccache:** `dragonarchy-cache ccache` and `ccache-run` use the same native
  cache as `sudo dev-vm-storage run JOB --ccache`:
  `/workspaces/.dev-cache/.dev-vm-storage/ccache`. For CMake, configure `ccache`
  as the compiler launcher, then run `dragonarchy-cache ccache-run cmake --build build`.
  Keep it in the foreground: both wrappers hold a shared lease for the command.
  `sudo dev-vm-storage cache-evict --to-bytes BYTES` takes that lease exclusively;
  it refuses while the cache is busy, regardless of unrelated jobs. Don't use raw
  ccache or its manual cleanup flags against this directory outside this workflow.
  Both wrappers read `ccache_budget_bytes` from root's
  `/etc/dev-vm-storage-policy.json` (default **20 GiB**). It is a native soft
  cleanup target, not a quota; storage jobs also check use and filesystem
  headroom at launch. Managed invocations use local-only ccache settings and
  ignore inherited `CCACHE_*` settings that could redirect storage or change
  behavior. To use your own ccache settings, set an explicit nonempty
  `CCACHE_DIR` outside the managed cache; the wrapper preserves your other
  `CCACHE_*` variables in that scope, outside the managed lease, budget and
  eviction. No data is copied from any older cache such as `/workspaces/.dev-cache/ccache`.
- **Cargo:** There is no supported Cargo option for a download-only directory.
  The wrapper links only `registry/` and `git/` to the cache. Each real Cargo
  home gets its own namespace, keeping Cargo's existing locks, configuration,
  credentials, installed binaries and tracking files in that home. The default
  remains `~/.cargo`; a custom `CARGO_HOME` must be a real, existing owned
  directory without symlink or group-writable ancestors. `CARGO_TARGET_DIR` is
  left alone: use a checkout-local target or set a per-job value deliberately.
  After linking, raw Cargo can follow the links but does not run the storage
  guard. Use guarded invocations for work on the guest.

### Cargo build artifact retention

After installing Cargo-GC as `ubuntu`, run Cargo commands that build
artifacts through `cargo gc`,
for example `cargo gc build --locked` or `dragonarchy-cache cargo gc clippy`.
Regular Cargo commands remain available and do not invoke Cargo-GC.

Chezmoi's guarded publisher provides `~/.cargo/config.toml` with `[gc]`
settings `keep = 4` and `max-size = "20G"`. Cargo-GC normally ages artifacts
out after four generations without use and may remove older generations
sooner above the 20 GiB soft target for each build profile directory. The
newest generation and artifacts used in the last run are protected, so a
profile may exceed 20 GiB. Provisioning doesn't run collection or select a
target directory.

Nearer Cargo configs override the home defaults key by key.
`CARGO_GC_KEEP` and `CARGO_GC_MAX_SIZE` override file settings; command-line
flags before the Cargo subcommand override both. In the same directory,
Cargo-GC chooses legacy `config` over `config.toml`. Guarded apply refuses
an existing `~/.cargo/config` or any `~/.cargo/config.toml` without this
publisher's ownership receipt; it does not merge or take over personal
settings. If either file is already yours, keep it and review the conflict
before retrying apply.

An alternate `CARGO_HOME`, including the isolated Rust driver's Cargo home,
uses its own config. For projects outside the managed login home, the
managed defaults are not read under those invocations; use project settings
or explicit Cargo-GC flags if needed. For projects inside that home,
`~/.cargo` may still be read as an ancestor of the working directory.

### Keep an existing Cargo cache before switching

`dragonarchy-cache cargo …` refuses a legacy `registry/` or `git/` directory,
even if empty, before changing it. Stop builds, editors, agents and raw Cargo
commands that use that Cargo home. As `ubuntu`, select that same home and run:

```bash
dragonarchy-cache cargo-adopt --cargo-idle
# For a custom or isolated home, use the same value for adopt and for Cargo:
CARGO_HOME="$HOME/.dragonarchy-dev-vm-rust/cargo" dragonarchy-cache cargo-adopt --cargo-idle
```

This is an explicit cold-cache cutover, not a merge. The command moves only the
old download directories into a new private `.dragonarchy-cache-backup-*`
directory inside the same Cargo home, prints that path and installs links to
the fresh cache. Unknown links and unsafe directories are refused. After an
interruption, inspect the printed backup and remaining originals before
rerunning; the command never replaces a backup or an unexpected link.
Keep backups until you have reviewed the new cache. To roll back while Cargo
is idle, verify the exact managed links, unlink only those links, and restore
the matching backup directories to their vacant original names without
overwriting anything. A raw Cargo process doesn't participate in the wrapper's
setup lock; `--cargo-idle` is your acknowledgment that writers are stopped.

### Rust with an explicit toolchain

Ubuntu's apt `rustc` and `cargo` remain the system defaults. As the developer,
invoke the isolated driver by its full path and choose the exact compiler
release and optional targets required by a trusted project:

```bash
rust_vm=/usr/local/lib/dragonarchy-dev-vm-rust/dragonarchy-rust
"$rust_vm" install 1.85.0 aarch64-linux-android
"$rust_vm" run 1.85.0 rustc --version
"$rust_vm" run 1.85.0 /usr/local/bin/dragonarchy-cache cargo gc build --target aarch64-linux-android
```

`install` fetches the chosen release and requested target libraries from
Rust's distribution server. These on-demand toolchains are separate from
the Rustup driver checksum pin. Omit the target for a host-only install; an
Android target doesn't supply the NDK or configure a cross linker. `run`
requires that exact release to be installed and selects it only for the
child command. It doesn't install a missing release or read or edit project
toolchain files. There is no login `PATH` override, default Rustup toolchain
or Rustup self-update. The driver's `RUSTUP_HOME` and `CARGO_HOME` are under
`~/.dragonarchy-dev-vm-rust/{rustup,cargo}`; the driver does not adopt or
change personal `~/.rustup`, `~/.cargo` or shell configuration.

## Opt in to the headless Android SDK

On the provisioned guest, run `dragonarchy-android-sdk` as the developer
in an interactive terminal, without `sudo`. Open the [Android SDK terms][android]
shown by the tool before typing `accept` on a fresh or resumed install.
This is your acknowledgment of the SDK license and authorization for the
downloads. The helper stages and verifies Google's command-line tools 23.0
archive before publishing it under `~/.local/share/dragonarchy/android-sdk`.
The included Android CLI then contacts Google's repositories. Allow roughly
1 GB of downloads and more space for the extracted SDK. The CLI may use
your normal Android preferences and caches. Dragonarchy never pre-seeds
licenses or answers vendor prompts for you. If you interrupt the install,
review the output and rerun to finish. The helper does not adopt another SDK
or update an already complete one.

The [Android CLI][android-cli] requests stable SDK package IDs `platform-tools`,
`platforms;android-36`, `build-tools;35.0.0`, `build-tools;36.0.0` and
`ndk;27.1.12297006`. The versioned IDs select those build tools and NDK;
`platform-tools` and the revision behind API 36 are chosen by Google's
stable repository and aren't byte-for-byte pins. In particular, this does
not pin Platform-Tools to the source VM's 37.0.1. Verify the installed
revision in `platform-tools/source.properties`. No sources, emulator, virtual
device, system image, Studio, passthrough, udev changes or ADB server start
are part of setup.

For builds in this shell (or equivalent CI/project settings):

```bash
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export ANDROID_HOME="$HOME/.local/share/dragonarchy/android-sdk"
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/23.0/bin:$PATH"
java -version
javac -version
adb version
```

If `ANDROID_SDK_ROOT` is already set, unset it or make it match `ANDROID_HOME`.
The underlying system `java` alternative and your shell config are not changed.
Inspect any existing `/usr/local/bin/bun` or `dragonarchy-android-sdk` before
guest provisioning; Ansible refuses to replace another owner. A future Bun
pin change needs explicit review of the old system link. If a failed initial
apply left an unmarked system directory, inspect it rather than claiming it
or deleting it automatically.

[bun]: https://github.com/oven-sh/bun/releases/tag/bun-v1.4.2
[opencode]: https://opencode.ai/docs/#cli
[opencode-updates]: https://opencode.ai/docs/config/#updates
[workmux]: https://github.com/raine/workmux#installation
[workmux-releases]: https://github.com/raine/workmux/releases
[twig]: https://github.com/leostera/git-twig#install
[twig-releases]: https://github.com/leostera/git-twig/releases
[cargo-gc]: https://github.com/leostera/cargo-gc#install
[cargo-gc-releases]: https://github.com/leostera/cargo-gc/releases
[rustup]: https://static.rust-lang.org/rustup/archive/1.29.3/x86_64-unknown-linux-gnu/rustup-init.sha256
[rust-role]: ../../infra/ansible/roles/dev_vm_rust/README.md
[go]: https://go.dev/doc/toolchain
[node22]: https://nodejs.org/dist/v22.23.2/SHASUMS256.txt
[corepack]: https://github.com/nodejs/corepack/releases/tag/v0.36.0
[android]: https://developer.android.com/studio#command-line-tools-only
[android-cli]: https://developer.android.com/tools/agents/android-cli/commands/sdk_install
