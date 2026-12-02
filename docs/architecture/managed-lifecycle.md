# Managed lifecycle contract and parity closure ledger

This is the canonical source-level lifecycle contract and continuation of the
existing numbered closure ledger. Start with the open gates below; use dated
evidence to understand prior decisions and checks, not to certify this working
tree. Reinspect the implementation before closing an item.

## Priority and authority

Retain required outcomes and remove obsolete provisioning before unrelated
features. The sole onboarding path is declarative `./install`: Ansible owns
system convergence, and chezmoi owns declared static user state. There is no
fallback installer or built-in onboarding for older systems. Handle those
systems manually, case by case, under separate authorization.

Repository retirement does not require Stow-seeded qualification or prior
live changes. Preserve required outcomes and still-used payloads, not duplicate
writers. Keep managed guards and interrupted managed source recovery. The
final post-deletion revision still needs native qualification on all three
incumbents. Omarchy reconciliation, duplicate-writer removal and cohesive
desktop orchestration remain in scope when tied to a retained capability.

Ansible owns system policy and activation, chezmoi owns declared static user
files, and runtime components own generated state and mutable preferences.
Each retained capability needs a per-host provider, payload, activation and
verification owner. A UI is not a second provisioner; static reconciliation
must not continually overwrite runtime or personal state. Selected package
groups are required, including selected AUR and script tiers: missing providers
must fail closed. Host extras need explicit disposition, not silent omission.
Declared pins and upstream-tracking inputs must be distinguished; convergence
alone is not reproducible package-version or byte-for-byte evidence.

The incumbent acceptance fleet is `firedragon` (Arch laptop and desktop,
including AMD/ASUS, power and networking), `ubuntu-mobile-dev` (Debian-family
desktop), and `microdragon` (Debian-family server). Reinspect their inventory
and source rather than inferring from historical matrices. The later recorded
firedragon power disposition removed selection of unsupported hibernation on the audited
zram-only laptop; it does not authorize swap, resume or boot changes.
Archived `hosts/legacy/{dragon,goldendragon}` remain archives, not active
targets. The separate mobile profile is not an Ansible fleet host.
`dev-vm` is a separate inventory profile, not an incumbent acceptance
target. [Local container targeting](host-model.md#local-container-opt-in)
remains an inventory opt-in with no enrolled host.

The owner explicitly retired NetBird completely on 2026-11-24. Its repository
integration and historical documentation references were removed. Existing host
services, identities, routing and DNS state require separate authorized
cutover; source removal does not mutate or qualify hosts.

The follow-up documentation cleanup removed obsolete references from
`docs/architecture/{host-bringup-parity-catalog,host-model,hot-path-tranche-5,ownership-review-tranches-1-5}.md`,
`docs/archive/merge-reconcile-2026-11-24/{chezmoi-README,host-bringup-parity-catalog,managed-lifecycle,theme-manager-contract}.md`,
`docs/archive/migration-2026-05/MIGRATION-RECONCILE-2026-05-11.md`,
the now-retired installer-elevation design,
and `docs/retirement/parity-2026-11-09/{README,legacy-to-managed,matrix,ubuntu-mobile-dev}.md`.
Offline checks matched the 305 retained audit IDs and classifications and resolved 212 referenced host
anchors. The separately authorized host-state cutover remains outstanding.

The selected desktop direction is Quiet Orbit on Pleamar, with Hokum as the
sole notification server and native Hyprland Lua requiring Hyprland 0.57.2 or
newer. Do not automatically fall back to Waybar or SwayNC. These selections
do not establish installed operation, safe incumbent cutover or native
qualification; preserve personal state and review unknown owners.

Preserve canonical `rm-bg`, personal data, unrelated dirty work, `packages/sddm`,
`hosts/firedragon/etc`, theme-manager, hardware, Walker, icons and bootloader
helpers while consumers remain. Trace consumers before deleting a specific
legacy item; do not delete whole payload trees. The Elephant Copilot plugin was
explicitly retired; that disposition does not retire independent editor or
OpenCode integrations. `microdragon` remains `core_cli` only; retirement
of unconditional legacy development-tool bootstrap there is not permission to
remove existing tools or personal state.

## Retirement priority and session protocol

1. Read [AGENTS.md](../../AGENTS.md) and this ledger, then inspect Git state
   and the relevant implementation. Preserve unrelated work; neither the
   historical `068f0fa` reconciliation nor a dirty tree is a qualified baseline.
2. Choose the first actionable gap, or a bounded replacement that closes its
   dependencies. Identify the retained outcome, affected hosts, current and
   replacement owners, and recovery boundary. Required outcomes stay in scope
   until the owner explicitly retires them. If blocked, advance another open gap.
3. Validate requirements, remove duplication, simplify the remaining work,
   shorten trustworthy feedback, and automate stable repetition as appropriate.
   Run focused checks without weakening acceptance. Never infer system,
   static-user or runtime ownership from matching bytes or a running service.
4. Update the existing row with exact changed paths, checks and results,
   remaining blockers and the next action. Keep evidence linked and dated;
   use the existing IDs, not a competing plan or completion percentage.
5. Keep unrelated features deferred until obsolete provisioning and CI
   dependencies are removed and the final revision is qualified on all three
   incumbents. Do not make retirement conditional on old-system onboarding.
   Bounded repository work is authorized; the
   [operating boundary](#qualification-and-operating-boundary) still governs
   live operations and release actions.

## Parity and retirement closure ledger

### Open gates and next repository actions

| Rows | Gate still open | Next bounded action |
| --- | --- | --- |
| 3/4/7/8/10/12/15 | Managed Lua startup and headless exclusions are verified in source plans. [Private launcher namespace reservation](#private-launcher-namespace-reservation) is covered offline; shared teardown, the pinned Walker/Elephant endpoint and provider/build coupling, pair recovery, incumbent polkit conflicts and optional swww remain open. | Keep the fixed Walker/Elephant pair selected. Review an immutable private-pair artifact and its provider/unit dependencies before considering runtime wiring; qualify native exit and interruption separately. |
| 1/2/6/13/15 | The [second source wave](#rows-16131415-second-source-wave) removed the experimental transition paths. Generation, refusal, [effective config](#guarded-apply-effective-config) and recovery evidence is offline or mocked, not native. [Core `.zshrc`](#core-zshrc-publication), [core `.zshenv`](#core-zshenv-publication), Neovim [`init.lua`](#core-neovim-initlua-publication), [`dragon_plugins.lua`](#core-neovim-module-publication), [Kickstart `health.lua`](#kickstart-health-publication) and [Snacks `snacks.lua`](#neovim-snacks-publication), [Fastfetch](#fastfetch-single-publisher) and [both Yazi files](#yazi-config-publication) use witnessed no-clobber publication and receipt-checked private updates. The [empty Neovim custom plugin scaffold](#neovim-custom-plugin-scaffold-withdrawal) is no longer delivered; the import slot is personal. The selected [Zoom preference baseline](#zoom-preference-baseline) adds read-only restore admission, not a restore path. | Review the remaining selected Kickstart plugin bulk leaves for retained outcomes and conflicts. Separately authorize clean-home, repeat and interruption qualification for guarded apply (both core Zsh and all four published Neovim files on every incumbent; Fastfetch, both Yazi files and Zoom on selected desktops) and local/SSH source recovery on the final revision. Source evidence is not target consent. |
| 2 | [Optional app config selection](#row-2-optional-app-config) is implemented in source. Older home files may still be read by manually launched clients; conflicting preferences block guarded apply. | Review existing external-app targets separately where needed. Qualify selected app config and plugin behavior on an authorized managed home; package/provider qualification is separate. |
| 3/4/5/14/15 | Fresh Git helper admission has offline evidence; native enrollment, repeat and upgrade remain unqualified. | Seek separate authorization for read-only native inspection and managed clean-home qualification. Do not use older hosts as onboarding fixtures. |
| 6/7/15 | Debian omits the Arch tray declaration in managed source; FireDragon still selects it without an executable or icon provider. | Obtain the owner's explicit retain/retire decision for FireDragon. If retained, cover both dependencies and qualify the tray natively; if retired, review incumbent preservation before removing its declaration and obsolete icon glue. |
| 9 | The [headless Docker declaration](#row-9-headless-docker) is verified offline. No installed host was changed. | Under separate authorization, qualify native package resolution, unit ownership and repeat convergence on `dev-vm`; it is not an incumbent acceptance host. |
| 9/12/15 | [FireDragon Plymouth](#firedragon-plymouth-staging) has package selection and guarded offline staging, not boot activation. State-bound Limine rebuild retry has source and mocked evidence only. | Review the active boot and initramfs layout, preservation and recovery before seeking separate boot qualification. Do not treat a pending rebuild as ready to reboot. |
| 14/15 | The first source wave removed the legacy Debian Docker/VM lanes and retained managed checkout validation and the plan exporter. These checks are not managed native acceptance. | Run full managed exporter checks with mikefarah yq v4 and qualify the final managed paths; no old installer or Stow-seeded test is a prerequisite. |
| 1–15 | No incumbent fleet acceptance or final post-deletion qualification. The VPN dispositions are repository retirements, not live cleanup. | Obtain scoped authorization for native qualification and any separate manual incumbent work; enforce the [completion gate](#qualification-and-operating-boundary) on each host. |

See the [numbered closure rows](#numbered-closure-rows) for the full retained
scope, including gaps outside these immediate actions.
The current [inventory](../../infra/ansible/inventory/hosts.yml) also lists
`dev-vm` under `debian` and `server`. Its separate headless source check
does not make it an incumbent acceptance target.

**Rows 8 and 10, optional dev-vm (2026-12-01):** The
[Quiet Orbit enrollment play](../../infra/ansible/playbooks/quiet-orbit-enrollment.yml)
uses the keyboard role's shared XKB checks and Lua template. Its dedicated
role entry stages the root marker and Lua only for the privately enrolled,
passive VM. An isolated Ansible fixture verified exact selection, target ID,
unknown-file refusal, `0644` creation, repeat and marker-collision rollback.
A frozen headless source and guarded user apply followed by the installed
offline generator verified theme output with a structural CSS fixture.
The inventory and native package plan are unchanged. The
[VM103 runbook](../runbooks/dev-vm.md#optional-manual-quiet-orbit-on-vm103) records
the separately required providers, real Walker CSS and authenticated seat0
qualification; this fixture does not establish native readiness.

**Rows 7/8/10/12, VM103 core follow-up (2026-12-02, preparation only).**
No inventory, role, package pin or #11 root enrollment changed.

- Row 8: `packages/quiet-orbit/.local/bin/dragonarchy-desktop` guards the
  effective UWSM 0.25.2 activation graph and only publishes the verified Wayland
  identity that its wait service needs. `packages/hyprland/.local/bin/dragon-desktop-session`
  waits outside the startup lock for that same boot/nonce, authenticated seat0
  launch and invocation, then uses the existing pidfd-backed output claim
  and startup journal. `packages/hyprland/.local/bin/dragon-session-outputs`
  binds the mode to the claim and admits only the core scene. Direct/SSH,
  stale and partial attempts do not fall back or recreate an owner.
- Rows 7/10: managed `hyprland.lua` and `lua/{autostart,environment,bindings}.lua`
  keep the exit chord and journal startup; the action and status wrappers,
  output owner, and `scripts/theme-manager/power-menu` omit or refuse VM
  workstation controls. `session-{core,quiet-orbit}.manifest` delivers the
  shared layout and the opt-in `orbit-core.{plm,luau}` separately. The core
  entrypoint has no permissions for audio, battery, network, Bluetooth or tray
  services; `orbit.luau` skips the corresponding watches and the VM status
  worker does not probe system power. Workstation controls retain their
  existing predicates and owners.
- Row 12: theme, owned monitor/workspace, clipboard, wallpaper, Hokum and
  Elephant → Walker remain in the startup trace. The held Pleamar 0.7.31
  artifact rejected the base `orbit.plm` (seven errors from three missing
  hit-box origins and an unsupported image `anchor`); both entrypoints
  pass `--check` with the shared `orbit-layout.plm` corrections and a generated
  palette fixture. This is a parser check, not a render.
- Row 8, Ubuntu vendor graph: the launcher admits only the pinned UWSM
  Fumon link and graphical background slice, and the enabled `xdg-user-dirs`
  0.19-1 pre-graphical oneshot with its inert desktop entry. It checks the
  package bytes, effective loaded graph and each launch phase; the owned
  monitor identity is rechecked for SSH teardown and must drain. The
  launcher does not enable, mask or stop the vendor units by name. The stock
  Elephant unit's repeatable `Environment=` directives stay intact; the
  command guard still refuses duplicate executable directives and hooks.
- `python3 -B tests/shell/session-auth-check.py -v` passed 15 cases including
  pending → confirmed, refusal, lost display/activation replies and exact
  scene selection, plus the stock vendor graph, phase and teardown checks
  and refusal of altered links, units and the inline updater fallback.
  Eight named startup/replay/pidfd/idle/scene cases from
  `desktop-outputs-check.py`, all three `managed-desktop-source-check.py`
  cases and all 11 `power-menu.bats` cases passed offline. Both passive
  `dev-vm` manifest plans selected the expected files with and without the
  Quiet Orbit opt-in. The changed Python, Lua 5.5 and Luau sources passed their
  syntax checks and the diff passed its whitespace check. No live manager,
  package operation, render, SSH or target action ran.

Next: review the exact diff, then separately authorize the
[VM103 read-only preflight](../runbooks/dev-vm.md#optional-manual-quiet-orbit-on-vm103).
Confirm the effective graph, existing user-folder preferences and held
executable before any seat0 trial. Runtime rollback evidence and native
readiness remain open. This does not close any incumbent gate.

### Row 9: Headless Docker

`infra/ansible/inventory/host_vars/dev-vm/00-defaults.yml` is the only checked-in
Docker opt-in. `scripts/install/deps.manifest.toml` and
`infra/ansible/roles/packages/{defaults/main.yml,tasks/docker-plan-preflight.yml}`
derive `native_docker`: Ubuntu apt selects exactly `docker.io`, `docker-compose`
and `docker-buildx`, without Hyprland or other desktop dependencies. Arch
Hyprland remains optional; the three incumbents stay opted out.

`infra/ansible/roles/system_services/tasks/{preflight,docker-preflight,main}.yml`
owns the existing package, configuration and unit safety gate.
`infra/ansible/playbooks/hot-path-tranche-1.yml` and
`infra/ansible/roles/packages/tasks/{install,upgrade}.yml` call it before native
package actions; `infra/ansible/playbooks/site.yml` rechecks it before enabling
the native socket and enabling/starting the engine. Ubuntu 26.04 over SSH with
systemd is required for the headless tuple; container/chroot targets are
refused. No Docker group grants, desktop services, daemon config or data
migration are selected. See the [dev-vm runbook](../runbooks/dev-vm.md).

Offline checks passed: `tests/shell/package-plan-export-check.py` (7, mikefarah
yq v4), `tests/shell/package-closure-check.py` (18),
`tests/shell/host-scope-check.py` (5), and Ansible syntax for `site.yml` and
`update.yml`. Native apt resolution and
activation, repeat convergence, and recovery have not been exercised. The next
step needs separate authorization; no package, service, SSH or VM action ran.

### Row 2: Optional app config

`infra/chezmoi/lib/host_selection.py` now freezes explicit normalized app and
package-config selections for local and remote source generation. The
`infra/chezmoi/manifests/app-*.manifest` variants move OpenCode, Zed, Typora
and the Xournal++ reference behind inventory opt-ins and align
LazyGit/Fastfetch/Yazi settings with their package profiles. Core Neovim and
tmux, managed Kitty, Hyprland, Vivaldi, Wlogout and capture are retained.
`microdragon` has no new package group or service enabled by this config change.

The OpenCode activation variants under `infra/chezmoi/app-state/` are always
managed. The relocated specs and helpers are in
`packages/opencode/dragon-integration/`. The Zsh startup files and
`packages/nvim/.config/nvim/lua/dragon_plugins.lua` gate the Dragonarchy
integrations and skip their previous autoload slots. No home cleanup runs.
`infra/chezmoi/lib/guarded_apply.py` uses the exact verified journal to refuse
alternate or unowned app source, redirected target ancestors, and differing
existing external preferences. It does not establish target ownership or
provide an existing-home migration. See the
[operator contract](../../infra/chezmoi/README.md#optional-app-configuration).

**2026-12-01 | Row 2 — `babygirl` Neovim.**
`infra/ansible/darwin/{inventory.json,packages.yml,install.py}` selects the
installed arm64 Homebrew editor and admits the files from
`infra/chezmoi/manifests/darwin-neovim.manifest` through its static user receipt.
The Darwin profile also selects the two exact OpenCode editor specs when both
packages are selected. See the [runbook](../runbooks/babygirl.md#neovim) and
the [Darwin OpenCode package](../../packages/opencode-v2/darwin/README.md).
The [Darwin OpenCode manifest](../../infra/chezmoi/manifests/darwin-opencode.manifest)
selects the Mac payload independently of the Linux OpenCode manifests.

The separately authorized Neovim-only deployment verified 12 static files
from commit `389a98ce677c74bc499147bf6e60ee49c7f1a7e7` and published them to the
absent `~/.config/nvim` using an exclusive APFS directory rename. The present
OpenCode marker and editor specs matched the pin. The private receipt at
`~/.local/state/dragonarchy/babygirl-neovim-389a98ce677c74bc.json` records the
file digests and identities. One native headless startup of `/opt/homebrew/bin/nvim`
0.12.6 used the deployed init and default plugin data with private state and
cache paths. It exited 0 after Lazy installed its plugins and Mason provisioned
`lua-language-server` and `stylua`. After Homebrew `tree-sitter-cli` 0.27.2
was installed, one synchronous repair installed and loaded all 11 selected
parsers. The repair receipt is
`~/.local/state/dragonarchy/babygirl-neovim-389a98ce677c74bc.parsers.json`.
The local graphical `./install` path still needs separately authorized
clean-home, repeat and interruption qualification.

**2026-11-28 | Rows 1/2/6/13/15 — static app destination types.**
Historical behavior before [Fastfetch isolation](#fastfetch-bulk-apply-isolation)
and [Yazi keymap publication](#yazi-keymap-publication):
`app-fastfetch.manifest` and `app-yazi.manifest` select regular
`~/.config/fastfetch/config.jsonc`, `~/.config/yazi/keymap.toml` and
`~/.config/yazi/yazi.toml`. The shared `infra/chezmoi/lib/guarded_apply.py`
now refuses non-regular entries at those mapped leaves before chezmoi or
its post-hooks run. It checks the link itself, including dangling links,
without reading or comparing target contents. Absent targets and regular
files retain their existing apply path, including across payload updates.
An unrelated regular file at one of these leaves is still indistinguishable
from a managed one; neither a source receipt nor equal bytes establishes
destination ownership. No target is checked if its mapping is absent.

`python3 -B tests/shell/chezmoi-apply-generation-check.py -v` passed 20/20
and `python3 -B tests/shell/managed-mime-apply-conflict-check.py -v` passed
5/5 in verified private ext4 scratch. The first check passes the mocked
local `install` and generated SSH handoffs through the real guard with
synthetic source generations. The subprocess sentinel was not reached for
conflicts, and target types, link text, inodes and personal bytes survived.
These are user-target refusals after source reconciliation, not rollback
of source or system work. Other ordinary static leaves (e.g. core Neovim),
unjournaled exact directories outside existing checks, and static shadowing
of excluded Zoom or theme runtime inputs are not covered by this change.
See [Zoom and theme runtime inputs](#zoom-and-theme-runtime-inputs) for the
follow-up. Qualify clean-home apply, repeat and interruption on the final
revision under separate authorization; older systems remain manual work.

#### Ordinary static regular-file admission

**2026-11-28 | Rows 1/2/6/13/15.** Local `install` and the generated SSH play
both enter `infra/chezmoi/lib/guarded_apply.py` with a source generation.
At this probe Fastfetch and Yazi had a regular-file type check at their
selected leaves; core `.zshrc` from `session-zsh.manifest` had no leaf check.
Absent targets and unknown regular files, equal or different, reached chezmoi
dispatch on those paths. The first [Fastfetch](#fastfetch-single-publisher)
and [Yazi keymap](#yazi-keymap-publication) changes covered only those two
leaves. In the same probe, for a selected LazyGit preference, the guard
instead requires the expected bytes and mode, the effective user's UID, a
single link and no xattrs on an existing regular file. An exact match passes
that compatibility check; it does not establish who published the target.
The later [Yazi config](#yazi-config-publication) and
[core `.zshrc`](#core-zshrc-publication) work supersedes the remaining two
ordinary static mappings reported in this historical probe.

[`tests/shell/managed-regular-file-conflict-check.py`](../../tests/shell/managed-regular-file-conflict-check.py)
passed **4/4** in verified private ext4 scratch. It used selected manifest
payloads, computed a real source generation before creating any destination
files, then ran the locked guard with every child mocked. The different
LazyGit target blocked all dispatch; the synthetic home and source were
unchanged across each guard call. This tests admission, not chezmoi's write
behavior or managed repeat convergence.

No retained target-side ownership record was found for these ordinary static
leaves. The retired target-exchange/successor evidence is not consumed by
ordinary apply. The retained Hokum palette publication has its own runtime
receipt and identity checks in `theme-bootstrap`; guarded apply rejects static
mappings into that runtime slot instead of borrowing its receipt. To protect
ordinary static updates without blocking legitimate repeats would require a
managed publication contract that records successful writes from absent
destinations and revalidates the target before later mutation, including
interrupted publication. This check changes no admission policy and does not
authorize adopting an existing home.

#### Read-only core `.zshrc` conflict diagnostic

**2026-11-28 | Rows 1/2/6/13/15.** The standalone
[`check-zshrc-conflict.py`](../../infra/chezmoi/lib/check-zshrc-conflict.py)
checks only the plain `.dragonarchy-zshrc.zsh` candidate from `session-zsh.manifest` against
the explicit `--home` (which must match `HOME`). It reuses the manifest and
candidate rules in `infra/chezmoi/lib/sync_manifest.py` with descriptor-read
inputs. It does not inspect or create ownership records. An existing regular
file is reported as unknown even when the bytes match. A two-link symlink is
reported as `symlink-unverified`, not as a verified publication.

`python3 -IB tests/shell/zshrc-conflict-check.py` passed **8/8** in verified
private ext4 scratch. Observed results: `absent` (0), `unknown-equal` (1),
`unknown-differing` (1), `symlink-unverified` (2), `unsafe-type` (2), and refusal (2). The source and
synthetic-home snapshots were unchanged, including input access times.
See the [CLI contract](../../infra/chezmoi/README.md#check-an-existing-zshrc-without-applying)
and [reproducible evidence](zshrc-conflict-evidence.md). Neither `install` nor
the generated SSH play calls the diagnostic; they use the shared guard below.
The diagnostic does not establish target ownership or native qualification.

#### Core `.zshrc` publication

**2026-11-28 | Rows 1/2/6/13/15.** `infra/chezmoi/manifests/session-zsh.manifest`
stages the unchanged shell payload as a hidden source-only input.
`infra/chezmoi/lib/guarded_apply.py` fences bulk mappings for the startup leaf,
private slot and staged-name alias before any apply child runs.
`infra/chezmoi/lib/fastfetch_publish.py` supplies the witnessed creation and
receipt-verified update in the home root, separate from Yazi and Fastfetch.
An unknown existing leaf blocks even when equal; stale source pruning does
not touch the home. The shell overlays are unchanged. See the later
[`.zshenv` publication](#core-zshenv-publication) for the second startup file.

[Synthetic checks passed 69/69](zshrc-conflict-evidence.md), covering the local
and generated SSH handoffs, refusal, clean creation, repeat, receipt-checked update,
interruption and actual Zsh startup/dot-sourcing semantics. The command
and both handoffs were tested without live homes, actual apply children or
hooks. No target adoption or recovery executor is provided. Next: separately
authorize final-revision native qualification and any review of incumbent
home conflicts; source generation is not proof of home ownership.

#### Core `.zshenv` publication

**2026-11-28 | Rows 1/2/6/13/15.** `infra/chezmoi/manifests/session-zsh.manifest`
stages the unchanged `.zshenv` as `.dragonarchy-zshenv.zsh`, a hidden source
input. `infra/chezmoi/lib/guarded_apply.py` is the common apply boundary for
`install` and the play generated by `scripts/lib/remote-sync.py`. It fences
bulk actions against `~/.zshenv`, `~/.dragonarchy-zshenv` and the encoded
input name on every stack, even with no journal entry for the input. It
requires the exact staged journal input and inspects its receipt and the
other applicable slots before dispatching chezmoi or hooks. Reconciliation
can prune an unchanged journal-owned `dot_zshenv` source entry; it retains
unjournaled source, and a remaining mapping blocks apply.

`infra/chezmoi/lib/fastfetch_publish.py` reuses the witnessed publisher in a
separate home-root slot. Existing unknown `.zshenv` blocks even if equal.
Clean creation links without replacement, and updates leave the public link
stable while replacing only the verified private input and receipt. The
unchanged payload runs on noninteractive Zsh startup; there is no wrapper.

Offline evidence: `python3 -IB tests/shell/<suite>.py -q` passed **74/74**:
`chezmoi-apply-generation-check` 43, `zshrc-conflict-check` 8,
`managed-regular-file-conflict-check` 5, `managed-mime-apply-conflict-check` 5,
and `managed-runtime-apply-conflict-check` 13. The generation suite uses the
local handoff and the guard from the generated SSH archive, with apply and
hooks mocked. It covers equal and different unknown files, source aliases,
no-clobber creation, stable updates, replacement receipts and interruption.
`tests/shell/remote-sync-check.py` was updated for the hidden input and
syntax-checked, not run. A read-only inventory/source plan checked all three
incumbents and `dev-vm`; `/usr/bin/zsh -dfn packages/zsh/.zshenv` and an
isolated noninteractive startup fixture passed. Logs and the inventory
probe: `/workspaces/.ubuntu-disposable-scratch/dragon-zshenv.bffDuM4U`.

There is no adoption, rollback or automatic recovery of publisher state.
Bulk apply, individual publications, and hooks are not one transaction;
interruption or a late refusal can leave earlier work in place. The source
lock covers supported writers, not other same-user processes or namespace
changes. Alternate `ZDOTDIR` and personal compiled startup files are not
managed. The next gate remains separately authorized final-revision native
qualification and review of any incumbent conflicts.

#### Core Neovim `init.lua` publication

**2026-11-28 | Rows 1/2/6/13/15.** The required Neovim directory in
`infra/chezmoi/manifests/devtools-core.manifest` previously mapped `init.lua`
as an ordinary file. With that mapping present, the prior guard reached
mocked bulk apply with different personal bytes already at the destination.
The manifest now excludes only that leaf from the directory mapping and
stages the unchanged payload as `.dragonarchy-nvim-init.lua`. All four
inventory plans (`firedragon`, `ubuntu-mobile-dev`, `microdragon`, `dev-vm`)
preserve every other source entry, including the OpenCode activation and
plugin selections.

`infra/chezmoi/lib/guarded_apply.py` fences bulk actions for the leaf, its
private slot and the encoded staged-name alias, including destructive source
and redirected target ancestors. An unchanged journal-owned old mapping can
be pruned from source only; a remaining mapping blocks apply. The required
exact staged input and `infra/chezmoi/lib/fastfetch_publish.py` publisher
receipt are checked before the local or generated SSH handoff dispatches
chezmoi or hooks. Both equal and different unknown `~/.config/nvim/init.lua`
files block without adoption. A clean publication creates the relative
`init.lua -> .dragonarchy-init/init.lua` link without clobbering; a verified
update replaces only the private payload and receipt, leaving the public
link and neighboring files unchanged. This does not take ownership of the
Neovim directory or change sibling bulk mappings.

Offline suites passed **84/84**: `tests/shell/chezmoi-apply-generation-check.py`
(46), `managed-{regular-file,mime-apply,runtime-apply}-conflict-check.py`
(5/5/13), `managed-desktop-source-check.py` (3), `optional-app-config-check.py`
(4) and `zshrc-conflict-check.py` (8). The generation suite covers mocked
handoffs, zero child dispatch and unchanged fixture identities/bytes on
refusal, aliases, unsafe layouts, clean link creation, receipt-checked update
and repeat. Scratch logs and probes:
`/workspaces/.ubuntu-disposable-scratch/dragon-nvim.e6dCIp1W`.
Neovim 0.11.6, isolated with a stubbed plugin manager, reported the same
`$MYVIMRC`, sibling module lookup and OpenCode off/on selections for the
plain file and published link. No real apply, SSH or plugin bootstrap ran.
There is no publisher adoption, automatic recovery or rollback. Next:
review incumbent conflicts separately and qualify final-revision clean
creation, repeat, and interruption under scoped native authorization.

#### Core Neovim module publication

**2026-11-28 | Rows 1/2/6/13/15.** `devtools-core` is selected in both
local reconciliation and the frozen SSH bundle for `firedragon`,
`microdragon`, `ubuntu-mobile-dev` and `dev-vm`. It mapped
`packages/nvim/.config/nvim/lua/dragon_plugins.lua` to the ordinary
`dot_config/nvim/lua/dragon_plugins.lua` bulk leaf; the prior shared guard
reached mocked bulk apply with different personal bytes at that target.
`init.lua` always calls `require('dragon_plugins')`, independently of
OpenCode opt-in.

`infra/chezmoi/manifests/devtools-core.manifest` excludes only this additional
leaf and stages its unchanged bytes as `.dragonarchy-nvim-dragon-plugins.lua`.
`infra/chezmoi/lib/guarded_apply.py` fences the old mapping, the private slot,
the encoded staged-input alias, and unsafe source or target ancestors before
chezmoi or hooks. Reconciliation prunes only the unchanged journal-owned old
source; retained mappings refuse. `infra/chezmoi/lib/fastfetch_publish.py`
uses an independent witness and receipt in
`~/.config/nvim/lua/.dragonarchy-dragon-plugins/`. An existing target without
that witness refuses even if bytes match. Clean publication creates the
relative `dragon_plugins.lua -> .dragonarchy-dragon-plugins/dragon_plugins.lua`
link without replacement. A verified update keeps the public link and
replaces only the private payload and receipt. No module logic, receipt
format, launcher, inventory, or overlay and opt-in selection changed.

Offline checks passed **86/86**: `tests/shell/chezmoi-apply-generation-check.py`
(48), `tests/shell/managed-regular-file-conflict-check.py` (5),
`managed-mime-apply-conflict-check.py` (5), `managed-runtime-apply-conflict-check.py`
(13), `managed-desktop-source-check.py` (3), `optional-app-config-check.py` (4)
and `zshrc-conflict-check.py` (8). The changed generation suite exercises the
local handoff and guard from the generated SSH archive: equal/different
unknown files and unknown links keep their bytes, inodes and link targets,
with no child dispatch. Synthetic fixtures also cover clean/repeat, stable
updates, source aliases, and redirected `lua` ancestors. The real inventory
plans match the frozen bundle plans on all four profiles, with no plan
delta beyond the relocated leaf. Isolated Neovim startup with a stub plugin
manager preserves runtime search, `require` and OpenCode off/on behavior
before and after publication and on repeat, with both Lua loaders. Raw
logs and probe: `/workspaces/.ubuntu-disposable-scratch/dragon-nvim-module.ePWmZDr6`.

No sibling bulk mapping changed in this slice. See
[Kickstart health publication](#kickstart-health-publication) for the later
isolation of one additional leaf. There is no adoption, automatic publisher
recovery, or rollback.

#### Kickstart health publication

**2026-11-28 | Rows 1/2/6/13/15.** `devtools-core` mapped
`packages/nvim/.config/nvim/lua/kickstart/health.lua` to the ordinary
`dot_config/nvim/lua/kickstart/health.lua` bulk leaf for all three incumbents
and `dev-vm`. The prior guard reached mocked bulk apply while different
personal bytes occupied the target. Neovim discovers the module at that
runtime path for `:checkhealth kickstart`.

`infra/chezmoi/manifests/devtools-core.manifest` excludes only that leaf and
stages its unchanged bytes as `.dragonarchy-nvim-kickstart-health.lua`.
`infra/chezmoi/lib/guarded_apply.py` fences the old and alternate bulk
mappings, private slot, encoded staged-input alias and unsafe ancestors.
Reconciliation removes only a matching journal-owned old source leaf; any
remaining mapping refuses. The existing `infra/chezmoi/lib/fastfetch_publish.py`
publisher creates `health.lua -> .dragonarchy-health/kickstart-health.lua`
with an independent witness and receipt. An existing unwitnessed target
refuses even with equal bytes. A verified update touches only the private
payload and receipt, not the public link, sibling files, or other receipts.
The Neovim tree, plugin selections, launcher and inventory are otherwise
unchanged.

Offline suites passed **88/88**: `tests/shell/chezmoi-apply-generation-check.py`
(50), `managed-{regular-file,mime-apply,runtime-apply}-conflict-check.py`
(5/5/13), `managed-desktop-source-check.py` (3), `optional-app-config-check.py`
(4) and `zshrc-conflict-check.py` (8). The generation suite exercises refusal through
the local launcher handoff and the guard from the generated SSH archive:
equal/different unknown files and unknown links retain their contents,
inodes or link targets, and no child is dispatched. It also covers mapping
aliases, unsafe `kickstart` ancestors, clean publication, verified update,
and repeat. `tests/shell/managed-regular-file-conflict-check.py` initializes
the additional required slot in its fixture. Read-only plans match the
frozen SSH bundle on all four profiles, with exactly one relocated leaf.
Isolated Neovim 0.11.6 discovery, completion, `require` and `:checkhealth
kickstart` output match for a plain file and the published link, including
repeat and both Lua loaders. `before.log`, `after-verified.log`, suite logs
and `probe.py`:
`/workspaces/.ubuntu-disposable-scratch/dragon-nvim-health.vvUP8NsR`.

The selected Kickstart plugin modules remain bulk leaves. The empty
`lua/custom/plugins/init.lua` scaffold was later
[withdrawn](#neovim-custom-plugin-scaffold-withdrawal), not published.
No live apply, SSH, adoption, recovery or rollback was run; final-revision
native clean creation, repeat and interruption remain separate qualification
gates.

#### Neovim Snacks publication

**2026-11-28 | Rows 1/2/6/13/15.** `devtools-core` is always selected,
including in frozen SSH bundles for the three incumbents and `dev-vm`.
It mapped `lua/custom/plugins/snacks.lua` into the ordinary Neovim bulk tree.
The prior local handoff and archived SSH guard both admitted mocked bulk
apply with a different personal `snacks.lua`. Neovim `init.lua` calls
`dragon_plugins.imports()`, which selects the public `.lua` name as
`custom.plugins.snacks`. Lazy resolves the individual import through `lsmod`
and `loadfile`, not `require` on the Snacks spec.

`infra/chezmoi/manifests/devtools-core.manifest` excludes only that leaf and
stages the unchanged payload as `.dragonarchy-nvim-snacks.lua`.
`infra/chezmoi/lib/guarded_apply.py` fences the old and alternate bulk
mappings, encoded input alias, private slot and unsafe ancestors before
chezmoi or hooks. A matching journal-owned old source is pruned; retained
mappings refuse. `infra/chezmoi/lib/fastfetch_publish.py` independently
witnesses the relative `snacks.lua -> .dragonarchy-snacks/snacks.lua` link.
An unwitnessed equal or different file or symlink refuses without creating
a child process. Repeat leaves the link, payload and receipt unchanged; a
verified update changes only the private payload and receipt. Other leaves,
prior receipts, plugin logic, providers, launcher and inventory are unchanged.

Offline suites passed **91/91**: `tests/shell/chezmoi-apply-generation-check.py`
(53), `managed-{regular-file,mime-apply,runtime-apply}-conflict-check.py`
(5/5/13), `managed-desktop-source-check.py` (3), `optional-app-config-check.py`
(4) and `zshrc-conflict-check.py` (8). The generation suite covers both mocked handoffs,
preservation of bytes, inodes and sibling entries, a racing occupied leaf,
bulk aliases, a redirected import directory and private updates.
`tests/shell/managed-regular-file-conflict-check.py` initializes the new slot
for unrelated admission checks. Real-inventory source plans match frozen SSH
plans on all four profiles with exactly one leaf relocated. Installed Lazy
and Neovim 0.11.6 discover the same import and resolve the same spec for the
plain file, final link and repeat with `vim.loader` off and on. No plugin
setup, bootstrap or activation ran. `before.log`, `after.log`, `probe.py`
and suite logs: `/workspaces/.ubuntu-disposable-scratch/dragon-nvim-snacks.exXYI26M`.

The next reviewed leaf was the
[empty custom plugin scaffold](#neovim-custom-plugin-scaffold-withdrawal).
No live apply, SSH, adoption, rollback or recovery ran. Final-revision
native clean creation, repeat and interruption remain separate gates.

#### Neovim custom plugin scaffold withdrawal

**2026-11-28 | Rows 1/2/6/13/15.** The prior local handoff and archived
SSH guard admitted mocked bulk apply over a different personal
`~/.config/nvim/lua/custom/plugins/init.lua`. The shipped source at
`packages/nvim/.config/nvim/lua/custom/plugins/init.lua` contained only
comments and `return {}`; it provided no plugin and was not needed to
resolve sibling imports. This slice removes that source and explicitly
excludes its bulk destination in `infra/chezmoi/manifests/devtools-core.manifest`.
`infra/chezmoi/lib/guarded_apply.py` refuses any retained mapping to the
personal slot (including modified, remove and other alternate spellings)
or an unsafe ancestor before dispatch. Normal reconciliation prunes
only the matching journal-owned source leaf; it does not delete or
claim the home file. There is no staged input, publisher or receipt for
this slot. The plugin discovery code, other mappings and receipts,
inventory and launcher are unchanged.

Offline suites passed **92/92**: `tests/shell/chezmoi-apply-generation-check.py`
(54), `managed-{regular-file,mime-apply,runtime-apply}-conflict-check.py`
(5/5/13), `managed-desktop-source-check.py` (3), `optional-app-config-check.py`
(4) and `zshrc-conflict-check.py` (8). The generation suite exercises
both mocked handoffs: ordinary admission preserves the existing personal
file with no selected writer; retained equal and different stale mappings
and destructive or redirected ancestors refuse with zero child dispatch
and preserve the source and target snapshots. The optional-app check
now supplies its own personal `init.lua` fixture.

Read-only local and frozen SSH plans match for `firedragon`, `microdragon`,
`ubuntu-mobile-dev` and `dev-vm`, with only the scaffold mapping removed.
Offline Neovim 0.11.6 and Lazy resolve the same plugin set with the old
scaffold and without it; a personal `init.lua` still adds its own spec, and
sibling file and directory imports still resolve with both Lua loaders.
No plugin setup, bootstrap, download or activation ran. `probe.py`,
`before.log`, `after.log` and suite logs:
`/workspaces/.ubuntu-disposable-scratch/dragon-nvim-plugin-init.PGZxfNbP`.

Next: review the remaining Kickstart plugin bulk leaves separately. No
live apply, SSH, adoption, recovery or rollback was run. Final-revision
native clean-home, repeat and interruption qualification remains open.

#### Fastfetch publication ownership blocker

**2026-11-28 | Rows 1/2/6/13/15.** The selected candidate was the plain
`~/.config/fastfetch/config.jsonc` on `firedragon` and `ubuntu-mobile-dev`.
[`app-fastfetch.manifest`](../../infra/chezmoi/manifests/app-fastfetch.manifest)
then mapped its package directory into `dot_config/fastfetch`. Both
[`install`](../../install) and the generated
[`remote-sync.py`](../../scripts/lib/remote-sync.py) play pass the source
generation to the packaged
[`guarded_apply.py`](../../infra/chezmoi/lib/guarded_apply.py). That guard
admitted ordinary regular files at the leaf and ran bulk chezmoi apply with
no per-file publication witness. A successful exit plus a path stat or hash
cannot establish that the inode now there was published by that invocation,
even if the guard recorded a pending intent before dispatch.

Do not add a second writer beside that bulk mapping. Isolating the leaf
requires closing effective target actions, including alternate mappings and
destructive ancestors; a manifest exclusion alone cannot remove an
unjournaled entry. The bulk path at that probe also did not pin the effective
chezmoi configuration; see the [effective-config follow-up](#guarded-apply-effective-config).
The [source-script refusal](#source-script-refusal) does not establish target
ownership.
A separate publisher could create from absence without clobbering, but a stat
followed by a rename is not a conditional replacement: the source lock does
not prevent unrelated writers from changing the name. Writing through an
already-open descriptor would spare a replacement inode but could still
modify the prior inode after it was moved elsewhere.

The publication probe did not change production, admission or inventory
behavior. In verified private ext4 scratch, the existing ordinary admission,
MIME and runtime guard suites passed **4/4**, **5/5** and **8/8**; six selected
apply-generation regressions including the mocked local and generated SSH
handoffs passed **6/6**; desktop source planning passed **3/3**.
No installer, native apply, SSH,
target publication or recovery ran. Next: establish the exclusive managed
write path for this leaf without changing other static branches, and define
which writers the publication protocol can exclude before implementing
verified replacement and a durable pending/complete record. Equal existing
bytes remain unproven; these checks do not qualify a managed home.

##### Fastfetch bulk apply isolation

**2026-11-28 | Rows 1/2/6/13/15.** `infra/chezmoi/manifests/app-fastfetch.manifest`
now selects the single canonical package file as
`~/.config/dragon/defaults/fastfetch.jsonc`. The former package directory had
no other assets. Read-only plans from the checked-in inventory show that this
input follows native `core_cli` (Arch `firedragon`) and `hyprland_session`
(Debian `ubuntu-mobile-dev`) selection; `microdragon` and `dev-vm` select
neither the input nor the default. Comparing with the prior manifest removes
only the old `dot_config/fastfetch` directory and `config.jsonc` entries and
adds the named input on the desktops. All other plans, including Yazi,
LazyGit, OpenCode and the explicit About config, are unchanged. No provider,
launcher, inventory or package change was needed.

`infra/chezmoi/lib/guarded_apply.py` reuses the runtime mapping check under
the exact-generation lock, before dispatch on both local and generated SSH
paths, independent of profile selection. It rejects the default even with
matching or journal-owned source content, alternate file/directory actions
(including `.literal` and `.literal.tmpl`), exact/remove/external or redirected
source ancestors, and any mapped ancestor that would replace a non-directory
target. `literal_.` cannot hide a descendant action by collapsing onto the
current parent. The existing inert source-control/script checks and pinned
effective config still apply. Plain retained siblings are not treated as
Fastfetch's default. A matching journal-owned prior mapping is pruned from
source by ordinary reconciliation; an unjournaled mapping remains in source
and blocks apply. Neither path adopts or removes the home default.

Verified in private ext4 scratch: `tests/shell/chezmoi-apply-generation-check.py`
**22/22**, `managed-runtime-apply-conflict-check.py` **13/13**,
`managed-desktop-source-check.py` **3/3**,
`managed-regular-file-conflict-check.py` **4/4**,
`managed-mime-apply-conflict-check.py` **5/5**,
`chezmoi-withdrawn-mappings-check.py` **5/5**, and the selection cases of
`optional-app-config-check.py` **2/2**. The Fastfetch guard fixtures used
completed source generations, mocked apply and hooks, checked zero dispatch
on refusal, and compared source and home names, bytes, inodes and link text.
Read-only `chezmoi managed --include=all` on inert synthetic sources with
explicit empty TOML confirmed `.literal` suffix order, the directory
distinction and `literal_.` flattening on chezmoi 2.72.2. No real apply,
adoption, publication, SSH or recovery ran.

At this stage there was no publisher or receipt. The [single publisher](#fastfetch-single-publisher)
below supersedes this temporary layout. The mapping fence is not general
confinement of arbitrary templates or concurrent same-UID processes.

##### Fastfetch single publisher

**2026-11-28 | Rows 1/2/6/13/15.**
`infra/chezmoi/manifests/app-fastfetch.manifest` stages the same selected package
payload as `.dragonarchy-fastfetch.jsonc` at the source root. It is not a bulk
target. `infra/chezmoi/lib/guarded_apply.py` uses only the exact generation's
regular-file record and refuses a retained unowned input, mappings to the
former named input, the default or publisher state, and unsafe mapped
ancestors. The guard checks publisher state before bulk and again after bulk,
before the desktop hooks. `infra/chezmoi/lib/sync_manifest.py` adds
`infra/chezmoi/lib/fastfetch_publish.py` to the actual SSH bundle allowlist.
`install`, `scripts/lib/remote-sync.py`, inventory and About are unchanged.

The private mode-`0700` `~/.config/fastfetch/.dragonarchy` directory is created
exclusively and is the first durable intent. The publisher creates a private
symlink witness, pins that inode, then hard-links the symlink itself into the
public `config.jsonc` name. An occupied name causes a no-clobber refusal, even
if it is a dangling symlink. The committed receipt binds the parent and state
identities, original symlink inode/metadata and exact link text (checked against
the witness), the private input's inode/metadata and digest, and the receipt's
own inode. Updates stage a new file and rename only inside the private
directory; the public name and inode are never replaced or written through.
The directory and receipt are fsynced. An incomplete directory, unexpected
artifact, changed link, or stale/mismatched receipt blocks later dispatch;
no equality-based adoption, cleanup, or publisher recovery is provided.
With no prior publication, deselection leaves personal defaults alone; with
an intact publication it leaves the last input in place and readable.

The source lock serializes supported publishers. No-follow directory opens,
target ownership and non-writable-to-others ancestry limit the publication
boundary; the filesystem must support hard links to symlinks, directory fsync
and stable file identities. An unrelated same-UID process or privileged
writer can still interfere, including moving the directory after it is
opened, or replacing the private input between verification and its internal
rename. The publisher does not claim a conditional rename in that namespace
or defend against forged private state by such a writer. Interruption can
leave new private bytes visible without a valid receipt; later apply refuses
rather than rolling back those bytes.

Scratch observations: Fastfetch **2.57.1** read a unique fixture from a
relative symlink named `config.jsonc`; `chezmoi managed --include=all` with
the pinned empty TOML on **2.72.2** omitted the hidden source-only fixture
and listed the control file. The generation suite exercised real publisher
filesystem operations only on synthetic homes with mocked apply and hooks,
and inspected the actual constructed SSH archive with Ansible dispatch mocked.
It checked early refusal of equal unknown defaults, unowned source, equal
copied receipt and interrupted state; no-clobber insertion of a competing
dangling default; stable-link create/repeat/update/deselection; and source
immutability across the guard. Verified in private ext4 scratch:
`tests/shell/chezmoi-apply-generation-check.py` **26/26**,
`managed-runtime-apply-conflict-check.py` **13/13**,
`managed-desktop-source-check.py` **3/3**,
`managed-regular-file-conflict-check.py` **4/4**, and
`managed-mime-apply-conflict-check.py` **5/5**.
No native apply, install, publication, recovery or SSH ran. Next: qualify
the installed target versions, filesystems, clean homes and interruption
behavior separately on the final revision.

##### Yazi keymap publication

**2026-11-28 | Rows 1/2/6/13/15.** `infra/chezmoi/manifests/app-yazi.manifest`
excludes only `dot_config/yazi/keymap.toml` from its bulk mapping and stages
the same package payload as `.dragonarchy-yazi-keymap.toml` at the source
root. `infra/chezmoi/lib/guarded_apply.py` checks the exact generation's
record for that input and fences the public leaf, private state directory
and unsafe mapped ancestors against bulk source actions. The guard checks
the selected keymap before chezmoi or hooks and rechecks after bulk apply
before publishing. The local `install` handoff and `scripts/lib/remote-sync.py`
SSH handoff and inventory are unchanged; the existing allowlist already
carries `infra/chezmoi/lib/fastfetch_publish.py`.

The shared publisher creates `~/.config/yazi/keymap.toml` exclusively as a
relative symlink to `.dragonarchy/keymap.toml`, backed by a hard-linked
symlink witness and a separate receipt under `~/.config/yazi/.dragonarchy`.
Fastfetch retains its original paths, receipt format and behavior. An
unknown keymap, including a regular file matching the selected bytes,
blocks selected apply without adoption. A verified publication supports
stable repeats and private input updates without replacing the public link.
Incomplete selected state blocks later dispatch; interrupted updates can
leave new private bytes visible without a matching receipt. Deselection
leaves the public leaf and state untouched. There is no adoption, rollback,
or publisher recovery. At this checkpoint `yazi.toml` still used the bulk
path, superseded by the [Yazi config publisher](#yazi-config-publication)
below. The Fastfetch publisher's filesystem and same-UID concurrency limits
also apply here.

Verified in private ext4 scratch: `tests/shell/chezmoi-apply-generation-check.py`
**28/28**, `managed-regular-file-conflict-check.py` **5/5**,
`managed-desktop-source-check.py` **3/3**,
`managed-runtime-apply-conflict-check.py` **13/13**, and
`managed-mime-apply-conflict-check.py` **5/5**. The desktop source plan kept
the hidden input and `yazi.toml` for FireDragon and Ubuntu mobile, and
neither for the two headless profiles. The local launcher function and the
actual generated SSH archive/playbook passed synthetic source receipts to
the real guard with target subprocesses mocked. Equal and different unknown
regular keymaps were unchanged; refusal reached zero bulk/hook dispatch.
Synthetic creation, stable repeat, private update, and interrupted-update
refusal checked link identity, receipt and sibling snapshots. A separate
isolated parser probe on local Yazi **26.9.1** observed a read-only open
through the relative link and the unique malformed referent text in its TOML
diagnostic; the selected payload at the same link layout produced no parse
diagnostic. No real install, apply, SSH or recovery ran. Next: qualify
selected host Yazi versions, clean homes, repeats and interrupted managed
apply on the final revision under separate authorization.

##### Yazi config publication

**2026-11-28 | Rows 1/2/6/13/15.** `infra/chezmoi/manifests/app-yazi.manifest`
selects both TOML payloads as hidden source-only inputs, with no bulk Yazi
mapping. `.dragonarchy-yazi.toml` stages the canonical `yazi.toml`.
`infra/chezmoi/lib/fastfetch_publish.py` reuses the witnessed publisher for
`~/.config/yazi/yazi.toml`, a relative symlink to
`.dragonarchy-config/yazi.toml`. This separate mode-`0700` directory contains
its own witness, private input and receipt. Existing keymap and Fastfetch
paths and receipt format are unchanged; neither receipt can authorize the
new slot. No launcher, SSH generator, bundle allowlist or inventory change
was needed.

`infra/chezmoi/lib/guarded_apply.py` verifies the exact staged inputs and
inspects selected slots before bulk dispatch, including an existing
publisher parent with no private state. Its bulk fence protects both Yazi
leaves, both state directories and their mapped ancestors regardless of
selection. Reconciliation prunes matching journal-owned old mappings only;
an unowned retained mapping blocks apply and is not cleaned up. An unknown
home `yazi.toml`, including identical bytes, blocks selected apply without
adoption. Deselection leaves the last publication and any personal files
alone. `infra/chezmoi/README.md` describes this behavior.

Verified in private ext4 scratch: `tests/shell/chezmoi-apply-generation-check.py`
**31/31**, `managed-desktop-source-check.py` **3/3**,
`managed-regular-file-conflict-check.py` **5/5**,
`managed-runtime-apply-conflict-check.py` **13/13**,
`managed-mime-apply-conflict-check.py` **5/5**, and the selection cases of
`optional-app-config-check.py` **2/2**. Desktop source plans contain both
hidden inputs; the two headless plans contain neither. The extracted local
handoff and the actual generated SSH archive/playbook fed the shared guard
with target subprocesses mocked. Synthetic tests checked stable public
link and receipt identity on repeat, a receipt-backed private update,
unchanged keymap state, deselection, and refusal of equal/different unknown
files and interrupted state with zero bulk or hook dispatch on later
conflicting runs. The injected interruption itself followed mocked bulk;
it left changed private bytes with a stale receipt and ran no hooks.

No native install, apply, SSH or recovery ran. Bulk and the sequential
publications are not atomic as a group and do not defend against unrelated
same-UID or privileged writers. The filesystem requirements and no-recovery
boundary above still apply. Next: qualify selected hosts' Yazi versions,
clean homes, repeats and interruption behavior on the final revision under
separate authorization.

#### Source-script refusal

**2026-11-28 | Rows 1/2/6/13/15.** The shared local/SSH
[`guarded_apply.py`](../../infra/chezmoi/lib/guarded_apply.py) now refuses
source-script names under the generation lock before chezmoi or any post-hook
dispatch. The check covers non-directory entries starting with `run_` at
scanned depths, including templated names and links without following them.
Ordinary literal names and real directories still pass this name check.

[`managed-runtime-apply-conflict-check.py`](../../tests/shell/managed-runtime-apply-conflict-check.py)
passed **9/9** in verified private ext4 scratch. Nine inert script name/type
cases each refused both headless and desktop guarded paths, with zero child
calls and identical source/home name, byte, inode and link snapshots.
Read-only plans for all four inventory profiles passed the same name check
without materializing payloads. No native apply or SSH ran. See the
[effective-config follow-up](#guarded-apply-effective-config). The Fastfetch
publisher and native qualification remain open.

#### Zoom and theme runtime inputs

**2026-11-28 | Rows 1/2/6/13/15.** `session-zoom.manifest` selects named
defaults and the helper only with `host_zoom_external` on Hyprland.
`zoom-configure` reads `zoomus.conf` and both case variants of the user
launcher after apply. The selected desktop manifests keep static theme
defaults and renderers separate from the preferences, selection, outputs
and recovery state that automatic `theme-bootstrap` inspects. Source
exclusions do not remove unjournaled entries from the reconciled source,
so unrestricted apply could replace those inputs before either helper saw
them. The shared `infra/chezmoi/lib/guarded_apply.py` now refuses these
mappings, their destructive or non-directory source ancestors, and a mapped
directory that would replace a non-directory home ancestor. Matching bytes
do not authorize the mapping. The guard leaves named defaults, installed
helpers and unrelated personal source alone; it does not inspect Zoom
account trees, interactive-only theme state, arbitrary selection targets or
arbitrary chezmoi controls. See `infra/chezmoi/README.md`.

In verified private ext4 scratch, `python3 -B
tests/shell/managed-runtime-apply-conflict-check.py -v` passed **6/6**;
`managed-mime-apply-conflict-check.py -v` passed **5/5**; six targeted
`chezmoi-apply-generation-check.py -v` cases passed (lock and post-hooks,
three static-app selection/type cases, and the local and SSH handoffs).
The new cases used a synthetic completed receipt and the real locked guard,
asserted no child dispatch on conflict, and compared source and home content
digests, inodes and link text. Read-only `chezmoi managed` on synthetic source
verified the file/directory spelling distinction; no actual target apply,
helper, recovery mode or native operation ran. Next: qualify final-revision
clean-home application, repeat and managed interruption separately.

<a id="zoom-preference-baseline"></a>
**2026-11-28 | Rows 1/2/6/13/15 — witnessed Zoom preference baseline.**
The existing local/SSH guarded post-hook
[`zoom-configure`](../../packages/theme-runtime/.local/libexec/dragon/zoom-configure)
reserves `~/.config/.dragon-zoom-preferences` only before adding missing
settings to `zoomus.conf`. The private intent durably records prior bytes and
observed metadata, or prior absence, and binds the exact target and staged
entry. The hook rechecks intent, stage and live baseline before publication;
first creation uses a no-clobber link. The final seal and read-only admission
bind the retained intent and live emitted entry by identity and digest, not
equal bytes alone. Admission returns an immutable prior signature and decoded
bytes, or `None` only for a valid sealed absence. It rejects malformed or
noncanonical intent and base64, size mismatches, and metadata inconsistent
with a prior regular file and the emitted entry. The publisher rejects a
staged mode or group mismatch before emission. The seal binds the exact
serialized prior; admission does not independently establish its historical
contents. `infra/chezmoi/lib/guarded_apply.py` rejects static source
mappings to the reserved slot even after Zoom is deselected. Neither the
launcher nor inventory changed.

An existing slot blocks new preference writes; a run with no missing
preferences requires no new slot. Partial or ambiguous attempts retain their
evidence and are not resumed, adopted or cleared. An existing preference with
extended attributes or an unsupported output group is not replaced. The
helper's cooperative lock is not a compare-and-swap against Zoom or other
same-user writers; Zoom must be quiescent. Admission is a read-only check,
not an atomic snapshot or a trust boundary against same-UID changes, and
does not authorize a later write. No restore executor or operator restore
command is added.

`python3 -B tests/shell/zoom-preference-baseline-check.py -v` passed **12/12**
in verified private ext4 scratch. Mocked post-hook writes were not reached
for missing, copied or stale baseline evidence and newly occupied absence;
an ambiguous mocked backend left the intent unsealed. Read-only admission
returned exact prior-file evidence (including an empty file) and accepted
sealed absence. It refused missing, edited and same-byte wrong-identity
entries, a changed prior with a stale seal, and malformed prior evidence
with a matching synthetic seal. Write and child traps stayed clear, and
fixture bytes and identities were preserved. No real publication, restore, native
apply or SSH ran. Next: separately authorize selected Zoom clean-home,
repeat and managed interruption qualification; these checks do not qualify
restoration or any incumbent host.

<a id="source-controls-before-guarded-apply"></a>
**2026-11-28 | Rows 1/2/6/13/15 — source controls before guarded apply.**
Reconciliation preserves unjournaled source entries, and the receipt binds
their names and contents without interpreting them. The shared
`infra/chezmoi/lib/guarded_apply.py` now refuses the source controls listed
in `infra/chezmoi/README.md` under the existing lock, after receipt verification
and before any apply or hook dispatch. The check does not alter the source
or cover general chezmoi configuration, template effects or target ownership.
The generated plans for the three declared incumbents and `dev-vm`, plus
desktop optional variants, contained no refused controls (eight read-only
plans covering 23 manifest names).
`python3 -B tests/shell/managed-runtime-apply-conflict-check.py -v` passed
**8/8** in verified private ext4 scratch; it exercised both desktop modes
with synthetic completed receipts, mocked all dispatches, and compared
source/home identities, content digests and link text.
`python3 -B tests/shell/managed-mime-apply-conflict-check.py -v` passed **5/5**.
No real apply, hook, or recovery ran. Native qualification remains the next
separately authorized step for this boundary.

<a id="guarded-apply-effective-config"></a>
**2026-11-28 | Rows 1/2/6/13/15 — guarded apply effective config.**
The shared `infra/chezmoi/lib/guarded_apply.py` now passes explicit empty TOML,
selected source and destination, and the selected home's default-layout state
path. It rejects explicit config and mismatched source overrides before any
child in either phase. The existing local and SSH handoffs and the remote
bundle allowlist already use this guard and need no changes. No selected
payload requires chezmoi config data or a config template.

Installed-binary metadata (`go version -m`, isolated `chezmoi --help`, and
`strace -f -e trace=%file` on isolated `chezmoi dump-config` with inert data
markers) identified chezmoi **2.72.2**. Default config discovery used
`XDG_CONFIG_HOME` (or `HOME/.config`) before `XDG_CONFIG_DIRS`. Multiple formats
at the selected location caused an error when no explicit config was passed.
`--config /dev/null --config-format toml` did not open the discovered files,
even when several existed; without an explicit state path the same command
looked for `/dev/chezmoistate.boltdb`. No config hooks, source templates, apply
or helpers ran in the trace.

In verified private ext4 scratch, `python3 -B tests/shell/<suite>.py -v`
passed for `chezmoi-apply-generation-check` **21/21**,
`managed-regular-file-conflict-check` **4/4**,
`managed-runtime-apply-conflict-check` **9/9**, and
`managed-mime-apply-conflict-check` **5/5**. The new generation case checked
exact child argv/env with inert home and XDG config evidence, zero dispatches
for overrides in both phases, and unchanged source, home and config snapshots.
The `tests/shell/update.bats` mock expectation was updated but the installer
suite was not run. Raw chezmoi, previews, personal template behavior, general
target ownership and final-revision native qualification remain outside this
evidence. Next: separately qualify normal state creation and repeat on the
supported target binaries; the Fastfetch publisher remains a separate blocker.

The Typora night theme remains reference-only because its CSS imports and
cursor images are absent. Xournal++ has no live preference writer. Zed AI
off applies to the selected Dragonarchy settings, not manually installed
profiles or untouched incumbent preferences. OpenCode runtimes, upstream
plugin/ACP compatibility and provider endpoints were not exercised. The
carried OpenCode profile references a loopback provider proxy at port 17322,
`codebase-memory-mcp`, `npx`/`uvx` and `secret-tool`; config selection does not
establish those dependencies or their credentials.

**2026-11-28 offline checks:** In verified `/workspaces` scratch,
`tests/shell/optional-app-config-check.py` passed 4/4,
`tests/shell/chezmoi-apply-generation-check.py` 17/17,
`tests/shell/checkout-acl-check.py` 7/7, and
`tests/shell/source-recovery-admission-check.py` 5/5. Six focused
`tests/shell/remote-sync-check.py` cases passed, including four-profile
local/bundle parity starting from a source with the optional apps selected.
Zsh syntax checks passed. No native home apply, remote host execution,
app/plugin launches or package-wave qualification; Bats was unavailable.

The `ops` gate leaves its output contract intact: the inspected
[OpenCode V2 renderer](https://github.com/anomalyco/opencode/blob/88ca792e024aa2085fa6e15288be37037c4871d2/packages/cli/src/run/noninteractive.ts)
emits incremental text slices. The shell joins only string `part.text` values,
uses `pipefail`, and preserves trailing newlines without writing a temporary
file. Successful piped output remains raw. Interactive output uses
`wl-copy` or hex, and partial output goes to stderr in hex; no raw
terminal fallback exists. External diagnostics, scrollback and clipboard
retention are outside this contract. The earlier tmux Wayland/X11 fallback
was reverted because async clipboard delivery cannot safely retry on an SSH
attach with stale display variables.

<a id="four-host-source-checkpoint--2026-11-28"></a>

### Historical source checkpoint — 2026-11-28

Rechecked the dirty working tree on the sole `main` worktree at `1553ad9`,
not a frozen release. Scoped validation ran in verified private scratch on
`/workspaces`. From `infra/ansible`, both `ansible-playbook -i inventory/hosts.yml
playbooks/{site,update}.yml --syntax-check` invocations used a restricted
inventory host limit and passed with Ansible core 2.20.1. No play ran.

For each historical baseline selection, `ansible-inventory --host` supplied
the selection. The table retains the results for the three incumbents.
Python `tomllib` and `scripts/install/resolve-package-plan.py` resolved the
package groups and features from `roles/packages/tasks/resolve.yml`; this
bypassed the shell/yq exporter. `host_selection.select_manifests` and
`sync_manifest.plan` checked selected source entries without rendering or
applying a home.

| Host | Package groups | Native packages | Script selections | AUR selections | Manifests | Planned entries |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `firedragon` | 15 | 191 | 12 | 0 | 10 | 663 |
| `microdragon` | 1 | 49 | 2 | 0 | 3 | 244 |
| `ubuntu-mobile-dev` | 7 | 169 | 19 | 0 | 10 | 657 |

All listed plans exclude Stow, OpenFortiVPN, NetBird and `wleave-git`. All selected
script names are covered by the source tier allowlist, not proven installed or
working. Only FireDragon selects native `plymouth` and `gcr-4`, the Arch tray
declaration and battery helper; only `ubuntu-mobile-dev` selects apt `gcr4`.
The 13 checked desktop inputs (session/controller, clipboard, theme, Hokum,
polkit, Orbit, WOB and idle) are selected on both desktops and absent on
`microdragon`. The retired Walker restart aliases and legacy fixed polkit unit
are not selected on any listed host. Static source traces and focused checks
are recorded with the named owners below.

With `/usr/bin/python3 -B`, the mocked `tests/shell/legacy-desktop-assets-check.py`
passed 3/3, `Dispatch.test_owner_dispatch_and_transition_only_assertions`
in `tests/shell/chezmoi-successor-transition-check.py` passed 1/1, and
`tests/shell/hokum-lifecycle-check.py` passed 6/6. Two mock startup cases
from `tests/shell/desktop-outputs-check.py` passed: exact-owner preparation
retry through successful theme startup, and refused theme publication with
shared activation fenced and output-only restart. No downloads, workflows,
native package/boot checks, Docker/VM runs or adoption/recovery execution.

### Evidence guide

- **Historical audits:** [November 9 retirement matrices](../retirement/parity-2026-11-09/README.md)
  retain per-capability IDs, classifications and Ubuntu observations. Their
  `LC:<line>` citations refer to the ledger as inspected during that audit,
  not to live line numbers in this document.
- **Historical pre-merge contracts and receipts:** [merge reference ledger](../archive/merge-reconcile-2026-11-24/managed-lifecycle.md)
  and its companion documents preserve earlier procedure, capability and test
  evidence. Their provider and host snapshots are not current selections.
- **Desktop source history:** the [November 24 desktop checkpoint archive](../archive/managed-lifecycle-desktop-checkpoints-2026-11-24.md)
  preserves the exact source progression and evidence behind the
  [desktop summary](#desktop-capabilities-and-ownership). Earlier findings
  within the archive can be superseded by later entries or reconciliation.
- **Evidence kept inline for now:** the first-pass residue changes, VPN
  dispositions, merge/remediation and combined offline checks, and detailed
  package and target-ownership checkpoints. These are dated or source-scoped
  observations, not current-tree validation.

The November 24 consolidation changed only `docs/architecture/managed-lifecycle.md`
and added `docs/archive/managed-lifecycle-desktop-checkpoints-2026-11-24.md`.
Read-only link, anchor, row-ID and archive-preservation checks and
`git diff --check` found no documentation regressions. No product checks or
qualification ran for this documentation pass. Keep package and
target-ownership evidence inline until its dependencies can be traced as a
separate slice.

### First-pass residue cleanup — 2026-11-24

- Removed the unreferenced `docs/HANDOFF-CHEZMOI-ARCHITECTURE-CLEANUP.md` and
  `docs/mobile/droiddesk-arch-feasibility.md`. The current contracts are
  [chezmoi ownership](../../infra/chezmoi/README.md) and
  [Omalauncher-only scope](../mobile/architecture.md). Kept the March foundation
  handoff and its linked ownership reviews and migration phases because the
  handoff records a legacy-seeded Arch cutover fixture not reproduced in the
  other checked docs. Kept the old parity catalog because two archived migration
  runbooks still cite it; it is not a current gate. Kept archived GoldenDragon
  Pangolin recovery and the linked host/NFS notes.
- Repaired three relative links in `docs/AUDIO_CONFIGURATION.md` and
  `docs/archive/merge-reconcile-2026-11-24/managed-lifecycle.md`; the latter was
  the only edit to the documentation archives. Removed transient provenance
  from `docs/architecture/firedragon-power-policy.md` and 37 missing receipt
  paths from `prototype/hokum/README.md`, `prototype/launcher/{README,session-lifecycle}.md`
  and `prototype/quiet-orbit/{README,HEADLESS-BOUNDARY,KEYBOARD-OWNERSHIP}.md`.
  Preserved evidence summaries, two reachable Hokum receipts, and Grok CLI
  documentation. The inbound scan found no surviving use of the deleted docs;
  all new relative targets and `git diff --check` passed.
- Removed three obsolete local-evidence rules from `.gitignore`, the unreachable
  tails of `hosts/firedragon/setup.sh` and `hosts/legacy/{dragon,goldendragon}/setup.sh`,
  and the dangling `packages/hardware/.config/systemd/user/graphical-session.target.wants/polkit-agent.service`
  symlink. MicroDragon's refusal was already minimal. The other worker reported
  passing Bash syntax, 36 isolated exact-refusal invocations, ignore and
  unchanged managed-polkit checks, and diff whitespace; those checks were not
  rerun for the docs edit.

No live operations ran. Legacy polkit startup remains unresolved; do not
infer a replacement from removing the dangling symlink. Follow up on session
ownership and recovery before any further dependent retirement. Clean-home
acceptance, cutover/recovery, repeat convergence, and final native qualification
of the incumbent fleet still require separate authorization and evidence.

### OpenFortiVPN — repository retirement

The owner confirmed complete retirement, including the native integration
reintroduced by `07faef1` after `89dfa19`. The separate container retirement
(`41ffe66`) and NetBird retirement are unchanged. No replacement VPN is required
for fleet parity.

- Removed the play and empty group from `infra/ansible/playbooks/site.yml`
  and `infra/ansible/inventory/hosts.yml`, and the package group and legacy
  selector from `scripts/install/{deps.manifest.toml,install-deps.sh}`.
- Deleted all tracked files under `infra/ansible/roles/openfortivpn/`,
  `scripts/utilities/openfortivpn-waybar`, its
  `scripts/utilities/openfortivpn-waybar-lib/{core,process,state,ui}.sh`
  helpers, and `tests/shell/{openfortivpn-waybar.bats,README.md}`.
- Under `hosts/legacy/goldendragon/`, removed selectors from
  `.traits`, `host_vars.yml` and `setup.sh` and deleted
  `dotfiles/.config/waybar-hosts/goldendragon/vpn-enabled`,
  `dotfiles/.local/bin/avular-vpn-dns`, and
  `etc/systemd/system/{openfortivpn,openfortivpn-cleanup}.service`.
  Pangolin and other unrelated networking remain unchanged. The existing
  chezmoi exclusion for old Waybar host overlays still keeps them out of
  managed selection; it does not remove personal state.
- Removed stale guidance in
  `docs/architecture/{ansible-chezmoi-foundation,host-bringup-parity-catalog,host-model,hot-path-tranche-5,ownership-review-tranches-1-5}.md`,
  `docs/archive/merge-reconcile-2026-11-24/host-bringup-parity-catalog.md`,
  `docs/archive/migration-2026-05/{MIGRATION-RECONCILE-2026-05-11,chezmoi-canonical-source-model,first-host-chezmoi-cutover}.md`,
  `docs/handoffs/2026-03-23-ansible-chezmoi-foundation-handoff.md`, and
  `docs/retirement/parity-2026-11-09/{legacy-to-managed,matrix,ubuntu-mobile-dev}.md`.
  Historical audit IDs and parity classifications remain intact.

Offline checks: `ansible-playbook -i inventory/hosts.yml playbooks/site.yml
--syntax-check` and the same command for `playbooks/update.yml` passed from
`infra/ansible/`. `/usr/bin/python3 -B tests/shell/package-closure-check.py`
(8 tests) and `/usr/bin/python3 -B tests/shell/host-scope-check.py` (3 tests)
passed, as did `bash -n` on both edited shell scripts. A focused Python
`tomllib` check against `f95a534` found only the retired package group removed;
`scripts/install/resolve-package-plan.py` resolved all four fleet selections
without either retired VPN and rejected the removed GoldenDragon group.
`/usr/bin/python3 -B tests/shell/package-plan-export-check.py` could not exercise
the exporter: the installed `yq` reports 3.4.3, not mikefarah yq v4.
The tracked-tree scan found no remaining integration paths or symlinks;
only this ledger, the historical `network-fortinet` audit ID, and the
Waybar overlay exclusion matched. All 212 referenced audit host anchors
still resolve. `git diff --check` passed.

No live cutover or host-state cleanup ran. Source retirement does not remove
installed packages, services, credentials, routing or DNS. Any live cleanup
requires separate authorization; native fleet qualification remains open.

### Serial merge and retirement disposition — 2026-11-24 (source checkpoint)

The merge of `main` `0ddf473a4341578a24703d59679f15664df3c704` into
`chore/reconcile-dotfiles` starting at `3ad2bad059f066e746a892b0611c6a4bd5be8158`
reconciles the main capability-derived role/preflight chain with the
destination's legacy-only Stow selection and single-decode package exporter.
The pre-merge detailed records are preserved as superseded historical evidence
under [merge-reconcile-2026-11-24](../archive/merge-reconcile-2026-11-24/).
The managed plans must not select Stow; legacy bundles continue to select it.
Local account selections from the pre-merge inventory were copied to new ignored
per-host `90-local.yml` files without replacing existing files; these private
local files are not part of the commit. New clones need their own selections.
The source retains historical Hyprland and legacy helper payloads without making
them an automatic Waybar/SwayNC fallback; Quiet Orbit/Hokum remain the selected
desktop direction. The Wayle theme helper remains installed. Legacy post-Stow
setup orchestration and its referenced helpers remain available behind the
existing legacy entrypoint rather than being silently retired before cutover.
No legacy installer, service or target operation was run in this merge.

At this merge checkpoint, desktop `stop` failed closed and stopped no units,
Debian smoke remained legacy-driven and unqualified, and `guarded_apply` lacked complete
target/generation authorization, and clean-home, recovery, repeat convergence
and final native qualification for the incumbent fleet remain outstanding. These
source resolutions do not establish that any host is functional or safe to
apply.

Offline checks on the staged source: Ansible `site.yml` and `update.yml`
syntax passed; host scope 3/3, package closure 8/8, package-plan exporter 3/3
using cached mikefarah yq v4.44.6, mobile safety 4/4, battery profile 8/8,
cursor/session safety 5/5, remote sync 11/11, and Wayle theme checks for ten
palettes passed. Python AST (53 files), TOML (5) and YAML (123) parsing,
restored legacy-helper Bash syntax and canonical `rm-bg` Bats 8/8 passed.
Vendored Bats: current update/power/public-update suites
39/39 passed, including a mocked guard dispatch and a real invalid-account
refusal. The preserved pre-merge legacy-public-update suite passed 14/15:
its old theme-update delegation expects a host-update action that the selected
installed theme-update contract rejects; it failed without running a real host
operation and remains for explicit reconciliation, not a green legacy claim.
The first remote-sync attempt failed because the scratch path exceeded the
Unix socket limit; a shorter private scratch job passed all 11 tests.

`git diff --cached --check` reported whitespace in incoming embedded patch
payloads, the retained legacy hardware setup script and an incoming tmux line.
Those bytes were not rewritten merely to satisfy formatting. The scoped check
excluding those exact paths passed. No Docker, VM, native package, service,
SSH, device or host apply was executed. Next: reconcile the retained legacy
theme-update assertion and the documented guarded-apply/session ownership
gaps, then separately authorize cutover/recovery and incumbent fleet qualification.

### Serial regression remediation — 2026-11-24 (source checkpoint at `f95a534`)

Historical, non-operating evidence. Later source removal supersedes the
installer and desktop caller observations below.

- **Rows 9/15, VPNs:** The OpenFortiVPN retirement above covers repository
  package selection, provisioning, archived activation, helpers, tests and
  guidance. A fresh working-tree text, path and symlink scan confirmed NetBird
  appears only in this ledger. OpenFortiVPN integration identifiers appear
  only here; `network-fortinet` survives as a historical audit ID in the
  archived catalog. A `tomllib` comparison with `f95a534` found only the
  GoldenDragon group removed. The inventory-derived resolver plans for all
  four hosts contain neither retired VPN and the withdrawn GoldenDragon group
  fails to resolve. This does not remove installed state or authorize cleanup.
- **Rows 6/13/14, source planning:** `infra/chezmoi/lib/sync_manifest.py` skips
  the exact superseded package leaf before checking its type or safety when
  the host replacement is selected; other paths still undergo validation.
  `tests/shell/remote-sync-check.py` proves the selected override and its
  neighbor survive local sync and bundled sync, and an escaping link or FIFO
  is still refused without the override. `tests/shell/chezmoi-sync.bats`
  supplies the current selection shape and independent v2 journal evidence;
  it still requires both sync and recovery to refuse v1 without changes.
- **Rows 8/12/15, incumbent desktop paths:** Removed residual Waybar/SwayNC
  start and restart paths in
  `packages/hyprland/.config/hypr/config/autostart.conf` and
  `scripts/theme-manager/restart-autostart`. Removed the unused
  `scripts/theme-manager/generate-swaync-themes` and its script allowlist
  entry in `infra/chezmoi/lib/sync_manifest.py`; historical payloads and
  incumbent user files were not removed. Deleted the misplaced
  `packages/hardware/.config/systemd/user/setup.sh` and removed duplicate
  thermal-profile activation and polkit restow/enable fallbacks from
  `scripts/install/setup/user-services.sh`. Legacy autostart still invokes
  `dragon-launcher-session`, which requests the named polkit unit after
  environment import; the restart helper no longer launches an alternate
  agent. A clean legacy polkit ownership and startup path remains open.
- **Rows 12/14, Wayle and update contract:** `scripts/theme-manager/lib/live.py`
  invokes the Wayle helper only when valid `wayle/config.toml` explicitly
  imports `palette.toml`. `tests/shell/wayle-live-refresh-check.py` checks
  dispatch, personal-file preservation and continuation after helper failure;
  `.github/workflows/validate.yml` runs it in the existing shell job with no
  new dependency. `tests/shell/legacy-public-update.bats` drops the obsolete
  expectation that installed theme update delegates to host `--user-only`;
  the unchanged `tests/shell/public-update.bats` checks repository-only theme
  update, refusal of host scope and preservation of runtime sentinels.
- **Rows 1/6/13, withdrawn mappings:** `infra/chezmoi/manifests/session-core.manifest`
  no longer selects the fontconfig default or the Neovim desktop launcher;
  their legacy payloads remain. `infra/chezmoi/lib/guarded_apply.py` refuses
  the old plain source spellings (including an empty `dot_config/fontconfig`
  directory) and managed non-directory target ancestors before apply.
  `infra/chezmoi/lib/sync_engine.py` no longer recommends raw apply after sync.
  `infra/chezmoi/README.md` documents the narrow block. The
  `tests/shell/chezmoi-withdrawn-mappings-check.py` cases cover source pruning,
  drift, personal files, folded/redirected paths and a no-apply preview. The
  preview requires native chezmoi, which the existing workflow does not
  provision, so this check was run locally and not added to CI.
- **Default play scope:** Bootvine was added by `4464a81`, is marked new
  product work in `infra/ansible/playbooks/bootvine.yml`, is excluded from the
  retirement matrices, and has no selected fleet host. Removed its import
  from `infra/ansible/playbooks/site.yml` and corrected
  `docs/architecture/ansible-chezmoi-foundation.md` and
  `infra/ansible/roles/bootvine/README.md`. The separate playbook, role
  implementation and empty opt-in inventory group are unchanged.

**Offline checks, unchanged source fingerprint across the combined batches:**
from `infra/ansible`, `ansible-playbook -i inventory/hosts.yml playbooks/<play>.yml
--syntax-check` passed for `site`, `update` and `bootvine` (core 2.20.1);
`ansible-playbook -i inventory/hosts.yml playbooks/bootvine.yml --list-hosts`
listed zero hosts. `/usr/bin/python3 -B tests/shell/<check>-check.py -v`
passed for `package-closure` (8/8), `host-scope` (3/3), `remote-sync` (12/12),
`checkout-acl` (6/6), `wayle-theme` (10 palettes), `wayle-live-refresh`
(2/2) and `chezmoi-withdrawn-mappings` (5/5, including both previews with
chezmoi v2.72.2). The workflow YAML parsed. `bash -n` passed for
`scripts/install/install-deps.sh`, `hosts/legacy/goldendragon/setup.sh`,
`scripts/install/setup/user-services.sh` and `scripts/theme-manager/restart-autostart`.
`git diff --check` passed before this ledger entry.

`./tests/shell/vendor/bin/bats --print-output-on-failure tests/shell/<suite>.bats`
passed `chezmoi-sync` (18/18), `power-menu` (11/11), `rm-bg` (8/8) and
`run-playbook` (60/60). The filtered `public-update` (15/15) and
`legacy-public-update` (13/13) runs excluded only the linked-worktree cases
`linked worktree invocation resolves its checkout and propagates failure` and
`direct CLI symlink and worktree invocations resolve their own checkout and propagate failure`,
respectively. No live operation cases were run.

**Target-binding and yq follow-up:** The initial target-binding run passed
26/28. `git log -S` and `git show` traced both failures to fixture drift:
`4464a81` asserts the older four-task block and a rejection from the staged
copy, while `89dfa19` added identity preflight before source sync, guarded
apply, and payload planning against the original checkout before copying.
`tests/shell/install-target-binding.bats` now checks the exact host, SSH limit,
account, home and source, including the filesystem check, non-changing
identity preflight, source sync and guarded apply in order. The unsafe-input
case requires the original artifact diagnostic and preserved bytes, empty
controller staging, no validation or transport dispatch, and no target source.
No production code changed in this follow-up.

`./tests/shell/vendor/bin/bats --print-output-on-failure tests/shell/install-target-binding.bats`
passed 28/28. The initial `update.bats` run passed 6/12 with distro yq 3.4.3
on PATH. A previously cached mikefarah yq v4.44.6 was verified with a TOML
parse and put on the private job's PATH, with no download or global changes.
With it, `./tests/shell/vendor/bin/bats --print-output-on-failure tests/shell/update.bats`
passed 12/12 and `/usr/bin/python3 -B tests/shell/package-plan-export-check.py -v`
passed 3/3. The compatible yq requirement still applies on other controllers.

**Next:** Carry open clean legacy polkit
ownership, identity-bound desktop stop/recovery, apply generation and target
authorization beyond the narrow withdrawn-path guard, and replacement of
legacy-driven Debian smoke. Separately authorize native acceptance: clean
home without Stow, cutover/recovery, repeat convergence and final
post-deletion qualification of the incumbent fleet. No live apply, SSH, VM,
Docker, package, service, boot or host cutover ran.

### Rows 14–15: acceptance scope and documentation retirement — 2026-11-28

The incumbent acceptance baseline is `firedragon`, `microdragon` and
`ubuntu-mobile-dev`; `dev-vm` remains separate. The retired host runbook and
the references to its managed Docker fixture were removed. Root guidance,
the host model, the closure and retirement ledgers (including the archived
copies), and the affected role documentation now use the incumbent scope.
Historical checks retain their original counts where those counts describe
runs rather than current acceptance. The generic local container tuple
remains an opt-in, with no enrolled host.

Scoped whitespace checks and the case-insensitive documentation scan passed.
All 305 retained audit IDs and classifications are unchanged, and the matrix
still resolves its 212 distinct host-evidence anchors.

This was a historical repository documentation checkpoint only. Its proposed
Stow-seeded and legacy-CI prerequisites are superseded by the [owner-directed
hard cut](#priority-and-authority).

### Rows 14/15 hard-cut source and documentation

- First source wave removed `install.sh`, the legacy writers under
  `scripts/install/`, Stow controls and package markers, the legacy Stow
  groups in `scripts/install/deps.manifest.toml`, standalone `migrations/`,
  and `hosts/{desktop,headless}/` fixture hooks. It also removed
  `.github/workflows/debian-vm-e2e.yml`, `scripts/ci/debian-{headless-smoke,vm-e2e}.sh`,
  `tests/docker/debian-headless/Dockerfile` and `tests/vm/debian-headless/README.md`.
  The package manifest, exporter/resolver, managed updater and selected
  shared payloads remain.
- Reported by the first source worker, not rerun for this documentation pass:
  `tests/shell/host-scope-check.py` (5/5), `managed-desktop-source-check.py`
  (3/3), `package-closure-check.py` (12/12), `remote-sync-check.py` (2/2),
  shell and Ansible syntax, and whitespace checks passed. Full
  `package-plan-export-check.py` coverage was unavailable with yq 3.4.3
   (mikefarah v4 is required). One unrelated cursor shutdown assertion still
   expected `stop`. These results precede the
   [second source wave](#rows-16131415-second-source-wave).
- This docs wave updates `README.md`, `hosts/README.md`,
  `packages/{README,applications/README,dragon-cli/README,hyprland/README}.md`,
  `scripts/lib/README.md`, `infra/{chezmoi,packer}/README.md`,
  `docs/{AUDIO_CONFIGURATION,HYPRLAND_AUTO_DETECTION}.md`,
  `docs/architecture/{managed-lifecycle,host-model,package-manifest-contract,ansible-chezmoi-foundation,proxmox-vm-template-strategy,theme-manager-contract}.md`,
  `infra/ansible/roles/hyprland/README.md`,
  `docs/runbooks/proxmox-validation-template-workflow.md` and
  `tests/vm/proxmox-validation/README.md`. It removes
  `docs/{MIGRATION-SYSTEM,PACKAGE_AUTO_DETECTION}.md` and
  `docs/design/install-elevation.md`. It labels non-operating evidence in
  `docs/design/debian-parity-matrix.md`,
  `docs/design/debian-resolution-engine/{ARD,EDD,PRD}.md`,
  the four chezmoi/rollout notes in `docs/archive/migration-2026-05/`, and
  `docs/retirement/parity-2026-11-09/README.md`. Scoped `git diff --check`
  passed; read-only checks resolved 125 relative links/anchors in the updated
  files and found no inbound Markdown links to the deleted manuals. All 15
  ledger IDs, 305 retained audit IDs/classifications and 212 host evidence
  anchors still resolve. No product checks were run for the docs wave.
- No native acceptance or host changes. The second-wave source and offline
  results are below; the full exporter and native qualification remain open.

### Rows 1/6/13/14/15 second source wave

Working-tree source at `1553ad9`, not a released or qualified revision:

- **Rows 1/13 — transition removal, managed safety retained.** `install`
  removed `--cutover-plan`, `--cutover-inventory` and
  `--offline-local-inspection`; `scripts/lib/remote-sync.py` removed
  `--review-bundle` and `--review-inventory-json`. Removed the public wrappers
  under `infra/chezmoi/bin/` (`chezmoi-cutover-{plan,review}`,
  `chezmoi-source-{candidate,merge,recovery,render,transition}`,
  `chezmoi-target-{exchange,recovery}`) and their implementations under
  `infra/chezmoi/lib/` (`cutover_{plan,review}.py`, `review_bundle.py`,
  `source_{candidate,merge,recovery,render,transition}.py`,
  `target_{exchange,recovery}.py`). Normal local and SSH sync and ordinary
  source-only recovery remain (`chezmoi-sync --recover-only` locally and
  `./install --recover-user-source` for the managed SSH route). The shared
  source lock and exact apply-generation handoff remain; `guarded_apply.py`
  holds the lock through apply and post-hooks. Sync, preview, ordinary
  recovery and guarded apply refuse all five foreign marker suffixes without
  adopting or clearing them: `.chezmoi-sync-cutover`,
  `.chezmoi-sync-source-release`, `.chezmoi-sync-target-cutover`,
  `.chezmoi-sync-target-ownership` and `.chezmoi-sync-target-release`.
- **2026-11-28 | Rows 1/2/6/13/15 — protect the runtime MIME baseline.**
  `install` and the SSH play generated by `scripts/lib/remote-sync.py` run an
  identity-only preflight, reconcile source, then call the same locked
  `infra/chezmoi/lib/guarded_apply.py`. A valid receipt can cover unjournaled
  source entries that survive manifest exclusions. The desktop guard now
  refuses plain or alternate MIME preference mappings and unsafe source
  ancestors before either chezmoi or its post-hooks run: static apply must
  not replace the original preference or suppress a removal before
  `mime-defaults` reads it. Matching bytes do not authorize that mapping.
  `tests/shell/managed-mime-apply-conflict-check.py` passed 5/5 in verified
  private ext4 scratch with every child command mocked; refusal preserved
  fixture preference bytes and inodes, and the ordinary desktop case reached
  the expected mocked child sequence. See `infra/chezmoi/README.md` for scope.

  The source generation is not a home backup. With the source lock still
  held, the installed Hyprland hook acquires its MIME lock and snapshots
  `mimeapps.list`, `defaults.list` and desktop-specific user preferences.
  `packages/theme-runtime/.local/libexec/dragon/mime-defaults` verifies and
  fsyncs the existing target inode (or records absence), stages and fsyncs
  the result, and fsyncs the intent and digest-bound pending marker and their
  directories. The intent binds the target's exact byte digest, device,
  inode, mode, UID/GID, link count, size and mtime, or `old: null` for absence,
  to the selected paths, directory identities and the new transaction.
  Before rename the helper now rereads and validates the saved intent and
  transaction identity instead of trusting a matching pending marker alone.
  It also rechecks the preference snapshots, exact artifacts and prior/stage
  topology. An exchange retains the original inode with its original bytes
  at `stage`; a no-replace rename is used for prior absence. After directory
  fsync and a published-topology check, `pending` becomes `published`.

  `python3 -B tests/shell/managed-mime-publication-check.py -v` passed 9/9 in
  verified private ext4 scratch; it mocks every target rename. Missing
  intent/pending, a stale receipt or target edit, a same-byte inode
  replacement, and mismatched saved intent/stage all refused with zero
  dispatch and no helper change to the target. A valid existing baseline and
  valid absence reached only the mock. The changed-intent regression reached
  the rename sentinel on the pre-fix helper at `1553ad9`; the apply conflict
  suite also passed 5/5 on the revised tree.

  **Rollback admission (offline only).** `session-core.manifest` installs
  the same helper that guarded local and SSH Hyprland apply runs without
  arguments. For direct recovery the selected user instead runs the installed
  `mime-defaults inspect|resume|rollback TX` with the same XDG paths; this
  takes the MIME lock, not the source lock. In
  `packages/theme-runtime/.local/libexec/dragon/mime-defaults`, `recover`
  now calls the extracted read-only `recovery_admission` before any write,
  without changing the accepted states. `transaction` binds the intent to
  the selected paths and transaction inode; `topology` must find the live
  new inode and the retained old inode at `stage` (or no `stage` for recorded
  absence) to admit reversal of a completed publication. Admission checks
  pending and completed markers against the intent digest and checks exact
  artifacts. `check_retained` validates other history separately; it does
  not substitute another backup for the selected transaction. The executor
  still rechecks topology immediately before any target rename.

  `python3 -B tests/shell/managed-mime-rollback-admission-check.py -v` passed
  10/10 in verified private ext4 scratch
  (`/workspaces/.ubuntu-disposable-scratch/mime-rollback-admission.076gS9EU/result.log`).
  Missing saved inodes, stale live or saved contents, equal bytes at the
  wrong saved inode, and mismatched intent, marker or transaction evidence
  refused; valid saved inode and recorded absence passed admission only.
  Tests snapshot fixture bytes and inodes and fail if any mutation API is
  called. Neither the executor nor actual rollback, resume, publication or
  crash recovery ran.

  Sync's stage/backup and `--recover-only` concern the source tree, not the
  home. MIME rollback is separate and scoped to its own recorded publication.
  This is not an off-filesystem backup or a guarantee against concurrent
  editors or power loss. A MIME refusal does not undo earlier apply, source
  reconciliation or Ansible system work. No real publication, recovery or
  native acceptance was exercised. Other target paths and arbitrary chezmoi
  controls are not certified; existing older homes remain separate manual
  work. Next qualify the final revision on clean managed homes under separate
  authorization.
- **2026-11-28 | Rows 1/6/8/15 — compositor palette rollback admission.**
  For `~/.config/hypr/colors-theme.lua` only,
  `packages/theme-runtime/.local/bin/theme-bootstrap` now records a SHA-256
  of the original bytes (or symlink text) in the existing recovery manifest.
  In `prepare()`'s ordinary publication-error handler, the read-only
  `palette_rollback_admission` checks that invocation's saved inode and
  original digest (or recorded absence) and the still-published inode
  and bytes immediately before the existing replace/unlink. Failure adds
  the leaf to `rollback-incomplete` and retains the evidence for inspection.
  This does not change interactive `theme-undo`, certify other theme leaves
  or make the checks atomic against unrelated writers.
  `python3 -B tests/shell/theme-palette-rollback-admission-check.py -v` passed
  8/8 in verified private ext4 scratch
  (`/workspaces/.ubuntu-disposable-scratch/theme-palette-admission.sgNWAmvv/result.log`).
  Tests use manufactured published-state fixtures, trap mutators and child
  dispatch, and compare contents and write metadata before and after.
  Missing or mismatched backups and stale or equal-bytes replacement inodes
  refused; matching evidence and recorded absence passed admission only.
  No executor ran. Native qualification and interrupted-write recovery still
  require separate authorization on the final revision.
- **2026-11-28 | Rows 1/6/8/15 — GTK3 stylesheet rollback admission.**
  `packages/theme-runtime/.local/bin/theme-bootstrap` extends the palette's
  read-only check to exactly one more generated leaf, `~/.config/gtk-3.0/gtk.css`.
  `prepare()` stages an `old` backup when the leaf exists and records its
  identity and the original SHA-256 (or prior absence) in the recovery manifest.
  On publication error, `file_rollback_admission` verifies that evidence and
  the live published inode and bytes before replace/unlink. Refusal skips that
  leaf and retains the `rollback-incomplete` evidence. GTK4, GTK settings and
  interactive undo semantics are unchanged.
  `python3 -B tests/shell/theme-palette-rollback-admission-check.py -v` passed
  19/19 in verified private ext4 scratch (read-only fixture admission and
  static caller wiring; [log](/mnt/common/dragonarchy-gtk3-rollback-report.AgtXZFWS/result.log)).
  No publication, rollback or recovery ran. Admission is not atomic against
  outside writers; native qualification remains separately authorized work.
- **2026-11-28 | Rows 1/6/8/15 — GTK4 stylesheet rollback admission.**
  `infra/chezmoi/lib/host_selection.py` selects `session-core.manifest` on
  `firedragon` and `ubuntu-mobile-dev`, not the headless profiles. The manifest
  installs `theme-bootstrap` and excludes `~/.config/gtk-4.0/gtk.css` from static
  management. Local `install` and the generated SSH play in
  `scripts/lib/remote-sync.py` hand off to `infra/chezmoi/lib/guarded_apply.py`,
  which invokes the installed helper without arguments after user apply.
  `dragon-desktop-session start` also invokes it without arguments.
  In `packages/theme-runtime/.local/bin/theme-bootstrap`, `prepare()` now
  witnesses the original GTK4 CSS bytes or link text (or absence) in bootstrap
  mode and records the SHA-256 with the existing original and staged-backup
  identities. On ordinary publication error, `file_rollback_admission` checks
  the staged identity and original digest (or recorded absence) and the
  published inode and bytes before restore by replace or unlink. Refusal skips
  this leaf and retains `rollback-incomplete` evidence. A first bootstrap
  already refuses a pre-existing output without a theme selection; the backup
  branch also covers changed CSS on subsequent bootstrap. GTK settings,
  interactive undo, other outputs, launcher selection and inventory are unchanged.
  `python3 -B tests/shell/theme-palette-rollback-admission-check.py -v` passed
  30/30 (11 GTK4 cases) in verified private ext4 scratch
  (`/workspaces/.ubuntu-disposable-scratch/theme-gtk4-admission.m4rTaOco/result.log`).
  Static checks trace the selected post-apply hook and order admission before
  both mutations. Read-only fixtures trap writes and child dispatch, preserve
  contents and inodes, and reject missing, stale, wrong-inode or mismatched
  evidence. Valid saved and absent baselines pass admission only. No executor,
  publication, rollback or recovery ran; this is neither crash qualification
  nor atomic against outside writers. Next: separately authorize final-revision
  clean-home, repeat and interruption qualification.
- **2026-11-28 | Rows 1/6/8/15 — all generated theme file rollback admission.**
  `packages/theme-runtime/.local/bin/theme-bootstrap` now records original
  SHA-256 (bytes or link text) or absence and the staged backup identity for
  every non-no-op entry in `prepare()`'s `publications`. In the ordinary
  publication-error handler, every tracked `published` entry must pass
  `file_rollback_admission` before replace or unlink: both the saved baseline
  and the live published inode and content must match. There is no inode-only
  backup fallback. Refusals leave the conflicting path untouched and retain
  `rollback-incomplete` evidence.

  The shared loop covers the compositor palette, Kitty, both GTK stylesheets,
  btop, Clipse, Walker, Quiet Orbit, the published palette identity, and the
  Hokum theme/owner pair. The live set/apply, preview, undo/revert and
  commit-preview callers in `scripts/theme-manager/lib/live.py` also supply
  both GTK settings files, Zsh autosuggest, Wlogout when the asset exists, and
  applicable `theme-backgrounds.json`, `preview-session.json` and
  `prev-background` records. Conditional `prev-theme`, `recent-themes` and
  `previous-generation` writes share the gate when emitted by set/undo/commit;
  bootstrap does not consult history. Live metadata and history use
  `$XDG_STATE_HOME/dragon/theme-manager` (default `~/.local/state/dragon/theme-manager`).
  The no-argument bootstrap and bare set/undo do not request live settings.
  Separate writes and refreshes after `prepare()` are outside this handler.

  `current/theme` is a separate symlink branch: its prior link text (or absence)
  is already witnessed and written to the manifest, and it is only restored
  or unlinked if the newly selected link still matches. Initialized defaults
  have no prior backup: exclusive creation cannot overwrite preferences, and
  the existing branch unlinks only a still-matching entry created by this
  invocation. Interactive undo dispatch, launcher selection and inventory did
  not change.

  `python3 -B tests/shell/theme-palette-rollback-admission-check.py -v` passed
  86/86 in verified private ext4 scratch
  (`/workspaces/.ubuntu-disposable-scratch/theme-file-admission.XCndWuql/result.log`).
  Static wiring checks cover staging, manifest, handler, modes and state;
  read-only admission fixtures reject missing, stale and wrong-identity
  evidence, and admit valid saved files/links and explicit absence. No
  publication, rollback/recovery executor or native operation ran. The checks
  are not atomic against outside writers or crash qualification. Next:
  separately authorize final-revision clean-home, repeat and interruption
  qualification.
- **2026-11-28 | Rows 1/6/8/15 — installed interactive theme Undo admission.**
  `session-core.manifest` delivers `packages/theme-runtime/.local/bin/theme-undo`
  and `scripts/theme-manager/lib/live.py`. The wrapper calls `theme-bootstrap
  live undo`; live dispatch uses `previous-generation` for normal Undo and
  the pre-preview generation for active-preview Undo (`prepare` mode `restore`).
  Previously normal Undo could validate one path, then have `prepare()` reread
  a different target; neither branch checked the live palette against the
  active generation before staging.

  `scripts/theme-manager/lib/live.py` and
  `packages/theme-runtime/.local/bin/theme-bootstrap` now carry observed
  selection, wallpaper, history and palette identities across that handoff.
  The earlier guard compared the captured palette only when `input/` existed.
  Both Undo branches now require the exact target's real `input/` directory
  and a regular, single-link `input/hyprland-palette.conf` that passes the
  canonical parser and matches the retained palette byte for byte. Snapshots
  without this evidence are left untouched and refused, even when the mutable
  theme source still matches. The selected generation still corroborates the
  live palette and its SHA-256 receipt; it is not a substitute for the Undo
  target. Read-only preflight runs before lock open/acquisition or state
  creation, and observations are checked again under lock before dispatch and
  at the handoff before preparation writes. No publication-error-handler,
  launcher or inventory change.

  `python3 -B tests/shell/theme-undo-admission-check.py -v` passed 18/18
  (synthetic read-only preflight, trapped handoff and source wiring);
  `python3 -B tests/shell/theme-palette-rollback-admission-check.py -v` passed
  86/86 (read-only rollback admission and updated caller wiring). Logs:
  `undo.log` and `publication-guard.log` under verified private ext4 scratch
  `/workspaces/.ubuntu-disposable-scratch/theme-undo-capture.h6M0pm1c/`.
  No installed Undo, prepare executor, publication, rollback or recovery ran.
  This corroborates the exact target palette, not the capture's provenance,
  other retained assets, atomicity against outside writers, or wallpaper and
  session effects. Next: separately authorize final-revision clean-home,
  repeat, native Undo and interruption qualification.
- **Rows 6/15 — checkout and desktop retirement.** Removed checkout
  `scripts/dragon-cli` and `scripts/dragon-cli-shell`, the installed CLI's
  `unmigrated` action and the corresponding CLI and Elephant menu entries.
  The installed `dragon-cli` and managed theme/menu actions remain;
  `launcher-check` replaces the
  Walker restart action with a diagnostic, not recovery. Removed stale
  Hyprland autostart, `restart-autostart`, the desktop-restart unit,
  the old `hyprland.conf` entrypoint, `dragon-launcher-session`, the fixed
  polkit unit and hardware wants link, fixed clipboard/applet/idle/WOB,
  monitor/workspace/battery and Orbit units, `dragon-orbit-session`, and
  Walker restart helpers and links. The selected Lua/session controller,
  platform polkit declaration and session manifests remain the managed
  owners; source deletion does not remove installed incumbents.
- **Row 14 — worker-reported checks, not rerun for this docs pass.**
  `tests/shell/chezmoi-apply-generation-check.py` passed 13,
  `checkout-acl-check.py` passed 7, `remote-sync-check.py` passed 2 mocked
  remote recovery cases, `update.bats` / `public-update.bats` passed 14
  selected update cases, `desktop-outputs-check.py` passed 5 selected
  cases, `polkit-lifecycle-check.py` passed 7, and `mobile-safety-check.py`
  passed 4. The linked-worktree invocation case in `public-update.bats`
  was not run. Mike Farah's yq v4 was unavailable for the full managed
  package exporter. The separate `session-cursor-safety-check.py` mismatch
  remains: its shutdown assertion
  expects `stop`, which `dragon-desktop-session` no longer exposes. Native
  qualification was not run. Run the full exporter with yq v4, resolve the
  cursor mismatch and separately authorize clean-home, repeat convergence
  and managed interruption/recovery qualification on all three incumbents.

### Numbered closure rows

These are the original task IDs, not new work items. **All remain open for
fleet closure.** Row 2 had a bounded, reviewed repository and isolated
acceptance in the reference; that did not qualify native apply or cutover.
Other historical bounded evidence likewise does not establish current-tree
correctness. Update the existing row with exact paths, commands and results,
remaining blockers and next action when work advances.

The November 28 entries below distinguish independent working-tree source
inspection on `main` at `1553ad9` from worker-reported checks. The row 13
follow-up added local offline transport checks; no ledger pass qualified
installation, deployment or recovery.

For the latest combined source batches, the independent worker reported 124
passing mocked/offline checks and four isolated source plans. The incumbent
counts were `firedragon` (663), `ubuntu-mobile-dev` (658), and `microdragon`
(244). `dev-vm` was excluded. These were not rerun for this ledger update and
do not establish native behavior, live smoke, crash outcomes or cutover.
The combined count does not include the subsequent
[legacy user Stow report](#row-15-legacy-entrypoint-and-migrations) or the
[four-only tray transport recheck](#rows-67-desktop-tray-and-menu-delivery).

Previously reported worker results, not rerun here: 17 offline startup/output
cases, then 25 in `tests/shell/desktop-outputs-check.py` and four baseline
source plans after idle caller closure (rows 8/10); ten stubbed reservation,
readiness and drift cases in `tests/shell/chezmoi-successor-evidence-check.py`
(row 13); and 29 Bats cases including `tests/shell/power-menu.bats` plus four
baseline plans for Wleave retirement (row 15). The earlier Walker-only restart
slice had three mocked checks and four baseline plans; that action is now
removed. None of those counts establishes the later end-to-end lifecycle.

| ID | Retained outcome and remaining closure |
| --- | --- |
| 1 | Keep static inputs separate from generated theme, GTK and launcher state. The [guarded apply source receipt](#package-and-target-ownership-observations) binds the reconciled source, not home target actions. Keep source and target safety refusals; verify managed initialization, refresh, and personal-state preservation on the final revision. |
| 2 | **Source and offline evidence only; acceptance open.** Core Neovim/tmux remain shared; Kitty and Fcitx5 are Hyprland-selected; [Kitty is the sole managed desktop terminal](#row-2-kitty-only-desktop). Local sync and SSH use the same [optional app selections](#row-2-optional-app-config); the separate mobile profile is unchanged. Sync prunes only matching journal-owned source entries, not home targets. Guarded apply is not adoption or existing-home cleanup. The gated `ops` function in `packages/zsh/.config/zsh/functions/misc-utils.zsh` still joins incremental OpenCode JSON text events without inserting separators, rejects producer/parser failure before copying or emitting a completed script, and uses hex for untrusted partial output or failed clipboard delivery. That behavior is not a guarantee for other CLI versions or a proof of output correctness. `packages/zsh/.config/zsh/profile.zsh` still defaults unset browser variables to Vivaldi only with a declared display and executable, preserving explicitly set values. The tmux vi-y binding remains xclip-only; attached sessions may retain stale display variables, and safe client-specific external clipboard delivery is unresolved. The tmux [3.2a](https://github.com/tmux/tmux/blob/3.2a/window-copy.c) and [3.4](https://github.com/tmux/tmux/blob/3.4/window-copy.c) source separately adds the internal buffer even if the external clipboard job fails. Next: review external clipboard routing independently and qualify selected app configuration and final-revision apply on authorized clean managed homes. |
| 3 | Supply all selected desktop runtimes and coherent launcher/plugin releases with supported platform facts and fail-closed providers. **2026-11-28:** `scripts/install/deps.manifest.toml` selects official Arch Extra `gcr-4` (not `gcr4`) for `firedragon`; `ubuntu-mobile-dev` retains apt `gcr4`. Neither headless plan selects these desktop providers. See [provider and agent evidence](#package-and-target-ownership-observations). Reconcile installed helpers and actual runtime compatibility; package admission alone is not native readiness. Decide retained host extras separately. |
| 4 | Preserve GitHub/Gist credential-helper precedence and approved credential routing; settle `gh`, libsecret, Secret Service, `gum` and `libinput-gestures` without changing user policy. **2026-11-28:** `infra/ansible/roles/packages/tasks/git-libsecret.yml` selects `infra/ansible/roles/packages/files/git-libsecret-apt-upgrade.py --install-helper`. The helper now checks the dpkg updates journal and helper status/info residue before apt, rechecks the journal at hook entry and rechecks helper absence at the actual unpack, retaining exact archive and apt witness checks. Worker reported five offline cases in `tests/shell/git-libsecret-enrollment-check.py`; no real apt or dpkg transaction. Next qualify enrollment, verified repeat/upgrade and credential behavior, and preserve unknown or interrupted state for review. |
| 5 | Deliver retained development tools and CLI workflows with explicit providers and safe incumbent ownership; preserve personal managers, project choices and history. **2026-11-28:** `packages/zsh/.config/zsh/profile.zsh` routes interactive `aptu` through the guarded managed caller when present and refuses recognized managed state without it. Raw apt, unattended upgrades and the explicit, confirmation-gated unguarded path are outside that guard. The worker also reported passing the focused `tests/shell/update.bats` upgrade-structure assertion; source confirms it checks both the selected Git guard and the plain `--no-remove` branch, superseding the historical mismatch below. Clean-home execution, updates, cutover and recovery remain unqualified; headless hosts remain core-only. |
| 6 | Curate static user payloads, themes, hardware inputs and installed helpers through the selected chezmoi manifests, not package markers or checkout links. Keep system-scoped SDDM and polkit packages Ansible-owned; separate the [per-user polkit declaration and runtime](#desktop-capabilities-and-ownership). [Desktop tray delivery](#rows-67-desktop-tray-and-menu-delivery) still needs a FireDragon owner disposition. Qualify clean-home payloads and preservation on repeat/recovery. |
| 7 | Retain launcher, menu, shell and helper outcomes. **2026-11-28:** the [launcher readiness path](#desktop-capabilities-and-ownership) replaces the managed Walker restart alias; it neither opens the popup nor recovers the pair. `packages/quiet-orbit/.config/quiet-orbit/orbit.plm` and `packages/quiet-orbit/.local/bin/dragon-orbit-action` distinguish **Restart display helpers** from full session restart (row 8). Settings uses Kitty class `termfloat`, not the `Dragon` scratchpad class in `packages/hyprland/.config/hypr/lua/rules.lua`; the earlier `uwsm` stub verified the Kitty argv, not focus or placement. `scripts/theme-manager/power-menu` keeps Wlogout as the sole graphical provider, with explicit optional gum TUI. The Elephant menu uses the shipped `dragon-control` icon; the [FireDragon tray retain/retire decision](#rows-67-desktop-tray-and-menu-delivery) remains open. Qualify these actions on both desktops; the retired Elephant Copilot plugin stays retired. |
| 8 | Establish session ownership and recovery. **2026-11-28:** Live-inventory `select_manifests` / offline `sync_manifest.plan` verified `hyprland.lua` → `lua/autostart.lua` → installed `dragon-desktop-session start` and `dragon-session-outputs` on `firedragon` (663 entries) and `ubuntu-mobile-dev` (657). Both keep fixed `elephant.service` and `walker.service` (Elephant requested first) and omit the retired autostart/restart paths and Waybar; `microdragon` (244) and `dev-vm` (244) omit the desktop files and units. Quiet Orbit still calls the monitor/workspace-only `restart` directly. `packages/hyprland/.config/hypr/lua/bindings.lua` exits its own compositor; `scripts/theme-manager/power-menu` binds logout before menu input, and `packages/hyprland/.local/bin/dragon-session-outputs` signals only the matching compositor pidfd. The output controller no longer issues unit-name stops on exit: its `BindsTo=`/`After=` workers follow their transient anchor, WOB is a direct child, and the admitted Hokum invocation watches pidfds. No Dragonarchy exit request stops the fixed launcher pair, distributor audio or keyring/GCR; unproven shared state stays untouched. Offline checks cover stale Wlogout with reused socket paths, exact logout, anchor exit with no manager stop, and source dependency declarations (`tests/shell/{desktop-outputs,battery-lifecycle,managed-desktop-source,hokum-lifecycle,polkit-lifecycle}-check.py`; `tests/shell/power-menu.bats` updated but Bats unavailable). The exact-owner WOB case passed in 5.010s in isolation; the full unfiltered `python3 -B tests/shell/desktop-outputs-check.py -v` passed all 53 cases in 117.463s with a 360s outer budget. The earlier 120s overall cutoff did not establish a WOB hang; no caller, ownership, fixture or launcher changes were needed. Next: qualify native exit, dependency drain and replacement startup under SDDM/UWSM, including their external `graphical-session.target` lifecycle and the unchanged launcher pair's `PartOf=` edge. Shared-owner and launcher-pair recovery and incumbent conflicts remain open. |
| 9 | Reconcile retained system services, networking, printing, Docker, usershares, multilib, application defaults and Zoom where selected. [FireDragon staging and boot evidence](#firedragon-plymouth-staging) covers guarded Plymouth staging, legacy writer removal and state-bound Limine rebuild retry, not native activation. Preserve personal settings and existing service/data ownership; qualify native activation and incumbent recovery. Vendor browser lifecycle effects and Docker's normal networking/security effects must not be hidden. |
| 10 | Close policy, keyboard, app/tray/helper, icon, firewall and hardware gaps under declared owners. **2026-11-28:** [desktop evidence](#desktop-capabilities-and-ownership) traces the selected battery, clipboard, applets, WOB and polkit callers and delivery. `packages/hyprland/.config/hypr/lua/autostart.lua` routes hotplug without asynchronous shutdown; `workspace-indicator.lua` routes Super+grave peek to the pinned worker. `packages/theme-runtime/.local/bin/{dragon-cli,idle-status,toggle-idle}` and `packages/quiet-orbit/.local/bin/{dragon-orbit-action,dragon-orbit-status}` route idle to the controller; `orbit.luau` displays the result and `infra/ansible/roles/packages/files/pleamar-0.7.31-quiet-orbit.patch` watches transient idle units, not fixed `hypridle.service`. Qualify output, hardware effects, applet registration, authentication prompts, native idle/listener and peek behavior without overriding preferences or the scratchpad shortcut. |
| 11 | Establish non-fingerprint Hyprlock PAM ownership from actual supported package/platform policy and retained authentication requirements. Do not assume a legacy PAM file works across distributions; separately qualify authentication. |
| 12 | Preserve theme publication, rollback, runtime preferences and live effects under a coherent owner. **2026-11-28:** managed startup and explicit refresh use the compositor's recorded `swaybg` ownership, not the fixed service; managed swww refuses without fallback. `theme-bootstrap` rechecks protected publication and selection identities rather than accepting matching bytes or link text. See [wallpaper and publication evidence](#desktop-capabilities-and-ownership). `scripts/theme-manager/lib/live.py` preflights history and the current generation before mutating the wallpaper link or `prev-background`; three earlier `--no-gui` cases in `tests/shell/theme-background-preflight-check.py` covered unknown history, unmanaged selection and a valid update. A later history write can still fail after link/undo mutation. Qualify startup, explicit refresh, undo, interrupted-write recovery and personal-state preservation; resolve swww separately before claiming support. This is not whole-session rollback or system SDDM ownership. |
| 13 | Keep normal local and SSH managed source reconciliation, source-only recovery and the guarded-apply receipt. The [second source wave](#rows-16131415-second-source-wave) removed the reviewed-bundle, target-exchange and successor entrypoints. Keep the [historical transition evidence](#row-13-successor-transition-and-delivery) non-operating. Qualify interruption and refusals on the final managed paths. |
| 14 | **Source and offline evidence only.** `.github/workflows/validate.yml` retains managed checkout checks, including the desktop source check; `infra/validate-parity.sh` and `scripts/install/export-package-plan.sh` remain. `.github/workflows/debian-vm-e2e.yml`, `scripts/ci/{debian-headless-smoke,debian-vm-e2e}.sh` and `tests/docker/debian-headless/Dockerfile` are absent; no CI run or native acceptance is implied. Run the full managed exporter with mikefarah yq v4; separately qualify clean-home, repeat and managed interruption/recovery on the final revision. |
| 15 | The [hard cut](#rows-1415-hard-cut-source-and-documentation) removed `install.sh`, legacy Stow provisioning and standalone `migrations/` scripts; `./install` remains. The retired desktop paths are `packages/hyprland/.config/hypr/config/autostart.conf`, `scripts/theme-manager/restart-autostart` and `packages/hyprland/.config/systemd/user/dragon-desktop-restart.service`. The excluded Waybar config and legacy Hypr keybind no longer dispatch the obsolete restart actions. No package symlink or bin-link manifest entry selected either startup leaf. [Earlier Stow evidence](#row-15-legacy-entrypoint-and-migrations) is historical, not a retirement precondition. Review remaining provider/ownership gaps, then qualify the final managed revision on all three incumbents; older installed systems remain separate manual work. |

#### Row 2 Kitty-only desktop

- `infra/chezmoi/manifests/{devtools-desktop,session-core}.manifest` withdraw
  `packages/alacritty/.config/alacritty/{alacritty,font}.toml` and its font
  default. `packages/theme-runtime/.local/bin/theme-bootstrap` only seeds
  the Kitty font; `scripts/theme-manager/font-menu` only updates that
  personal file. Linux `term` in
  `packages/zsh/.config/zsh/functions/app-launchers.zsh` launches Kitty
  or reports it missing. `packages/hyprland/.config/hypr/{lua/rules.lua,config/windowrules.conf}`
  retain the Kitty animation without Alacritty rules.
- Retain `packages/themes/.config/themes/*/alacritty.toml`: existing home
  configurations can still import `current/theme/alacritty.toml`; separately,
  `infra/chezmoi/manifests/mobile/common.manifest` maps Gruvbox for Omalauncher's
  palette reader. No home cleanup, adoption, source safety change, or package
  selection change. Existing Stow links into the deleted checkout files can
  become dangling; leave those for separate manual disposition.
- Offline: `tests/shell/theme-publication-identity-check.py` (9),
  `tests/shell/mobile-safety-check.py` (4), two desktop source cases in
  `tests/shell/managed-desktop-source-check.py`, and Python/Zsh/Lua syntax
  passed. A disposable source fixture confirmed journal-owned pruning,
  refusal on drift, preservation of home files, and that `chezmoi managed`
  can still list unjournaled source files. Both desktop source plans and
  stubbed font selection and `term` checks passed. No native qualification.
  Next: audit one optional application bundle using the existing inventory
  package-group and chezmoi manifest selections; qualify the Kitty path only
  with separate native authorization.

#### Rows 6/7 desktop tray and menu delivery

- `infra/chezmoi/lib/host_selection.py` adds
  `infra/chezmoi/manifests/session-autostart-debian.manifest` to Debian
  Hyprland selection. It excludes `dot_config/autostart/arch-update-tray.desktop`
  from the shared `session-shell.manifest` mapping for `ubuntu-mobile-dev`.
  Narrowing a disposable source prunes the journal-owned copy; this is not
  permission to remove a launcher from an incumbent home.
- `firedragon` still selects `packages/hyprland/.config/autostart/arch-update-tray.desktop`
  with `Exec=arch-update --tray` and `Icon=arch-update_updates-available-blue`.
  Neither dependency is provisioned by the managed plan. Earlier icon aliases
  relied on pre-existing system Cachy SVGs, not a managed provider. Obtain an
  explicit retain/retire decision before changing
  the FireDragon declaration or claiming support. The Elephant Dragon menu
  in `packages/hyprland/.config/elephant/menus/dragon.toml` now names
  `dragon-control`, the icon already shipped by `session-core.manifest`.
- **Rechecked 2026-11-28:** `/usr/bin/python3 -B` ran only
  `RemoteSyncTest.test_inventory_scoped_sources_survive_isolated_transport_for_active_fleet`
  from `tests/shell/remote-sync-check.py`, with the `dev-vm` iteration omitted
  in memory and the repository fixture unchanged. One test passed across
  four historical selections, including the three incumbent hosts,
  in verified private scratch on `/workspaces`. The fixture compared source
  paths, modes and bytes between checkout sync and extracted frozen-bundle
  sync with target inventory lookup blocked. It verified tray presence only
  on `firedragon`, pruning from the other seeded sources, and
  preservation of both personal sentinels. It did not run a publication,
  recovery or apply executor, contact a host, or test tray runtime or icon
  rendering. The unrelated `dev-vm` state was neither changed nor counted.
  Read-only checks confirmed the row IDs, new cross-references and stated
  source removals; `git diff --check` passed for this ledger and
  `scripts/lib/README.md`.

#### Row 15 legacy entrypoint and migrations

**Historical pre-removal checkpoint.** These were observations about an earlier
working tree, not supported commands, admission rules or current prerequisites.

- Deleted `hosts/{firedragon,microdragon}/setup.sh` and
  `hosts/legacy/{dragon,goldendragon}/setup.sh`, not their payloads. `install.sh`
  resolves the explicit or detected target once and refuses unsupported
  targets before loading install state or starting reset, package or Stow
  work. Archived Dragon and GoldenDragon are refused by name or directory
  identity even with legacy opt-in.
- **Inventory-independent legacy entrypoint admission (2026-11-28).**
  `install.sh` now admits only the explicitly selected `desktop` and
  `headless` fixtures with real profile directories, or the three incumbent
  recovery profiles (`firedragon`, `microdragon`, `ubuntu-mobile-dev`) with
  both `DOTFILES_SYSTEM_OWNER=ansible` and `DOTFILES_LEGACY_INSTALL=1`.
  Detection still resolves an incumbent short hostname; it does not select
  a fixture. Directory aliases to an incumbent still receive that
  incumbent's guards and canonical name; a redirected canonical recovery
  path is refused. Name-based mobile recovery still works without a legacy
  directory. Archive identity refusal takes precedence. Unknown and other
  managed targets refuse before state, without reading inventory or
  `host_vars` or launching Ansible.
  The historical host model reserved the fixture names
  against canonical enrollment and excludes non-incumbent collisions with
  recovery names and directory identities. No current collision was found.
  Ansible-owned legacy recovery still refuses `--packages-only` and
  `--reset-packages` before state and skips package dispatch. `microdragon`
  forces headless mode, refuses non-`core_only` bundles, and skips user Stow,
  theme, utility and post-setup actions. Direct `scripts/install/install-deps.sh`
  keeps its distinct inventory-backed managed-local ownership refusal below.
  This slice does not authorize recovery or retire live writers, Stow or CI.
  In verified private scratch, `bash -n` passed for `install.sh` and
  `scripts/install/install-deps.sh`; three focused `tests/shell/host-scope-check.py`
  tests passed (canonical enrollment, pre-state refusal/admission with and
  without inventory, and mocked dispatch). All five
  `tests/shell/install-deps-admission-check.py` and all three
  `tests/shell/legacy-desktop-assets-check.py` tests passed. The changed checks
  use mock state and writers; no native install, adoption or recovery ran.
- **Direct package admission (2026-11-28).** `scripts/install/install-deps.sh`
  handles help and rejects malformed arguments, Ansible or invalid system
  ownership, and implicit selection without explicit legacy ownership.
  On an unmanaged system the legacy path requires `--host`, `--bundle` or
  `DOTFILES_SYSTEM_OWNER=legacy`. It checks both the detected local hostname
  and the requested host against `infra/ansible/inventory/host_vars`, including
  case-folded and short DNS names: a bundle or alternate selection cannot
  bypass a managed local identity. This is a refusal check, not proof that an
  unlisted system is unmanaged. Unsupported platform, unknown bundle and
  Debian `--best-effort` also refuse before `scripts/lib/install-state.sh`
  creates state. Worker reported five passing offline mocks in
  `tests/shell/install-deps-admission-check.py`: CLI, ownership, managed local
  and selected names, invalid selection, and admitted fixture paths reaching
  only the mocked package boundary. No real package manager ran.
- Deleted `migrations/20260111_0002_fix-stow-conflicts-kitty-walker.sh` and
  `migrations/20260111_0004_remove-user-hicolor-override.sh`.
  `migrations/20260111_0001_fontconfig-path-and-stow-safe-theme.sh` now only
  prepares the current fontconfig directory, leaving the old path alone.
  `migrations/20260111_0003_remove-home-usr-symlink-from-sddm.sh` backs up and
  removes only a direct `~/usr` link to the exact existing SDDM payload and
  refuses an occupied backup path. The narrowed scripts keep their filenames
  and explicit legacy ownership checks. These source edits did not run a
  migration or change installed files, links or migration state.
- **User Stow preservation.** Deleted `scripts/lib/stow-helpers.sh`.
  `install.sh` sends base packages and admitted host overlays through
  `scripts/install/stow-user.pl`; `scripts/lib/fresh-mode.sh` and `--fresh`
  affect first-run flow, not conflict handling. The wrapper uses the GNU
  Stow 2.4.x planner with adoption and directory folding disabled, reads
  only the base checkout's `packages/.stowrc` ignore options, and refuses
  conflicts before applying that pass. It permits exact restow of links to
  live entries in selected packages (including unfolding an exact old link),
  not deletion or backup-and-replacement of personal files, arbitrary links
  or directories, or temporary rewrites of package symlinks. Base discovery
  still skips system-scoped packages, and `--no-dotfiles` skips both passes.
  These are per-pass checks, not whole-installer rollback or a managed-home
  takeover. `packages/README.md` documents the narrower recovery path.
- **Reported disposable evidence, not rerun here:** all six
  `NativeUserStow` cases in `tests/shell/legacy-user-stow-check.py` passed
  with real GNU Stow 2.4.1: clean then repeat, unfolding then repeating the
  exact dot-package link, refusal of a personal file despite `--adopt`,
  refusal through a personal symlink parent without changing its referent,
  refusal of another package's link despite `--override`, and refusal of a
  stale other-package link. These checks are separate from the 124 reported
  offline checks and do not establish existing-home cutover or native fleet
  readiness.
- **Root Stow and duplicate polkit rule.** Removed root dispatch from
  `install.sh` and deleted `scripts/install/stow-system.sh`,
  `packages/polkit/.package` and
  `packages/polkit/etc/polkit-1/rules.d/49-wheel-admin.rules`. The managed
  system rule remains in `infra/ansible/roles/base/tasks/configure.yml`.
  This did not remove an installed rule or alter the native polkit package,
  the separate user agent, the system-scoped SDDM payload or archived host
  payloads. Legacy polkit startup still needs resolution.
- **Legacy setup writers.** `scripts/install/setup.sh` no longer dispatches
  `scripts/install/setup/{pacman-tweaks,steam,user-services}.sh`; all three
  files were deleted. The Steam hook was a duplicate multilib writer, not
  a Steam uninstall; managed multilib remains in
  `infra/ansible/roles/base/tasks/pacman.yml`. The dispatcher limits
  `scripts/install/setup/samba-usershare.sh` to non-headless installs with
  explicit `DOTFILES_SYSTEM_OWNER=legacy`; direct calls without that owner
  return before creating install state. The selected managed Samba role
  and existing shares are not retired. Deleting `user-services.sh` removes
  the unpinned workspace-indicator latest-release installer and its fixed
  workspace-indicator/dynamic-monitors enable/start calls, not the selected
  package provider or compositor-owned monitor/workspace outcomes.
  Admitted generic `hosts/{desktop,headless}/setup.sh` hooks and legacy CI
  remain, as do incumbent state and qualification gates.

#### FireDragon Plymouth staging

- FireDragon declares `plymouth` in `infra/ansible/inventory/host_vars/firedragon/00-defaults.yml`.
  The package role maps it to the native Arch package in
  `scripts/install/deps.manifest.toml`. The `site.yml` import chain reaches
  `infra/ansible/playbooks/hot-path-tranche-1.yml`, whose post-task selects
  `infra/ansible/roles/base/tasks/plymouth.yml` after packages. The task
  requires Arch Hyprland and the resolved native package selection.
- The reported offline staging covers nine assets under
  `scripts/theme-manager/plymouth/dragon`; this checkpoint rechecked all nine
  are regular, nonempty files and did not run staging. The guarded destination
  is `/usr/local/share/dragonarchy-plymouth-stage`, outside Plymouth's active
  theme path. The role checks protected parents without following symlinks,
  requires a private root-owned stage with the exact owner marker if it
  already exists, and refuses changed or unsupported assets rather than
  replacing them. There is no active theme selection, kernel parameter or
  initramfs/boot hook change, and no boot activation was performed.
- **Historical boot and icon evidence (rows 6/9/12/15).** The pre-hard-cut
  installer removed its orphaned Plymouth setup writer and narrowed the
  remaining refresh and system hicolor writers to full legacy desktop runs.
  The three mocked cases in
  `tests/shell/legacy-desktop-assets-check.py` passed (full-install scope,
  managed or ambiguous markers, and direct-command admission). No active
  theme or system icon change ran. Retained boot and icon payloads are not
  retired.
- **Limine rebuild retry (rows 9/12/15, 2026-11-28).**
  `scripts/lib/bootloader.sh` requires one supported local Limine config
  under `/boot` or `/boot/limine`. It appends missing parameters only to
  explicit Linux entries, preserving other input and refusing conflicting
  or unsupported syntax. Before replacing the config it flushes a unique
  adjacent backup and records the selected path, filesystem identities and
  before/after hashes in `/boot/.dragonarchy-limine-rebuild-pending`. An
  exact unchanged pre-image permits a fresh append; an exact published image
  permits retry only when no further edit is needed. Missing or failed
  rebuild tools leave the receipt pending; success clears it only after
  rechecking the state. Changed or ambiguous state requires review, not
  restoration or adoption. The helper serializes its own writes, not
  independent writers. See
  [FireDragon's Limine reference](../../hosts/firedragon/docs/LIMINE_SETUP.md#what-the-shared-append-helper-can-edit).
  The worker's `tests/shell/limine-append-check.py` evidence covers mocked
  mkinitcpio/dracut, same-request retry and no-op, injected failures on
  either side of replacement, and refusal on receipt or config drift.
  These checks do not qualify actual initramfs output, the firmware-selected
  file, generated or checksum-enrolled configs, retries across remount or
  reboot, or Plymouth activation. No real `/boot` edit, initramfs rebuild
  or boot activation ran.

#### Row 13 successor transition and delivery

**Historical, non-operating evidence.** The pre-removal working tree explored
an explicit one-leaf successor exchange and retained review bundle. Those
experiments are not managed onboarding, update or recovery procedures.
The prototype bound readiness and forward/reverse intent to exact filesystem
evidence, recorded each exchange prefix, and changed the generation pointer
last. Its separate exchanges could expose mixed generations; quiescence was
an operator assertion, not mechanically established.

The owner evidence lives at `<source>.chezmoi-sync-target-ownership/`, not
in the original target transaction or the transport archive. It retains
`SUCCESSOR-INTENT.json`, readiness, `SUCCESSOR-FORWARD.json`,
`generation-successor-<intent-sha256>.json`, and, on rollback,
`SUCCESSOR-REVERSE.json` and `generation-restored-<intent-sha256>.json`.
After rollback, `HEAD.json` points to the restored generation; the prior
committed pointer stays at `SUCCESSOR-REVERSE-HEAD.json`. Neither result makes baseline
restore/release, ordinary sync/apply or a second successor available. Retain
all controls, original review inputs, images and exchanged names. The writer
reopens both names and compares parent, mount and inode/metadata evidence
against the pinned operands immediately before every pair or reverse HEAD
exchange. This does not make the name-based syscall safe against racing,
noncooperating writers.

**Delivery evidence:** The prototype review bundle carried an offline inventory
receipt, selected payload and reviewed import closure; ordinary remote sync
excluded the reviewed components. Bundle consistency was not authentication or
target authorization.

**Evidence:** The writer worker reported 38 initial pure/mocked checks. The
independent worker reported 29 pure/mocked checks after the pinned-operand
recheck fix, including refusal for a replaced inode, changed mount or last
name-stat mismatch in `tests/shell/chezmoi-successor-transition-check.py`.
These are overlapping runs, not 67 distinct tests. Separately, the delivery
pass ran `python3 -B scripts/lib/remote-sync.py --host HOST --review-bundle
DEST --review-inventory-json INVENTORY`, `create_archive` and `tar --extract
--same-permissions --no-same-owner` in verified private scratch for four
synthetic selections, including the three incumbent host names. All four
extracted copies passed v2 receipt verification,
`make_plan` with a mocked target tuple and absent synthetic home/source, and
the two wrappers' Bash `--help` paths for candidate, readiness, inspection
and the three writer commands. All four ordinary archives, built with mocked
inventory resolution, excluded reviewed components. This pass changed only
this ledger and the remote wrapper instructions in
[`infra/chezmoi/README.md`](../../infra/chezmoi/README.md). No successor,
adoption, recovery, publication or exchange executor ran, even in scratch.
No live, remote, crash or fleet result was established.

**Reader admission follow-up (2026-11-28):**
`infra/chezmoi/lib/target_exchange.py` now rejects each live-name transition
without `--readers-quiescent` before inventory or lock access.
`infra/chezmoi/README.md` documents the assertion and its scope. The `Dispatch`
test in `tests/shell/chezmoi-successor-transition-check.py` passed in verified
private scratch: all three transitions reject the missing flag with exit 2
and `the following arguments are required: --readers-quiescent`, and only
dispatch with it; fence inspection, planning and readiness still dispatch
without it. Inventory, lock and operation calls were mocked; no executor or
native qualification ran. The separate source/journal transition retains its
existing `--readers-writers-quiescent` requirement. This is historical prototype evidence, not a qualification requirement.

Row 5 offline syntax follow-up: `infra/ansible/roles/packages/tasks/native-cli-preflight.yml`
and `infra/ansible/roles/packages/tasks/yazi.yml` now use folded YAML scalars
for the existing package-owner and ELF-machine assertions; their expressions
are unchanged. With Ansible core 2.20.1 and the checkout's `ansible.cfg`, from
`infra/ansible`, `ansible-playbook -i inventory/hosts.yml playbooks/update.yml
--syntax-check` passed; the equivalent `playbooks/site.yml` check failed while
loading the shell task at `roles/asus_laptop/tasks/verify.yml:40` with an
unbalanced Jinja block or quotes error. Independent PyYAML loading and Jinja
parsing confirmed both edited expressions match their original text.
The subsequent fix in `infra/ansible/roles/asus_laptop/tasks/verify.yml`
replaces Bash array-length expansions, which Ansible parsed as Jinja comment
starts, with an explicit count of the same Mains entries. The one-supply guard,
diagnostic and online-state checks remain. With the same Ansible configuration
and version, both `ansible-playbook -i inventory/hosts.yml playbooks/site.yml
--syntax-check` and `ansible-playbook -i inventory/hosts.yml
playbooks/update.yml --syntax-check` passed from `infra/ansible`. An extracted
shell `bash -n` check and six private fixture cases passed: zero, one offline,
one online and multiple Mains supplies, plus invalid and missing online state.
Another worker was editing package upgrade paths during this work. The
later [source checkpoint](#four-host-source-checkpoint--2026-11-28)
rechecked both playbooks, not a final post-deletion revision. No host
operations ran. These offline checks do not
qualify real hardware, cutover or fleet acceptance; those remain open.

### Rows 4–8, 10, 13–15: combined offline checkpoint

Historical, non-operating evidence predating the hard cut.

On `main` at parent `89dfa194d0e2fe5371058d8a7f7f629a9063b7f8`, the
combined changes in this checkpoint comprise these exact paths:

* `.github/workflows/validate.yml`, `docs/architecture/managed-lifecycle.md`,
  `infra/ansible/playbooks/hot-path-tranche-1.yml`,
  `infra/ansible/roles/asus_laptop/tasks/verify.yml`,
  `infra/ansible/roles/packages/tasks/arch-native.yml`,
  `infra/ansible/roles/packages/tasks/arch-upgrade-admission.yml`,
  `infra/ansible/roles/packages/tasks/arch-upgrade.yml`,
  `infra/ansible/roles/packages/tasks/native-cli-preflight.yml`,
  `infra/ansible/roles/packages/tasks/upgrade.yml`, and
  `infra/ansible/roles/packages/tasks/yazi.yml`.
* `infra/chezmoi/README.md`, `infra/chezmoi/lib/review_bundle.py`,
  `infra/chezmoi/lib/source_render.py`, `infra/chezmoi/lib/sync_engine.py`,
  `infra/chezmoi/lib/sync_manifest.py`, `install.sh`,
  `packages/hyprland/.local/bin/dragon-desktop-session`,
  `scripts/hardware/power-saving-mode`, `scripts/lib/remote-sync.py`, and
  `scripts/theme-manager/cursors/cursor-menu`.
* `tests/docker/debian-headless/Dockerfile`,
  `tests/shell/battery-profile-check.py`, `tests/shell/checkout-acl-check.py`,
  `tests/shell/package-closure-check.py`, `tests/shell/power-menu.bats`,
  `tests/shell/public-update.bats`, `tests/shell/remote-sync-check.py`,
  `tests/shell/session-cursor-safety-check.py`, and `tests/shell/update.bats`.

The shared Arch upgrade admission is invoked before base package actions and
again by both native convergence and `--update`; it refuses pacman-only
upgrades when foreign packages exist without paru. Its checks are structural,
not evidence of live package behavior. Checkout POSIX ACLs may be stripped
only without widening owning-group access; unsupported xattrs and incumbent
personal source ACLs remain refused. Checkout writers must be trusted and
quiescent. Battery profile reconciliation now relinquishes completed receipts
on a known source transition without a cross-source restore; pending or
otherwise ambiguous writes remain blocked. This supersedes the earlier
[source-only description](../archive/managed-lifecycle-desktop-checkpoints-2026-11-24.md#power-monitors-and-window-shortcuts)
that retained every completed transition receipt.
Cursor initialization preserves existing preferences, and the retired
`--secrets-only` flag is rejected before installer state initialization.
The Docker change only makes a validation pipeline propagate failure; it does
not convert the legacy smoke driver into managed acceptance.

Worker-reported offline results, not rerun in this checkpoint: six checkout
ACL cases and 11 remote-sync cases passed as full suites before two subsequent
targeted refinements; two targeted cases passed after those refinements.
Eight isolated battery cases, eight package-closure cases, nine power-menu
cases, 15 selected public-update cases, eight target-binding cases and five
cursor/secrets/session cases passed. The preceding syntax follow-up records
the worker's YAML/ASUS findings and six shell fixtures. These are isolated,
mocked or structural checks, not live acceptance.

Fresh combined-snapshot checks: from `infra/ansible`, Ansible core 2.20.1
passed both `ansible-playbook -i inventory/hosts.yml playbooks/site.yml
--syntax-check` and the equivalent `playbooks/update.yml --syntax-check`.
The full tracked diff and nonignored untracked contents had matching
fingerprints before and after the checks. The job used a unique private
scratch TMPDIR after verifying the required ext4 mount and ownership; no
host, service, package, SSH, Docker, VM or download operation ran.
`git diff --check` passed before this ledger update.

**Blockers at that checkpoint:** desktop `stop` failed closed; session
progression and recovery remained unsolved. Debian smoke used the legacy
driver; Docker, VM and native qualification were not run. Guarded apply did
not then carry a source generation receipt. See the
[current gates](#open-gates-and-next-repository-actions) for what changed;
reviewed target authorization and incumbent fleet qualification remain open.

The next actions from that checkpoint are tracked in the
[current gates](#open-gates-and-next-repository-actions). The ACL and profile
transitions still need independent review and a full rerun after refinements.

## Current source checkpoint

### Desktop capabilities and ownership

Both Hyprland desktops select SDDM and the managed session; `microdragon`
does not select a desktop session. The desktop observations below describe
selected source, not installed behavior.

- **Session and retired fallback (rows 6–8, 12, 14–15).** Native Lua
  `autostart.lua` calls [`dragon-desktop-session`](../../packages/hyprland/.local/bin/dragon-desktop-session),
  which verifies its compositor owner before environment import and shared
  activation. [`session-core.manifest`](../../infra/chezmoi/manifests/session-core.manifest)
  installs [`dragon-session-outputs`](../../packages/hyprland/.local/bin/dragon-session-outputs)
  instead of delivering fixed monitor/workspace/desktop-restart units, the
  monitor power drop-in or fixed `hypridle.service`. The pidfd-bound
  `dragon-output-owner-*.service` anchors `dragon-output-{monitors,workspace,idle}-*.service`
  and the transient owners below. `dragon-desktop-session` no longer exposes
  a full `stop` command. The remaining shared services still lack a safe
  full-session teardown and recovery protocol.
  Quiet Orbit/Pleamar is the desktop surface and Hokum the sole notification
  server. The obsolete Waybar/SwayNC package selections,
  start/restart paths and SwayNC renderer are removed; excluded payloads and
  personal state are not automatically removed. Retain `wlogout`, status
  helpers, Elephant menus and icons while consumed. The old bundle
  provisioner, Debian VM driver and legacy Waybar restart callers were
  retired. Reconcile the stale installed-theme
   acceptance scenario in `tests/shell/remote-sync-check.py` without weakening
   recovery assertions. [Fallback and caller evidence](../archive/managed-lifecycle-desktop-checkpoints-2026-11-24.md#waybar-and-swaync-fallback-retirement).
- **Distributor audio (rows 3/8/10).**
  [`dragon-audio-session`](../../packages/hyprland/.local/bin/dragon-audio-session)
  requests only non-active distributor `pipewire.socket`, `pipewire-pulse.socket`
  and `wireplumber.service` with `--job-mode=fail`. It inspects the loaded
  vendor definitions, socket services and activation dependencies before
  dispatch: queued jobs, overrides, unreviewed pulls/conflicts and
  nonquiescent legacy/shutdown stop targets, unexpected stop propagation or
  legacy audio processes cause refusal without fallback. It does not stop,
  enable or take ownership of
  the units or write the old `owners` receipt. The cooperative check is not
  atomic with queueing and cannot establish sound or safe shared teardown.
  See `tests/shell/audio-lifecycle-check.py` for mocked request/refusal cases.
- **Launcher (rows 7/8/12/15).** Startup still requests fixed
  `elephant.service` then `walker.service`; its bounded, optional diagnostic
  runs after startup is recorded and cannot fence it. The
  [Elephant menu](../../packages/hyprland/.config/elephant/menus/dragon.toml)
  opens held Kitty for `dragon-cli launcher-check`; the
  [CLI](../../packages/theme-runtime/.local/bin/dragon-cli) terminal menu and
  [`walker-dragon`](../../scripts/walker/dragon/walker-dragon) expose the same
  diagnostic. `dragon-session-outputs launcher-check` checks pinned
  binaries, invocation and session, a providerless Elephant socket round
  trip and Walker's D-Bus owner PID, without opening Walker's toggle socket
  or restarting either unit. [`live.py`](../../scripts/theme-manager/lib/live.py)
  no longer requests Walker restart on theme publication; the code expects
  CSS to load on the next open, which is not proof of native theme refresh.
  Scope is the two managed desktops, the checksum-pinned Walker 2.17.2 /
  Elephant 2.22.1 pair and the 15 same-release plugins listed in
  [`vars/launcher.yml`](../../infra/ansible/roles/packages/vars/launcher.yml);
   this is not approval to add providers or reintroduce Copilot. The legacy
   `dragon-launcher-session` and `scripts/install/setup/user-services.sh`
   callers were removed. The exact pinned endpoint behavior and its coupling
   to the selected provider builds, pair recovery and native menu/plugin
    behavior remain open. The diagnostic is not evidence that the pair can
    recover.
- **Private launcher namespace reservation (rows 3/7/8/15).**
  <a id="private-launcher-namespace-reservation"></a>
  On 2026-11-28, the installed
  [`dragon-session-outputs`](../../packages/hyprland/.local/bin/dragon-session-outputs)
  private helper gained one exclusive descriptor-relative `mkdir` after exact
  terminal compositor, invocation, pidfd and cgroup proof. It verifies the
  private runtime anchor and the incumbent and new directory identities, then
  rechecks terminal evidence before yielding the fresh, empty `0700` directory
  and its context-owned descriptor. Collisions are not adopted or retried.
  Exit or refusal closes the helper's descriptors; a refusal after creation can
  leave a directory because the helper never removes a path. These checks do not
  fence a noncooperating same-UID process.
  The [controller](../../tests/shell/launcher-controller-pair-check.py) (22)
  and [collector](../../tests/shell/launcher-cgroup-evidence-check.py) (14)
  checks passed with mocked process and manager evidence and synthetic
  filesystems. The [prototype pair](../../tests/shell/launcher-private-pair-check.py)
  (8) and [public readiness](../../tests/shell/launcher-readiness-check.py) (9)
  checks also passed. The fixed units, selected providers and read-only
  `launcher-check` did not change; no caller, service action or recovery was
  enabled. The immutable private-pair artifact remains unapproved. Review its
  passive transport and provider coupling before any cutover, and separately
  authorize native desktop launcher and final-revision incumbent qualification.
- **Power, display and input (rows 7/8/10/15).** `firedragon` selects ASUS/battery
  policy, panel and keyboard effects. [`session-battery.manifest`](../../infra/chezmoi/manifests/session-battery.manifest)
  delivers `scripts/hardware/battery-monitor` as `~/.local/bin/battery-monitor`.
  Startup calls `battery-start`; declared `battery.enabled` gates the
  compositor-bound `dragon-output-battery-*.timer`/oneshot `.service` pair
  (one minute after activation, then 30 seconds after completion, with a
  ten-second accuracy setting). `battery-check` rechecks the compositor,
  policy and fixed-unit quiescence before running the retained helper.
  `battery-status` only reads the recorded pair and manager properties.
  The fixed `packages/hardware/.config/systemd/user/battery-monitor.{timer,service}`
  sources are deleted; incumbent timer/service names remain cutover checks.
  Status does not prove that the schedule ran or delivered a warning.
  `ubuntu-mobile-dev` selects PPD and brightness controls, not battery policy.
  `power-saving-mode` coordinates panel keys, monitor and manual policy
  writes with cooperative locking and pending intents; known source
  transitions relinquish completed profile receipts without cross-source
  restoration. Unknown and pending receipts stay blocked for review.
  `dynamic-monitors` separates brightness policy from display layout, defers
  unsafe mixed layouts and does not persist partial layouts over personal
  rules. Orbit reads status without mutating the journal; event and readback
  failures do not prove the effects are absent. Review native hardware,
  interrupted writes, warning delivery, notification feedback, personal
  overrides and hotplug/reload behavior before cutover.
  [Power and input progression](../archive/managed-lifecycle-desktop-checkpoints-2026-11-24.md#power-monitors-and-window-shortcuts)
  · [firedragon power policy](firedragon-power-policy.md).
- **Window shortcuts and media (rows 7/8/10).** Super+Q and Super+C request
  native close; Super+W is explicit force-kill. Keep Super+Shift+M for
  minimize and Super+Tab for next monitor. The owner moved session exit to
  Super+Ctrl+Alt+M, universal copy to Super+Ctrl+C and next grouped window to
  Super+Ctrl+Tab. `moonlight-media` refuses a failed focus query. Focused
  Moonlight uses the private SSH alias and does not fall back on alias/SSH
  failure. The local path caps volume using the loudest channel and reports
  through WOB. Qualify actual focus, audio, SSH and personal-binding behavior
  separately.
  `dragon-wob` forwards values to `dragon-session-outputs wob-show`; local
  media (`dragon-media-local`) and legacy `config/keybinds.conf` brightness
  use that wrapper. The controller feeds `/usr/bin/wob` through anonymous
  stdin in the anchor's cgroup, not a separate unit; personal `wob.ini`
  stays excluded. The fixed `dragon-wob.service` source and the legacy
  `/tmp` FIFO startup in `config/autostart.conf` and `restart-autostart`
   are gone. The owner reaps the exact child and budgets at most three
   replacements (1, 2 and 4 seconds backoff); unconfirmed exit or a failed
   relaunch stops the retry sequence. Input remains nonblocking and drops
   feedback when the renderer or pipe is unavailable. Native overlay and
   key/audio/brightness behavior remain unqualified.
  [Shortcut evidence](../archive/managed-lifecycle-desktop-checkpoints-2026-11-24.md#power-monitors-and-window-shortcuts)
  · [media evidence](../archive/managed-lifecycle-desktop-checkpoints-2026-11-24.md#media-keys-and-clipse).
- **Applets and platform polkit (rows 8/10/15).** `applets-start` requests
  separate `dragon-output-applet-{fcitx5,swayosd,network-applet,udiskie}-*.service`
  workers for Fcitx5, SwayOSD, `nm-applet --indicator` and Udiskie
  (`--tray --notify --automount`); core excludes the four deleted fixed
  `packages/hyprland/.config/systemd/user/dragon-*.service` counterparts.
  `polkit-start` uses `dragon-output-polkit-*.service`. The Arch and Debian
  manifests deliver platform `polkit-agent.conf` as `~/.config/dragon/polkit-agent`:
  literal MATE agent paths under `/usr/lib/mate-polkit/` and `/usr/libexec/`,
  respectively, not a fallback search. The worker checks its effective
  logind session before exec; known fixed/desktop/autostart incumbents are
   refused, not disabled. Core excludes the old fixed agent and drop-ins;
   the Hyprland fixed unit, hardware
   `graphical-session.target.wants/polkit-agent.service` link and the
   `dragon-launcher-session` / `restart-autostart` callers are removed from
   source, not from incumbent homes. Qualify applet registration,
   exit/failure and real prompts before cutover.
- **Wallpaper (rows 3/7/8/10/12/15).**
  [`theme-bg-apply`](../../scripts/theme-manager/theme-bg-apply) and
  [`live.py`](../../scripts/theme-manager/lib/live.py) pass the committed
  generation to [`wallpaper-apply`](../../scripts/theme-manager/wallpaper-apply).
  Managed startup can admit a new compositor-bound `swaybg` worker but
  never restarts an incumbent. Explicit refresh requires the compositor's
  recorded renderer, rechecks the invocation and executable, signals only
  that renderer via pidfd, and waits for exit and unit settlement before
  replacing it. Unconfirmed operations are not replayed. The broken legacy
  autostart and `restart-autostart` dispatch, the package link
  `packages/hyprland/.local/bin/theme-bg-apply` and its entry in
  `scripts/tools/bin-links.manifest` are gone. The managed manifest still
  delivers the working wrapper. Quiet Orbit Settings opens `dragon-cli`, whose
  Next background action uses `theme-bg-next` and the same live-theme engine;
  Restart display helpers is not a wallpaper restart.
  `scripts/install/deps.manifest.toml` requires native `swaybg` in Arch and
  Debian `hyprland_session`. Its only `swww` mapping is in Arch `pacman.hyprland_base`,
  not any declared profile. The package role resolves native tiers but has no
  separate swww provider or admission path. `auto` now selects only owned
  swaybg, regardless of swww binaries on `PATH`; explicit `swww` refuses
  before an owner request. `session-core.manifest` and `sync_manifest.py` no
  longer deliver the fixed `dragon-wallpaper.service` or standalone
  `wallpaper-run` launcher, and `wallpaper-apply` no longer offers `--legacy`.
  The controller still checks for unknown incumbent services/processes and
  refuses to adopt or disturb them. Personal `wallpaper.conf`, image selection,
  mode, color and saved swww settings are not replaced by the cut.
  **2026-11-28 offline:** Real inventory and package export retained native
  swaybg on `firedragon` (476 planned payload entries) and `ubuntu-mobile-dev`
  (469), and excluded desktop wallpaper on `microdragon` (58) and the separate
  `dev-vm` profile (244). Neither swww nor opencode-runtime was selected;
  a separate Arch exporter probe retained swww only in `hyprland_base`.
  `tests/shell/managed-wallpaper-check.py` passed 8 cases and
  `tests/shell/package-plan-export-check.py` passed 7; four focused mocked
  desktop/anchor cases passed. These are dirty-tree source plans, not native
  acceptance or authorized target changes.
  Next: qualify a supported swww client/daemon pair and a compositor-bound
  invocation with an exclusive endpoint; prove endpoint ownership and request
  routing at connect time, plus replacement and exit without touching another
  daemon. Neither a socket pathname nor a systemd MainPID establishes that
  binding. No native swww path is qualified on either desktop.
- **Theme and notification recovery (rows 7/8/12).** `theme-bootstrap` owns the
  Hokum KDL palette and its receipt; `hokum-prepare` preserves personal or
  legacy config rather than overwriting it. The provider's patched
  `themes::source` calls
  [`managed_theme::read`](../../infra/ansible/roles/packages/files/hokum/managed-theme.rs),
  which holds a shared `flock` on `current/.theme-bootstrap.lock` across the
  actual managed palette and receipt read. `theme-bootstrap` takes the
  exclusive lock on the same publication path. The Rust reader checks
  lock and file identities, rejects unresolved recovery and verifies the
  receipt digest; personal reads are not made under the publication lock.
  `packages/theme-runtime/.local/bin/theme-bootstrap`
   captures and rechecks the protected Hokum output/receipt and current
   selection identity across render and publication, including same-byte
   replacements, same-destination symlinks and no-write outputs. New
   publications do not overwrite an unexpectedly occupied path; ordinary
   rollback checks destination and backup identities, and interrupted or
   unconfirmed writes retain recovery evidence. See
    `tests/shell/theme-publication-identity-check.py`. The inotify recovery
    watcher subscribes before sampling, but watcher loss, alias and
    noncooperating-writer races are not qualified; this is not crash-atomic
    publication, rollback or live refresh. After successful theme bootstrap,
  startup requests `orbit-start` for `dragon-output-orbit-*.service`; core
  still delivers scene files and `dragon-orbit`, not the deleted fixed
  `dragon-quiet-orbit.service` or `dragon-orbit-session`. The worker validates
  the current scene and managed palette and uses a private `orbit.sock`;
  `bindings.lua` Super+O calls `dragon-orbit peek` against the recorded peer.
  Theme `live.py` calls `dragon-orbit reload`, which rechecks inputs and
  try-restarts only the recorded running unit; an absent or stopped scene
  is not started.

  [`session-notifications-hokum.manifest`](../../infra/chezmoi/manifests/session-notifications-hokum.manifest)
  still delivers fixed `dragon-hokum.service` and the
  `org.freedesktop.Notifications.service` activation entry. The entry has no
  direct launch fallback; the `Type=notify` unit runs `dragon-session-outputs
  hokum-run`, which admits the exact systemd invocation to a live
  compositor, runs `hokum-prepare`, and watches its registered child and
   notification bus owner. The explicit `dragon-desktop-session start`
   request for `dragon-hokum.service` comes only after `theme-bootstrap`
   succeeds; a successful start request is followed by `hokum-reload`.
   Refused publication skips both requests, as the two mock startup tests
   confirm. That gate applies to this explicit startup caller, not separate
   D-Bus activation or the `hokum-recover` command. Theme `live.py` (via
   `dragon-notifications reload`) also routes through `hokum-reload`. The
  [provider patch](../../infra/ansible/roles/packages/files/hokum/notification-center.patch)
  pins the admitted child and compositor and addresses the unique D-Bus
  owner for reload, without activation or retargeting. `dragon-desktop-session
  hokum-recover` verifies the live controller, requests start of that fixed
  activation unit and checks the admitted server; it neither resets history
  nor restarts another owner. Orbit consumes Hokum status and
  tracks requests; timeout, heartbeat or acknowledgement does not prove
  rendering, and a full Orbit restart loses in-flight request notices.
  Review and qualify the exact provider build, theme bootstrap/undo,
  failed publication and restart, config/history safety, and native
  presentation and outage recovery.
  [Theme contract](theme-manager-contract.md)
  · [Hokum and Orbit evidence](../archive/managed-lifecycle-desktop-checkpoints-2026-11-24.md#hokum-quiet-orbit-and-theme-recovery).
- **Clipboard (rows 3/7/8/10/15).** Core delivers
  [`packages/hyprland/.local/libexec/dragon/clipboard-session`](../../packages/hyprland/.local/libexec/dragon/clipboard-session)
  as `~/.local/bin/dragon-clipboard-session`. Startup calls `clipboard-start`;
  Lua `bindings.lua` sends the restart chord to `clipboard-restart`.
  `scripts/utilities/launch-clipse.sh` calls the managed wrapper's `--start`,
  which checks the recorded group rather than independently starting it.
  A single `dragon-output-clipboard-*.service` supervises the text and image
  `wl-paste` watchers and `wl-clip-persist`; restart verifies the recorded
   group and refuses incumbents or ambiguous state. The fixed
   `clipse-text.service`, `clipse-image.service` and `wl-clip-persist.service`
   sources were removed. The separate package-tree helper is not selected
   for managed delivery and is not a fallback. The selected Clipse 1.2.1 source provider
  (`dragonarchy-clipse-source-v3`) wires `clipboard-menu` and
  Super+Ctrl+Alt+C to confirmed `-dragon-clear`. It includes pinned entries,
  not Elephant or current clipboard, and removes images only with sufficient
  ownership evidence, including eligible generation-bound orphans. Unknown
  or shared references, ambiguous state and interrupted receipts must be
  preserved; older providers are not silently upgraded and do not share the
  protocol. Independently qualify the exact build, clear/partial and
  cross-history cases, and interruption recovery before quiescent cutover.
  [Clipse progression](../archive/managed-lifecycle-desktop-checkpoints-2026-11-24.md#media-keys-and-clipse).

### Package and target-ownership observations

- **Vendor keyring/GCR (rows 3/4/8/10, November 28).**
  `dragon-desktop-session` inspects the vendor sockets and services, their
  loaded activation/stop dependencies and socket incumbents before any
  `--job-mode=fail` start. It does not take ownership of those units or
  stop an incumbent. `packages/hyprland/.config/hypr/lua/environment.lua`
  defaults only an unset `SSH_AUTH_SOCK` to `$XDG_RUNTIME_DIR/gcr/ssh`,
  preserving inherited personal/forwarded values and explicitly empty
  values. The caller requests GCR only for the selected vendor endpoint
  and excludes `SSH_AUTH_SOCK` from its own systemd/D-Bus imports; the
  vendor socket's own manager-environment hook is separate. The
  [package contract](../../infra/ansible/roles/packages/README.md#desktop-keyring-and-ssh-agent)
  records the official Arch Extra `gcr-4` file list and Debian-family `gcr4`
   selection with `gnome-keyring` on both desktops. The removed `packages/.stowrc`
   had excluded `.config/systemd/user/sockets.target.wants/gcr-ssh-agent.socket`;
   source retirement does not remove an existing enablement link.
  The reported offline batch above is not a new run of
  `tests/shell/session-auth-check.py`. Those mocked guard cases are not
  native socket activation, PAM unlock, Secret Service or Git
  credential-routing evidence.

- **Guarded apply source receipt (rows 1/6/13/15, November 28).**
  [`install`](../../install) captures the local `chezmoi-sync
  --print-apply-generation` stdout and passes it as `--source-generation`;
  the normal frozen [`remote-sync.py`](../../scripts/lib/remote-sync.py)
  play registers the same remote stdout and passes it to the remote guard.
  Both run identity preflight before reconciliation.
  [`sync_engine.py`](../../infra/chezmoi/lib/sync_engine.py) emits a
  `v1:<sha256>` receipt only for the just-reconciled completed source under
  lock, covering source path, desktop/Zoom selection, lock and v2 journal
  identities, journal bytes and the full tree including retained entries.
  [`guarded_apply.py`](../../infra/chezmoi/lib/guarded_apply.py) requires the
  receipt, reacquires the source lock, rechecks the user/home/source tuple,
   absence of foreign markers, completed topology and exact receipt, and
  retains withdrawn-mapping checks before apply and post-actions. This
  closes the ordinary split-lock **source** handoff, not target-path
  approval, existing-home takeover, protection against noncooperating
  writers, or transactional post-apply recovery. Separate authorization
  is still required before apply or cutover.

The following detailed checkpoints record source observations from earlier
revisions and dirty checkouts. Reinspect the implementation and evidence before
reusing a finding. They are non-operating evidence, not procedures or prerequisites.

* **Row 4 Git provider, source implementation only:** `scripts/install/deps.manifest.toml`,
  `infra/ansible/roles/packages/{vars/git-libsecret.yml,tasks/git-libsecret-preflight.yml,tasks/git-libsecret.yml,tasks/install.yml,tasks/upgrade.yml,files/git-libsecret-package-check.py}`
  and `infra/ansible/playbooks/hot-path-tranche-{1,2,5}.yml` implement a
  local `dragonarchy-git-libsecret` dpkg package at version `2.53.0-1`,
  built from the existing checksum-pinned upstream Git source. `dpkg-dev`
  supplies dependency calculation from the built ELF and installed library
  metadata; the package has the host dpkg architecture, upstream license,
  dpkg checksums and no `Replaces` or forced overwrite. A fresh path requires
  absent helper, package identity, provenance, staging, old anchor and marker;
  a repeat requires fully installed, error-free `install` or `hold` dpkg
  selection, exact version and architecture, package ownership and integrity,
  and separate root-protected controller provenance. The selection is not
  changed. Unknown, damaged or interrupted state, including the earlier
  hard-link provider, is preserved for review, not adopted or repaired.
  The superseded untracked `files/git-libsecret-publisher.py` source was removed
  after a repository reference search found no active callers; this does not
  remove or migrate any target-host provider.
  The blanket repeat/upgrade refusals were removed; normal upgrades require a
  verified enrolled provider. Rechecks bracket base and native package
  actions and follow optional provider package actions.
  `tasks/upgrade.yml` now calls `files/git-libsecret-apt-upgrade.py` for the
  selected enrolled provider: the actual `apt-get upgrade -y --no-remove`
  resolver receives its installed `dragonarchy-git-libsecret=2.53.0-1` version
  and `APT::Get::Only-Upgrade=true`, avoiding an auto/manual selection change.
  An additional transaction-local `DPkg::Pre-Install-Pkgs` version 2 hook
  rejects any action on that package, including same-version reinstalls and
  cross-architecture actions, before dpkg; malformed or unsupported hook
  input fails closed. The hook is attached to the actual transaction, not a
  preceding simulation. The existing package hold is not changed. The
  temporary Ansible-transferred script and command-line apt settings add no
  persistent preference; an interrupted transfer/upgrade does not require
  deletion of a persistent policy, and an unavailable hook aborts apt. The
  installed-native-CLI admission now uses a scoped list rather than replacing
  the selected apt plan. `playbooks/update.yml` is the managed upgrade caller;
  at this checkpoint the separate user shell alias `aptu` in
  `packages/zsh/.config/zsh/profile.zsh` still invoked plain `apt upgrade`.
  The later interactive caller (row 5) supersedes that observation. Other
  personal apt commands and unattended upgrades are outside this transaction-local
  boundary. The existing trusted-administrator, serialized
  package-operation and non-hostile maintainer-script assumptions remain.
  Apt configuration, solver and hook behavior, including explicit-version
  handling on supported distributions, requires independent qualification;
  a hook refusal may block the whole upgrade rather than silently skip it.
  Source evidence: Debian apt 2.6.1 `apt-private/private-upgrade.cc`,
  `apt-private/private-install.cc`, `apt-pkg/upgrade.cc` and
  `apt-pkg/deb/dpkgpm.cc`, and the upstream `doc/apt.conf.5.xml`: the command
  applies explicit versions before resolution; the pre-install hook receives
  actions and failure aborts before dpkg. Local Ansible script action source
  transfers an executable and removes its temporary path in `finally`.
  Source/Git reads only (`git status --short`, `git diff`, `cat`, `sed`,
  `rg`) and official upstream source reads; no tests, builds, lint, syntax
  checks, fixtures, probes, apt simulations, package/Ansible execution or
  live operations were run. Next independently review and qualify the
  transaction, address the unprotected `aptu`/other package callers without
  overriding user policy, and separately authorize native acceptance.
  GitHub/Gist helper precedence and the canonical helper path are unchanged;
  a binary does not establish an unlocked user Secret Service or working auth.
  **The following was the pre-install-guard checkpoint, superseded in part
  by the selected-caller implementation below:**
  `site.yml` imports tranches in order: foundation, tranche 1 base then
  packages, SDDM, Hyprland, fingerprint/GPU roles, TLP/resolved/AIO, site
  services and edge cases. `base/tasks/configure.yml` can install UFW before
  `packages/tasks/install.yml` installs the resolved native apt list. Both
  use unguarded package-module transactions on repeat runs. The Vivaldi deb
  in `packages/tasks/vivaldi.yml` may install apt dependencies after Git
  enrollment; SDDM and TLP legacy package overrides in their `install.yml`
  files are empty by default but can be selected. These paths are unprotected
  before dpkg, even though later provider checks can detect changed ownership.
  A selected dependency requiring a higher version of the same package name
  can replace an unheld enrolled provider and run its maintainer scripts
  before that postcheck. Managed provisioning is **not operationally ready**.
  The initial helper deb in `git-libsecret.yml` is different: the fresh-build
  check requires the provider to be absent and the selected locally built deb
  must be allowed to enroll it. All three active Debian hosts select core;
  Arch has a different provider. A direct
  `aptu`, unattended apt, and arbitrary personal package operations remain
  outside the managed upgrade guard.

  The locally installed Ansible 2.20.1 `modules/apt.py` uses python-apt to
  decide `state: present`, invokes apt-get for repository installs and
  missing local-deb dependencies, then invokes dpkg directly for a local
  deb; it can also bootstrap python3-apt. The repository declares minimum
  Ansible versions rather than pinning this implementation. A PATH wrapper
  around that one local module implementation therefore does not prove that
  every supported module version sends its actual apt transaction through
  the guard. Replacing the module with unconditional apt-get also changes
  selected-package and local-deb semantics. Neither shortcut was retained.
  These distinctions must be retained in a supported replacement.

  `files/git-libsecret-apt-upgrade.py` now queries apt configuration with
  `apt-config` using `apt-get` as argv[0], so apt's binary-specific
  configuration scope is applied, and refuses inherited Simulate,
  Download-Only and Print-URIs rather than reporting a no-action upgrade as
  complete. This is a separate configuration read before exec, not an atomic
  guarantee against concurrent administrative configuration edits; serialized
  configuration and package operations are required. Upstream apt 2.6.1
  `apt-private/private-cmndline.cc`, `cmdline/apt-config.cc`, and
  `apt-pkg/contrib/configuration.cc` describe argv[0] scope selection and
  boolean query handling. Source/Git and official upstream source reads only;
  no tests, builds, lint, syntax checks, fixtures, probes, apt simulation or
  execution, Ansible/package execution, live operations or credentials were
  used. The no-action change and all provisioning callers still require
  independent source review and separately authorized native qualification.
  **Provisioning guard removed, source only:** the attempted
  `tasks/git-libsecret-guarded-apt.yml` overlay and its branches in
  `base/tasks/configure.yml`, `packages/tasks/{install,git-libsecret,vivaldi}.yml`
  and `{sddm,tlp}/tasks/install.yml` were removed because admission required
  ansible-core 2.20.1 and an absent or literally empty system apt
  configuration; it was not a parity solution. The overlay-only admission
  function was removed from `files/git-libsecret-apt-upgrade.py`; its existing
  actual upgrade hook and no-action checks remain. Existing package-tier,
  fresh-build and enrolled-provider assertions were not weakened or removed.
  That restored the immediately preceding apt/package calls, **not provider
  safety**; at that checkpoint there was no provisioning transaction hook.

  Debian's official `apt.conf(5)` says `APT_CONFIG` is read before fragments
  and the main configuration, and `#clear` can erase a hook; the command-line
  `-o` is applied later. Ansible's apt module does not expose a general
  transaction-level apt option in its public parameters. The inspected
  2.16 and 2.20.1 module sources resolve `state: present` and local-deb
  dependencies through python-apt and apt-get, then install a selected deb
  directly with dpkg; replacing this with a plain apt-get command or relying
  on an earlier simulation does not establish equivalent behavior. No safe
  general transaction-bound provisioning solution preserving existing apt
  configuration and supported module semantics was established in that pass.
  Source/Git and official upstream reads only; no tests,
  builds, lint, syntax checks, fixtures, probes, apt simulations or execution,
  package/Ansible execution, credentials or live operations were run.

  **Selected provisioning transactions, source implementation only:**
  `infra/ansible/roles/packages/files/git-libsecret-apt-upgrade.py` additionally
  implements bounded concrete-name `state: present` installation;
  `base/tasks/configure.yml` uses it for Debian UFW and
  `packages/tasks/install.yml` uses it for the resolved native apt list
  when the selected helper was verified enrolled. The existing package
  modules remain for fresh/unselected cases and check mode. APT's real
  `apt-get install` receives a unique command-line pre-install hook after
  normal configuration, aborting on any action on the helper. The earlier
  Python-selected explicit versions were removed: missing names go to the
  actual apt-get resolver without versions, so its binary-specific default
  release and configured preferences choose candidates. Its command-line
  `APT::Cmd::Pattern-Only=true` prevents implicit regex fallback; accepted
  names cannot contain wildcard syntax or end in apt's `+`/`-` modifiers.
  Python-apt inspects installed state, not candidate versions. For a virtual
  name it selects the sole fully installed provider whose installed version
  actually provides that name; multiple installed providers fail rather than
  being guessed. After installation every selected name is rechecked and
  only concrete installed owners are passed to `apt-mark manual`; a changed
  incumbent provider or a helper selected as provider fails. The guard compares
  relevant apt-get, apt-mark and Python package state/index views, and refuses
  divergent views or binary-specific architecture-list overrides it cannot
  safely reproduce. This is not a general proof that every configuration
  option or Python/apt version has equivalent behavior.

  `apt-mark showauto` before and after the actual action contributes to the
  changed result even when nothing needed installing. The apt-get
  simulate/download-only/print-URIs settings are checked before *any* install
  or manual mark, including no-install runs; apt-mark's separate simulation
  setting is also refused. These configuration reads are separate from the
  action and require serialized administrative changes. A subsequent mark or
  verification failure can occur after an install and is not a rollback.
  The guard retains default dpkg conffile options and uses `--no-remove` only
  for the resolved list, as before. The resolved list still refreshes the cache
  using the apt module; a system python-apt import is required before that
  refresh to prevent its automatic, unguarded dependency bootstrap. UFW also
  requires system python-apt. This is a narrower contract than the module:
  non-concrete package selectors, apt modifier suffixes, and an explicitly
  selected helper are refused; missing system python-apt is not automatically installed. Check
  mode uses the original module, not the hook; a simulation is not a guard
  against a later real transaction. Existing verification and hold selections
  are not changed. The no-action setting check is a separate config read;
  the hook examines the actual resolver's action stream. Ansible role
  invocation outside the normal preflight sequence, unknown python-apt
  behavior, and differences in cache, lock retry, failure, virtual package,
  auto/manual marking and check-mode behavior need independent review and
  native qualification; equivalence to all supported Ansible versions is not
  established.

  **Open at this checkpoint:** fresh UFW/native actions and the initial local Git
  deb use the original module; the latter's direct dpkg action must enroll
  the locally built helper, but its prior apt dependency transaction is not
  guarded. The fresh-build incumbent absence check remains in place.
  Vivaldi's local deb may invoke an unguarded apt dependency transaction
  after enrollment before direct dpkg. The optional SDDM/TLP override checkpoint
  is superseded by the bounded implementation below. Postchecks cannot undo
  maintainer scripts or package replacement. Personal `aptu`, unattended
  upgrades and other out-of-band callers remain unprotected. The design assumes a trusted administrator,
  serialized configuration and package changes, and nonhostile other
  maintainer scripts; it does not defend against hostile root, existing hooks
  or package scripts modifying the helper. Supported distribution behavior,
  caller semantics, clean install/repeat, failures and native qualification
  remain open, and managed provisioning is not operationally certified.
  Source and Git reads plus official apt 2.6.1 and Ansible 2.16.14 /
  2.17.14 source/documentation reads, and local python-apt source reads only.
  Apt 2.0.10 and 2.6.1 `apt-pkg/cacheset.cc` show the exact-name-first
  lookup and `Pattern-Only` regex restriction, `private-install.cc` applies
  the candidate in the actual resolver, and `apt-mark.cc` describes manual
  marking and its separate simulation flag. No tests, builds, lint, syntax
  checks, fixtures, probes, apt simulation/execution, package or Ansible
  execution, services, network operations on targets, SSH/VM, apply/cutover/
  recovery, credential reads, staging, commits or pushes were run. Next
  independently review the bounded caller semantics and close the local-deb
  dependency transaction before native qualification.

  **Optional Debian overrides, source implementation only:**
  `infra/ansible/roles/{sddm,tlp}/tasks/install.yml` route nonempty Debian
  overrides through `infra/ansible/roles/packages/tasks/git-libsecret-optional-apt.yml`;
  non-Debian overrides still use the original package module. Before a real
  Debian action, that task file revalidates and resolves the canonical package
  plan, admits its required tiers, and invokes `git-libsecret-preflight.yml`
  for a selected Git helper,
  rather than trusting a previous play's readiness fact. This covers direct
  role invocation only when the normal package inventory, controller manifest
  exporter, role defaults and gathered facts are available; missing or invalid
  selection fails rather than authorizing an unguarded selected transaction.
  It also means direct callers must meet the package-role selection contract.
  `packages/defaults/main.yml` resolves the controller repository relative to
  the packages role when it has a role context, rather than assuming the
  caller's playbook directory; the existing playbook-relative fallback remains
  for `update.yml`, which imports `upgrade.yml` as tasks outside a role.
  The normal tranche 2/5 playbooks retain their existing postchecks. The task
  file reinspects and asserts enrollment after its own guarded transaction,
  including on direct invocation, but that is detection, not rollback.

  With a selected, verified enrolled provider, the shared file invokes the
  existing `files/git-libsecret-apt-upgrade.py --install allow-remove` on the
  actual apt-get transaction, with noninteractive apt environment and no cache
  refresh. The transaction-local hook rejects actions on the helper before dpkg;
  no broad apt configuration is installed. `allow-remove` preserves the
  optional package module's lack of `fail_on_autoremove`, unlike the resolved
  native plan. The helper rejects unsupported selectors/configuration, requires
  system python-apt without an unguarded bootstrap, inspects installed concrete
  owners and manual marking, and reports changed or failure; the caller also
  requires exactly one changed-result marker. As with the existing bounded
  callers, package and apt-mark changes before a later failure are not rolled
  back. Its apt configuration, solver, hook and state semantics remain subject
  to the existing serialized-administrator assumptions and qualification gaps.
  A selected provider reported ABSENT now fails before the optional action:
  otherwise the original module could install or replace that package as a
  dependency before a postcheck. The actual inspection fails on unknown,
  damaged or interrupted ownership; it does not report those cases as ABSENT.
  Enroll a fresh selected provider through the packages role first. An
  unselected provider still uses the original package module without a hook,
  including its possible python-apt bootstrap; an installed but unselected
  helper is not protected by this path. In check mode the original
  package-module path remains (the SDDM role's main entry already skips
  installation in check mode);
  check mode and prior simulations are not transaction protection. TLP's
  manifest group and default platform mapping remain Arch-only; the guarded
  Debian code does not establish or select a supported Debian TLP provider.
  Postchecks are conditioned on this invocation's selected real path, not a
  potentially skipped or stale registered script result. Real selection no
  longer defaults a missing plan to an empty list. This assumes the normal task
  sequence; manually starting after or selectively skipping admission tasks
  does not establish a guard. The original and guarded package actions inherit
  caller privilege escalation; inspection explicitly becomes root. Guarded
  execution requires `/usr/bin/python3` with python-apt and does not bootstrap
  it. At this checkpoint Vivaldi, fresh UFW/native package actions, fresh Git
  deb dependencies, `aptu`, unattended upgrades and other out-of-band callers
  were outside the guard; see the later selected-caller checkpoints below.
  Source and Git reads only, including
  `git status --short`, `git branch --show-current`, `git rev-parse HEAD` and
  source file inspection; no tests, builds, lint, syntax checks, fixtures,
  probes, patch application, downloads, apt simulations or package/Ansible
  commands, live operations or staging were run. The follow-through review
  likewise used only source/Git reads, including the installed Ansible
  variable-manager, script-action and apt-module source; no commands from those
  prohibited categories were run. Next independently review these caller/role
  semantics, close the Vivaldi local-deb gap and separately
  authorize native qualification; managed provisioning is not certified.
  **Vivaldi after selected Git enrollment, bounded source implementation:**
  `infra/ansible/roles/packages/tasks/vivaldi.yml` now reinspects and requires
  the selected helper before a real first Vivaldi install, requires system
  python-apt before the separate apt-module cache refresh, and calls
  `files/git-libsecret-apt-upgrade.py --install-vivaldi`. The earlier statements
  that this selected enrolled Vivaldi path is unguarded are superseded. The
  original local-deb module remains for an unselected helper and check mode;
  the existing role sequence still enrolls the selected fresh Git provider
  first. The helper's own fresh deb dependency installation is not protected.
  After the guarded operation the role reinspects the helper; this postcheck is
  detection, not rollback. The browser receipt is written only after success.

  The bounded implementation checks the preflight's same deb checksum and
  native name, version and architecture, requires fresh browser package state,
  the inspected host dpkg status view, selected compatible apt state views,
  and no redirected dpkg executable/chroot. It admits only inherited dpkg
  conffile-selection flags and rejects other options rather than assuming they
  cannot redirect state. This can reject legitimate configuration. It passes that
  deb to the actual `apt-get install` resolver with `--no-remove`, the module's
  default conffile options and lock timeout. Its unique command-line version 2
  hook rejects any helper action and checks each Vivaldi unpack action in its
  actual action stream for first-install version fields, the pinned SHA-256 and
  the protected original archive's inode. A hook round without that unpack is
  allowed: apt may run more than one package-manager round. A single hook
  stream can also precede multiple dpkg invocations, including Pre-Depends
  ordering; a dpkg invocation does not itself imply another hook round. The
  cross-round witness described below records a fully checked
  unpack stream; the separate final installed-version check remains detection,
  not proof of the action stream. No dependency names are
  extracted or flattened: apt resolves the
  deb's alternatives, version constraints and virtual packages itself. A
  successful result additionally requires fully installed Vivaldi at the pinned
  version and emits exactly one Ansible changed marker. The apt module's cache
  refresh is still a separate task; its changed result may be reported separately.

  This is a **narrow replacement, not local-deb module equivalence**. The
  inspected Ansible 2.20.1 module uses `DebPackage.check()` and its selected
  missing names, apt-get for those dependencies and then direct dpkg; 2.17.14
  uses a similar split but differs in dependency auto-marking. The guarded
  command instead lets apt resolve the whole local deb and mark its resulting
  dependencies. Its ordering, alternative selection, failures, auto/manual
  marks and package side effects can differ, as can behavior across supported
  versions. To avoid adding browser recommendations that the module's default
  local-deb path does not explicitly install, a deb with a nonempty Recommends
  field is refused rather than silently changing that behavior; whether the
  pinned artifact meets this admission was not probed. Apt configuration and
  recommendations for dependency packages remain in effect. A later failure
  can leave earlier completed rounds or package scripts in place, including
  when the separate cache refresh succeeded before the guarded command. An interrupted or existing
  browser state is preserved, not repaired or downgraded. The check-mode and
  unselected paths remain the original unguarded module behavior. Do not infer
  protection for personal apt, unattended upgrades, initial helper enrollment,
  or arbitrary package callers. Serialized trusted administration and
  nonhostile dpkg configuration/hooks and maintainer scripts remain assumptions;
  this is not a defense against indirect file replacement or hostile root.

  Independent source review: the installed official apt.conf(5) specifies that
  version 2 uses unqualified names, old version, direction, new version and
  action; `- < VERSION` is first installation. Unrecognized action tokens now
  fail closed. The fresh deb preflight now preserves an existing unknown,
  symlinked, hardlinked or writable bootstrap, and a symlinked or writable cache
  directory rather than allowing `get_url` or directory normalization to replace
  it. An existing matching protected artifact/directory is left unchanged; the
  command also checks the original artifact with `O_NOFOLLOW`, fstat and SHA-256.
  These checks are not atomic with later apt/dpkg opens: serialized trusted
  administration remains required. The artifact's actual metadata, including
  Recommends and Pre-Depends, was not established in this review. Existing
  python-apt caches are reopened after apt and their state paths are compared,
  but complete binary-specific configuration equivalence and supported-version
  freshness remain unqualified. Apt can mark the browser/dependencies differently
  from the module's separate apt dependency install and direct dpkg install; no
  additional mark adjustment is claimed. The selected provider preflight occurs
  after its earlier enrollment, while the original fresh helper dependency path,
  unselected path and check mode are not guarded. The existing `update.bats`
  structure assertion concerns the separate upgrade caller, not this Vivaldi
  flow; no assertion was modified. No target qualification is implied.

  **Cross-round action witness, source only:**
  `infra/ansible/roles/packages/files/git-libsecret-apt-upgrade.py` now creates
  an anonymous root-owned memfd for each admitted Vivaldi invocation. Its open
  descriptor and device/inode identity are passed to that apt process, and a
  unique command-line `APT::Keep-Fds` entry keeps the descriptor for its hook;
  no persistent hook or named receipt is created. Each hook round requires the
  same anonymous descriptor identity, validates the whole version-2 stream and
  refuses any Git-helper action. An unpack of Vivaldi must have first-install
  fields and both the original protected no-follow deb and apt's unpack path
  must hash to the pin and identify the same inode. Only after the entire stream
  passes does the hook write its single witness byte. The parent requires that
  byte from its still-open original descriptor after successful apt completion,
  then checks the installed version. A missing descriptor, absent witness,
  duplicate unpack witness or unexpected identity fails closed; earlier rounds
  without the browser unpack remain allowed. The byte is not a package
  ownership receipt and is not emitted; the invocation-specific anonymous
  file identity and inherited descriptor, not a reused pathname or matching
  bytes alone, scope it.

  In the reviewed apt 2.6.1 source, `APT::Keep-Fds` is merged into child
  descriptor sets, including the hook's, not just the hook. Thus this evidence relies on the existing trusted-root and
  nonhostile apt hooks, dpkg configuration and maintainer-script assumptions;
  it is not authentication against a privileged or deliberately interfering
  child. A separate transaction cannot satisfy it merely by leaving a file or
  producing the same byte. The archive and state reads are still separate from
  later dpkg opens and require serialized administration. Supported apt
  implementations' fd preservation, hook delivery, repeated dpkg rounds,
  anonymous-file availability and the equality of apt's selected file inode
  with the original need independent qualification. A legitimate copied archive
  or unavailable descriptor fails instead of weakening that binding. Apt failure
  or missing witness may occur after dependencies, browser scripts or the
  earlier cache refresh have changed the system; the command reports this and
  does not write the Vivaldi receipt. Preserve any resulting installed or
  interrupted state for review, not automatic cleanup or recovery.

  **Independent descriptor and receipt follow-through, source only:** apt 2.6.1
  `configuration.cc` accepts a named child under `APT::Keep-Fds`, and
  `fileutl.cc` reads each child value and retains that descriptor across its
  `ExecFork` sanitization. `dpkgpm.cc` takes the hook command's first word as
  the options key, runs the full command through `/bin/sh -c`, sends version 2
  actions on the requested descriptor and waits for the hook before proceeding.
  Its `Go()` expands pending actions and runs the hook once before its dpkg
  calls; `private-install.cc` can repeat `DoInstall()` on incomplete media
  rounds. This is source evidence for that apt version, not qualification of
  descriptor inheritance, hook delivery or round behavior on supported targets.
  `pass_fds` passes the memfd to apt; the hook requires its root-owned anonymous
  inode and records a byte only after the whole action stream is accepted. Both
  hook modes share the Git-package rejection. The descriptor can also reach
  other children and may outlive the apt parent if a child retains it; it is
  not a security boundary against trusted-root child interference.

  `tasks/vivaldi-preflight.yml` now refuses a protected receipt when the browser
  is absent, rather than using it to skip first-enrollment vendor checks; it also
  preserves an unsafe or symlinked receipt directory and writable receipt.
  `tasks/vivaldi.yml` reinspects the directory and receipt after package actions,
  does not normalize an existing directory or receipt, and queries the host dpkg
  administrative directory for fully installed amd64 browser state before
  creating a new receipt. Check mode only predicts these writes and remains
  unguarded. These checks remain non-atomic and do not prove vendor scripts or
  other trusted package actions cannot replace files. No cleanup or rollback is
  attempted after a failure.

  This follow-through used only source and Git reads, including installed
  `apt.conf(5)`, apt's example `APT::Keep-Fds` configuration, Python
  subprocess source and the current role/preflight; no test, build, lint,
  syntax check, fixture, probe, download, network or package/Ansible execution,
  live operation, staging or commit ran. No target qualification is implied.

  Source/Git reads and read-only official apt 2.6.1 and Ansible 2.17.14 source,
  plus installed Ansible and python-apt interface source/metadata, only; no
  tests, builds, lint, syntax checks, fixtures, probes, patch application,
  downloads, apt simulations, package or Ansible commands, live operations,
  credentials, staging, commits or pushes. No target qualification is implied.
  Next establish the exact deb metadata and independently review and qualify the
  cross-round descriptor binding, configured dpkg state, marks, partial failures and supported versions, then
  separately authorize isolated and native qualification; managed provisioning
  remains uncertified.

  **Fresh Git local deb, deliberately restricted source correction:**
  `infra/ansible/roles/packages/tasks/git-libsecret.yml` replaces the fresh
  `ansible.builtin.apt` local-deb call with
  `infra/ansible/roles/packages/files/git-libsecret-apt-upgrade.py
  --install-helper`. This supersedes the earlier statements that this
  particular local-deb dependency transaction still uses the unguarded module.
  The existing fresh-build ownership/absence recheck remains immediately
  before the command. The command requires system python-apt without module
  bootstrap, host dpkg/apt state and bounded apt and dpkg configuration,
  checks the built archive's native identity, dependencies and expected member
  names, and rejects replacement/conflict/provides and recommendation metadata.
  It binds the protected workspace archive's SHA-256 and device/inode to the
  actual `apt-get install` action, with `--no-remove`, default conffile flags,
  a transaction-local version-2 hook and the existing anonymous cross-round
  witness pattern. Only a first unpack of that exact helper and its own
  configuration are admitted. The hook rejects **every other package action**
  before that hook round's dpkg calls, rather than guessing whether another
  deb claims or replaces the canonical helper. It checks real actions, not an
  earlier simulation. Final installed version, canonical file ownership,
  metadata and dpkg verification are checked before writing provenance;
  the normal enrolled-provider check remains after provenance.

  This is a safe **subset, not full dependency installation**: when apt needs
  to install, upgrade, remove or configure any other package, including a
  required alternative, the transaction fails rather than dropping the
  dependency or installing it unguarded. Apt may fail earlier during resolution
  or acquisition. More generally a safe combined resolver must inspect and
  bind every other actual unpack archive and its path ownership across rounds
  before broadening this restriction. Existing fully satisfied dependencies
  are still resolved by apt, not flattened into names. This materially narrows
  module behavior: apt selects and marks the local deb and dependencies as a
  combined transaction, while inspected Ansible 2.17.14/2.20.1 uses
  `DebPackage.check`, an apt dependency transaction and direct dpkg; versions,
  alternative selection, marks, ordering and failures may differ. No claim of
  equivalence or successful fresh installation is made. The current dpkg
  admission allows only comment/blank lines, `no-debsig` and the conventional
  dpkg log directive in its system and HOME configuration: legitimate other
  settings, including the locally observed needrestart status logger, fail
  closed. This restriction is not applied to repeat, upgrade or Vivaldi paths.

  A failed or interrupted command can leave the build workspace and, if an
  earlier apt round or dpkg action completed, an installed or interrupted helper,
  scripts, triggers or package state without provenance. A later provenance or
  cleanup failure can also leave partial state. There is no rollback, automatic
  removal or adoption; preserve and review it. Apt's pre-invoke hooks run before
  the pre-install hook, and dpkg triggers or trusted scripts can have effects
  outside the listed package actions. The design assumes serialized trusted
  administration, stable configuration and nonhostile hooks/scripts; digest,
  inode, preflight and later dpkg opens are not atomic. Repeat/upgrade and
  selected Vivaldi retain their existing bounded guards; fresh UFW/native
  actions before enrollment, unselected/check-mode module paths, personal apt
  and unattended upgrades remain unguarded. Arch remains on its separate path.
  Supported apt hook and descriptor behavior, archive membership conventions,
  package marks, incomplete-round behavior and all fleet/native acceptance
  remain unqualified.

  Source/Git inspection only (`git status --short`, `git rev-parse --short HEAD`,
  `cat`, `sed`, `rg`, `ls`), installed Ansible/python-apt/dpkg configuration
  source and read-only official apt 2.6.1, dpkg 1.22.22 and Ansible 2.17.14
  source reads. No tests, builds, lint, syntax checks, fixtures, probes, patch
  application to upstream sources, downloads, apt simulations or execution,
  package/Ansible execution, live operations, staging or commits were run.
  Next independently review the restricted action stream and configuration
  assumptions, design safe actual dependency-archive admission without
  claiming other owners, then separately authorize isolated and native checks.

  **Fresh Git dependency admission, source only:** the preceding all-other-
  actions refusal is superseded in
  `infra/ansible/roles/packages/files/git-libsecret-apt-upgrade.py`; the task
  label in `infra/ansible/roles/packages/tasks/git-libsecret.yml` reflects the
  changed boundary. The actual version-2 hook now admits dependency unpack
  actions after inspecting each staged deb's control and filesystem tar streams
  through `dpkg-deb` on an already-open descriptor, without extracting files.
  Package name and version must match the hook, architecture must be enabled
  or `all`, and duplicate control fields, protected-helper conflict/replacement/
  provide declarations, unrecognized control layout, dangerous conffiles and
  unsupported archive members fail closed. Across all unpacks in that hook round, names,
  links and ancestor paths are checked against the helper leaf, dpkg sidecars,
  local documentation, provenance, workspace and earlier provider anchors.
  The check considers normalized paths, existing and staged symlink resolution,
  hardlink destinations and protected ancestor ownership/modes. Ambiguous
  staged symlink parents and duplicate symlink actions are refused. Archives
  require protected parent directories, no-follow regular files owned by root
  or the trusted `_apt` sandbox, and no group/other write or hardlinks; their
  SHA-256 and device/inode are rechecked before the hook returns. This is not
  an invented package pin: apt still resolves real dependency alternatives.
  `--no-remove` remains and the hook also rejects remove actions. A non-helper
  configure action is admitted only when that name and version has an inspected
  unpack in the same hook round and exactly one apt architecture is enabled;
  standalone, later-round or multiarch configuration is refused rather than
  attributing version-2's unqualified name to an unproven archive. Unknown
  package scripts still run normally under the existing trusted-script
  assumption. The exact observed needrestart dpkg status-logger directive is
  now admitted along with the earlier harmless settings; arbitrary status
  loggers and other unreviewed dpkg options remain refused.

  **Fresh-dependency source corrections:** the same hook now checks the host
  dpkg diversions and statoverride databases against every protected path and
  ancestor, including existing and proposed symlink resolution. Relevant
  diversions or overrides and unrecognized record layouts or paths fail closed;
  absent optional databases are treated as empty. The protected administrative directory and
  state files must have safe root-owned metadata. This also checks the helper
  action when the round contains no dependency unpack. A dependency unpack now
  requires apt's first-install action fields and a read of dpkg's status and
  info directory: any installed, interrupted or residual conffile state, or
  matching residual info file, is refused. Thus upgrades and reinstalls that
  could remove old package files are not admitted merely because the new
  archive is safe. Matching info filenames can conservatively refuse a distinct
  package with a dotted name. This does not drop a required dependency: apt
  fails the transaction instead. A configure must follow its matching
  inspected unpack in the actual same-round action stream; the prior paragraph's
  same-round condition alone is insufficient.

  These checks rely on dpkg treating absent optional databases as empty and on
  the inspected status/info representation; neither that interpretation nor
  the filename conservatism has been qualified on supported targets. They do
  not model every possible dpkg state transition, indirect effects from other
  installed packages, or changes by root, other hooks or maintainer scripts
  between inspection and dpkg's later reads. Existing trusted-administrator,
  nonhostile-script and serialized-operation assumptions remain essential.
  Repeat/upgrade and Vivaldi guard paths are unchanged. This correction used
  source and Git reads and installed manuals only; no tests, builds, lint,
  syntax checks, fixtures, probes, upstream patch applications or downloads,
  package/Ansible execution, live operations, staging or commits were run.

  This is **not an atomic binding to dpkg's eventual open**: apt's version-2
  hook supplies pathnames and runs before dpkg, while dpkg subsequently reopens
  those paths. The hook cannot force dpkg to use its inspected descriptors.
  Archive inode/digest rechecks therefore depend on serialized trusted
  administration, trusted `_apt` and nonhostile hooks and scripts; another
  privileged writer or an earlier script in the same round can change the
  archive or namespace after inspection. The guard does not inspect or establish
  the behavior of maintainer scripts. Apt can run several dpkg calls after one hook stream, and
  can run independent later rounds: a later rejection or any failure can leave
  dependency installs, marks, maintainer scripts, triggers, helper state and
  the build workspace in place without provenance. Nothing is rolled back or
  adopted. The helper first-install archive identity and anonymous witness,
  enrolled repeat/upgrade and Vivaldi paths remain as before; fresh pre-enroll
  UFW/native and out-of-band package callers remain unguarded. Apt's combined
  resolution/auto marks remain different from the module's split transaction.
  This is a bounded improvement, not proof of supported-platform operation,
  multiarch support, all dependency or conffile semantics, or parity closure.

  Source and Git reads only: `git rev-parse --short HEAD`, `git status --short`
  for the three changed files, `cat`, `sed`, `rg`, plus read-only official apt
  2.6.1 `dpkgpm.cc` and `private-install.cc`, dpkg 1.22.22 `archives.c`,
  `unpack.c`, `tarfn.c`, `options.c` and `src/deb/{main,extract}.c`, and Python
  tarfile source. Apt's hook sends unqualified names before `Go()` invokes
  dpkg; dpkg-deb provides both decompressed tar streams and dpkg processes
  control/conffiles and data separately. No tests, builds, lint, syntax checks,
  fixtures, probes, downloads, upstream patch application, apt simulations,
  package/Ansible execution, live operations, staging or commits were run.
  Next independently review parser equivalence, archive/path race assumptions
  and multi-round handling, then obtain separate authorization for isolated and
  native qualification.

  **Selected pre-enrollment UFW and native transactions, source only:** the
  earlier statements that these two fresh paths use an unguarded module are
  superseded. For real Debian UFW actions,
  `infra/ansible/roles/base/tasks/configure.yml` now validates and resolves
  the canonical package plan, admits its tiers and inspects the selected helper
  before choosing a package action. This also applies to direct base-role
  calls; they need the normal package-role defaults, inventory, controller
  manifest exporter and facts. `infra/ansible/roles/packages/tasks/install.yml`
  likewise validates and resolves the plan for real Debian calls and inspects
  the selected helper, including direct `tasks_from: install` calls, instead
  of relying on a missing or stale readiness fact. Missing selection inputs
  fail rather than implying an unselected provider. The normal earlier and
  later state assertions remain detection, not rollback. Selective task
  skipping or starting after admission is not a supported guarded invocation.

  When the selected provider is verified absent, both callers use
  `infra/ansible/roles/packages/files/git-libsecret-apt-upgrade.py
  --install-fresh` on the real resolved package names, not a prior simulation.
  Its unique command-line version-2 pre-install hook rejects any helper package
  action and applies the fresh dependency archive, dpkg status/info, diversion,
  statoverride, staged link and protected path checks described above to every
  other action in each actual hook round. It additionally requires every
  archive directory, or implicit parent of an archive member, that is an
  ancestor of a protected path to exist already as a root-owned,
  non-group/other-writable real directory. Thus a transaction
  that needs to create such an ancestor is refused, including a fresh Git
  package that would create a missing `/usr/lib/git-core`. Existing safe
  directory entries are admitted; their handling relies on dpkg's treatment
  of existing directories and the trusted-script assumptions, not an atomic
  filesystem lock. Names, symlink resolutions and link destinations are checked
  against the helper, dpkg sidecars, documentation, provenance, workspaces and
  older protected anchors listed in `PROTECTED`.

  Only first unpacks of packages with no installed or residual dpkg state are
  admitted; upgrades, reinstalls, removals and standalone configuration are
  refused. Configuration must follow that name and version's inspected unpack
  in the same hook stream with exactly one enabled apt architecture. A later
  round's configuration can therefore fail even after an earlier round
  succeeded. The guard does not filter away resolver actions or require the
  helper itself to be installed. UFW retains its ordinary allow-remove solver
  option, but the fresh hook nevertheless rejects removals; the native list
  retains `--no-remove`. Archive format, identity, contents, metadata and
  namespace restrictions can also reject legitimate packages. Host dpkg
  state and bounded apt/dpkg configuration must be inspectable, and system
  python-apt is required without an unguarded bootstrap; the native cache
  refresh is a separate apt-get action after the import check.
  Concrete-name, installed-provider, apt-mark, conffile, lock and cache
  differences from the original module remain as described above. Existing
  enrolled callers retain their package-action guard, which does not inspect
  other archives or claim the stronger fresh path protection.

  Unselected Debian and check-mode paths retain the original modules, including
  their possible python-apt bootstrap and lack of a real transaction hook;
  Arch is unchanged. Other package callers, unattended upgrades and personal
  apt operations are not covered by these two guards. Apt pre-invoke hooks,
  maintainer scripts and triggers are not audited; the archive identity and
  state checks precede dpkg's later pathname opens. Serialized trusted
  administration, trusted `_apt`, stable configuration and nonhostile
  hooks/scripts are necessary assumptions, not guarantees against hostile
  root or indirect script effects. A failure, including a later hook round or
  apt-mark failure, may follow earlier package actions, scripts, triggers or
  cache changes; no rollback, adoption or cleanup is claimed.

  The implementation extends the existing transaction executable rather than
  duplicating its archive parser. Consequently
  `packages/zsh/.config/zsh/profile.zsh` pins its new SHA-256 for a fresh
  matching private aptu installation. The existing byte-identical-only
  `git-libsecret-aptu-install.py` deliberately refuses an older installed
  executable, and deploying the new shell before a reviewed system-helper
  cutover makes that shell refuse the old bytes. No automatic replacement or
  compatibility migration was added. Existing installations need a separately
  reviewed provider/helper and shell cutover; repeat convergence is not
  claimed. The new transaction mode, direct-role paths, dpkg directory
  behavior, apt hook rounds and all supported target versions remain
  unqualified. This work used source/Git reads and `sha256sum
  infra/ansible/roles/packages/files/git-libsecret-apt-upgrade.py` to author
  the shell pin; no tests, builds, lint, syntax checks, fixtures, probes,
  upstream provider patch application, downloads, apt simulations,
  package/Ansible commands or live operations ran. Next independently review
  the source and cutover gap, then obtain separate authorization for isolated
  and native qualification.

  **Selected apt source follow-through:** `tasks/git-libsecret-preflight.yml`
  now accepts only the checker's explicit `READY` or `ABSENT` result before
  deriving readiness; an unknown successful output no longer becomes absence.
  The selected non-check-mode cache refresh in `tasks/install.yml` uses
  `/usr/bin/apt-get --error-on=any update` rather than the apt
  module, so a module interpreter import failure cannot trigger an unguarded
  python-apt bootstrap there. The stricter error mode refuses a partial fetch
  rather than proceeding with stale indexes. The
  earlier system-python import check remains, and the guarded install still
  independently requires python-apt. Unlike the prior module task, the command
  reports changed on every successful refresh and does not provide the module's
  retry behavior; cache/index effects can precede a later refusal. Unselected
  and check-mode module branches are unchanged and not protected by this
  correction. Direct check-mode installation still depends on an already
  resolved plan; missing inputs fail, not a fresh-guard qualification.

  Source inspection of the normal tranche and direct-role paths found that
  selected real UFW and native package calls choose the enrolled guard for
  `READY` and the fresh guard for `ABSENT`; the latter refuses removals,
  upgrades, unproven old state and later-round-only configuration. This remains
  a deliberate restrictive subset, not proof that every safe transaction is
  admitted. It does not cover independently invoked roles or package commands,
  apt pre-invoke hooks, nonhostile scripts and triggers, or root races; no
  rollback is implied after a later error. The checkout shell's two digest
  literals match the two current source files, as read with `sha256sum`; the
  local `/var/lib/dragonarchy-aptu` path was absent and no target installation
  was inspected. Older or unknown installed bytes still fail the installer's
  byte-identical check; no replacement, shell restart or repeat convergence is
  claimed. Source/Git and installed Ansible source reads only; no tests, builds,
  lint, syntax checks, fixtures, probes, downloads, upstream patch application,
  package/Ansible execution or live operations ran.

  **Bounded pre-enrollment installed-package transitions, source only:** the
  earlier blanket refusal of every upgrade and reinstall is superseded for
  `--install-fresh` in `infra/ansible/roles/packages/files/git-libsecret-apt-upgrade.py`.
  A version-2 unpack with an old version can now be admitted as an upgrade or
  same-version reinstall only when there is exactly one enabled apt architecture
  and exactly one matching, fully installed native or `all` dpkg status entry
  at that old version. The dpkg updates directory must be safe and empty, also
  for fresh-only rounds. The old package must have one unambiguous root-owned
  dpkg `.list` inventory; its paths and status conffiles, including obsolete
  entries, are checked along with the actual inspected new archive against the
  protected namespace, staged and existing links, diversions and stat overrides.
  An old protected ancestor is admitted only as a safe existing real directory
  explicitly retained as a directory by that same package's new archive. An
  incoming `Replaces` declaration is refused for these transitions rather than
  guessing another package's disappearance or ownership effects. New archive
  version, architecture, metadata, paths and inode/digest binding retain the
  earlier checks. Apt still chooses dependencies and performs the real actions;
  no dependency or solver action is filtered out.

  Downgrades, removals, multiarch ambiguity, residual or interrupted old state,
  unknown inventory or conffile formats, unretained protected ancestors,
  replacement relationships and standalone or later-round-only configuration
  remain refused. A common package upgrade can therefore still stop the plan;
  this is not general package-action parity. The checks use dpkg's recorded
  inventory as ownership evidence, not matching file bytes, and do not inspect
  unlisted script-created files or sandbox maintainer scripts. Dpkg status,
  archive and namespace inspection are not atomic with dpkg's later opens;
  serialized trusted administration and nonhostile hooks/scripts remain
  assumptions. Earlier apt rounds, scripts, triggers and marks can persist after
  a later refusal, without rollback. Repeat, Vivaldi, helper-enrollment and
  interactive hook policies are unchanged.

  `tasks/git-libsecret-aptu.yml` supplies the changed executable and checker to
  the inode-bound managed-generation installer. The current shell verifies the
  selected generation's recorded digests rather than a source digest literal;
  no shell repin or adoption of unknown/legacy installations is performed.
  Existing shells, deployment ordering and all supported targets remain
  unqualified. Source/Git and installed documentation reads only; no tests,
  builds, lint, syntax checks, fixtures, probes, upstream patch applications,
  downloads, simulations, package/Ansible commands or live operations ran.
  Next independently review dpkg inventory and archive semantics, then separately
  authorize isolated and native qualification.

  **Pre-enrollment admission follow-through, source only:**
  `infra/ansible/roles/packages/files/git-libsecret-apt-upgrade.py` now
  conservatively inspects every dpkg configuration fragment whose first
  character matches the documented shell pattern `[0-9a-zA-Z_-]*` before
  `--install-fresh`; the previous full-name character restriction could miss
  a fragment such as `90.local` under that documented pattern. Unrecognized
  options in such fragments fail closed, including options that redirect dpkg
  state or change file handling. This does not change the enrolled interactive
  or helper-enrollment configuration policy; those paths still use the
  narrower filename filter and need separate review of the documented pattern.
  Fresh fragment opens and both
  dependency archive opens are nonblocking before regular-file checks, so an
  unexpected FIFO is refused instead of hanging. The fragment interpretation
  is deliberately conservative and remains unqualified against each supported
  dpkg version. No package operation is dropped or retried.

  The source review also traced the status and `.list`/conffile checks,
  diversions and stat overrides, archive identity and descriptor reads, link
  resolution, action ordering, partial-round error handling, and the selected
  aptu generation publisher and shell. The publisher supplies both current
  sources as a new inode-bound generation and the shell verifies its recorded
  digests; matching bytes do not establish ownership. Archive decompression and
  member enumeration are not size-bounded apart from control metadata, and
  dpkg's later opens are not bound to inspected descriptors. Parser equivalence,
  cross-package ownership/disappearance, exact supported dpkg fragment and
  apt hook semantics, and interrupted rounds still require independently
  authorized qualification. No readiness or rollback is claimed.
  Source/Git and installed dpkg/apt manual reads only; no tests, builds, lint,
  syntax checks, fixtures, probes, upstream patch applications, downloads,
  simulations, package/Ansible commands or live operations ran. Next qualify
  these cases in an explicitly authorized isolated environment before native
  acceptance.

  **Shared guarded dpkg configuration admission, source only:** the preceding
  distinction between the fresh and narrower interactive/helper fragment filters
  is superseded. `infra/ansible/roles/packages/files/git-libsecret-apt-upgrade.py`
  now uses the same configuration admission for fresh and enrolled selected
  installs, helper enrollment, managed upgrades, Vivaldi enrollment and aptu.
  The newly covered modes also bind apt's dpkg executable, host state and
  inherited dpkg options using the existing host configuration check. Apt
  command, solver, prompt and hook policies are otherwise unchanged; plain
  personal or unattended apt remains outside this guard.

  Each enumerated fragment matching the manual's shell pattern is inspected in
  deterministic byte order; an enumerated fragment that disappears or cannot
  be safely opened fails instead of being silently skipped. Fragments and
  optional main/HOME files require no-follow, nonblocking opens and safe
  root-owned regular-file metadata. Existing root-owned non-writable
  configuration directories remain required. The common policy admits the
  documented conffile force/refuse choices in dpkg files and inherited apt
  dpkg options, including comma-separated choices, without changing their order
  or values; existing `no-debsig`, default log and
  the previously recognized needrestart status logger remain admitted.
  A custom absolute log under `/var/log/` is admitted only when its existing
  ancestors are root-owned, non-writable real directories and an existing log
  is a root-owned, non-writable, single-link regular file. Other custom log
  locations or symlinks, unsafe metadata, file filters, redirection and
  unreviewed options remain refused, even where a particular configuration
  might be harmless. The previously admitted default-log directives retain
  their existing treatment.
  The fragment pattern is conservative, and independently validating every
  supported dpkg parser and option is still required. Configuration inspection
  is not atomic with dpkg's later reads; serialized, trusted administration
  and nonhostile hooks/scripts remain assumptions.

  `tasks/git-libsecret-aptu.yml` still supplies both current source files to the
  inode-bound generation installer; it neither adopts an unknown installation
  nor relies on matching bytes as ownership. Publication, deployment ordering,
  existing shells and all supported targets remain unqualified. Source/Git
  and installed dpkg manual reads only; no tests, builds, lint, syntax checks,
  fixtures, probes, downloads, upstream patch applications, simulations,
  package/Ansible commands or live operations ran. Next separately authorize
  isolated qualification of parser/option semantics and guarded caller paths.

  **Shared dpkg admission correction, source only:** the prior default-log
  exception is superseded in
  `infra/ansible/roles/packages/files/git-libsecret-apt-upgrade.py`. Every
  explicitly admitted log directive, including `/var/log/dpkg.log`, now uses
  the existing safe log-path and metadata inspection. If no explicit log is
  found, the default log is inspected as well; an explicitly selected safe
  custom log does not require the unused default to be safe. This prevents a
  default log symlink or hardlink from being accepted without inspection.
  Configuration directories now require safe root-owned real ancestors as well
  as safe leaves; noncanonical HOME paths are refused. Missing optional
  directories and files remain optional.

  The exact path `/var/lib/dragonarchy-dpkg-log/dpkg.log` is also admitted under
  the same metadata checks. A host must explicitly select it in dpkg's
  configuration; the guard does not create it or override a directive. An
  unsafe stock log directive still causes refusal even when the alternate
  path is also configured.

  Host dpkg admission now rejects `DPKG_FORCE` even when it is present but
  empty: the installed dpkg manual says an empty value disables built-in force
  defaults. It also rejects `DPKG_PATH_PASSWD` and `DPKG_PATH_GROUP`, which the
  manual describes as overriding dpkg's account database paths. Alternate-root
  and administrative-directory variables are likewise refused when present,
  including empty values. The
  accepted conffile flags are passed through in their original order, including
  conflicting choices and the selected noninteractive callers' appended
  defaults; no precedence or prompt equivalence is asserted. The implicit-log
  and environment restrictions can refuse legitimate configurations.

  The selected aptu publisher continues to publish paired payloads within its
  inode-bound generation protocol; no unknown installation is adopted and no
  shell digest pin is introduced. Configuration and log-path inspection remain
  separate from dpkg's later reads and opens; trusted serialized administration
  and nonhostile scripts/hooks are still required. Parser equivalence, force
  precedence, dpkg versions, interactive prompting, failures after earlier
  rounds and all supported hosts remain unqualified. Source/Git and installed
  dpkg manual reads only; no tests, builds, lint, syntax checks, fixtures,
  probes, downloads, upstream patch applications, simulations, package/Ansible
  commands or live operations ran.
* **Row 4 interactive aptu, source implementation only:** the earlier
  statements that the current `aptu` alias is unprotected describe the prior
  source, not this change. `infra/chezmoi/lib/host_selection.py` selects
  `manifests/session-zsh.manifest` even for `host_desktop_stack: none`;
  that manifest supplies `packages/zsh/.zshrc` and `.config/zsh`, and `.zshrc`
  sources `profile.zsh`. This includes `microdragon`,
  whose server inventory selects `core_cli`; the canonical Debian
  `core_cli` script tier selects `git-credential-libsecret`. The inventory
  resolver and package preflight, not shell helper presence, select the provider.
  Existing home targets, old shells and personal or host-specific later alias
  overrides are not changed by these source edits and can still use plain apt.

  After the selected provider's normal `READY` preflight,
  `infra/ansible/roles/packages/tasks/git-libsecret.yml` and the selected
  `tasks/upgrade.yml` branch import `tasks/git-libsecret-aptu.yml`. Its
  root `files/git-libsecret-aptu-install.py` now creates
  `/var/lib/dragonarchy-aptu` mode 0700 with a protected owner record binding
  its own and that newly created directory's device/inode. It publishes the
  controller's `files/git-libsecret-apt-upgrade.py` and
  `files/git-libsecret-package-check.py` together in a new private generation,
  with a protected selection binding the directory, selection, generation and
  both file inodes and digests. This supersedes the earlier byte-identical-only
  and pinned-shell descriptions above; matching bytes never establish ownership.
  An existing directory without valid owner evidence, including the prior flat
  layout, is left untouched for separately authorized review and cutover. Check
  mode does not install it. The managed role update still uses its existing
  noninteractive `apt-get` path; installing the interactive caller is an
  adjacent selected-provider role action.

  The revised `profile.zsh` dispatch first checks root-owned non-writable
  ancestors and a private caller directory; a root `python3 -I -c` bootstrap
  reopens components without following links, checks root ownership, modes,
  link counts, owner and selection inode bindings, complete generation membership
  and both recorded SHA-256 digests, then runs the selected helper without
  reading a checkout under sudo. Its shared directory lock remains held through
  the checker, interactive apt and transaction hook; the installer takes an
  exclusive lock. The checker and executable hook use isolated Python. The shell
  itself is user-controlled and sudo must authorize both `apt` and Python; this
  is not a privilege boundary against the authorized sudo user or hostile root.
  The real installed helper separately runs the existing provider checker and
  requires `READY` before and after its transaction. It refuses unsafe or
  unfamiliar host dpkg configuration and apt no-action settings, then invokes
  interactive `/usr/bin/apt upgrade` with the installed helper version and the
  existing transaction-local version-2 pre-install hook on that actual apt
  process. It does not use the role's `-y`, noninteractive frontend or force
  conffile options; apt retains its normal output, prompt and exit status.
  As before, `sudo apt update` runs first and a failed update stops upgrade;
  it can have refreshed indexes before a later preflight or hook refusal.
  Managed `aptu` rejects extra arguments rather than silently broadening the
  protected operation. Hook refusal and postflight failure do not roll back
  completed apt actions or maintainer scripts. Apt and sudo configuration,
  serialized operations and nonhostile root/hooks/scripts remain assumptions.

  Without the private caller, recognizable current or old provider provenance,
  package state or build workspace stops `aptu`; an unreadable/unsafe inspected
  directory or dpkg query failure also stops it, including for the explicit
  unguarded option. With no recognizable state, ordinary `aptu` explains that
  selection is unknown and offers `aptu --unguarded [upgrade arguments]`.
  That explicit option warns that no Git provider protection or transaction
  hook is active, requires typing `UNGUARDED` on the controlling terminal, and
  then runs the original interactive `sudo apt update && sudo apt upgrade`,
  forwarding the remaining arguments to upgrade. A missing terminal, failed
  read or different answer cancels before apt starts. An existing caller path,
  including an incomplete or old one, never permits this option; it must be
  reviewed rather than bypassed. No selection marker is written and no
  provisioning is required for the explicit option on an otherwise ordinary
  unselected system.

  These limited absence checks are not an inventory query: selection never
  provisioned on the machine, an entirely removed footprint, alternate apt/dpkg
  state or an unrecognized old installation cannot be distinguished from an
  unselected system. The unguarded option can therefore affect a managed host
  whose state is not recognized; the warning is not a safety certification.
  The checks and the subsequent apt commands are not atomic with other
  administrators or provisioning, so trusted administration must be serialized.
  Provider files installed outside this contract, other personal apt/apt-get commands, unattended upgrades,
  already running shells and personal aliases remain unprotected; no persistent
  apt hook or personal system policy is installed. There is no automatic
  provider enrollment merely from invoking `aptu`.

  Independent source review corrected `profile.zsh`: a local variable named
  `path` was Zsh's special array tied to `PATH`, so directory inspection
  changed command lookup and could prevent `sudo` from being found. The renamed
  variable preserves PATH; managed cache refresh names `/usr/bin/apt`
  explicitly. Before elevation the managed branch checks `/usr/bin` and the
  root-owned, non-writable, single-link apt and Python executable leaves;
  Python may be a root-owned direct symlink to a leaf in `/usr/bin`.
  Other Python link layouts are refused. An orphaned
  `/usr/share/doc/dragonarchy-git-libsecret` also
  is reported as prior state, and the missing-caller path checks dpkg status
  ownership, write bits and link count before offering the explicit unguarded
  option. Neither check detects a selected host with all recognizable state
  removed. Unsafe inspected personal state is refused.

  Within an inode-bound installation, a changed pair is written and synchronized
  in a new random generation before atomic selection; unchanged selected bytes
  are verified without replacement. An interrupted update before selection
  leaves the old pair selected, while interruption after selection can leave the
  new complete pair selected. After a power loss before the directory sync the
  durable selection may instead be the old one. Retry verifies the selection and can publish
  again; abandoned generation and selection files are preserved, not reused or
  deleted. A valid owner with no selection can retry initial publication. An
  interruption before a complete owner record, or a changed, incomplete or
  unfamiliar selected record/generation, stops for review; it is not adopted or
  repaired. Old generations and abandoned files accumulate intentionally.
  Concurrent trusted installers and callers serialize through the private
  directory lock; administrative changes outside this protocol, hostile root
  and power-loss/filesystem guarantees beyond the fsync operations are not
  covered. The format is a compatibility contract: a future incompatible
  bootstrap or generation format needs an explicit coordinated cutover, not
  silent reinterpretation. Older shell revisions still pin the flat layout and
  cannot use this new one; deploying shell and system changes independently may
  temporarily refuse aptu. Ansible script transport and become execution rely
  on controller, connection
  account and remote temporary-file protection; the interactive bootstrap does
  not establish trust in deployment. Official apt 2.6.1 `dpkgpm.cc` derives
  hook options from the first space-delimited command word, supplies the
  configured descriptor and sends the expanded action list before dpkg;
  `private-cmndline.cc` uses `argv[0]` for binary-specific configuration.
  These source observations do not qualify installed versions or hostile root,
  configured hooks or maintainer scripts. Interactive prompting and partial
  transactions still need real qualification.

  A subsequent source-only review found that a restrictive inherited umask
  could create the private directory with less than mode 0700 and strand the
  first installation before its owner record. The installer now sets its own
  private umask before creating either the installation or a generation.
  Both the installer and shell bootstrap open expected control and payload
  files nonblocking before checking their type, so an unexpected FIFO is
  refused instead of hanging the caller.
  The missing-caller shell check now matches the exact dpkg binary package name
  (including an architecture suffix), rather than refusing unrelated package
  names containing that string. The explicit unguarded confirmation and
  recognized managed-state refusals are unchanged.

  Creation and opening of the installation directory are separate operations:
  its owner record binds the opened directory, not an inode returned atomically
  by `mkdir`. The parent is root-owned and not writable by other users, but
  replacement by an independent root administrator is outside this protocol.
  Two initial installers also can open the same new directory and the one that
  did not create it can acquire the directory lock first, refuse the missing
  owner record and require a retry; it does not adopt the directory. Later
  cooperating callers retain the shared lock until interactive apt and its
  hook finish, and old generations remain for those callers. Direct execution
  of an old generation outside the shell bootstrap is not covered by that
  selection/locking protocol. Updating helper scripts with the existing provider
  pin runs through the selected install or upgrade path; changing the package
  pin itself requires an explicit provider migration because the new preflight
  will otherwise reject the previously enrolled version before helper refresh.

  This follow-through used source/Git reads only;
  no tests, builds, lint, syntax checks, fixtures, probes, patch application,
  downloads, simulations, package/Ansible commands or live operations ran.
  Source wiring is not operational proof: independently review shell parsing,
  ownership and crash recovery, source/system revision coordination, sudo policy,
  apt option and hook behavior, and detection limits, then seek separate approval for
  isolated and native qualification. The incumbent fleet and final revision remain
  unqualified.
* **Historical test mismatch (row 4):** the older `tests/shell/update.bats`
  assertion expected exactly two Debian upgrade command tasks and
  `apt-get upgrade -y`. It predated the guard in
  `infra/ansible/roles/packages/tasks/upgrade.yml` and the `--no-remove`
  fallback. That source-only finding is superseded by the current focused
  assertion (row 5), not by native upgrade qualification.
* Debian Policy
  [§7.6](https://www.debian.org/doc/debian-policy/ch-relationships.html#overwriting-files-and-replacing-packages-replaces)
  says file collisions with another package are normally errors but `Replaces`
  permits takeover, usually with `Breaks`; it is not protection against a
  package intentionally declaring replacement or its maintainer scripts.
  [dpkg's unpack source](https://raw.githubusercontent.com/guillemj/dpkg/1.22.22/src/main/unpack.c)
  describes atomic overwrite of existing regular files, so an unowned helper
  cannot be entrusted to ordinary package collision checks. The supported
  boundary assumes a trusted administrator, serialized package operations and
  normally behaving package maintainer scripts, not hostile root or deliberate
  replacement. dpkg verification is integrity checking, not authentication.
* The managed package callers inspected are base's UFW package action before
  the packages role, the resolved apt transaction and Vivaldi bootstrap in that
  role, optional TLP/SDDM package overrides in subsequent roles, and the
  `update.yml` apt upgrade. Legacy installer and image/CI bootstrap scripts
  also contain apt calls; they are not evidence that the managed path is safe.
  Existing native package ownership supplies normal dpkg collision handling
  after enrollment; the fresh path rechecks absence after earlier transactions.
* `infra/chezmoi/lib/{sync_engine,source_recovery,source_candidate,source_merge,source_render,source_transition,cutover_plan,cutover_review,target_recovery,target_exchange}.py`
  and their `infra/chezmoi/bin/` entrypoints contain source reconciliation,
  offline review, preservation and bounded exchange work. The sync engine
  accepts v2 journals only; unsupported journals are opaque and preserved, not
  silently decoded or upgraded. The offline merge receipt describes that
  output rather than authorizing the separate source transition. A bounded
  single-leaf exchange does not grant ongoing managed target ownership.
  `infra/chezmoi/README.md` states normal local and remote convergence still
  invokes unrestricted `chezmoi apply`, without enforcing review or
   identity-bound target publication and rollback. Matching bytes or a source
   journal never authorize home-target adoption.
* **Row 13 normal source preservation, source implementation only:**
  `infra/chezmoi/lib/sync_engine.py` now observes source entries without
  following symlinks, rejects unsupported ownership, groups, hardlinks, mounts,
  ACLs/xattrs and meaningful inode flags, corrects staged uid/gid/mode including
  symlinks, and compares retained unowned entries and shared directories after
  managed changes before promotion. It restores and verifies root and retained
  unowned/shared directory mtimes, not selected manifest-owned directory mtimes.
  Both fresh and existing candidates receive a final metadata scan; desired
  regular-file xattrs are refused before staging. Linux extent layout flags
  and directory index layout flags are allowed, without preserving layout.
  Metadata inspection is restricted to 64-bit Linux x86_64 and aarch64.
  `infra/chezmoi/lib/preview_snapshot.py` uses the
  same copy correction and comparison. `infra/chezmoi/README.md` documents the
  scope. Normal local and remote sync already invoke this engine; no new
  module or remote-bundle dependency was added. The v2 journal format and
  managed-ownership authority are unchanged. Python `copy2` alone does not
  preserve POSIX owner/group; see the
  [Python shutil documentation](https://docs.python.org/3/library/shutil.html).
  The coordinator, not the user, withdrew its extra unchanged-journal-after-
  staging condition. Detectable preflight refusals should precede staging;
  later failures may retain the existing `staging` intent and partial stage
  for inspection. No automatic cleanup is authorized.
  This is not runtime, atime, ctime, ACL/xattr or crash qualification; detected
  unsupported metadata fails closed, and stable UID/namespace, cooperative lock and
  quiescent writers are assumptions. Symlink inode flags and some
  filesystem-specific metadata are not inspected. `source_recovery.py` now
  uses the same architecture-guarded inode-flag inspection as normal sync;
  FS_IOC_FSGETXATTR additionally refuses nonzero project IDs and other reported
  extended inode attributes. These filesystem requirements remain unqualified.
  The separate `source_transition.py` implements an explicit reviewed-stage
  source/journal exchange and rollback with a durable pending link, retained
  names and finish. Cooperating normal sync checks the marker before its
  pre-lock journal read and under lock; local and both remote normal/recovery
  bundles use the same `sync_engine.py`. The known orientations are old/old,
  new/old and new/new; unknown topologies or names are retained. This is
  unexecuted source implementation, not authorization or crash qualification.
  Before linking the pending marker, begin now explicitly sets its newly
  created exclusive intent to 0600, fsyncs it and verifies owner, type, link
  count, mode, bytes and readable intent identity. Incomplete intent artifacts
  are retained. Subprocess identity-resolution failures are reported without
  exposing the subprocess command or captured output. These corrections have
  not been executed or independently qualified.
  Raw readers and apply do not obey the lock; all readers and writers must be
  quiescent. Source and journal publication are multi-name, not atomic; marker
  durability depends on filesystem fsync guarantees. Target ownership and safe
  existing-home apply remain unimplemented. No tests, lint, syntax checks,
  builds or product operations were run in this batch.
* **Row 13 merge receipt alignment, source inspection only:**
  `infra/chezmoi/lib/source_merge.py` now emits the blocker that a separate
  reviewed source and journal transition is required, rather than claiming its
  implementation is absent. Verification accepts only the exact new blocker
  list or the exact historical v1 list, with all other receipt and reconstructed
  output checks unchanged; it does not rewrite existing artifacts.
  `infra/chezmoi/README.md` distinguishes the historical claim from current
  implementation readiness and notes that older verifiers refuse new receipts.
  Offline merge remains non-publishable; staging revalidates it and the separate
  authorized transition remains unexecuted and unqualified. Old journals remain
  opaque. No tests, builds, lint, syntax checks or product operations were run
  for this correction.
* **Row 13 target-exchange coordination, source implementation only:**
  `infra/chezmoi/lib/target_exchange.py` now binds a pending source-sibling
  marker to the selected identity, reviewed transaction and intent before an
  explicit one-leaf commit/rollback. `finish` revalidates the reviewed leaf,
  retained inode and independent backup and moves the marker to a retained
  no-replace name. Unknown or partial markers block rather than being deleted.
  `sync_engine.py`, `preview_snapshot.py`, `source_recovery.py`,
  `source_merge.py` staging and `source_transition.py` check that marker at
  their cooperating boundaries; target exchange checks the source transition
  marker under the same lock. `guarded_apply.py`, called by both `install`
  and `scripts/lib/remote-sync.py`, holds the source lock across the existing
  unrestricted apply and the existing Zoom/MIME/icon/theme post-actions.
  The remote normal bundle's explicit component list carries the wrapper
  and its imports; the separate remote source-recovery bundle already carries
  `sync_engine.py`, which contains the gate. Remote apply and post-actions are
  now one Ansible command rather than separately reported post-action tasks.
  Sync and preview use nonblocking lock acquisition to refuse recursion rather
  than wait on an apply holding the lock. Arbitrary source scripts or helpers
  that block on that lock can still deadlock; they are outside the asserted
  cooperative/quiescent subset. Sync releases the lock before the apply wrapper
  acquires it; a complete intervening source transition can change the source
  read by apply. These code paths have not been executed.

  Independent source-review corrections: `guarded_apply.py` exposes one
  read-only identity preflight used before normal local and remote source sync;
  it repeats the account/UID/passwd-home/HOME/source and apply-option checks
  under the apply lock. `install` and `scripts/lib/remote-sync.py` wire it
  before sync; the normal remote bundle already carries its Python imports.
  Dry-run and remote source-only recovery do not invoke the apply preflight.
  `sync_engine.py` creates a missing lock exclusively, fchmods only that new
  inode to 0600, and checks regular-file type, owner, link count, mode,
  initialization record or empty contents, and path identity before and after
  locking. Its earlier blanket refusal of
  all unjournaled locks is superseded by the self-bound initialization protocol
  described below. Existing journal-paired locks still have no authenticated
  provenance; invalid or incomplete locks are retained. Recovery without a
  journal, lock or initialization intent does not create a stray lock.
  `target_exchange.py` pins lock-parent components using no-follow
  O_PATH rather than requiring O_NOATIME on a shared parent; actual snapshot and
  exchange operations retain their stricter metadata requirements. Under the
  lock, commit/rollback now reject another transaction's pending or finished
  marker before writing local intent and recheck exclusive publication before
  exchange. Unknown markers remain untouched. These corrections are unexecuted.

  Source inspection also shows `tests/shell/install-target-binding.bats`
  expects four remote block tasks and a direct `chezmoi ... apply`, whereas
  the current caller has an additional identity preflight and guarded apply;
  its synthetic local account/home also does not establish the real passwd
  identity now required. This is a source-derived mismatch, not a test result;
  the existing tests and assertions were not altered. Separate qualification
  must resolve the test harness without weakening its safety assertions.

  Fresh-lock retry correction in `infra/chezmoi/lib/sync_engine.py`: for an
  absent v2 journal, manifest validation and planning now precede any lock
  creation even when the parent exists, and are repeated under lock. The new
  exclusive 0600 lock-intent inode contains its own source path, uid, device,
  inode and nonce; a no-replace hardlink publishes it as the normal lock.
  A fully recorded intent and matching two-link lock can be resumed before a
  journal; concurrent first creators either use that inode or refuse. After a
  complete journal, the held lock drops only its verified intent link and is
  emptied, restoring compatibility with `target_exchange.py` and snapshots.
  A crash between unlink and truncate leaves a self-bound one-link lock which
  can be finished when the supported complete journal is present. Recover-only
  retains a recognized pre-journal pair and may finish it after a complete
  journal. Unsupported/opaque journals and unknown lock names remain refused.
  A partially written initial intent, an unjournaled single-link lock without
  its intent, unrecognized records or unknown links remain for inspection:
  they cannot safely be distinguished from personal files. Same-UID spoofing,
  fsync/power-loss durability and filesystem behavior are not authenticated or
  qualified. This source-only protocol and fresh/repeat flows were not run.

  Lock topology review: sync now acquires the nonblocking lock, re-reads the
  current supported journal, and only then classifies its inode. A single-link
  lock requires a journal and no intent name; a two-link initializer requires
  the self-bound record and matching intent. The shared lock used by guarded
  apply and source/target exchanges refuses any intent beside its established
  empty lock; guarded apply also requires a complete v2 journal and no stage
  or backup. Preview checks topology under an existing lock, or rejects any
  lock-intent before and after an unlocked copy. Independent source snapshot
  refuses an intent it cannot include in its fixed snapshot format. None of
  these checks remove or repair the name. A creator that saw no lock can still
  create an intent just after another creator publishes and finishes a different
  lock; its no-replace publication refuses and leaves the conflicting intent
  for inspection. Partial records and nonblocking contention can likewise
  refuse; these flows and their filesystem races remain unexecuted.

  Reviewed-leaf publication extension, source implementation only:
  `infra/chezmoi/lib/target_exchange.py` reuses its report/decision validation,
  source lock, intent, pending marker and finish/recovery state machine for a
  `create` decision on an absent regular-file leaf under an existing parent.
  `prepare` requires explicit `--authorize-create`, stages the selected payload
  with reviewed mode and records the identity-bound inode; commit moves it to
  the absent target using no-replace rename; rollback moves the unchanged inode
  back to an absent stage using no-replace rename. Interrupted before/after
  states are inspectable and retryable only if the recorded topology still
  matches. Existing replacement still needs explicit `--authorize-replace`, a
  separately verified backup and retains the original inode; old replacement
  intents without an operation field retain their interpretation. A completed
  create or replacement can now use `verify-commit` for any selected supported
  regular leaf, not only Git config. It verifies the reviewed transaction, not
  current desired state or ongoing ownership. Parent directory mtime/ctime can
  change; existing parent modes are not deliberately altered. No new parent,
  desired symlink, hardlink, opaque-journal adoption or multi-leaf transaction
  is supported. This is an extension of the explicit operator tool, **not**
  wired into normal convergence and not runtime- or crash-qualified.

  Caller closure was blocked by a concrete selected-desktop counterexample:
  `session-core.manifest` excludes `dot_config/mimeapps.list`, but
  `guarded_apply.py` invokes `mime-defaults`, whose `initialize` inserts
  missing associations and previously replaced `~/.config/mimeapps.list`
  without retained recovery. The runtime-specific source implementation below
  addresses that helper's prior-state retention, not target ownership.
  Independently, `sync_engine.py` preserves
  unselected existing source entries and the two callers invoke unrestricted
  `chezmoi apply`; those entries and source controls can affect unreviewed
  targets. The selected manifests also expand trees, executable files and
  symlinks and include runtime exclusions and shared parents. `source_render`
  renders source names, not a fully authorized chezmoi action set;
  `cutover_plan` statically decodes a subset and marks scripts, templates,
  `exact_` and other unsupported semantics unresolved. The operator exchange
  handles an already existing parent and one desired regular file only. It
  cannot substitute for a fresh desktop or safe multi-entry convergence.
  `install` and `scripts/lib/remote-sync.py` remain unchanged: both sync then
  perform unrestricted guarded apply and post-actions. The remote normal bundle
  carries a frozen selection rejected by the offline
  inventory planner; bundled code alone is not a remotely callable ownership
  workflow. The separate explicitly retained reviewed-bundle path below does
  not change that normal temporary bundle. No manifest or matching checksum
  grants consent.

  Explicit reviewed remote bundle, source implementation only:
  `scripts/lib/remote-sync.py --review-bundle ... --review-inventory-json ...`
  builds a fresh retained private bundle without invoking Ansible or SSH or
  copying the separately supplied full inventory. `review_bundle.py` compares
  selected rendered source entries, types, modes, link text and file digests
  against both the canonical inputs and copied bundle; its private receipt
  binds selected manifests, selection and full inventory digest. It includes
  the existing planner/review, source snapshot/render/candidate/merge/
  transition and target snapshot/exchange entrypoints and Python imports.
  Partial output is retained. The bundled identity-sensitive entrypoints check
  a separately supplied private full inventory outside the bundle, exact
  literal host, frozen selection against independently derived inventory
  selection, receipt inventory digest and local non-root passwd/UID/HOME/source
  tuple. Planner, render, candidate and merge revalidate the selected payload
  receipt; recovery operations retain their existing independent evidence,
  lock and opaque-journal restrictions. Bundle and parent must be private and
  user-owned on the target. These checks are consistency evidence, not
  authentication of host, inventory, bundle code or adoption; same-UID
  tampering and transport provenance remain outside their protection. The
  reviewed bundle and inventory are operator-retained and never placed in
  normal remote sync's cleanup stage. Neither this path nor its transport has
  been executed, and normal local/remote apply is not changed into reviewed
  publication.

  Remote bundle parity/security correction: `sync_manifest.plan` no longer
  opens a package leaf through a mapping superseded by a selected host override;
  an independent mapping may still select that physical file. Both ordinary
  and reviewed `remote-sync.py` builds copy the effective plan rather than
  recursively copying the package root. A fixed normal/reviewed entrypoint and
  import allowlist replaces the Python wildcard; no-follow ancestor/file
  checks and content/mode readback protect copied components. The separate
  recovery-only bundle uses the same no-follow component copy. Exact allowed
  bundle names are scanned without following links. The reviewed v2 receipt
  includes that full transport inventory, including dependency hashes/modes,
  and verification rejects extras, omissions and changes. Earlier v1 receipts
  lack this evidence and are refused, not upgraded or deleted. Bundle Python
  imports and tuple resolution precede full receipt verification, so the
  receipt is consistency evidence, not a trusted executable bootstrap.
  Selected directory contents are still determined by manifest planning and
  safety heuristics, not authenticated authorship or proof of nonpersonal
  data. Existing `tests/shell/remote-sync-check.py:1692-1699` expects unsafe
  payload rejection after `build_bundle`, while the builder now rejects it
  during planning; this is a source-derived mismatch, not a test result.
  No normal or reviewed transport has been executed or qualified.

  Ordinary remote selection correction: controller-side `build_bundle` now
  requires its explicit inventory, rejects any checkout-local frozen selection,
  and resolves the host via `ansible-inventory -i` with ambient
  `INVENTORY_JSON` removed. The newly generated transported snapshot determines
  both target sync manifests and remote post-apply options. Target-side frozen
  selection, local sync precedence and separately reviewed full-offline
  inventory/receipt behavior are unchanged. `install` and the builder resolve
  inventory at separate times, so a stable inventory remains an assumption;
  the snapshot is not host authentication. Exclusions apply to destination
  mappings, not all physical sources: the Kitty and Alacritty font inputs are
  separately selected as Dragon defaults and can be transported.
  Existing `tests/shell/remote-sync-check.py` calls `build_bundle` without an
  inventory and has frozen-checkout fixtures; those calls need a separately
  reviewed harness update for the new controller contract. This is source
  evidence, not a test result; no tests or assertions were changed.

  Further target-ownership source review, no implementation delivered:
  `target_exchange.py` verifies one completed create or replacement while the
  recorded new inode is still at the target and, for replacement, the old inode
  and independent backup remain. A subsequent separately reviewed replacement
  displaces that new inode into the later transaction; the earlier
  `verify-commit` then cannot establish its committed topology. `finish` moves
  the pending marker to an action-specific retained name, but the old
  transaction still permits a separately authorized rollback. A finished
  marker or matching bytes therefore cannot safely be promoted to ongoing
  ownership without coordinating the histories and rollback paths.
  `target_recovery.py` supplies an independent one-leaf snapshot, not a target
  ownership record. Both the local wrapper and the retained reviewed remote
  bundle expose the existing exchange; neither exposes an owned-update
  journal or a chained publication. Normal local and remote guarded apply
  remains unrestricted and can invalidate an earlier leaf publication.

  Next: design and implement an identity-bound journal with explicit
  create/replace provenance and a durable, mutually exclusive transition
  coupling the old and new transaction, journal head, pending gate, retained
  originals and independent backups. Inspection and rollback must classify
  interruptions without overwriting unknown names or user edits, and old
  rollback paths must not bypass an active successor. Revalidate source
  journal, selected desired semantics, parent/mount and leaf identities at
  publication; preserve opaque state. Wire the supported operator workflow
  through the existing local and reviewed remote entrypoints and component
  closure, then separately qualify it under explicitly approved isolated
  filesystem and crash tests. No change here grants ownership, modifies normal
  apply, or covers shared directories, removal, multi-entry atomicity,
  templates, scripts, exact controls or post-actions. Source review only; no
  tests or operations were run.

  There is no owned-target successor journal or head-aware successor recovery.
  The bounded baseline enrollment described below gates normal guarded apply
  while its root exists; otherwise apply remains unrestricted and unqualified
  as safe target convergence. Successor transitions still require coordinated
  provenance and rollback; matching bytes alone do not grant ownership.

  Target-exchange fsync retry correction, source implementation only:
  `infra/chezmoi/lib/target_exchange.py` now checks the recorded leaf topology,
  parent/transaction inodes and mounts, fsyncs both leaf directories and
  rechecks that topology before a commit or rollback completion marker, even
  when a retry sees the post-rename orientation. It re-fsyncs recognized intent,
  completion and pending controls, including their directories; `finish`
  rechecks and re-fsyncs both leaf directories before release. If marker
  archiving already occurred, finish pins the observed archive inode, refuses
  a conflicting pending name, and re-fsyncs the source parent before accepting
  it. The pending-to-archive path likewise checks the pinned inode before and
  after no-replace rename and fsync, allowing rename ctime changes. Replacement
  retains and rechecks its independent backup. The marker parent is rebound to
  the held lock inode and its mount; a lock on a separate mount is refused.
  Unknown controls, changed topology or fsync errors refuse without cleanup.
  If archive rename succeeds but its parent fsync or a later check fails, the
  pending name may already be absent. The lock-held absence barrier described
  below syncs that observed absence before cooperating mutations, but does not
  establish that the failed finish was inspected or otherwise completed.
  Operators must retain state and quiesce writers through explicit inspection
  and finish.

  `infra/chezmoi/README.md` documents these retries and limits. The existing
  local wrapper and newly built retained reviewed bundles already include
  `target_exchange.py`; the v2 bundle receipt includes component bytes.
  Existing retained bundles keep old code, not this correction, and must not
  be edited to update it. Bundle consistency is not executable authentication.
  This is unexecuted source work, not filesystem or crash qualification.
  That correction added no owned-target protocol, successor, old-rollback
  retirement or apply gate. Next implement the explicitly reviewed identity-bound ownership
  and successor protocol, including its mutually exclusive pending transition,
  legacy mutator and guarded-apply gates, local and reviewed-remote caller
  closure, and separately authorized crash qualification. No shell commands,
  tests, lint, builds, syntax or diff checks, fixtures or operations ran.

  Cooperating absence barrier, source implementation only:
  `sync_engine.py` pins the source-marker parent and its mount, checks the held
  lock inode and lock mount by descriptor and no-follow name, checks the target
  pending name by directory-relative no-follow stat, fsyncs the parent, then
  rechecks binding and absence. Errors refuse without removing state. It is
  called under the existing nonblocking source lock by normal/fresh sync and
  recovery, `guarded_apply.py`, mutating `source_transition.py` operations,
  `source_merge.py` same-filesystem staging, and target-exchange prepare.
  Exchange commit/rollback/finish apply it when the pending name is absent;
  when present, their existing owner-specific checks retain and validate it.
  Lock-held source snapshots and previews also use it. Lockless preview and
  no-lock recover-only no-op do not mutate the live source; fresh lock creation
  can precede the barrier. The barrier needs a readable parent directory and
  working directory fsync, not `O_NOATIME`; unsupported or failing filesystems
  refuse. It makes observed absence durable only if the filesystem honors fsync;
  it is not proof of inspection, ownership or protection from uncooperative
  writers. Older code and raw chezmoi bypass it.

  Source-review follow-up: `target_exchange.py` now pins the source-marker
  parent and held lock and checks their identity and common mount before
  `prepare` creates a transaction or stage, again immediately before that
  creation and before writing its controls. Commit, rollback and finish pin
  and recheck the binding before mutation and at later transition boundaries.
  A mismatch refuses without removing existing artifacts. This is the existing
  exchange-specific same-mount requirement; the general absence barrier still
  permits a separately mounted lock and binds its mount independently.

  The barrier's directory-fsync requirement also affects disposable source
  validation: normal `scripts/lib/remote-sync.py` runs a fresh source sync in
  its controller temporary directory before transport, and local `install
  --dry-run` runs sync against its temporary preview source. An unsupported
  temporary filesystem can therefore stop those paths under their existing
  cleanup behavior. The remote controller chooses `/tmp/opencode` if present,
  otherwise Python's temporary-directory default; local preview uses `TMPDIR`
  or `/tmp`. Lockless live-source preview still does not acquire a live lock
  or prove durable live-marker absence. Remote install dry-run does not invoke
  the normal remote validation. These are source-derived dependencies, not
  test results.

  The ordinary and reviewed remote allowlists already carry the modified
  `sync_engine.py`, exchange and guarded-apply imports; reviewed mode also
  carries transition and merge. The separate remote recovery bundle copies
  `sync_engine.py`. New reviewed receipts cover these bytes; existing retained
  bundles remain old code and are not upgraded. No shell commands, tests,
  builds, lint, syntax/diff checks, fixtures or operations ran. Next independently
  review and separately qualify the barrier and the target exchange, then
  implement the connected ownership/successor and rollback protocol.

  **Frozen reviewed-baseline enrollment and restoration, source implementation
  only:** `infra/chezmoi/lib/target_exchange.py` exposes `enroll`,
  `inspect-ownership` and `restore-ownership` through the existing local and
  reviewed-remote exchange wrapper. Enrollment requires explicit consent,
  quiescence and stable UID/mount assertions, a finished reviewed create or
  replacement, unchanged committed inode topology and decision/plan, and a
  current complete v2 journal and unchanged selected static desired/source
  observations. Replacement revalidates the retained original inode and
  independent backup; creation binds reviewed absence. It exclusively creates
  a private source-sibling ownership root under the existing lock and fsyncs
  its parent. A self-inode-bound enrollment record retains the exact identity,
  lock, source parent/mount, transaction intent, finished marker and target
  provenance. Matching bytes or a marker alone do not confer authority.

  Presence of that root, including unknown or partial entries and symlinks,
  now blocks cooperating source sync/recovery, source staging/transition,
  snapshots/previews and guarded apply via `sync_engine.py`'s target gate.
  Legacy target prepare/commit/rollback/finish also refuse under the lock,
  including already-prepared transactions. Unknown and incomplete roots remain
  in place; no creator-less gate or cleanup is introduced. The explicit
  restoration command writes a separate self-bound intent, reuses the reviewed
  transaction's identity-checked rollback/finish under the same lock, and
  retains a completion record only after restored topology and archived marker
  verification. Inspection reports verified state or unverified partial names;
  retry resumes recognized pre/post leaf and finished-marker states. Failure
  during root/control creation can leave an incomplete gated root requiring
  separate manual review. The gate remains after restore until the separately
  authorized release described below completes.

  This is a usable **single frozen baseline and one restoration**, not an
  ongoing version chain: no mutable HEAD, successor publication or rollback
  across successors is implemented. Normal apply is
  still unrestricted when no root exists. Raw chezmoi, older code/bundles,
  uncooperative writers and hostile same-UID actors bypass cooperative
  protection; stable UID/mount, quiescence, and filesystem rename/fsync support
  are assumptions. A newly built reviewed remote bundle already includes both
  changed Python modules and the wrapper in its v2 transport receipt; old
  retained bundles remain old code. `infra/chezmoi/README.md` gives the exact
  commands and availability impact. Source/Git reads only:
  `git status --short --branch -- infra/chezmoi/lib/sync_engine.py
  infra/chezmoi/lib/target_exchange.py infra/chezmoi/lib/guarded_apply.py
  infra/chezmoi/README.md docs/architecture/managed-lifecycle.md`. No tests,
  builds, lint, syntax checks, fixtures, product commands or operations ran.
  Next independently review and separately qualify this baseline, then build
  identity-bound successor HEAD/intent/archive transitions and head-only
  rollback without weakening the retained gate or adopting by content.

  **Baseline source-evidence and release correction, source implementation
  only:** `cutover_plan.py` emits v2 journal evidence as JSON arrays without
  changing `Transaction.read()` tuple decoding; `target_exchange.py` compares
  plan fields and selected entries in their canonical JSON shape. Enrollment
  additionally requires the exact selected regular source leaf to have a
  matching complete-v2 journal file entry, current file evidence, selected
  payload content/mode and desired semantics. Empty journals, unjournaled or
  drifted leaves and opaque journals do not authorize enrollment. A retry of
  an observed `RESTORED.json` now pins and fsyncs that control, its directory,
  the finished rollback marker and source parent before reporting success.

  `release-ownership` requires separate explicit authorization and revalidates
  the completed restored baseline, original/backup and exact control inodes.
  Under the existing source lock it records a self-bound release intent and
  exclusive source-sibling release gate, moves the owned root to a deterministic
  no-replace archive, fsyncs it, hard-links the verified gate into that archive,
  fsyncs the archive, and unlinks only the verified source-side gate link.
  Archive and parent are re-fsynced and checked. The existing lock-held
  `target_absence_barrier` now checks absence of both ownership root and release
  gate around the parent fsync for normal cooperating mutations; owner-specific
  release/recovery retains access to its recognized gate. This covers normal
  and fresh sync, guarded apply, transition/staging, snapshots/previews and
  legacy target mutation callers through their existing gate paths. Interrupted
  release can retry with original root/gate, archived root/gate, two matching
  gate links or only the retained archive link. Partial, unknown or conflicting
  state refuses without cleanup. After release, ordinary unrestricted apply is
  not safe existing-home convergence. Raw chezmoi and older code bypass the
  protocol, and actual filesystem, fsync and power-loss behavior is unqualified.
  The local wrapper and reviewed remote component allowlists already include
  these modules; retained older bundles remain unchanged. No tests, builds,
  lint, syntax checks, fixtures, product commands, live operations or Git
  mutations ran. Next independently review and separately qualify this release,
  then implement reviewed successor HEAD and head-only rollback transitions.

  **Source-transition retry durability correction, source implementation
  only:** `infra/chezmoi/lib/source_transition.py` now revalidates its pinned
  intent inode, exact known links, parent/stage identities and old/new topology,
  then fsyncs the intent and both directories before continuing a commit or
  rollback from any recognized orientation. It repeats the checks and fsyncs
  before accepting completion, including after an exchange succeeded but its
  directory fsync failed. A `finish` retry recognizing an already released
  marker also rechecks and fsyncs those inodes/directories before success;
  inspection remains read-only. Unknown names, contradictory links/topology,
  changed data or fsync errors refuse and retain artifacts. A failed finish
  can leave its source pending name absent; absence is not proof the archive
  marker is durable or that inspection occurred. All source readers/writers
  must remain quiescent through explicit inspection and finish.

  This is an actual correction to the existing local and retained-reviewed
  remote `chezmoi-source-transition` caller, not a target successor. Both
  reviewed bundle allowlists already include the modified module; previously
  retained bundles keep their older bytes. Normal source sync and the separate
  source transition remain blocked while the target ownership root exists.
  A changed desired payload therefore cannot become a journal-backed successor
  by simply reusing the frozen v2 source. Further, a successor would move the
  baseline's recorded target inode away from the location required by
  `load_ownership`/`ownership-status`; the present baseline restore and release
  logic cannot classify or roll back that new history. No successor, mutable
  HEAD, coordinated source/journal/target transition or head-aware rollback
  was added. Next implement those as one identity-bound, reviewed and
  interruption-classified operator flow; do not bypass the source freeze or
  treat matching bytes as authority. Source reads/searches only; no commands,
  tests, builds, lint, syntax checks, fixtures, probes or operations ran.
  Filesystem and crash behavior remains unqualified.

  **Source-transition relink and release gate, source implementation only:**
  `infra/chezmoi/lib/source_transition.py` now revalidates and fsyncs the
  intent, recognized links, exact marker-absent source/journal topology and
  both directories before either pending relink on commit/rollback retries.
  `finish` publishes and fsyncs an exclusive source-side release link to the
  bound intent before moving the pending link into the stage. It retains the
  gate until the stage's release marker and an archived gate link have been
  revalidated and fsynced, then removes only the recognized source link and
  rechecks/fsyncs its absence. Recognized pending-plus-gate and released-plus-
  gate interruptions can retry finish; unknown names, links and topologies are
  retained. If unlink succeeded but a later check/fsync failed, the source gate
  can already be absent; stage evidence was synchronized before unlink and
  the next cooperating lock-held absence barrier synchronizes and rechecks
  absence before mutation. A later mutation can invalidate a finish retry;
  absence does not prove the operator inspected or saw success.

  `infra/chezmoi/lib/sync_engine.py`, `target_exchange.py` and `source_merge.py`
  connect that gate to the actual sync/recovery, guarded apply, target exchange,
  staging, snapshot and preview callers, including target-owner barrier paths.
  The existing normal/recovery remote engine and freshly built reviewed
  component closure include these changed modules. Older bundles/code, raw
  chezmoi and noncooperating readers/writers do not enforce this gate; older
  finish operations cannot acquire the new guarantee retroactively. Keep all
  readers/writers quiescent through inspection and resolution. V2 journal
  handling and opaque preservation are unchanged. No runtime, filesystem or
  crash qualification is claimed; independent review and separately authorized
  validation remain necessary. The target successor gap remains open.

  MIME runtime preservation, source implementation only:
  `packages/theme-runtime/.local/libexec/dragon/mime-defaults` retains its
  existing missing-only MIME selection, protected defaults/removals and
  first-existing desktop-ID behavior. Before an actual update it creates a
  private 0700 `XDG_STATE_HOME/dragon/mime-defaults` transaction, fsyncs the
  old regular file and new staged file, and records UID, home, config/data/
  state paths, directory and inode identities, mode, group and digests.
  The pending record precedes publication. A no-replace rename publishes a
  new target; exchange publishes a replacement while retaining the original
  inode in private state. `inspect`, `resume` of an already-published pending
  update and explicit `rollback` use the MIME lock; rollback verifies both
  inode identities, metadata and contents, and uses no-replace or exchange
  to retain the displaced result. Unknown or changed state is retained.
  Existing targets with symlinks, multiple links, ACLs/xattrs or special mode
  bits refuse; same-filesystem rename support and private user-owned state
  directories are required. Directory ctime/mtime and crash/power-loss
  guarantees are not claimed. This is not an off-filesystem backup.

  `guarded_apply.py` now supplies the same selected-home XDG state directory
  to MIME as to the icon helper; existing `install` and remote callers invoke
  it unchanged. The desktop manifest already delivers the helper, and the
  remote bundle copies selected payloads. Apply holds the source lock, then
  acquires the MIME lock; direct recovery acquires only the MIME lock.
  `infra/chezmoi/README.md` supplies commands and explains pending and changed
  states. Quiescent personal writers and a trusted stable UID/namespace are
  assumptions, not enforcement. Other source effects, unrestricted apply,
  theme/icon/Zoom post-actions and broader ownership remain unresolved. This
  helper and recovery flow have not been run or crash-qualified.

  MIME source-review follow-up: before another update the helper validates
  retained completed publication, rollback and cancellation artifacts and
  their retained inode; incomplete, unknown or changed transaction names
  refuse without deletion. An explicit rollback can close a complete
  pre-pending intent in the unchanged prior orientation. Resume/rollback check
  the exact permitted names and destination marker before mutation, including
  interrupted recognized orientations. No-additions convergence makes no new
  transaction. Target and staged regular inode inspection now applies the
  same 64-bit Linux x86_64/aarch64 ioctl contract as `sync_engine.py`,
  rejecting unsupported flags and fsxattr fields; unreported filesystem
  metadata and layout remain outside the contract.

  MIME provider discovery retains first matching desktop-ID and `TryExec`
  behavior, and parses the supported freedesktop `Exec` quoting/field-code
  subset without shell evaluation. It checks both `env` and its literal
  assignment-wrapped program; PATH assignments, env options, shell/known
  indirect wrappers and D-Bus activation remain unsupported. It reports
  missing providers using only known policy category/candidate IDs, never
  arbitrary personal preference or policy text. Executable presence is not a
  launch guarantee. Both local and remote callers still use the installed
  helper and selected-home state path. This follow-up remains source-only:
  no actual initialization, retry, recovery or provider selection was run.

  Completed MIME history now revalidates the config directory's device, inode
  and user without requiring its historical mode/group to match, while
  retaining existing state-root, transaction, marker, artifact and stage
  checks. Active publication and recovery still require the full recorded
  directory identity; historical records are not rewritten. `TryExec` now
  receives the same Desktop Entry string escape decoding as `Exec` before a
  literal executable lookup, with malformed escapes refusing that entry and
  no shell or field-code expansion. Both normal caller paths are unchanged.
  This correction is source-only and does not qualify recovery or launch.

  This is **not** identity-bound ongoing target ownership, reviewed multi-entry
  adoption, or recoverable normal convergence. The clean-home path still uses
  normal chezmoi apply after sync, now under the lock; it has not been
  qualified. A concrete blocker is that an existing source can contain
  unselected entries and chezmoi control files, scripts or `exact_` attributes;
  unrestricted apply can change targets outside any selected source journal or
  single-leaf review. Existing target directories may also be chmodded, and
  post-apply helpers have independent runtime effects. Source bytes or matching
  target bytes cannot authorize these operations. Next implement a target
  ownership journal and a reviewed, bounded publication/recovery protocol that
  covers the actual rendered target set, shared-directory metadata, new paths,
  retained backups and post-apply effects, then wire both callers to that
  protocol. Do not treat the coordination marker or a successful raw apply as
  adoption. Raw chezmoi and other noncooperating readers/writers do not obey the
  lock. Filesystem fsync/crash behavior and the clean-home and repeat paths
  remain unqualified. Source evidence: read the target recovery/exchange,
  cutover planner/review, source transition, manifest/render pipeline, callers,
  bundles and existing sync Bats source; inspected official chezmoi apply and
  source-attribute documentation. Git/source commands were `git branch
  --show-current`, `git rev-parse --short HEAD`, scoped `git status --short`,
  scoped `git diff --stat`, and `rg -n` searches for markers, locks, caller
  wiring and post-actions. A search for
  `packages/hyprland/.local/libexec/dragon` found no such directory; the actual
  theme-runtime helper paths were searched separately. No tests, lint,
  diff-check, syntax checks, builds, fixtures or product operations ran.

**Next actionable work:** complete independent review of the new Git package
source and, with separately scoped authorization, qualify fresh installation,
verified install/hold repeats, apt upgrade, collision refusal and
interrupted-state preservation. The focused offline upgrade assertion (row 5)
does not establish these behaviors.
Repair and migration of old hard-link or unknown states remain manual review;
no automatic repair or adoption is implemented.
For row 13, verify the retained managed guards and source-only recovery on
final code. Preserve unsupported journals, unknown targets and personal state;
no automatic adoption or destructive retry.

## Qualification and operating boundary

Completion requires each of the three incumbent hosts to function for its declared role
and retained capabilities, independently of legacy provisioning: clean-home
acceptance with Stow absent, repeat convergence and interruption/recovery
for managed operations on the final post-deletion revision, with appropriate
native package, boot, user-session and hardware qualification. A working
desktop, source sync, empty pending tier, static check or legacy-seeded home is
not fleet acceptance. Missing evidence or deferred checks keep the gate open.

Native qualification is **blocked/deferred**. Repository-only changes do not
authorize live host, SSH, native package, VM, service, boot, apply, cutover or
destructive target operations; each needs scoped approval. Do not stage, commit,
push or open a PR without a request.

Before asking for execution approval, freeze the exact candidate revision and
review each baseline host's inventory tuple (host/transport, account, home and
source), platform facts, retained capability selections and incumbent owners.
Review exact provider packages/builds and activation contracts against that
baseline; unresolved selected AUR/script tiers, platform compatibility, or
swww ownership must fail closed, not default to an unreviewed replacement.
Get separate approval for read-only inspection on each native target and any native clean-home run or
other mutation. Specify the exact target, allowed operations, preserved state
and stop conditions. A disposable check would not qualify a native target
or authorize cutover.

The managed installer is not a conversion path for a previously provisioned
host. Handle any such host manually, case by case, under separate approval.
Keep personal data, unknown ownership and independent backups intact. There is
no recovery or host execution authorization in this document.

**Historical source-ledger restoration:** inspection was limited to repository
source and Git state. No tests, lint, syntax checks, builds, fixtures, runtime
plans, package or service operations, live inspection, SSH, VM, apply or
cutover were run. Current-tree validation of the implementation, real
repeat/upgrade behavior, source and target recovery, clean-home flows and
native incumbent fleet qualification remain deferred; earlier reference-checkout
results are historical and are not asserted for this tree.
