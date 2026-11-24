# Managed lifecycle contract and parity closure ledger

This is the canonical source-level lifecycle contract and continuation of the
existing numbered closure ledger. It is intentionally incomplete: the
preserved reference checkout contains the detailed historical decisions,
evidence and qualifications. Historical observations are not evidence for this
working tree. Reconcile material details against that reference before closing
an item; do not substitute a new plan or treat this summary as certification.

## Priority and authority

Supported outcome parity and cohesive replacement come before unrelated
features. The order is retained capability parity, independent managed
install/update/recovery, safe cutover and qualification, removal of obsolete
legacy provisioning, and qualification of the final post-deletion revision.
Guards and deprecation are not retirement. Preserve required outcomes, not
obsolete implementations. Omarchy reconciliation, duplicate-writer removal,
corrective refactoring and cohesive desktop orchestration are in-scope when
they close retained parity gaps. Unknown compatibility or providers are
blocked, not guessed. Unrelated platforms and speculative features remain
deferred.

Ansible owns system policy and activation, chezmoi owns declared static user
files, and runtime components own generated state and mutable preferences.
Each retained capability needs a per-host provider, payload, activation and
verification owner. A UI is not a second provisioner; static reconciliation
must not continually overwrite runtime or personal state. Selected package
groups are required, including selected AUR and script tiers: missing providers
must fail closed. Host extras need explicit disposition, not silent omission.
Declared pins and upstream-tracking inputs must be distinguished; convergence
alone is not reproducible package-version or byte-for-byte evidence.

The active acceptance fleet is `firedragon` (Arch laptop and desktop, including
AMD/ASUS, power and networking), `ubuntu-mobile-dev` (Debian-family desktop),
`microdragon` (Debian-family server), and
`opencode-runtime` (Debian-family local container, without inappropriate boot
or desktop activation). Their inventory and source must be reinspected rather
than inferred from historical matrices. The later recorded firedragon power
disposition removed selection of unsupported hibernation on the audited
zram-only laptop; it does not authorize swap, resume or boot changes.
Archived `hosts/legacy/{dragon,goldendragon}` remain archives, not active
targets. The separate mobile profile is not an Ansible fleet host.

The owner explicitly retired NetBird completely on 2026-11-24. Its repository
integration and historical documentation references were removed. Existing host
services, identities, routing and DNS state require separate authorized
cutover; source removal does not mutate or qualify hosts.

The follow-up documentation cleanup removed obsolete references from
`docs/architecture/{host-bringup-parity-catalog,host-model,hot-path-tranche-5,ownership-review-tranches-1-5}.md`,
`docs/archive/merge-reconcile-2026-11-24/{chezmoi-README,host-bringup-parity-catalog,managed-lifecycle,theme-manager-contract}.md`,
`docs/archive/migration-2026-05/MIGRATION-RECONCILE-2026-05-11.md`,
`docs/design/install-elevation.md`,
`docs/retirement/parity-2026-11-09/{README,legacy-to-managed,matrix,ubuntu-mobile-dev}.md`,
and `docs/runbooks/opencode-runtime-dragonarchy.md`. Offline checks matched the
305 retained audit IDs and classifications and resolved 212 referenced host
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
OpenCode integrations. The two headless hosts remain `core_cli` only; retirement
of unconditional legacy development-tool bootstrap there is not permission to
remove existing tools or personal state.

## Parity and retirement closure ledger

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

Desktop stop still fails closed and stops no units, Debian
smoke remains legacy-driven and unqualified, `guarded_apply` lacks complete
target/generation authorization, and clean-home, recovery, repeat convergence
and final native qualification for all four hosts remain outstanding. These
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
gaps, then separately authorize cutover/recovery and four-host qualification.

### Serial regression remediation — 2026-11-24 (source checkpoint at `f95a534`)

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
post-deletion qualification on all four hosts. No live apply, SSH, VM,
Docker, package, service, boot or host cutover ran.

These are the original task IDs, not new work items. **All remain open for
fleet closure.** Row 2 had a bounded, reviewed repository and isolated
acceptance in the reference; that did not qualify native apply or cutover.
Other historical bounded evidence likewise does not establish current-tree
correctness. Update the existing row with exact paths, commands and results,
remaining blockers and next action when work advances.

| ID | Retained outcome and remaining closure |
| --- | --- |
| 1 | Separate static inputs from runtime exclusions, including generated theme, GTK and launcher state. Carry exclusions across retained payloads and qualify initialization, refresh and personal-state preservation without competing writers. |
| 2 | **Source change only; acceptance open.** `infra/chezmoi/lib/host_selection.py` now selects `infra/chezmoi/manifests/devtools-desktop.manifest` only for Hyprland; `infra/chezmoi/manifests/devtools-core.manifest` retains nvim, OpenCode, tmux, lazygit, yazi and fastfetch settings for both headless and desktop selections. The desktop manifest moves Kitty, Zed, Alacritty and Fcitx5 unchanged, including Kitty color/font and Alacritty font/backup exclusions and separate font defaults; `infra/chezmoi/README.md` updates the manifest table. Native `kitty-terminfo` remains in core package groups for remote terminals and does not require GUI config. Local sync, normal remote bundle planning and frozen target sync, and reviewed remote bundle/planner/render/candidate/merge derive paths through the shared selector; the separate mobile profile is unchanged. Existing retained bundles keep their older code and selection; rebuild and review rather than edit them. A headless sync of a prior v2 source will prune matching journal-owned, now-unselected GUI source entries (nonempty directories remain); drift blocks reconciliation and unjournaled personal/runtime entries are retained. Selection does not clean home targets or establish ownership/adoption: retained unjournaled source entries can still be applied by ordinary chezmoi, and normal local/remote apply and post-actions are not safe existing-home cutover. Review source and targets, preserve independently and obtain separate authorization before any migration or apply. Shared `packages/zsh/.config/zsh/functions/misc-utils.zsh` joins string `part.text` values from JSON text events using `jq -j` with no inserted separator; malformed text and error events fail with fixed diagnostics, unrelated events are ignored, and function-local `pipefail` rejects producer or parser failure before copying or emitting a completed script. The inspected [OpenCode V2 renderer](https://github.com/anomalyco/opencode/blob/88ca792e024aa2085fa6e15288be37037c4871d2/packages/cli/src/run/noninteractive.ts) emits text events as incremental slices, including reconciled suffixes; this is source evidence for that revision, not a guarantee for other CLI versions or a proof of model output correctness. A sentinel preserves captured trailing newlines while the subshell returns the pipeline status; no temporary file is created. Captured partial output is explicitly untrusted and displayed as hexadecimal bytes on stderr; successful piped output remains raw. Interactive copy reports only `wl-copy` acceptance; if unavailable or failing, the captured script is displayed as hexadecimal bytes on stdout rather than executing generated terminal controls. `od` is required only when hexadecimal display is needed; its absence or an output failure is reported without raw fallback. Display can enter terminal scrollback, clipboard retention and external-program diagnostics are not controlled. `packages/zsh/.config/zsh/profile.zsh` preserves explicitly set browser variables, including empty values, and defaults unset variables to Vivaldi only with a display and executable `/usr/bin/vivaldi-stable` available on PATH; display variables do not prove a live session. The attempted Wayland/X11 dispatch in `packages/tmux/.tmux.conf` was reverted to its previous xclip-only vi-y binding: a tmux session may retain a server desktop's stale Wayland display after an SSH attach, and a failed pipe cannot be replayed to a fallback. The incidental final newline added by that prior edit remains the only tmux diff; the available patch format cannot remove it. Xclip may be absent or fail on headless/Wayland systems and its inherited X11 display may likewise be stale; actual external delivery and safe client-specific clipboard routing remain unresolved. Official tmux [3.2a](https://github.com/tmux/tmux/blob/3.2a/window-copy.c) and [3.4](https://github.com/tmux/tmux/blob/3.4/window-copy.c) source show `copy-pipe` launches an asynchronous job and separately calls `paste_add`; clipboard failure does not remove the internal buffer. Other versions and terminal clipboard settings remain unqualified. Source reads/searches, official upstream reads and Git inspection only; no tests, syntax checks, builds, probes, sync or apply run. Existing `tests/shell/remote-sync-check.py` fleet manifest-set assertion and desktop fixture assume older manifests/selection and need later review alongside current selector requirements; do not weaken assertions. Next: remove that incidental tmux newline with a suitable editor, independently review shell failure handling, safe display and clipboard routing, update stale fixtures/assertions only with justified user-visible acceptance coverage, then obtain scoped approval for isolated and native qualification. All four hosts, cutover/recovery and final revision remain unqualified. |
| 3 | Supply all selected desktop runtimes and coherent launcher/plugin releases with supported platform facts and fail-closed providers. Reconcile installed helpers and actual runtime compatibility; package admission alone is not native readiness. Decide retained host extras separately. |
| 4 | Preserve GitHub/Gist credential-helper precedence and which helpers receive approved credentials. Resolve `gh`, libsecret and Secret Service availability without silently changing authentication policy. Explicitly resolve retained `gum` and `libinput-gestures` scope. The repeat/upgrade blocker below is critical. |
| 5 | Deliver retained development tools and CLI workflows on selected hosts with explicit providers and safe incumbent ownership. Preserve personal managers, project choices and history. Qualify clean-home execution, updates, cutover and recovery; headless hosts remain core-only as stated above. |
| 6 | Curate static user payloads, helpers, themes and hardware inputs without importing mutable state or checkout-dependent links. Qualify installed clean-home payloads and ownership; system-scoped SDDM and polkit are not user-manifest omissions. |
| 7 | Retain selected launcher, menu, shell and helper outcomes with coherent compatible inputs and runtime owners. Resolve unimplemented actions and supported behavior explicitly; qualify real menu actions, personal preferences and old-owner cutover. Do not revive the retired Elephant Copilot plugin. |
| 8 | Establish one appropriate session owner for launchers, clipboard and retained hardware/desktop services, with safe activation and recovery. Existing unit declarations or active status do not establish UI, plugin, focus, clipboard or hardware readiness. |
| 9 | Reconcile retained system services, networking, printing, Docker, usershares, multilib, application defaults and Zoom where selected. Preserve personal settings and existing service/data ownership; qualify native activation and incumbent recovery. Vendor browser lifecycle effects and Docker's normal networking/security effects must not be hidden. |
| 10 | Close remaining system and desktop policy, keyboard, app/tray/helper, icon, firewall and hardware gaps with declared owners and explicit dispositions. Validate actual platform facts and preserve customization; source wiring is not native evidence. |
| 11 | Establish non-fingerprint Hyprlock PAM ownership from actual supported package/platform policy and retained authentication requirements. Do not assume a legacy PAM file works across distributions; separately qualify authentication. |
| 12 | Preserve theme publication, rollback, runtime preferences and live effects under a coherent owner. Qualify installed selection, undo, refresh, personal-state preservation and recovery; do not claim whole-session rollback from a file transaction or infer system SDDM ownership from user theming. |
| 13 | **Historical verifier split only; successor publication and acceptance open.** `infra/chezmoi/lib/target_exchange.py` factors reviewed transaction/backup provenance from live topology and makes the existing ownership loader verify the bound enrollment transaction, review, original backup, finished marker and frozen retained pre-enrollment inode separately before its unchanged live-target topology check. This is connected to existing ownership operations, not a successor command or authorization; `infra/chezmoi/README.md` documents the distinction. Existing source/target reservation, image, cancellation and release controls remain in place. The loader still refuses a displaced enrolled target; no HEAD, source/journal/target/HEAD publication, generation history or head-only rollback exists. Normal apply and legacy transitions remain gated. Source and Git reads only (`git status --short --branch -- infra/chezmoi docs/architecture/managed-lifecycle.md; git branch --show-current; git rev-parse --short HEAD`: `main`, `dbc382d`, with pre-existing dirty work); no tests, builds, lint, syntax checks, fixtures, probes, downloads, product commands or host operations ran. Next independently review the verifier split and implement an identity-bound history/topology state machine, coordinated commit/recovery/rollback and final fleet qualification. Preserve unknown, v1 and incomplete journals; never silently decode or upgrade them. |
| 14 | **Source change only; acceptance open.** `.github/workflows/validate.yml` manifest-check no longer downloads or installs yq: it uses `scripts/lib/manifest-toml.sh` to require the first PATH-selected mikefarah yq v4, checks jq on PATH, and passes the resolved yq path to both subsequent checks. Bundle enumeration, group enumeration and group lookup now propagate parser errors instead of silently swallowing them; existing manifest and bundle assertions and job dependencies remain. Source inspection only; the job and checks were not run. Runner-image metadata listing these tools is not a future availability guarantee: missing or incompatible tools fail the job without bootstrap. `tests/docker/debian-headless/Dockerfile` remains a stale CI risk: it exercises legacy `install.sh` and does not explicitly install jq or mikefarah yq before `scripts/install/install-deps.sh`'s `manifest_validate` requires both; this is not a test failure or authorization to remove the lane or assertions. Next, replace legacy-dependent CI acceptance with meaningful managed clean-home, Stow-seeded cutover, repeat-convergence and recovery checks while preserving assertions; separately approved native package, boot and session qualification and final post-deletion qualification remain open. |
| 15 | After retained outcomes and recovery are proven, trace and remove obsolete legacy execution, fallback dispatch, Stow ownership, migrations, fixtures, CI dependencies and instructions. A guarded legacy installer is not the permanent recovery path. Qualify the final revision after deletion. |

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
Another worker was editing package upgrade paths during this work, so the
playbook checks do not establish a stable final combined snapshot; rerun them
after those edits finish. No host operations ran. These offline checks do not
qualify real hardware, cutover or fleet acceptance; those remain open.

### Rows 4–8, 10, 13–15: combined offline checkpoint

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
source-only description below that retained every completed transition receipt.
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

**Open blockers:** desktop `stop` currently fails closed and stops no units;
session ownership, progression and recovery remain unsolved. The managed
Debian smoke still uses a legacy driver, and its fixture distro/provider is
unsupported; Docker, VM and native qualification were not run. The existing
`guarded_apply` target/generation authorization gap remains. No clean-home
fleet, cutover, recovery, repeat convergence, hardware or final post-deletion
qualification is established.

**Next:** establish identity-bound session ownership and safe stop/recovery;
design and verify target/generation-bound guarded apply; replace the
legacy-driven Debian smoke with supported managed clean-home and recovery
acceptance without weakening assertions. Independently review the ACL and
profile transitions and rerun their full suites after the final refinements.
Obtain separate authorization for native and live qualification, then complete
all four hosts and the final post-retirement revision.

## Current source checkpoint

The implementation checkout contains substantial uncommitted work, not a
qualified baseline. The following observations are source inspection only and
must be rechecked as concurrent work proceeds:

* **Rows 7/8/10, desktop power and window controls, source implementation
  only:** `packages/quiet-orbit/.local/bin/dragon-orbit-status` now reads power
  once on system-monitor startup/reconnection, rather than waiting for a bus
  signal; the existing telemetry timer does not poll power. Its inotify watch
  includes the runtime power journal and parent, so atomic `effects.json`
  replacements by the policy, including the battery-monitor notification
  action, trigger a fresh read. The existing system-bus signals continue to
  invalidate power. Status reads no longer chmod the journal directory or
  lock; the watcher ignores attribute events, matching
  named journal content/structural events and watched-directory removal or
  replacement instead. `dragon-orbit-action` action 12 runs the existing
  disable command, then creates and removes a uniquely named empty directory
  under the user-owned runtime directory as an explicit named CREATE event,
  including after failure or no-op. It does not touch the policy journal or
  recursively remove anything; an interrupted or failed cleanup may leave
  that private directory for inspection. A refresh-request error is
  reported without masking an earlier disable error. This is an invalidation
  only, not another policy owner.
  Failed readback, a failed event watch or a retired system monitor reports
  power unavailable; starting `dbus-monitor` does not prove bus acceptance,
  and subsequent stream failure invalidates the initial successful read.
  Journal-watch recovery requires a later filesystem event; custom bus
  addresses retain the existing no-path-retry limitation. Native delivery of
  provider signals, loss/restart behavior and action failure remain unqualified.
  `battery-monitor.timer` already runs every 30 seconds after its initial
  minute, and its journal saves can trigger reads; no new polling timer was
  added. Current `session-core.manifest` delivers Orbit and native bindings to
  both Hyprland desktops, while `host_selection.py` selects
  `session-battery.manifest` only for declared battery capability:
  `firedragon` selects battery/ASUS; `ubuntu-mobile-dev` selects PPD but not
  battery. The shared journal helper is delivered on both desktops, but its
  battery actions remain unavailable without the declared capability, not
  inferred from PPD. `hyprland.lua` loads the bindings and autostart
  reaches `dragon-desktop-session` and `dragon-quiet-orbit.service`.
* The unsafe class-regex `pkill` binding in
  `packages/hyprland/.config/hypr/lua/bindings.lua` is now native
  `d.window.close()` on Super+Q: it requests closure of the active window,
  not termination of every matching application process and not delayed
  forced termination. Super+W remains the explicit native force-kill binding.
  `git show 9130ea2` shows Super+Q was originally a close binding before the
  class-wide command; that commit also introduced Super+C close. The legacy
  `keybinds.conf` and `keybinds-clipboard.conf`, plus history `aae4bc9` and
  `26150fd`, retained three ambiguous overlaps. The user selected “Minimize;
  move exit”: `packages/hyprland/.config/hypr/lua/bindings.lua` retains
  **Super+Shift+M** for the minimized-workspace toggle and moves direct
  `uwsm stop` session exit to **Super+Ctrl+Alt+M**, removing the obsolete
  overlap comment. The selected power menu's logout path remains unchanged.
  The user also selected “Close; move copy”: the same `bindings.lua` retains
  **Super+C** for close and moves universal copy, still sending Ctrl+Insert,
  to **Super+Ctrl+C**; its obsolete overlap comment was removed. The matching
  shortcut entry in `packages/hyprland/.config/clipse/README.md` was updated;
  the legacy-oriented README's other content was not reviewed for accuracy.
  The user selected “Monitor; move group (Recommended)”: the same
  `bindings.lua` retains **Super+Tab** for the next monitor and moves the next
  grouped window to **Super+Ctrl+Tab**, removing the obsolete overlap comment.
  **Super+Alt+Tab** remains the previous grouped window and **Super+Shift+Tab**
  remains the previous monitor. Actual native dispatch and the changed
  shortcuts require separately authorized qualification. Source inspection
  found no existing managed binding for the new exit, copy or group shortcuts;
  mutable personal inputs can add bindings and have not been qualified. These
  decisions used source reads and
  `git status --short --branch`, `git diff` and `git worktree list` only; no
  tests, builds, lint, syntax checks, fixtures, probes or live operations ran.
  Source/Git reads only: `git status --short --branch`, `git log`/`git show`
  for the bindings, and `cat`, `rg`, `sed` and file reads of the paths above,
  the power helpers, scene, inventory and reference ledger. One `rg` included
  nonexistent `hosts/ubuntu-mobile-dev` and exited 2 after printing other
  matches; inventory host vars were read separately. No tests, lint, syntax,
  builds, probes, product commands or native operations were run. The
  feedback-loop correction likewise used only source and Git reads; event
  masks, initial/replaced journal handling, temporary-marker cleanup, error
  precedence and installed callers have not been executed. Next:
  independently review the source refresh/failure path and separately
  authorize real desktop, shortcut, personal-binding, battery,
  event-loss and cutover/recovery qualification. These rows and fleet closure
  remain open.

* **Rows 7/8/10, battery panel and keyboard brightness, source implementation
  only:** `scripts/theme-manager/dynamic-monitors` delegates its selected
  battery/AC transition to `scripts/hardware/power-saving-mode` instead of
  separately writing panel and keyboard brightness. Under the existing
  `dragonarchy-power/lock`, the power policy now keeps one panel baseline and
  independent battery 40% and manual 30% intents. The effective target is the
  lowest active cap and the captured baseline: ending either layer keeps the
  other, and ending the last restores the baseline only if actual brightness
  still equals the last applied/read value. A different readback relinquishes
  that episode rather than overwriting a personal adjustment. The independent
  ASUS keyboard-backlight receipt retains battery-off/restore behavior; an
  absent keyboard is not fabricated. Panel and keyboard identity include the
  resolved sysfs path, device/inode and maximum. Missing, ambiguous, changed,
  invalid or unreadable devices fail closed and preserve existing receipts.
  The panel floor is one native brightness unit; keyboard off remains zero.
  Writes record a pending intent before touching hardware and verify identity,
  source and readback afterward. An interrupted/ambiguous write leaves a
  pending receipt for manual review, not an automatic retry or claimed
  restoration. Comparing readback cannot detect a personal change that returns
  to the same value, and the sysfs read/check/write is not atomic against
  uncooperative writers. Native panel brightness keys now use the same
  exclusive journal lock as the manual and monitor panel transitions. Before
  a key write, the owner records the selected device identity, observed value
  and requested direction in `panel_key_pending`; an existing
  panel effect is marked as a personal override in that same publication.
  Pending policy or key writes and changed panel identity block the key; a
  pending key also blocks managed panel transitions, without blocking
  independent profile, Bluetooth or keyboard effects. A verified key readback
  removes only its intent and preserves an existing override, so ending that
  policy episode does not restore over the key choice. An interruption,
  mismatch or uncertain write preserves the intent for review, even when
  readback later happens to match. The key passes the original native
  `brightnessctl` relative `+5%`/`5%-` operation under the lock; it records
  the validated observed result before clearing the intent rather than
  guessing a target or imposing the policy panel floor. Old v2 absolute-target
  key intents remain readable but block pending review. Native success and a
  direction-consistent readback are not atomic proof against external writers.
  The WOB client is called before releasing that same lock, preventing a later
  cooperative key from sending WOB before an earlier key's delayed feedback.
  WOB failure is reported separately and does not relabel a completed hardware
  write as failed; the WOB client's existing absent-renderer behavior remains.
  Key journal acquisition waits up to five seconds, then reports failure
  without a hardware write; separate key processes need not acquire in input
  order. Uninterruptible filesystem operations may outlast the deadline.
  First use prepares a private unique directory containing an exclusively
  created, held lock and synced ownership marker, then publishes the complete
  candidate with `renameat2(RENAME_NOREPLACE)`. A simultaneous first writer
  opens the winner's lock rather than adopting an unmarked live directory.
  Interrupted or losing candidates remain for review; no unknown candidate is
  cleaned automatically. An existing unmarked directory or a marked directory
  with no lock remains preserved and refused by all journal writers, including
  manual and thermal profile writers. These changes prevent adoption of
  ambiguous state. Read-only status still never
  creates or reconciles journal state. The monitor now reads and reconciles its
  policy-authoritative source under the journal lock at the existing five-second
  interval, before handing that source to the brightness transition. A later
  brightness call rereads under the lock and uses the handed-off source only
  as an expectation, never as an older journal event. If source observation
  fails, the monitor reports it and defers brightness. A separate fresh
  display-only sysfs read chooses the layout refresh, requiring an identifiable
  system battery and external supply; it never enters the journal or authorizes
  a brightness write. If that read is unavailable or invalid, the watch loop
  uses an explicit unknown state rather than assuming AC. External-only
  layouts and an available explicit internal refresh still apply. With mixed
  outputs and automatic internal refresh, the internal rule is omitted and
  external outputs begin at the rightmost observed internal edge using its
  current x, width and scale; only valid untransformed internal geometry is
  accepted. If that geometry is missing, invalid or transformed, the mixed
  layout is deferred rather than guessing positions. Internal-only automatic
  layout remains unchanged until the source is known. In a safe mixed layout,
  `dynamic-monitors` applies the external subset transiently and never
  replaces the complete `monitor-runtime.lua` with partial rules. The existing
  file is preserved without assuming its connector identities still match
  after hotplug; if none exists, none is fabricated. On compositor reload,
  the retained file may therefore be stale or absent and transient external
  positions may be lost until a complete layout can be selected.
  `packages/hyprland/.config/hypr/hyprland.lua` refuses a transient partial
  layout when any captured personal monitor rule exists: replaying those
  rules could change the omitted internal output, and their selectors cannot
  safely be assumed not to match an external. Normal complete layouts still
  reapply personal rules last. The transient path uses a distinct compositor
  function so an older loaded consumer cannot silently ignore its guard.
  Before a transient update, the monitor now also uses the complete
  publication path's existing runtime-file check: a symlink or an existing
  file without the managed marker is preserved and the update is refused.
  A missing file or marked file passes that check without being created or
  rewritten by the transient path. The marker is not authentication, the
  path checks are not atomic against replacement, and the file's current
  contents do not prove which rules the compositor previously loaded.
  This conservative refusal leaves the current
  layout and runtime file alone; external placement is deferred. Geometry is
  a snapshot and cannot protect against concurrent personal or compositor
  changes; a failed compositor call can have partially applied effects.
  While mixed layout is deferred for unsafe internal geometry, the existing
  watch poll compares internal connector/right-edge readiness and reconsiders
  only when that signature changes; successful layouts are not continuously
  re-enforced. Invalid or unavailable explicit internal modes and refused
  transient layouts are not reapplied until source or refresh preference
  changes or the owner restarts; monitor hotplug already restarts the owner.
  Source observation continues on the existing poll. Panel and keyboard transitions acquire the journal
  separately and nonblocking, so lock contention cannot hold the layout loop
  waiting for a manual hardware operation and a panel failure does not suppress an independently safe
  keyboard restoration. A malformed shared journal still blocks both, because
  safely saving either would otherwise overwrite unknown receipt contents.
  Their errors are aggregated. Pre-write source mismatches are returned as
  75 (panel), 76 (keyboard), or 77 (both); pre-acquisition journal contention
  uses 78, 79, or 80 for the corresponding device set. If source mismatches and
  contention occur together, the contention code covers their retryable set;
  stderr retains each reason. Other independent errors are still reported.
  The helper also returns per-device `ok`, `retry` or `error` outcomes with
  details. The monitor retries only the identified safe devices at most twice,
  one existing poll apart; it retains and reports each permanent failure even
  if another device's retry succeeds. A permanently failed device is excluded
  from subsequent source-transition attempts until owner restart and review.
  Exhaustion of proven pre-write contention or source-mismatch retries is
  retained and reported separately, without labeling the effect permanently
  failed: a later successfully observed source transition starts a fresh
  bounded attempt for that effect. A successful attempt on that later source
  clears the prior exhaustion report; it does not prove convergence on the
  earlier source. Each newly unresolved effect also attempts a critical
  notification bounded by five seconds; delivery failure is reported on stderr.
  This retained failure state is in memory, not a durable recovery record;
  the underlying pending/unknown receipts remain preserved independently.
  Pending or otherwise ambiguous failures are not blindly retried; permanent
  failures require review and owner restart. Layout remains
  independent, and earlier recorded effects can remain in place. The
  nonblocking guarantee applies only to journal lock acquisition, not to
  filesystem operations or the existing hardware subprocess timeouts once a
  transition has acquired it.
  The firedragon drop-in selects the five-second battery policy; the shared
  service's default leaves it off on the non-battery `ubuntu-mobile-dev`.
  Source/Git inspection only: `git worktree list`, `git status --short --branch`
  for these two scripts and this ledger, plus `rg` and reads of the helpers,
  drop-in, manifest and inventories. No tests, builds, lint, syntax checks,
  fixtures, probes or live operations ran. Next: independent source review
  and separately authorized contention, interrupted-write and display
  qualification. This source update changed
  `scripts/theme-manager/dynamic-monitors` and this desktop/hardware ledger
  only. `git worktree list`, `git status --short --branch -- scripts/theme-manager/dynamic-monitors docs/architecture/managed-lifecycle.md`,
  `git show HEAD:scripts/theme-manager/dynamic-monitors` and targeted `rg`
  and source reads traced the watch loop, baseline, compositor consumer and
  hotplug restart. No tests, builds, lint, syntax checks, fixtures, probes or
  live operations ran. Next: independent source review and separately
  authorized mixed-topology, personal-rule, refresh and restart qualification.
  The subsequent partial-layout correction changed
  `scripts/theme-manager/dynamic-monitors`,
  `packages/hyprland/.config/hypr/hyprland.lua`, and this ledger section.
  `git worktree list`, `git status --short --branch -- scripts/theme-manager/dynamic-monitors docs/architecture/managed-lifecycle.md`
  and targeted source reads and `rg` inspected the owner, runtime consumer and
  hotplug handler; no executable checks or live operations ran. Next:
  independent source review and separately authorized compositor reload,
  deferred geometry, personal-rule and hotplug qualification.
  The runtime-file guard follow-up changed
  `scripts/theme-manager/dynamic-monitors` and this ledger section only.
  `git worktree list`, `git status --short --branch -- scripts/theme-manager/dynamic-monitors packages/hyprland/.config/hypr/hyprland.lua docs/architecture/managed-lifecycle.md`,
  targeted `rg`, and source reads inspected both layout paths and the
  compositor's rule capture. No executable checks or live operations ran.
  Next: independent review and separately authorized unknown-file, symlink,
  stale-loaded-rule and compositor qualification.
* The power journal now requires an owned v2 marker and a matching policy
  identity, validates directory/lock/receipt metadata and compares its
  previously read receipt before replacing it; first publication is exclusive.
  Existing unmarked `effects.json`/`effects.new`, a changed policy identity,
  or any existing `dynamic-monitors-power` legacy path blocks the affected
  transition without reading or deleting that legacy receipt. The exact old
  `/run/user/<uid>/power-saving-mode.state` also blocks new manual, automatic
  profile and monitor brightness operations via `lstat`, including for a
  symlink, without reading, adopting or deleting it. No automatic
  migration or adoption is authorized, even for an apparently empty legacy
  directory. The marker is cooperative provenance, not authentication against
  another same-UID writer; metadata checks and replacement are not an atomic
  CAS; staged-file and journal-directory fsync are attempted, but filesystem
  and crash durability are not qualified. Legacy or
  interrupted state needs a separately approved quiescent cutover/recovery.
  `session-core.manifest` delivers `dynamic-monitors` and
  `thermal-profile-cycle` and its shared `power-saving-mode` journal helper;
  `session-battery.manifest` delivers the battery timer/helper only for
  battery-capable desktops. The firedragon monitor drop-in sets `MONITOR_BATTERY_POLICY=1`
  and its inventory selects unique panel, battery and ASUS policy. The
  notification action calls the same `manual` function while holding the
  journal; Orbit action 12 calls disable and requests invalidation, and Orbit
  watches `effects.json` while status now reads actual panel brightness.
  `ubuntu-mobile-dev` receives the shared helper for profile journaling, but
  battery operations remain capability-gated; headless selections receive
  neither desktop helper.
  The existing `packages/hardware/.local/bin/power-saving-mode` source symlink
  remains unchanged. Source/Git inspection only; no tests, builds, lint,
  syntax checks, fixtures, product commands, hardware, service, Ansible,
  SSH or live operations ran. Next: independent source review and separately
  approved isolated multi-order/override/failure and native hardware,
  metadata, old-receipt cutover and recovery qualification.
* **Profile and Bluetooth pending intents, source implementation only:**
  `scripts/hardware/power-saving-mode` retains the existing v2 completed
  `profile` and `bluetooth` receipt shapes and adds separate
  `profile_pending`/`bluetooth_pending` records before enable or restore
  writes. Each records operation, observed and intended values, original
  baseline, reason, source and device identity. Profile identity contains
  the selected backend and executable identity, plus ASUS's resolved kernel
  profile path and inode; Bluetooth records BlueZ adapter path and address.
  Before and after writes the policy checks source, identity and readback.
  Failure, timeout, interruption, an unexpected comparison or ambiguous
  result leaves the complete pending record for explicit inspection: later
  operations on that effect refuse rather than infer whether it succeeded.
  Successful verified enables publish the existing completed shape; verified
  restores remove it. External value changes now refuse restoration instead
  of reporting success after silently discarding the receipt. Existing
  completed v2 receipts remain readable without adopting unmarked legacy
  files. Bluetooth restore now checks for a pending intent first and, only
  when no completed Bluetooth receipt exists, returns without querying BlueZ.
  An owned receipt still requires adapter discovery, address comparison,
  source and readback checks and a recorded restore intent; a pending intent
  still blocks. Enable behavior and legacy/unknown journal guards are
  unchanged. Source inspection of `scripts/hardware/power-saving-mode`, the
  battery-warning caller and Orbit/legacy action references, plus
  `git worktree list`, targeted `git status --short --branch` and `rg --hidden`,
  is the only evidence for this follow-up. No tests or executable checks ran;
  BlueZ availability, interrupted writes and native recovery remain
  unqualified. Next: independent source review and separately authorized
  adapter-loss and pending-receipt qualification.
  Source reconciliation retains completed receipts and records
  `profile_invalidated` on a source transition observed under the journal lock, missing prior source,
  or receipt/source mismatch. That durable invalidation remains through later
  source changes, even if asusd returns to the old applied value; it blocks
  policy apply/restore until reviewed. Matching values are not renewed ownership.
  An observed profile value different from the completed receipt likewise
  records `external-change` invalidation before refusing; a later return to the
  applied value cannot revive that receipt's restoration authority.
  This deliberately defers automatic profile convergence across such a
  transition when a receipt remains.
  Manual operations report aggregate profile/panel/Bluetooth failures and
  continue independent effects only after reloading the unchanged journal
  snapshot; an unknown or externally changed journal blocks the rest.
  `scripts/hardware/thermal-profile-cycle` takes the same journal lock for
  user-selected ASUS/PPD writes, including the non-battery desktop. An
  explicit set/cycle invalidates any completed profile receipt, including a
  same-value selection, before a write; it records `profile_pending` with
  operation `select`, user reason, source (`none` for a non-battery host),
  backend and device identity before a native write. A timeout, interrupted
  call or unverified result leaves that intent and any invalidated receipt
  intact. Existing low-battery automatic and
  notification-action callers use the same power policy functions. PPD's
  executable identity is not proof of a particular D-Bus service instance;
  neither it nor ASUS/BlueZ identity checks serialize external daemons or
  arbitrary personal tools. Comparisons are not atomic hardware CAS, and a
  daemon can still act after a readback. Source transitions that occur
  entirely between lock-held observations, including while a lock is busy or
  an observer is delayed or terminated, cannot be detected. An unlocked
  warning fallback is reported but cannot safely be attributed to a receipt
  created while the lock was unavailable; it is not replayed. A source change
  and return in any such gap can therefore leave an existing receipt apparently
  valid. Legacy receipts cannot prove earlier unobserved transitions. The journal fsyncs its staged file
  and directory, but crash durability, old-receipt recovery and physical hardware
  behavior remain unqualified. No automatic recovery of a pending intent was
  introduced. Source inspection of the profile and battery callers, manifests
  and this ledger, plus `git status --short --branch -- scripts/hardware/power-saving-mode
  scripts/hardware/thermal-profile-cycle scripts/hardware/battery-monitor
  infra/chezmoi/manifests/session-core.manifest
  infra/chezmoi/manifests/session-battery.manifest docs/architecture/managed-lifecycle.md`
  and `git worktree list`, confirmed the implementation worktree and its dirty
  paths only. No executable checks or native operations ran. Next: independent
  review of these interruption and invalidation paths, then separately
  authorized isolated and native qualification.
* **Ordered power observations and native lock, source implementation only:**
  `scripts/theme-manager/dynamic-monitors` obtains its policy observation from
  `scripts/hardware/power-saving-mode` while the latter holds the journal lock;
  the manual, automatic, warning-action and thermal-selection callers likewise
  reconcile fresh source reads under that lock. The thermal cycle also chooses
  its next profile under the lock rather than using a pre-lock profile read.
  `scripts/hardware/battery-monitor` does not replay its warning's older
  observation after waiting. Layout-only one-shot/suspend reads and the warning
  fallback are not ordered power-journal events. Ordering only covers successful
  cooperative observations and saves, not physical events, external daemons,
  process termination, filesystem failures or unobserved round trips.
  Native ASUS/PPD writes take the journal lock first, then
  `native-profile.lock`: `scripts/hardware/thermal-profile-cycle` opens verified
  private runtime and power directories without following their final symlinks,
  validates the held journal inode and the native lock's owner, type, single
  link, mode and path identity, rejects aliases, and creates a missing lock
  exclusively. It never chmods an existing directory or lock. Unknown or
  replaced lock paths fail without a native write; an already published pending
  profile intent is preserved. These checks are cooperative, not protection
  from an arbitrary same-UID writer racing path replacement. Native lock and
  journal behavior remain unexecuted and require independent review plus
  separately authorized isolated and native qualification. Source reads and
  `rg -n 'battery_status\(|reconcile_source\(|source_is\(|power_source\(|--monitor-source|--monitor-power|set_profile\(|set_native_profile\(|--automatic-profile|--warning-enable|--observe-source|native-profile\.lock' scripts/hardware scripts/theme-manager/dynamic-monitors packages/quiet-orbit/.local/bin`
  traced the callers. `git status --short --branch` for these four scripts and
  this ledger showed the scripts modified and the ledger untracked;
  `git worktree list` confirmed the relocated `release-sanitized-main` tree.
  No executable checks or live operations were run for this source batch.
* **Battery warning independence, source implementation only:**
  `scripts/hardware/battery-monitor` first makes a bounded, nonblocking attempt
  to read and record source under the journal lock, then attempts the low-battery
  warning before automatic profile work, even when the power journal, old manual
  receipt or automatic profile is blocked. If the attempt fails, it reports
  the error and makes an unlocked read for the warning only. Warning-action and
  automatic workers make fresh lock-held observations rather than replaying
  that earlier value against possibly newer ownership. Inaccessible or failed
  source recording cannot establish whether an intervening transition affected
  a receipt; it is not evidence that restoration remains safe.
  Its automatic/action journal acquisition is
  nonblocking, so a held journal cannot indefinitely postpone that warning.
  Its separate private `dragonarchy-battery-warning-v1` runtime record and
  lock contain notification episode state only, not hardware ownership.
  Initial creation now locks and initializes a private temporary inode before
  Linux `renameat2(RENAME_NOREPLACE)` publishes it; competing initializers
  cannot observe an empty record or replace a pre-existing file/symlink.
  Interrupted unpublished temporary files may remain for inspection. A
  delivered/attempted warning is limited to one per low episode; explicit
  notification-service failure is reported and retried no sooner than five
  minutes using the existing timer, at most three attempts per episode; a
  timed-out wait reports unknown delivery and is not re-prompted during that
  episode. An unknown or corrupt
  warning record itself fails closed and is preserved, so warning delivery is
  then unavailable pending review. A selected power action marks handled only
  after `manual` succeeds; failure attempts a critical user notification,
  reports errors and preserves any partial effects, without repeatedly
  prompting in the same episode. If the notification server cannot report the
  action failure, the error remains on the service's stderr. Episode state is
  runtime-local and subsequent in-place updates are not crash-qualified.
  `battery-monitor.service` now allows three minutes. The warning wait is
  bounded to 35 seconds, the synchronous selected-action child/process group
  to 45 seconds plus up to five seconds to reap after termination, the failure
  notification to five seconds, the source-observation child to five seconds
  plus up to five seconds to reap, and the separate automatic-profile child to
  20 seconds plus up to five seconds to reap. The nominal worst path is
  therefore 125 seconds before scheduling and filesystem overhead, below the
  service limit. This avoids summing the existing 20-second per-command limits:
  a manual operation may enumerate multiple Bluetooth adapters and invoke
  `busctl`, profile and brightness commands repeatedly, as well as wait on
  the native-profile lock. Deadline termination reports failure, never marks
  the action handled, and does not intentionally discard existing receipts.
  Profile, Bluetooth and panel writes now record a pending intent before
  their managed hardware calls, but a timeout still leaves an unknown outcome
  requiring review. A machine crash can exceed the journal's established
  durability, external owners are not journaled, and an uninterruptible
  process or filesystem operation can still outlast the nominal deadline.
  Neither kill/reaping nor service timing is native-qualified.
  **Brightness-key and Orbit snapshot source follow-up:**
  `packages/hyprland/.config/hypr/lua/bindings.lua` routes both native
  brightness keys through the installed `dragon-orbit-action`, which calls
  `power-saving-mode` for one explicit backlight-device write and readback,
  sends the verified percentage to the existing WOB client, and emits the
  existing event-only power invalidation. A failed or uncertain write also
  emits invalidation and reports failure on stderr and, when available, by
  notification; WOB or event delivery can independently fail. No retry or
  second hardware owner is introduced. The panel selector uses the declared
  battery panel on firedragon; a non-battery desktop accepts only a unique
  backlight and reports a missing or ambiguous device rather than inventing
  battery support. Panel `brightnessctl` operations use the backlight class.
  `power-saving-mode status`, used by Orbit status and action 11, now reads
  without creating the journal directory, lock, marker or receipt and without
  reconciling source. An absent journal is reported as absent; existing
  journals require the established metadata, marker, identity and content
  checks under a nonblocking shared lock. Legacy, unknown or busy state is
  unavailable rather than adopted. Battery, native profile and panel
  readback are separate snapshot components: a missing, ambiguous or
  unreadable panel is explicitly unavailable without hiding valid journal
  ownership or disabling recovery for a declared battery policy. Battery and
  profile read failures are likewise reported separately. Snapshot
  `brightnessctl` and PPD subprocess reads use three-second individual
  deadlines; uninterruptible filesystem access is not bounded by these.
  The structured status retains component errors and owned effects and now
  includes a concise two-line summary for Orbit and action 11 instead of raw
  JSON. Battery-less snapshots leave battery-savings actions unavailable.
  A selected non-battery liquidctl backend can use the independent unique
  panel key path without claiming native profile readback or battery support;
  liquidctl remains unsupported for battery policy.
  Action 12 attempts a critical notification for failure or partial
  restoration, reports notification failure separately and preserves the
  original failure. After successful manual operations, the CLI releases the
  journal and reports observational component failures in its structured
  output instead of treating telemetry as operation failure. Action 12 reports
  unavailable post-action readings as such, without calling the completed
  operation partial; its notification is best effort. Genuine effect errors
  remain failures, and post-action observations can race later changes.
  The selected battery warning calls `manual` directly, while Orbit status and
  action 11 use the read-only status path. The retained but unselected legacy
  Waybar configuration calls status and disable and was not changed.
  The notification cannot guarantee delivery.
  `dragon-orbit-status` retries a busy snapshot on the existing journal
  writer's lock-close event, not on every close; read-only snapshot closes
  cannot feed that event back into another read. No new polling or service
  was added. Snapshot components and hardware identity comparisons are not
  atomic against external writers or source changes. Cooperative key and
  panel-policy writes serialize; non-cooperating tools can still race them.
  Event loss, a disappearing lock, and an unavailable
  system bus or filesystem watch can leave status unavailable or stale.
  Directory/marker absence and later creation can race a snapshot. These source
  changes do not qualify hardware, event delivery, cutover or recovery.
  Source reads and `git worktree list`, `git status --short --branch`, and
  targeted `rg` inspected the bindings, Orbit callers, power/thermal helpers,
  manifests and host selections. No tests, builds, lint, syntax checks,
  fixtures, probes, product commands or live operations ran. Next: independent
  source review and separately authorized contention, feedback-loop,
  multi-device and selected-desktop qualification.
  The review follow-up changed `scripts/hardware/power-saving-mode`,
  `scripts/hardware/thermal-profile-cycle`,
  `scripts/theme-manager/dynamic-monitors`,
  `packages/quiet-orbit/.local/bin/dragon-orbit-status` and
  `packages/quiet-orbit/.local/bin/dragon-orbit-action`, plus this desktop/power
  ledger subsection. Source reads, `git worktree list`, targeted `git status`
  and `rg` traced the selected manifests, preflight and actual callers; no
  tests, builds, lint, syntax checks, fixtures, probes or live operations ran.
  Next: independent review and separately authorized panel-loss, mixed-effect
  failure, action-notification, liquidctl and desktop qualification.
  The panel single-writer follow-up changed `scripts/hardware/power-saving-mode`
  and this desktop/power ledger subsection. `git worktree list`, targeted
  `git status --short --branch`, `rg --hidden` and source reads traced native
  bindings, Orbit actions, panel selectors and policy writers. No executable
  checks or live operations ran. Next: independent review and separately
  authorized rapid-key, contention, interruption, legacy-journal and
  selected-hardware qualification.
  The subsequent initialization, native delta and WOB-order correction changed
  `scripts/hardware/power-saving-mode`,
  `packages/quiet-orbit/.local/bin/dragon-orbit-action` and this desktop/power
  ledger subsection. `git worktree list`, targeted `git status --short --branch`,
  `rg --hidden` and source reads inspected the existing callers, journal,
  warning-state publication pattern and WOB client. No executable checks or
  live operations ran. Next: independent source review and separately
  authorized concurrent first-use, interruption, native delta and WOB
  qualification.
  The next source follow-up changed `scripts/hardware/power-saving-mode`,
  `scripts/theme-manager/dynamic-monitors`,
  `packages/quiet-orbit/.local/bin/dragon-orbit-action` and this desktop/power
  ledger section. `git worktree list`, targeted `git status` and `rg`, and
  source reads traced the manual CLI, Orbit action, battery caller and
  per-effect retries. No executable checks or live operations ran. Next:
  independent review and separately authorized restore/telemetry and
  source-transition contention qualification.

* **Rows 7/8/12, Hokum desktop palette, source implementation only:**
  the selected provider is `infra/ansible/roles/packages/vars/hokum.yml`'s
  Hokum 0.1.3 commit `541ce948545c3084dd84dbb3c4b9f694b90ef4dc`, plus
  `files/hokum/notification-center.patch`; the official
  [v0.1.3 tag](https://api.github.com/repos/anomalyco/hokum/git/ref/tags/v0.1.3)
  identifies that commit. Pinned upstream
  [`docs/theming.md`](https://github.com/anomalyco/hokum/blob/541ce948545c3084dd84dbb3c4b9f694b90ef4dc/docs/theming.md),
  [`docs/themes.md`](https://github.com/anomalyco/hokum/blob/541ce948545c3084dd84dbb3c4b9f694b90ef4dc/docs/themes.md)
  and [`src/theme.rs`](https://github.com/anomalyco/hokum/blob/541ce948545c3084dd84dbb3c4b9f694b90ef4dc/src/theme.rs)
  specify KDL tokens, base inheritance, bundled-name precedence, custom path
  references and personal config overrides. Upstream
  [`src/watch.rs`](https://github.com/anomalyco/hokum/blob/541ce948545c3084dd84dbb3c4b9f694b90ef4dc/src/watch.rs)
  watches the selected direct theme file; its reload reads the current config,
  not a new theme selection. The local patch makes Reload report invalid config
  and script errors and updates both UI owners.
  `packages/theme-runtime/.local/bin/theme-bootstrap` derives a Capsule-based
  KDL theme from each validated selected or retained palette and publishes
  `current/.dragon-hokum-theme.kdl` with
  `current/.dragon-hokum-theme.owner` in the existing file transaction. This
  covers bootstrap, live/offline selection, refresh, preview, undo and old
  retained generations without rewriting historical snapshots. An absent pair
  is created exclusively; a partial, symlinked, foreign, hard-linked or
  content-changed pair is refused rather than adopted. Before replacement both
  are rechecked; the owner receipt is cooperative provenance, not a security
  boundary, and the checks and multi-file publication are not atomic against
  uncooperative writers. Existing transaction rollback and recovery records
  include both outputs; the native reader changes below are intended to prevent
  cooperative readers of the identified managed file from seeing an intermediate
  generation during publication or rollback.
  `packages/hokum/.config/dragon/hokum.defaults.kdl` and
  `packages/hokum/.local/libexec/dragon/hokum-prepare` select that absolute
  path only while exclusively seeding an absent personal `config.kdl`, after
  checking the theme and receipt under the existing shared publication lock
  and refusing unresolved `.recovery-*` records. Preparation opens that lock
  read-only with `O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC` before its existing
  regular-file, owner and single-link descriptor checks and shared flock, so a
  FIFO without a writer is refused rather than blocking on open. The adjacent
  managed theme and receipt reads already use the same nonblocking, no-follow
  open flags and reject nonregular descriptors before reading; their existing
  regular-file reads remain unbounded. Preparation now reads the defaults before
  acquiring the publication lock, using a no-follow, nonblocking open and a
  1 MiB limit. It requires a user-owned regular single-link leaf and user-owned
  non-symlink parent, compares named and opened inode and metadata before and
  after reading, and rechecks the names after acquiring the lock. Changed,
  oversized, symlinked or otherwise unknown inputs are refused without modifying
  them. The selected manifest maps the regular repository defaults file to a
  regular chezmoi entry, not a `symlink_` entry; a personal symlink or hard link
  at the destination is therefore preserved but no longer accepted for seeding.
  This is a sampled snapshot, not protection from later uncooperative writes or
  ancestor replacement. Regular-file I/O or metadata operations can still block
  on some filesystems, but the defaults byte read no longer holds the publication
  lock. The lock-open and defaults changes have not been tested, built, linted,
  syntax-checked, or run against a fixture or live service.
  Existing configurations, tokens, rules and
  personal theme choices are never rewritten; users of existing Capsule or a
  custom theme do not automatically follow Dragon colors and must explicitly
  choose the generated theme path if desired. If `config.kdl` is absent but
  legacy `settings.json` exists, preparation refuses to seed: upstream would
  otherwise migrate those preferences, but seeding suppresses that migration.
  It neither migrates nor deletes the old file. A fresh no-config activation
  before successful theme bootstrap fails rather than inventing a palette.
  The unit now runs `hokum-prepare --exec` as its main process: preparation
  failures exit 78 and `RestartPreventExitStatus=78` suppresses automatic
  retries; successful preparation execs the same Hokum service. This avoids
  three automatic attempts from one early activation. Repeated external D-Bus
  activation can nevertheless exhaust the existing start limit.
  `packages/hyprland/.local/bin/dragon-desktop-session` asks the already
  selected Hokum owner to reload after successful bootstrap on start or restart;
  a failed bootstrap no longer causes an explicit reload. It still attempts to
  start Hokum so independent personal themes are not blocked. After a successful
  bootstrap and before that start request, it now requests
  `systemctl --user reset-failed dragon-hokum.service`: this clears failed/rate
  state without restarting a running owner, allowing the selected session to
  retry after early activation exhausted the limit. Failure is reported along
  with other session failures. This is a bounded session-start action, not a
  recovery-completion watcher; concurrent activations can exhaust the limit
  again. The separate running-daemon recovery wakeup is described below; a
  stopped daemon is not automatically started on manual recovery completion.
  `scripts/theme-manager/lib/live.py` returns the synchronous session effects
  to `packages/theme-runtime/.local/bin/theme-bootstrap`, which runs them after
  releasing `.theme-bootstrap.lock`. This includes select/apply/preview/undo/
  revert, install's apply, and background effects; `--no-gui` still skips them.
  The separate user-owned `current/.theme-operation.lock` serializes the
  complete cooperative command and its effects so a later command cannot
  overtake an earlier refresh; it is checked as a regular, user-owned,
  single-link inode and is not the lock a Hokum reader would acquire. A live
  effect failure still reports after publication; the added lock order is
  operation then publication. Reentrant personal session hooks that invoke
  theme-bootstrap while an effect waits for them could still block on the
  operation lock; the managed wallpaper, Walker and Orbit entrypoints inspected
  do not directly invoke theme-bootstrap. The pinned upstream
  `theme::available()` reads gallery titles directly, `source()` formerly
  collapsed read errors into `Option`, `resolve()` follows up to four
  KDL-parsed base references, and `config::load_src()` substitutes Capsule on
  resolution failure. The selected
  `infra/ansible/roles/packages/files/hokum/notification-center.patch` now
  routes gallery titles and each resolved theme source through
  `files/hokum/managed-theme.rs`. File reads first try to open the existing
  user-owned, single-link `.theme-bootstrap.lock` without following its final
  symlink, take a shared flock, and verify its named inode. Under that lock a
  direct managed path, a canonicalized symlink alias, or an alias with the same
  current inode is identified as managed. The reader then validates
  the current and snapshots directories, checks for `.recovery-*`, and reads
  the user-owned single-link output and owner receipt while the lock is held.
  It compares the entire receipt with the v1 header, lowercase SHA-256 of the
  exact output bytes and final newline; malformed or mismatching receipts are
  refused without rewriting either file. Descriptor and named-inode metadata
  are checked after the reads for replacement or sampled content changes.
  These checks do not defeat uncooperative writers. No lock is held during
  synchronous session effects.
  Independent themes are eligible only if the followed input is a regular
  file, matching upstream `theme::find()`. Metadata and a nonblocking open plus
  descriptor check reject FIFOs and devices; opening and reading independent
  bytes happen outside the publication lock. After opening, a second lock and
  inode/path classification distinguish a managed input before the independent
  descriptor is read. An uncooperative path swap remains outside the guarantee;
  some filesystems can still block on metadata, open, or regular-file reads,
  but those independent byte reads do not hold the publisher's lock.
  Personal KDL is not rewritten. Resolution carries a distinguished managed
  problem through inherited themes and managed KDL parse errors. Cold service
  startup exits 78 rather than accepting Capsule, Reload reports the managed
  problem, and the overlay and settings keep their last accepted state. The
  gallery skips and logs managed errors instead of reading the partial file.
  D-Bus Reload and SetDoNotDisturb now wait for the actual overlay callback's
  applied/refused/stale result; a refused or superseded load is an error, not
  a successful DND response. An applied result carries the overlay's DND
  value. The D-Bus DND property reads the same shared aggregate updated by the
  overlay rather than a separately stored speculative value. Notification
  content is not returned. Settings receives the same configuration request,
  subject to its own revision check; an overlay acknowledgement is not proof
  that the settings window has rendered.
  The pinned provider patch now uses `watch::Config::validate()` for service
  startup, bus requests and both UI owners: config problems, script read
  failures and script compile errors are refused before either owner adopts
  the new loaded state. The overlay compiles the script under its revision
  gate before changing theme, active script or DND; a refused or stale callback
  preserves the previous visual/routing state and keeps history retention
  closed. Settings validates and prepares its gallery before taking the gate,
  then checks the revision again before replacing its state; it may show an
  error without adopting the rejected state. This also prevents
  `reject_config()`'s error-reporting callbacks from applying the refused
  config. Cold service startup now exits 78 for invalid script or other
  invalid config as well as managed-reader failures; it does not invent a
  prior active script or theme. Both upstream headless entry paths likewise
  validate one `watch::load()` and exit 78 on failure before constructing their
  UI; that same validated load supplies settings state or cards sizing and
  state. This applies to Rune's other headless flags as well as `--snap`.

  The patched upstream `config::text()` now distinguishes an absent config from
  an unreadable, redirected, nonregular, foreign-owned or replaced config or
  native config directory.
  Its latter errors become fatal load problems consumed by service startup,
  Reload, the overlay and settings; settings edits also refuse them instead of
  writing defaults. A truly absent config can still use defaults or migrate a
  valid existing `settings.json`. Migration creates `config.kdl` exclusively,
  reports read/parse/write failures and preserves the original legacy file
  rather than renaming it; a failed write can leave the newly created partial
  config for explicit inspection. The selected `hokum-prepare` continues to
  refuse seeding when a legacy file exists.

  The same provider source now closes an in-process history-retention gate at
  the beginning of every `watch::load()`, including Reload, watcher and settings
  reloads. Only the overlay accepting the newest load with valid config and a
  readable, successfully compiled current script reopens it; stale queued
  loads cannot reopen it. A refused managed/config load also sets the overlay's
  `history_safe` false before returning. `retain_notification()` checks the
  gate while inserting, in addition to the existing opt-in generation and
  script/filter checks. A runtime script failure also closes the gate until a
  later accepted reload. Existing opted-in entries and consent remain in memory;
  the gate does not export or automatically clear them. Script reads distinguish
  genuine absence from dangling links and other errors and reject nonregular
  inputs without a blocking FIFO read. Settings `Edit::open` and native-config
  editor-open failures close the gate, request one fresh load and queue it for
  actual overlay acceptance, and retain the original error in the window. The
  settings UI does not synchronously wait on its own event loop: if that
  request is invalid, stale, or its overlay callback cannot run, history
  remains closed until a later accepted load; there is no unbounded retry.
  The existing aggregate `history_enabled` reports consent, not whether this
  temporary safety gate is open; it does not advertise lost retention as an
  acknowledged delivery guarantee.
  This is not instantaneous detection of external changes: upstream's existing
  fingerprint watcher still observes files on its 700 ms schedule, and changes
  outside its watched graph or permission-only changes that leave its sampled
  modification times unchanged can be missed.

  Overlay configuration holds the history revision gate from current-revision
  validation through application and the acceptance result. Notification
  retention takes the history mutex before the gate, but both retention and
  configuration execute on the single overlay queue; other inspected history
  users do not take the gate while holding that mutex. The gate is not the
  theme publication lock. DND now has its preflight load accepted before
  editing. If preflight, `Edit::open`, save, or the post-save apply fails, it
  makes one fresh load and requests real overlay acceptance, preserving the
  original error and reporting a revalidation failure; it does not retry
  indefinitely or reopen history just because an edit failed. A saved DND
  preference is not rolled back on a later apply failure.

  A subsequent bounded source correction changes
  `infra/ansible/roles/packages/files/hokum/notification-center.patch` and
  `scripts/theme-manager/lib/live.py`. Previously a three-second bus wait could
  return an error while its still-queued notification, center toggle, DND
  preflight or reload callback later ran; a user retry could then duplicate a
  notification or reverse the requested center state. The bus callbacks for
  Notify, ToggleCenter and the overlay `ask` path now race an atomic
  queued-to-started claim against queued-to-cancelled on timeout. A timeout
  winning before execution prevents that callback's mutation; if execution
  already started, or the reply channel closes, the error says the outcome is
  unknown. Cancellation describes only that callback, not a DND preference
  already saved or other independent activity. The atomic protocol adds no
  mutex or publication-lock acquisition. Once an overlay configuration
  callback runs, it queues the settings update itself after `configure`
  releases its revision gate, even if its bus waiter has timed out; settings
  still applies its own revision check. This is not a rendering acknowledgement.
  The actual `dragon-notifications` mutation caller warns that a failed request
  may have taken effect and advises inspecting state before retry; the live
  theme refresh reports effects as failed or unacknowledged rather than
  claiming they necessarily failed. The session owner's request error remains
  a request error, not an assertion that no effect occurred.

  Independent source review additionally adds uncertainty warnings to the
  pinned upstream `hokum dismiss`, `hokum invoke`, and mutating `hokum dnd`
  error paths in `notification-center.patch`; a client-side disconnect can
  hide even the server's started/cancelled distinction. The warnings are
  conservative, including when failure preceded dispatch.

  `packages/quiet-orbit/.config/quiet-orbit/orbit.luau` and `orbit.plm`
  now connect the selected bell and DND actions to Pleamar's `run` completion
  callback with stderr collection. One request is tracked at a time until an
  explicit acknowledgement permits another despite an unresolved earlier one; a
  pending request shows Wait, and a failed or unacknowledged request shows
  Check, opening a labeled, scrollable status panel on the selected monitor.
  An exact pinned-Hokum center cancellation response is identified as
  cancelled; a synchronous launch refusal is a failure; other nonzero or
  missing outcomes, including all DND errors after dispatch, are unknown.
  DND's normal JSON is not mistaken for an error. A later successful callback
  after the warning reports acknowledgement, not rendering. A 15-second
  watchdog does not retry or claim cancellation: its explicit acknowledgement
  says the old request may still run and permits a deliberate later request.
  Old callbacks cannot clear a newer request. The event-driven status watcher
  can update availability and DND but cannot clear the notice or prove the
  request's result. An unavailable owner still permits opening a pending
  notice. Existing `dragon-notifications` arguments and its inherited
  `XDG_ACTIVATION_TOKEN` path are unchanged; neither Orbit nor the status
  panel becomes a notification owner. The existing session manifests already
  deliver the scene, logic and control helper.

  Pleamar's pinned `run` launches on a worker and its completion callback gets
  collected output and exit code; it does not provide an execution timeout or
  a child handle. A logic reload preserves facts but retires callbacks, so a
  pending request becomes an explicit unknown notice. The watchdog and
  acknowledgement do not fence other clients or cancel such work. Result
  matching intentionally treats unrecognized diagnostics as unknown, and a
  client failure before dispatch may be reported conservatively.

  A further source-only review changed
  `packages/quiet-orbit/.config/quiet-orbit/orbit.luau` and `orbit.plm`.
  Fresh process starts no longer invent an uncertain request or require
  acknowledgement when none was observed. Logic reload still preserves a real
  outstanding request as an unknown notice, and preserves an existing notice.
  A full process restart, however, loses both pending and notice facts: if an
  actual request was in flight or its result was already unknown, the new
  process cannot distinguish that interruption from a clean start and does not
  show its warning. The user must inspect state before manually retrying after
  such an interruption. This is a real recovery limitation, not a claim that
  the prior request was cancelled or succeeded. The watchdog is installed only
  if the request is still pending after `run` returns, also avoiding a spurious
  timer if callback scheduling ever becomes synchronous.

  Below 420 logical pixels the bell was hidden, including its Check entrypoint;
  the System button now shows Wait/Check and opens details for a notice there.
  `SUPER+O` opens a notice panel on the focused monitor, where `a` explicitly
  acknowledges and Up/Down scroll. The message no longer has an eight-line
  cutoff. `packages/hyprland/.config/hypr/lua/settings.lua` uses preferred monitor
  mode and allows personal overrides, not a fixed fleet width. Thus accessibility
  at every selected width or height is **not established**: very small surfaces,
  text clipping, keyboard focus, pointer scrolling and actual renderer behavior
  require native qualification. Acknowledgement does not stop a prior request.

  The selected `dragon-notifications` wrapper simply execs the patched Hokum
  binary; it owns no request state. Pinned Pleamar's `run` uses
  [`apart`](https://github.com/k4ditano/pleamar/blob/33b2a81ea5a75a56120680a6aaded9bc4517c0ef/src/platform/mod.rs), which
  gives the child a process group but does not invoke `die_with_parent`; it
  retains a completion callback, not a child handle. `spawn` uses the separate
  parent-death and tracked-child path. The selected
  `packages/quiet-orbit/.config/systemd/user/dragon-quiet-orbit.service` has
  `KillMode=control-group`, but stopping clients cannot cancel a server callback
  that has started or prove its result. `run` inherits the process environment
  with `child_env` overrides, and the wrapper preserves the existing activation
  token path. `packages/quiet-orbit/.local/bin/dragon-orbit-action` creates only
  uniquely named transient power-refresh directories; it is not a request
  journal. `scripts/hardware/power-saving-mode` demonstrates that safely owning
  persistent runtime state requires validated private directory, lock and
  identity handling. A notification marker would additionally need to be
  established before dispatch, coordinate startup, callbacks and explicit
  acknowledgements, and preserve unknown pre-existing personal paths. That
  durable protocol materially exceeds this bounded correction; no marker,
  automatic mutation retry, ownership inference or personal-file cleanup was
  added. A watcher sample cannot substitute for a request result.

  Source evidence: pinned Pleamar
  [`logic_luau.rs`](https://github.com/k4ditano/pleamar/blob/33b2a81ea5a75a56120680a6aaded9bc4517c0ef/src/logic_luau.rs)
  checks permissions synchronously, returns no child handle, starts `run` on a
  worker, sends `(output, exit code)` back to the logic event loop, trims output,
  and appends trimmed stderr after stdout with `errors = true`. Spawn or wait
  errors reach the callback with code -1; timers are minimum 1 ms, dispatched
  on the logic loop, and cancellation removes scheduled timers, not callbacks
  already collected as due. Fresh logic copies facts and the monotonic process
  ID but retires callbacks and timers; the request generation and pending check
  guard late callbacks/timers within a logic instance. The pinned
  [`compiler.rs`](https://github.com/k4ditano/pleamar/blob/33b2a81ea5a75a56120680a6aaded9bc4517c0ef/src/language/compiler.rs)
  handles named column layouts, `view`, `lines: 0`, and key rules; its language
  reference describes wheel scrolling and key names. These are source readings,
  not a syntax or runtime check. For center cancellation, the patch emits
  `center: cancelled before execution` plus the generic warning; pinned
  [zbus 5.19.0 error formatting](https://github.com/dbus2/zbus/blob/zbus-5.19.0/zbus/src/error.rs)
  and Pleamar trimming explain the exact match. DND can emit JSON before an
  error, so every nonzero DND outcome remains unknown. A changed name owner,
  status/connection error, malformed reply, or output failure is likewise
  unknown; the watch can report unavailable or exit and retry without resolving
  an action. Its failure or a silently stalled watch can leave stale availability.
  `dragon-notifications` reads an inherited `XDG_ACTIVATION_TOKEN` for center
  requests, and Pleamar's `run` does not create a fresh press token in the
  inspected path; focus on tokenless/stale-token requests is not established.
  No manifest or pin change was needed; the existing session manifests deliver
  these exact files and the wrapper still execs the selected Hokum binary.
  Review used `git status --short`, `git rev-parse --short HEAD`,
  `git branch --show-current`, and
  `git status --short -- packages/quiet-orbit/.config/quiet-orbit/orbit.luau packages/quiet-orbit/.config/quiet-orbit/orbit.plm docs/architecture/managed-lifecycle.md`,
  `git rev-parse HEAD`, source reads/searches and read-only official
  source/metadata; no tests,
  builds, syntax or lint checks, fixtures, probes, patch application, product
  commands, or live operations ran. Next, separately qualify those paths and
  real multi-monitor, narrow-screen, restart and accessibility behavior.
  This continuation used
  `git status --short --branch -- packages/quiet-orbit packages/hokum/.local/bin/dragon-notifications infra/ansible/roles/packages/files/hokum/notification-center.patch docs/architecture/managed-lifecycle.md`,
  `git rev-parse HEAD`, `git branch --show-current`, and
  `git status --short -- packages/quiet-orbit/.config/quiet-orbit/orbit.luau packages/quiet-orbit/.config/quiet-orbit/orbit.plm docs/architecture/managed-lifecycle.md`,
  alongside source reads and official pinned upstream source. No executable
  validation or live operation was performed.

  Review used `git status --short`, `git branch --show-current`,
  `git rev-parse HEAD`, `git diff -- scripts/theme-manager/lib/live.py`,
  targeted source reads/searches, and read-only pinned Hokum, Rune, Pleamar
  and zbus upstream source; no patch application or executable checks were
  run. Next, separately qualify the connected UI and patch behavior.

  The protocol cannot cancel a started callback, a settings callback already
  queued by it, an independently triggered reload, or a request whose client
  times out or loses its bus connection before the server's own timeout.
  A started callback can still finish after an unknown response. A closed
  channel may also mean a callback unwound after partial work. A DND save can
  precede an unacknowledged apply, and concurrent DND toggle callers can still
  derive the same requested value from the same snapshot. External state can
  change after acknowledgement; queued property signals are not a whole-session
  ordering guarantee.

  A running daemon additionally subscribes to inotify events on the existing
  `.theme-snapshots` directory before an initial reload; creation/removal or
  rename of `.recovery-*` requests a reload of both UI owners. It takes the
  reader lock inside the reload, not while waiting for events, and does not
  recover or poll. This is bounded by filesystem events, not a guarantee of
  automatic recovery: watch setup failure, directory replacement, a stopped
  daemon, or manual recovery that does not coordinate with the publication
  lock require explicit review and another session/reload request. The existing
  upstream 700 ms direct-theme fingerprint remains unchanged and does not watch
  inherited files. Event and existing watcher/reload queues can race each other;
  whole-session visual atomicity and monotonic UI ordering are not established.
  Quiet Orbit consumes `dragon-notifications watch`; no Quickshell notification
  watcher was found in the earlier repository search. The watcher subscribes
  before its initial sample, filters event sender by the sampled unique owner,
  and compares per-owner versions; owner changes trigger a new sample without
  activating a daemon. Previously, a lost final `StatusChanged` emission or a
  stalled subscription could leave a live watcher and stale available status
  indefinitely, because no later event was required. The pinned
  [zbus connection](https://github.com/dbus2/zbus/blob/zbus-5.19.0/zbus/src/connection/mod.rs)
  documents that a full unfiltered queue blocks reception: the existing watcher
  creates its iterator before adding both match rules on that connection, so a
  burst while awaiting an AddMatch reply can also stall setup. Its separate
  query connection does not prevent that setup stall.

  The subsequent source correction changes
  `infra/ansible/roles/packages/files/hokum/notification-center.patch`,
  `packages/quiet-orbit/.config/quiet-orbit/orbit.luau` and `orbit.plm`.
  Hokum repeats its aggregate through the existing status channel after a
  five-second interval, taking the history mutex while reading and enqueueing
  it. Mutations increment and enqueue under the same mutex, so these aggregate
  messages enter that channel in version order; no theme lock is taken.
  The watcher accepts a strictly newer version or an exact repetition of its
  current version and payload from the currently checked owner, forwarding the
  latter as a heartbeat. Older versions and conflicting same-version payloads
  do not refresh the presentation. Version exhaustion retains the existing
  fail-closed owner exit rather than wrapping; a different owner receives a new
  sampled version domain.

  Orbit validates the aggregate types and arms a 20-second watchdog after each
  valid watch line, including unavailable lines. A silent or malformed stream
  invalidates the display, kills only that spawned watch, then uses the existing
  backoff to start another subscribe-before-sample watch; a quiet no-owner watch
  is periodically resampled without activating an owner. Watch and timer
  generations prevent a retired child's lines, exit callback or already-due
  watchdog from reviving or invalidating a newer watch. Unknown availability
  shows `--`, not the Bell/DND value inferred from the internal false default.
  Existing pending/notice action feedback and mutation behavior are unchanged.

  This is bounded convergence under a responsive bus, owner, pipe and Orbit
  event loop, not instantaneous or proven delivery. A blocked setup, stopped
  emitter or failed final emission expires the displayed status and prompts a
  fresh snapshot, but a successful snapshot can appear available again before
  another expiry if signals remain broken. Buffered old output or a stalled
  Orbit event loop can delay expiry; owner validation, snapshot, signal delivery
  and presentation are not atomic, and a replacement can race a displayed
  snapshot. A heartbeat proves neither rendering nor the result of a command.
  The inotify, stale-theme-event and crash-durability gaps remain unchanged.

  Independent source review found that the first heartbeat worker read the
  history mutex directly, without traversing the overlay's notification queue.
  A stalled overlay could therefore keep emitting a stale, apparently available
  aggregate indefinitely, preventing Orbit's silent-watch watchdog from firing.
  The bounded correction in
  `infra/ansible/roles/packages/files/hokum/notification-center.patch` queues
  the heartbeat through the same Rune overlay update path as notification work,
  using `update_if` without requesting a redraw. The worker waits for each
  callback before scheduling another, so a stalled queue has at most one
  heartbeat queued; it periodically checks a weak history reference and exits
  after history disappears, lock/send failure, or callback-channel closure.
  Once executed, the callback reads and enqueues under the same history lock
  as mutations. Pinned Rune
  [`overlay.rs`](https://github.com/anomalyco/rune/blob/c1fd012dd191ea8cc3d4d1c038be455fe4f72298/crates/rune/src/overlay.rs)
  describes and implements queued `update_if` handling for hidden overlays.
  Neither that source reading nor a successful heartbeat proves settings-window
  presentation, rendering, an action result or end-to-end service health. A
  successful initial status snapshot can still display available until the
  watchdog expires when the overlay is stalled; buffered signals and a stalled
  Orbit event loop can delay that expiry. No mutation or activation-token path,
  source pin, lockfile or manifest changed.

  This review used
  `git status --short --branch -- infra/ansible/roles/packages/files/hokum infra/ansible/roles/packages/vars/hokum.yml infra/ansible/roles/packages/tasks/hokum.yml infra/chezmoi/manifests/session-notifications-hokum.manifest infra/chezmoi/manifests/session-core.manifest packages/quiet-orbit packages/hokum docs/architecture/managed-lifecycle.md`,
  `git rev-parse HEAD`, `git branch --show-current`, source reads/searches and
  read-only official pinned Hokum, Rune, zbus and Pleamar source. No upstream
  patch application, tests, build, syntax or lint checks, fixtures, probes,
  product commands or live operations ran. Patch context, compilation and
  actual outage/recovery behavior remain to be separately qualified.
  Source inspection used
  `git status --short --branch -- docs/architecture/managed-lifecycle.md infra/ansible/roles/packages/files/hokum packages/quiet-orbit infra/ansible/roles/packages/vars/hokum.yml`,
  `git rev-parse HEAD`, targeted source reads/searches, and read-only official
  pinned Hokum 0.1.3, zbus 5.19.0 and Pleamar source. No patch application,
  build, syntax or lint checks, tests, fixtures, probes, product commands or
  live operations ran. The existing provider hashes the changed patch into its
  build identity; no source pin, lockfile or manifest changed. Independent
  review and separately authorized native outage, replacement, ordering and
  actual Orbit presentation qualification remain necessary.

  This is a **bounded source slice, not parity closure**. An uncooperative
  concurrent alias/path replacement, an orphaned hard link to an earlier inode,
  or a missing multi-hop dangling symlink when the lock is unavailable cannot be
  reliably identified as managed. Such aliases and replaced directory/lock
  inodes require a stronger coordinated identity protocol; no filesystem
  safety against uncooperative writers is claimed. Native config loading checks
  the `hokum` directory itself, not every ancestor after session preparation;
  concurrent ancestor redirection and preference replacement need stronger
  coordination. Malformed personal
  config that cannot be parsed cannot expose its intended inheritance graph.
  Headless validation is a snapshot, not protection against subsequent external
  changes or against the remaining alias and identity races.
  A process or machine crash can leave prepared recovery evidence or a partial
  migration file; neither the watcher nor the in-memory gate repairs it, and
  theme publication's existing journal is not a crash-atomic durability proof.
  No prior backup is automatically trusted or recovered. The Ansible task
  copies the Rust reader into the exact pinned source before patch/build, and
  `vars/hokum.yml` includes both reader and patch hashes in the source/build
  identity. The patch exposes `ring` 0.17.14 directly for SHA-256; that exact
  version is already in the pinned lock through rustls. The task checks the
  patched lock by removing only Hokum's single direct `ring` entry and hashing
  the result against the original pinned lock before `cargo build --locked`.
  This does not introduce a new transitive package or permit re-resolution.
  Existing selected service, session and manifests remain the callers.
  The local patch's main initialization context was corrected against pinned
  upstream `src/main.rs`, and the nearby bus signal-thread closing context
  against pinned `src/bus.rs`; other patch contexts were inspected without
  applying the patch. Patch application, build, callback behavior and the
  reader/watcher remain unverified.
  The systemd
  [service documentation](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
  says `RestartPreventExitStatus` applies only to the main process, not
  `ExecStartPre`, motivating the main-process wrapper. The palette regex in
  `theme-bootstrap` has the closing `\)` after its six-or-eight-digit
  alternation; the alleged alpha truncation was not adopted as a finding.
  `session-core.manifest` already delivers the engine and
  `session-notifications-hokum.manifest` delivers the defaults, preparation,
  service and control helper; the system provider supplies the patched binary.
  No SwayNC owner is revived. Source/Git reads and official upstream HTTP
  source/metadata only; no tests, syntax, lint, builds, fixtures, product CLI,
  service, live apply or native operations ran. Existing
  `tests/shell/remote-sync-check.py` theme/undo callers were inspected but not
  run; the SwayNC-specific assertions have since been reconciled as described
  below, while other stale desktop assertions remain.
  The subsequent correction was inspected using `git status --short --branch`,
  `git rev-parse HEAD`, `git diff --stat`, targeted `rg` searches and source
  reads in the specified dirty worktree, plus read-only official pinned Hokum
  source and Rune tree metadata. HEAD was
  `dbc382d03da6c32684454ad9dc741df8e54c1aef`; the checkout contained extensive
  pre-existing changes. No patch application, tests, builds, lint, syntax
  checks, fixtures, probes, product commands or live operations ran. The patch
  hash remains part of the existing computed build identity; no pin or source
  hash was changed.
  Next: independent source review of the queue protocol, patch contexts,
  reader identity and watcher,
  address the concrete gaps above, then separately authorized real KDL,
  bootstrap, selected/personal config, refresh, old-generation undo, failure
  rollback, concurrent-writer and native session qualification; this is not a
  parity or recovery certification.

* **Rows 6/12/14/15, retired SwayNC renderer, source only:**
  `scripts/theme-manager/generate-swaync-themes` was removed. Exact repository
  searches and inspection of `theme-bootstrap`'s explicit renderer list,
  `live.py`, `session-core.manifest`, `session-shell.manifest`,
  `sync_manifest.py`'s script allowlist, `remote-sync.py`'s manifest-driven
  bundle, and `scripts/tools/bin-links.manifest` found no retained managed
  execution or delivery caller. `host_selection.py` selects the core, shell
  and Hokum manifests for Hyprland; the Hokum provider/config helper and
  Quiet Orbit scene consume their own KDL and Pleamar palette, not SwayNC CSS.
  `session-shell.manifest` excludes incumbent `swaync/`; the repository's
  SwayNC config, style base, generated theme assets and historical archive
  documentation are preserved, not automatically removed. The retained
  `style-base.css` comment and archived history still name the old renderer.
  The later package-selection slice below removes the obsolete Waybar and
  SwayNC selections while retaining the older groups and their other packages.
  `docs/architecture/theme-manager-contract.md` now describes actual Lua,
  Clipse JSON, Hokum, Orbit and selected renderer owners and explicitly
  distinguishes staged file rollback from crash-atomic publication and live
  effects; the Hokum reader/recovery gap above remains open.
  `tests/shell/remote-sync-check.py` no longer copies or disables the retired
  renderer. Its SwayNC fixture instead checks preservation of personal files;
  the structural input/failure checks now target selected Walker/Pleamar.
  Its broad installed-theme scenario still expects an excluded Waybar source,
  Waybar keyboard helper and Waybar theme publication, and has other legacy
  fixture assumptions; those unrelated assertions were not removed or
  qualified. Reconcile that scenario against selected Orbit/Hokum in a
  separate bounded change without weakening recovery assertions.
  Source/Git reads only; no tests, builds, lint, syntax, fixtures, product CLI,
  service or live operations ran. This retirement is not clean-home, cutover,
  recovery, final-revision or native qualification.

  **Package and caller closure, source only:** The owner explicitly retired
  Waybar/SwayNC fallback and selected Hokum as the sole notification server.
  `scripts/install/deps.manifest.toml` no longer selects `swaync` or `waybar`
  in Arch `pacman.hyprland_base`, `swaync-widgets-git` in Arch
  `paru.hyprland_aur`, or `waybar` in Debian `apt.hyprland_base`. It retains
  `wlogout`: `scripts/theme-manager/power-menu` uses it as the selected power
  UI. No other old-group package was reassigned or omitted. `desktop_base`
  still composes these groups; `desktop`, `desktop_smb` and `creative` extend
  it. `scripts/install/install-deps.sh` resolves bundle membership and, without
  a bundle, selects `hyprland_` prefixes on Arch and all matching groups on
  Debian; its provider preflight still requires selected tiers. It refuses
  managed inventory hosts because its selection cannot express their
  capabilities. The old groups cannot yet be deleted: these legacy bundle and
  dispatcher callers, `.github/workflows/debian-vm-e2e.yml`,
  `scripts/ci/debian-vm-e2e.sh` and the `wleave-git` assertion in
  `tests/shell/power-menu.bats` still consume them, and the remaining package
  dispositions are not established. Ansible's `roles/packages/tasks/resolve.yml`
  requires every selected group, and `tiers-preflight.yml` still fails on
  unprovided AUR/script tiers; no fail-closed rule was relaxed.

  `infra/ansible/inventory/host_vars/{firedragon,ubuntu-mobile-dev}/00-defaults.yml`
  select `hyprland_session`, not the old groups; the two server hosts inherit
  `core_cli` from `group_vars/server.yml`. `host_selection.py` selects
  `session-core.manifest`, `session-shell.manifest` and
  `session-notifications-hokum.manifest` for Hyprland. Native Lua autostart
  calls `dragon-desktop-session`, which requests Hokum and Quiet Orbit;
  `orbit.plm`/`orbit.luau` use `dragon-notifications` for its bell and DND
  and Pleamar for the scene. Orbit's status/action helpers still consume
  `keyboard-layout`, `disk-usage` and `thermals`; these and the retained
  `wlogout` layout/icons, Elephant menus and Dragon hicolor icons remain.
  The excluded Waybar/SwayNC payloads, theme assets, icon helpers and
  `hosts/legacy/{dragon,goldendragon}` remain intact, as do archived history
  and personal incumbent files. `scripts/lib/hosts.sh` still uses the word
  `waybar` as one legacy host-detection heuristic; removing it without resolving
  that caller's compatibility would change detection, not retire a package.

  The directly connected old checks were reconciled: `install.sh` no longer
  demands Waybar to reuse package state; `scripts/install/validate.sh` no
  longer reports it as a required archive-track component; the Packer
  `infra/packer/scripts/bootstrap-arch-graphical-validation.sh` template no
  longer preinstalls it (its HCL build and VM workflow remain). `README.md`,
  `docs/HYPRLAND_AUTO_DETECTION.md`, `docs/design/install-elevation.md`,
  `hosts/firedragon/docs/GESTURES_QUICKSTART.md` and
  `packages/fcitx5/README.md` distinguish the selected desktop from those
  retired controls. This does not make the legacy bundles a managed desktop
  provider. Existing `tests/shell/remote-sync-check.py` still has the stale
  Waybar assertions noted above; it was not modified or run.
  `git status --short --branch`, `git worktree list`, targeted `git diff`,
  source reads and repository searches were used; no tests, builds, lint,
  syntax, fixtures, probes, product commands, package/service/network or
  native operations ran. Next: independently review these source changes,
  resolve remaining old-group/package and detection consumers, reconcile the
  stale acceptance scenario without weakening recovery assertions, then obtain
  separate authorization for clean-home, cutover/recovery, repeat convergence,
  final-revision and all-host native qualification.

* **Rows 7/8/10, desktop media and Clipse clear, source implementation and
  blocker only:** `packages/hyprland/.config/hypr/lua/bindings.lua` routes the
  six media keys to `scripts/utilities/moonlight-media`. Its non-Moonlight
  branch now execs installed `packages/hyprland/.local/bin/dragon-media-local`;
  that existing helper reads the loudest sink channel for both its 100% cap
  and WOB value, rather than the first channel. Mute still sends WOB 0, volume
  operations still use `dragon-wob`, playback still uses `playerctl`, and
  neither local path sends a notification. A failed Hyprland/jq focus query
  now fails the key action instead of assuming local focus. Valid first-action
  handling and the prior treatment of extra arguments remain unchanged.
  Focused Moonlight still requires the private `dragon/moonlight-ssh-host`
  alias, uses the existing fixed remote commands and never falls back to local
  on alias/SSH failure; its separate remote first-channel cap is unchanged.
  `session-core.manifest` delivers the router and bindings and
  `session-shell.manifest` delivers the local helper; `host_selection.py`
  selects both on `firedragon` and `ubuntu-mobile-dev`. The desktop package
  groups declare `pactl`, `playerctl`, jq and WOB providers; native availability,
  audio, focus, WOB and SSH behavior are unqualified.
* **Clipse clear remains blocked:** Super+Ctrl+Alt+C now calls
  `clipboard-menu --review-clear`; the same action replaces the menu's former
  `clipse -clear-all` choice. It warns that this action did not clear history
  and opens the user's Clipse `config.json` in Kitty/Neovim to review
  `historyFile` and `tempDir`. It neither deletes data nor starts/restarts a
  clipboard owner. This is a settings-review interaction, **not** a safe clear
  or a claim that pinned items were removed. The existing separate quick-TUI
  choice remains available, but its deletion behavior is not certified safe.
  The selected managed provider is Clipse 1.2.1 commit
  [`95d666b6`](https://api.github.com/repos/savedra1/clipse/git/ref/tags/v1.2.1).
  Its [`cmd/root.go`](https://github.com/savedra1/clipse/blob/95d666b6cd8cbaec22732d605bc838365f144617/cmd/root.go)
  declares `-clear-all` including pinned items, and
  [`config/history.go`](https://github.com/savedra1/clipse/blob/95d666b6cd8cbaec22732d605bc838365f144617/config/history.go)
  writes the configured history but also calls `DeleteAllImages` on the
  configured `tempDir`. Despite its name,
  [`utils/files.go`](https://github.com/savedra1/clipse/blob/95d666b6cd8cbaec22732d605bc838365f144617/utils/files.go)
  removes every removable directory entry, not only Clipse-owned images.
  `config/config.go` also continues after malformed JSON and can use defaults;
  `WriteUpdate` can return success when low disk space prevented the write,
  and image-removal errors are logged rather than returned. The managed
  `clipse-text.service` and `clipse-image.service` each run `wl-paste --watch`
  with separate `clipse --wl-store` invocations; upstream reads and rewrites
  history without a shared transaction lock. A clear or per-item read/modify/
  write can lose concurrent clipboard updates. In pinned upstream
  [`app/update.go`](https://github.com/savedra1/clipse/blob/95d666b6cd8cbaec22732d605bc838365f144617/app/update.go),
  TUI deletion asks for confirmation when selected entries are pinned, but
  [`config/history.go`](https://github.com/savedra1/clipse/blob/95d666b6cd8cbaec22732d605bc838365f144617/config/history.go)
  matches by recorded timestamp and deletes every matching image's stored
  `filePath` with `os.Remove`, including an unknown file or symlink. The
  TUI's `GetHistory` can also apply the user's `deleteAfter` setting, and
  [`shell/common.go`](https://github.com/savedra1/clipse/blob/95d666b6cd8cbaec22732d605bc838365f144617/shell/common.go)
  invokes `KillExistingFG` on TUI launch. Consequently per-item TUI deletion
  is not a safe fallback merely because selection is manual, and neither
  `-clear` nor `-clear-all` supplies the requested concurrency and ownership
  guarantees. The selected `clipse.yml` installs the pinned official binary,
  not a patched source build. A safe clear still needs a coordinated provider
  change covering all history writers, personal config/path validation,
  explicit pinned semantics, image ownership and honest errors; no new
  provider, deletion policy or duplicate owner was introduced. Elephant
  history is separate and was not touched. `session-core.manifest` already
  delivers the menu, binding and existing TUI helper; no manifest change was
  required.
* **Clipse provider replacement prerequisite, not a clear implementation:**
  `infra/ansible/roles/packages/tasks/clipse.yml` now compares a present
  `/usr/local/bin/clipse` to the executable extracted from the existing
  checksum-pinned release before copying, rejecting symlinks, nonregular files
  and different content rather than knowingly overwriting an unknown provider.
  This is a source-only preflight, not an atomic guarantee against a concurrent
  privileged writer; an existing different version requires a reviewed
  cutover. It does not install a corrected provider or change any clipboard
  data. The upstream [Wayland image handler](https://github.com/savedra1/clipse/blob/95d666b6cd8cbaec22732d605bc838365f144617/handlers/wayland.go)
  also creates a time-derived pathname with `os.Create` and renames it into
  `tempDir`: a correction must prevent collisions and symlink-target writes,
  not merely suppress history-image deletion. Its store errors are logged and
  return without propagating failure to `cmd.Main`. In
  [`config/history.go`](https://github.com/savedra1/clipse/blob/95d666b6cd8cbaec22732d605bc838365f144617/config/history.go),
  initialization, expiry, add/deduplicate/eviction, delete, pin, clear and
  sanitize all affect history; a transaction must cover the whole read/change/
  write, including expiry, not only `WriteUpdate`. TUI multi-delete logs
  errors while displaying deletion, so its result reporting also needs repair.
  The current upstream [`go.mod`](https://github.com/savedra1/clipse/blob/95d666b6cd8cbaec22732d605bc838365f144617/go.mod)
  requires Go 1.24 and identifies toolchain 1.24.7; its
  [Makefile](https://github.com/savedra1/clipse/blob/95d666b6cd8cbaec22732d605bc838365f144617/Makefile)
  specifies `CGO_ENABLED=0 go build -tags wayland`. The selected official
  binary artifacts do not contain the needed fix. No verified source-build
  provider, versioned patch, coordinated old-writer cutover or safe clear was
  delivered in this batch. A new lock cannot serialize an old running binary,
  and runtime/build/fixture checks and live cutover were expressly excluded;
  those checks are needed to qualify a data-preserving replacement rather
  than expose an unverified destructive action. Next implement and qualify
  the complete patched provider, source/dependency integrity and quiescent
  cross-generation handoff before reconnecting clear; retain unproven image
  payloads and present explicit pinned semantics. Source/Git and official upstream reads only; no
  tests, lint, syntax, build, fixtures, CLI, probes, SSH, service or live
  operations ran. The earlier source `rg` for media/clear-specific symbols
  returned no matches (exit 1); the broader Clipse/clipboard source search
  found existing `tests/shell/remote-sync-check.py` helper checks, which were
  read but not run.
* **Clipse source preparation:** The agent-authored, incomplete and unconnected
  `infra/ansible/roles/packages/files/clipse-1.2.1/config.go` draft was removed
  after a repository reference search found no provider consumer. Existing
  `/usr/local/bin/clipse`, both watchers, the TUI and the review-only clear
  entry points remain unchanged. Safe clear is still unavailable; implement
  and wire the coordinated history and image provider plus honest UI reporting.
  The deferred live quiescent cutover is a deployment prerequisite, not a
  reason to defer writing that source.
* **Rows 7/8, additional Clipse source review; replacement still absent:**
  The pinned upstream [`handlers/common.go`](https://github.com/savedra1/clipse/blob/95d666b6cd8cbaec22732d605bc838365f144617/handlers/common.go)
  has a second timestamp-derived image writer, `SaveImage`, used by the
  platform listeners. It writes directly to the configured image directory;
  correcting only `handlers/wayland.go` would leave that writer unsafe.
  Upstream [`shell/wayland.go`](https://github.com/savedra1/clipse/blob/95d666b6cd8cbaec22732d605bc838365f144617/shell/wayland.go)
  interpolates image paths into shell redirections for both copying and the
  image-capture fallback, so a personal path containing shell metacharacters
  also needs argument-safe handling. Image deduplication depends on the
  size-prefixed filename format in upstream `utils.GetImgIdentifier`; changing
  image names requires retaining that behavior or an explicit equivalent.
  TUI delete and pin identify entries by `recorded`, not an immutable unique
  identity: even with locked writes, a stale selection or timestamp collision
  can act on a different or newly pinned entry. The pinned confirmation must
  therefore be checked against the current transaction, not just the displayed
  list. The proposed config overlay's exclusive config creation is also not
  sufficient coordination: another process can read the file before its first
  writer finishes, and nested `null` values are not rejected.

  No provider, menu, service or draft source was changed in this review:
  the complete history/image/TUI transaction, trustworthy source-build
  provenance and provider integration remain unimplemented. The keyboard and
  menu still offer settings review rather than clear; the existing TUI remains
  subject to the upstream risks above. The next source batch must address these
  together and preserve unknown image payloads; separately approved quiescent
  cutover remains required because old writers do not honor a new lock.
  Only Git status, repository source and official upstream source/metadata were
  read. By request no tests, builds, lint, syntax checks, fixtures, probes,
  qualification, product commands or live operations were run.

* **Rows 7/8, connected Clipse configuration guard only:**
  `packages/hyprland/.local/bin/dragon-clipboard-session` is already delivered
  by `infra/chezmoi/manifests/session-core.manifest` and called by both watcher
  units and `scripts/utilities/clipse-wrapper` before the official TUI. Its
  existing pre-start check now rejects duplicate JSON keys, non-JSON numeric
  constants, noncanonical case variants of known Go struct fields, and
  integers outside the selected 64-bit Go `int` range. This avoids some cases
  where Python accepted a config that the pinned official provider would
  partially decode or interpret differently; it leaves the file unchanged.
  An empty `XDG_CONFIG_HOME` now selects the home default, as Go does. Unknown
  fields remain allowed, while duplicate keys anywhere and alternate casing of
  recognized fields require explicit review. The official tag metadata still
  points to `95d666b6cd8cbaec22732d605bc838365f144617`; no version or source
  artifact was invented.

  This is a narrow, connected preservation improvement, **not** a replacement
  provider or safe clear. The config can change after the check; already-running
  watchers are not stopped by a later rejection. The official binary still
  races independent history writers and can remove arbitrary image paths; a
  new lock around only one caller would not coordinate it. Existing TUI,
  capture and review-only clear remain as described above. Next implement a
  complete source-verified provider covering all history transactions, image
  provenance and stale selections, wire every caller and provider without
  bypassing incumbent checks, then arrange separately authorized quiescent
  cutover and recovery. Source/Git and official upstream reads only; no tests,
  builds, lint, syntax checks, fixtures, probes, upstream patch application,
  native qualification or product/live operations were run.

* **Rows 7/8, further Clipse source inspection; no provider change:**
  The pinned `app/model.go` carries a timestamp, value, path and pinned state
  in displayed items, but `SelectedItem` omits the path and upstream deletion
  ultimately identifies items by timestamp alone. A replacement must carry
  and compare the complete displayed selection inside the history transaction,
  including after the pinned confirmation; merely serializing `DeleteItems`
  can remove a different entry or one newly pinned. Upstream `GetHistory`
  returns no error and can expire entries, so error propagation and locking
  must include its TUI and output callers as well as apparent write calls.
  The realtime reader polls the history pathname, which also matters when
  replacing in-place writes with crash-safe publication. Separately, upstream
  `SaveImage` and Wayland image capture both create image files, while image
  copy uses shell interpolation. These paths cannot safely be left on the
  official implementations by changing only history or menu code.

  No replacement source, build, package-provider wiring, menu clear or service
  change was completed in this pass. The official binary and the previously
  recorded clear and data risks remain. Quiescent incumbent handoff is a
  deployment prerequisite, not a reason to omit the source implementation;
  the remaining implementation work is to close all the transactions and
  image/caller paths together without adopting unknown state. Git and source
  reads only, including pinned official source and tag metadata; no tests,
  builds, lint, syntax checks, fixtures, probes, upstream patch application,
  product commands, network mutation or live operations ran.

  Subsequent owner direction requires confirmed clear to handle image files as
  well as history, not a records-only completion. The official
  [Go downloads metadata](https://go.dev/dl/?mode=json&include=all) lists
  Go 1.24.7 Linux archive SHA-256 values
  `da18191ddb7db8a9339816f3e2b54bdded8047cdc2a5d67059478f8d1595c43f`
  (amd64) and
  `fd2bccce882e29369f56c86487663bb78ba7ea9e02188a5b0269303a0c3d33ab`
  (arm64); this metadata was read, not downloaded or verified as artifacts.
  It does not itself resolve the source implementation. No product code or
  provider wiring was changed in this follow-up, and no image/history clear
  was implemented or executed. Next implement and wire the complete
  coordinated provider and recoverable image handling described above; do
  not represent these metadata reads as progress on caller closure.

* **Rows 7/8, incomplete Clipse substitute removed:** The unexecuted
  `scripts/utilities/clipse-image-backup` review-and-backup substitute and its
  manifest and source-allowlist entries were removed. The menu and binding
  again offer settings review with clear explicitly unavailable. The substitute
  did not coordinate with the official writer and was not the requested clear.
  The patched provider and recoverable confirmed history **and image** clear,
  including caller wiring and the other safeguards above, remain open. No
  history, image, backup or clipboard data was deleted, and no test, build,
  lint, syntax check, fixture, probe, product command or live operation ran.

* **Rows 7/8, Clipse continuation:** The PATH-shadowing image shell adapter
  and its manifest, session, wrapper and ledger additions from the preceding
  attempt were removed; they are not part of the provider. The existing
  official binary remains selected, and clear remains unavailable in the menu
  and binding. No replacement patch or partial provider was left in the tree.

  The connected native replacement is still unimplemented. In the pinned
  source, `GetHistory` can mutate history for expiry while returning no error;
  `DeleteItems` and `TogglePinClipboardItem` identify selections only by
  `recorded`; both image creation paths write before calling
  `AddClipboardItem`; and deletion, deduplication and eviction can remove image
  paths without ownership evidence. A safe implementation needs these calls
  changed together, including image publication and recoverable clear, rather
  than a lock or source patch that leaves competing mutations outside its
  transaction. This is unfinished implementation work, not a claim that a
  product disposition is needed. Independently, `handlers/wayland.go` indexes
  `input[1:4]` after checking only that input is nonempty; one- to three-byte
  inputs beginning with `0x89` can panic. Preserve old binaries and require a
  separately authorized quiescent handoff; a new lock cannot govern them.

  The continuation inspected Git state, repository source and pinned official
  upstream source only. No patch application, tests, builds, lint, syntax
  checks, fixtures, probes, downloads, product commands, or live operations
  ran. Next implement and integrate the native transaction and owned-image
  protocol with honest partial-image errors, then qualify it and obtain separate
  cutover authorization; do not present the current review action as clear.

  Further pinned-source caller tracing: `shell.WLCopyImage` returns no error
  through `display.WaylandDS.CopyImage` and the `display.DS` interface to
  `app.Model.handleChooseOperation`, which can display a copied status or
  quit after that call. Correcting only the shell command would still hide
  copy failure from the TUI. The fallback `shell.WLSaveImage` does return an
  error, but `handlers.StoreWLData` logs it and returns, and `cmd.Main` then
  returns zero for `--wl-store`; the watcher cannot infer successful capture
  from that exit status. Its normal image path uses `os.Create` and a later
  `os.Rename`, while `handlers.SaveImage` uses `os.WriteFile`: an exclusive
  fallback alone does not prevent other image collisions or overwrites.
  The managed watcher units invoke `dragon-clipboard-session --run` and
  `/usr/bin/wl-paste --watch /usr/local/bin/clipse --wl-store`; the managed TUI
  wrapper starts those units and executes `/usr/local/bin/clipse
  -enable-real-time`. Both still select the official binary release recipe in
  `infra/ansible/roles/packages/tasks/clipse.yml`, not patched source.

  No source patch, build recipe, coordination, ownership protocol or clear was
  implemented in this continuation. The existing provider check does not
  authorize replacing an incumbent or coordinate already-running binaries.
  Implement the connected native patch and provider with honest failure
  propagation, then the history/image transactions and recoverable confirmed
  clear; preserve unproven image paths and require separately authorized
  quiescent cutover. Only Git status, repository source and official upstream
  source/metadata were read; no patch application, tests, builds, lint, syntax
  checks, fixtures, probes, downloads, product commands or live operations ran.

  **Provider preflight continuation:** The selected package role now inspects
  `/usr/local/bin/clipse` in `providers-preflight.yml`, before package actions,
  and rejects an existing symlink, non-regular file or non-root-owned file.
  `clipse.yml` repeats the root-ownership check alongside its existing official
  executable checksum comparison immediately before installation. This
  preserves an obvious non-system incumbent earlier; it does not identify all
  unknown root-owned executables until the later comparison, close races with
  privileged writers, detect running incumbents, or install a source build.
  The selected watchers and TUI still run the official binary and the menu and
  binding still offer review, not clear.

  Read-only official Go proxy metadata associates `v1.2.1` with commit
  `95d666b6cd8cbaec22732d605bc838365f144617`; the Go checksum database records
  module sum `h1:F/4EPGOYJ57GcUJmpIE9gkoyna/z2lKQy/+2CKbQ7Zo=` and go.mod sum
  `h1:nemm8szZm+a2DTmhu4Ygs/4AANFNZY+Xb7YhDZg5xA8=`. These are metadata only,
  not verified downloads or a source-build provider. The native transaction,
  provenance-bound image creation and recoverable confirmed history-and-image
  clear remain unwritten, as do full identity/pin validation, argument-safe
  image commands and copy/watcher error propagation. Next implement those in
  the real provider, wire all selected callers, and qualify before any
  separately authorized quiescent cutover. No clear was executed. No tests,
  builds, lint, syntax checks, fixtures, probes, patch application, downloads
  or live operations were run.

  **Bounded pinned-source provider, not clear parity:** The selected
  `infra/ansible/roles/packages/tasks/clipse.yml` now describes a fresh-install
  build from official commit `95d666b6cd8cbaec22732d605bc838365f144617`.
  It selects the recorded official Go 1.24.7 architecture checksum, uses a
  dedicated unprivileged build identity and job, checks the clean Git commit
  and the official Git blob IDs for `go.mod` and `go.sum`, builds with
  read-only module metadata and the Go checksum database, and preserves the
  upstream license. The role consumes the checked-in source overlays and
  `callers.patch` under `infra/ansible/roles/packages/files/clipse-1.2.1/`.
  This is authored source, not an executed or qualified build.

  The source overlays replace the shell-interpolated Wayland image operations
  with file-descriptor input to `wl-copy` and captured output from `wl-paste`.
  Both image writers use exclusive no-follow creation of a final
  size-prefixed, numeric `.png` name; the old replacing rename is gone.
  Wayland copy errors reach the TUI rather than a success status, and
  `--wl-store` returns failure for reported storage errors; the low-disk
  history write also returns an error. Short PNG signatures no longer panic.
  A failed image write or history insertion leaves its newly created image in
  place for inspection rather than guessing whether it is safe to remove.
  The selected Wayland callers remain the two curated units through
  `dragon-clipboard-session` and the TUI through `clipse-wrapper`, all using
  `/usr/local/bin/clipse`. TUI launch no longer automatically kills another
  Clipse foreground process.

  `clipse-preflight.yml` and `providers-preflight.yml` reject an existing
  `/usr/bin/clipse`, a foreign `/usr/local/bin/clipse`, unprotected provider
  directories, or an unrecognized build identity. Repeated runs recognize
  only a root-owned provider record matching the published executable SHA-256.
  Publication uses a no-replace hard link; interruption before the owner record
  deliberately requires explicit recovery. Existing official binaries are not
  adopted or replaced, and no running owner is stopped or switched. A separately
  authorized quiescent cross-generation cutover remains necessary.

  This batch does **not** coordinate history writers or expiry, validate stale
  selected identity and pinned confirmation, establish image provenance, or
  implement recoverable confirmed history-and-image clear. Upstream dedup,
  eviction and TUI deletion can still remove paths without provenance. The
  selected Wayland build reports image copy as unavailable rather than calling
  the legacy X11/Darwin void APIs. The menu and binding remain settings review,
  not clear. Next implement the shared transaction and provenance/recovery
  protocol across every history and image caller, then qualify the complete
  provider and obtain scoped cutover authorization. Git/source and official
  upstream source/metadata were read only; no tests, builds, lint, syntax
  checks, fixtures, probes, patch application, downloads, product commands,
  clear, service changes or live operations were run.


  **Connected history transaction continuation; clear remains incomplete:**
  `infra/ansible/roles/packages/files/clipse-1.2.1/config/history.go` is now
  selected by `infra/ansible/roles/packages/tasks/clipse.yml` for a fresh source
  build. Initialization and the pinned upstream history entry points for reads,
  expiry, stores, deduplication, eviction, pin, delete, sanitize and the
  remaining clear modes use a shared per-directory advisory lock and atomic
  history publication. The lock is outside the replaced history inode; aliases
  of the parent directory resolve to the same lock. Symlinked or hard-linked
  history files, other owners, unknown JSON fields and unsuitable locks are
  refused rather than rewritten. Image files are no longer unlinked by these
  history operations: image entries may be removed while their payloads remain.
  This avoids deleting unproven paths, but accumulates orphaned images and is
  not image-clear parity. `-clear-all` and `-clear-images` return an error
  without clearing rather than claiming to remove images; the keyboard/menu
  action remains the existing settings review. The existing source provider
  does not replace an already recorded install, and old Clipse binaries do not
  honor the lock. Separately authorized quiescent cutover remains required.

  The `callers.patch` app hunk had an incorrect new-line count; it was corrected,
  and its old low-disk hunk was removed because the selected history overlay
  now returns that error itself. Neither patch application nor a build was run.
  The transaction and overlay are unqualified source, not a readiness claim.
  Pinned deletion and pin toggling still identify selections by timestamp and
  do not revalidate the full displayed identity or confirmation; the TUI can
  still report deletion on an error. Image creation is outside the history lock,
  has no durable ownership journal, and has no recoverable image-removal
  protocol. The overlay also rejects some existing history layouts, and atomic
  replacement does not preserve extended ACLs/xattrs. The upstream config load
  can still race or accept malformed preferences outside the curated guard;
  lock replacement or other noncooperating same-user writers are not governed.
  Do not expose a confirmed clear as complete yet. Next implement transactional
  selection and pin confirmation, provenance-bound image creation and
  interruption recovery together with the real confirmed menu/keybinding caller;
  then qualify all callers and separately authorize cutover. This continuation
  read Git state, repository source, and official pinned upstream source/tag
  metadata only. No tests, build, lint, syntax checks, fixtures, probes,
  patch application, downloads, product commands or live operations were run.


  **Connected image-store and history publication continuation, not clear
  completion:** `infra/ansible/roles/packages/tasks/clipse.yml` now also selects
  `infra/ansible/roles/packages/files/clipse-1.2.1/config/image.go`.
  The selected Wayland watcher passes decoded PNG data through `SaveImage` in
  `handlers/common.go`, as do upstream platform-listener image callers. That
  helper now calls `config.StoreImage` inside the same history lock and
  read/change/publication transaction used by text stores. A fresh, private,
  marked subdirectory of the configured temp directory contains an exclusive,
  synced intent; an exclusively created image; a hard-link inode anchor; and a
  separate synced creation record containing device, inode, canonical history
  path and entry identity. The creating descriptor remains open through anchor
  verification. Interrupted/failed stores retain their intent, image, anchor
  and/or record for review; a creation record by itself does not prove history
  publication. Existing temp-directory files and historical image paths are not
  adopted or removed. Image history deduplication no longer treats equal byte
  lengths as equal image content; only the same path and title deduplicate, so
  repeated copied images may now remain as separate records.

  `config/history.go` no longer uses `os.Rename` to replace an existing history
  path. It resolves existing symlink targets, rejects hard-linked history files,
  checks the open inode and configured pathname, and writes in place only after
  recording and syncing a private before/after recovery journal. This retains
  inode ACLs and user xattrs; set-id and potentially write-sensitive security or
  other xattrs fail before history mutation. An existing or interrupted journal
  blocks subsequent operations for review. Missing history is initialized by
  linking a fully synced private file with no replacement. A crash during that
  initialization can leave an extra `.clipse-history-init-*` hard link and
  require review. Null or missing `clipboardHistory` is accepted; duplicate,
  ambiguous or unknown JSON fields are refused rather than silently discarded.
  Journal contents include clipboard data and are mode 0600. None of this
  coordinates an old or other noncooperating writer, prevents a malicious
  same-user process replacing paths between system calls, or supplies automatic
  recovery; the private anchor/record protocol is not an authorization boundary
  against the account owner. Existing binaries are still not adopted, and
  separately authorized quiescent cutover remains mandatory.

  This is an unbuilt source subset, not the requested confirmed clear. No code
  consumes the creation records to clear images, validate all live references,
  quarantine/remove owned inodes or recover interruptions. Unknown images must
  remain preserved and reported as incomplete. `-clear-all` and `-clear-images`
  still refuse, and the actual menu/keybinding still opens settings review.
  The TUI still passes timestamps rather than the displayed value, path and
  pinned state to deletion and pinning, and its multi-delete can falsely display
  success after failure. The upstream config race and error propagation gaps
  also remain; this source must not be represented as qualified or a finished
  clear. Next implement and connect provenance-consuming recoverable clear,
  explicit CLI and real menu confirmation, full transactional selected identity
  and pinned confirmation, and honest TUI failure handling; then build and
  exercise the complete protocol under separately authorized qualification.
  Git state, repository source and pinned official upstream source were read
  only. No tests, builds, lint, syntax checks, fixtures, probes, patch
  application, downloads, product commands, installation, service changes,
  deletion, cutover or live operations ran.


  **Confirmed Clipse history-and-image clear, source implementation only:**
  `infra/ansible/roles/packages/files/clipse-1.2.1/{config/clear.go,config/history.go,config/image.go,cmd/dragon_clear.go,callers.patch}`
  and `infra/ansible/roles/packages/tasks/clipse.yml` connect the selected
  source build to `clipse -dragon-clear`. The command validates the existing
  configuration, requires an interactive terminal and the typed word `CLEAR`,
  and explicitly says pinned entries are included and Elephant/current
  clipboard are not cleared. `scripts/utilities/clipboard-menu` launches this
  command in a retained Kitty window from its clear choice, and
  `packages/hyprland/.config/hypr/lua/bindings.lua` routes Super+Ctrl+Alt+C to
  that same action. The distinct flag is not upstream `-clear-all`; an old
  upstream binary rejects it rather than invoking its unrestricted removal.
  Existing source-owned binaries are not automatically upgraded by this role.

  Under the history lock, a fresh clear builds a private synced plan of the
  exact before/after history, inode, current pinned state and individually
  selected images. It preserves image entries without unique matching creation
  intent, record, anchored inode and unchanged content/metadata; text and
  positively identified image entries are selected, including pinned ones.
  New image creation records also include content hash, size and inode change
  time as change detectors, not as ownership authority. Older creation records
  missing those fields are retained and reported incomplete. The image-store
  scan reports unpaired intents, orphaned records and unrecognized entries;
  personal files outside that store are not scanned or removed. The source
  rejects clears over 64 MiB history, 4096 history entries or 16384 store
  entries, treats images over 128 MiB as incomplete, and selects at most 512
  images or 512 MiB per clear. A partial result
  reports the preserved paths/reasons and exits nonzero.

  A synced per-image start marker precedes unlinking the image; its verified
  anchor remains until the first unlink is synced. A synced completion marker
  then records the removed pair. History publication follows the image steps
  and uses the existing before/after history journal. A pending plan blocks
  ordinary cooperating history operations; another separately confirmed
  `-dragon-clear` resumes recognized marker phases and a matching partial
  journal on the same history inode. Changed paths, mismatched or malformed
  evidence, unsupported metadata, incomplete marker/journal writes and other
  unrecognized states are preserved for review, not automatically repaired.
  History entries remain until the image steps complete, so an interruption can
  leave visible entries for already removed images, explained by the retained
  plan. A crash during plan/marker creation may need manual review rather than
  automatic retry. This does not authenticate same-user writers, coordinate old
  binaries or prove cross-generation quiescence; separately authorized cutover
  remains mandatory. Configuration can still be raced by a noncooperating
  writer.

  **Source-level follow-through, still unqualified:** The clear command now
  initializes from its validated configuration snapshot without upstream
  `Init`, which otherwise could create history or use a changed configuration
  before the post-confirmation check. Missing image directories are treated as
  absent, while existing image entries without evidence remain a partial result;
  an absent history is not initialized by clear. A missing history parent still
  prevents locking and requires review. Recovery syncs an existing image start
  or completion marker and syncs the image directory after observed unlinks
  before progressing, including after an earlier sync failure. Malformed or
  incomplete journals and records remain review-only, not automatic recovery.
  History entries missing serialized fields and history objects missing their
  history field are now refused rather than silently rewritten. Unknown
  preference fields, including nulls, remain allowed.

  The caller patch now passes the displayed value, timestamp, image path and
  pinned state into locked TUI delete and pin operations, rejects changed or
  non-unique selections, and displays failure without removing a list entry or
  claiming success. The selected menu already uses `kitty --hold`, retaining
  success, partial and failure output; the keybinding reaches that same menu
  action. The existing legacy timestamp API now also rejects ambiguous
  timestamps. These source changes have not been applied to upstream or run.
  The provider record is `dragonarchy-clipse-source-v2` so a previously
  recorded v1 binary is not mistaken for this implementation; v1 is preserved
  and refused, not silently upgraded. The build-cache identity remains v1
  because its ownership protocol has not changed.

  The image policy still preserves unproven historical images and orphaned or
  incomplete provider records, so a partial result is possible; it does not
  claim to remove all past images. Old writers remain uncoordinated, and
  same-user path races are outside this cooperative protocol. This is authored
  source only, not evidence that clear, patch application, build, recovery, or
  host integration works. Git/source and pinned official upstream source and
  metadata were read only. No tests, builds, lint, syntax checks, fixtures,
  probes, patch application, downloads, product commands, deletion,
  installation, service changes, cutover or live operations ran. Next
  independently review and qualify the exact pinned build, selection, confirmed
  success/partial and each interruption boundary in an authorized isolated
  environment, then separately review a quiescent cutover.

  **Independent source correction, still unqualified:** In the selected
  `infra/ansible/roles/packages/files/clipse-1.2.1/config/{clear,history,image}.go`
  overlays, clear no longer interprets a missing configured image directory as
  a relative directory under the process working directory; a dangling final
  symlink is refused. It also reports and preserves image-looking entries
  directly in the configured temp directory, including unreferenced upstream
  images, as a partial result. This nonrecursive, extension-based scan cannot
  discover every possible historical image or images elsewhere. The original
  Clipse 1.2.1 Wayland and common handlers stored images directly there; names
  are not proof of ownership. Matching, unchanged provider-created images
  with unique live history entries remain selected for the same confirmed
  clear. Missing temp directories without image references remain clearable.

  History and confirmed-clear configuration decoding now refuse invalid UTF-8
  and unpaired Unicode surrogates that Go's JSON decoder would otherwise
  replace, potentially changing a path or history on rewrite. The legacy
  timestamp-only pin API now refuses ambiguous matches. The root-filesystem
  disk-space heuristic was removed from history publication and image storage:
  upstream checks `/` rather than the configured target filesystem; actual
  file creation, write and sync errors still stop the operation and preserve
  its journal or image evidence. Official v0.0.71, v1.0.0, v1.1.0, v1.1.5
  and pinned v1.2.1 history sources inspected here serialize all four entry
  fields; empty arrays and null history are supported, while missing or
  unrecognized fields remain review-only rather than silently normalized.
  The pinned tag and official module blob metadata match the selected recipe.

  Orphaned/incomplete creation records and images changed after planning can
  still require review; a pending plan can block cooperating writers until
  resumed or reviewed. Normal expiry, eviction and TUI deletion can orphan
  provider images because those paths do not remove the payload. Old binaries
  and noncooperating writers do not share the lock; existing provider binaries
  are not upgraded by this recipe. These changes do not authorize cutover or
  establish readiness. This continuation used Git/source and read-only
  official upstream source/metadata only; no tests, builds, lint, syntax
  checks, fixtures, probes, patch application, downloads, product commands or
  live operations were run. Next qualify the exact source build, common and
  partial clears, and interruption recovery in an authorized isolated job,
  then separately review quiescent cutover.

  **Generation-bound orphan clear, source implementation only:** The existing
  confirmed `-dragon-clear`, menu and Super+Ctrl+Alt+C path now also plans a
  provider-created orphan when its history has no entry at that image path and
  its complete creation record and intent uniquely match an unchanged anchored
  inode, content and metadata. `config/image.go` first publishes a random
  `dragonGeneration` field in the history and a private generation record
  binding that token to the canonical history path, device and inode. New
  version-2 image intents and creation records carry that binding. The generation
  is preserved across history updates and confirmed clears. The optional
  history field is a deliberate format extension: pinned upstream's JSON
  decoder ignores it, but an upstream or older writer can discard it on rewrite;
  those writers are not coordinated and still require quiescent cutover.

  `config/clear.go` indexes intent paths and creation paths/inodes across the
  shared image store and requires unique claims. It refuses an orphan when the
  history generation or inode differs, a history entry still refers to its
  path, creation evidence is incomplete, a competing claim is present or an
  unreadable claim prevents establishing uniqueness. Version-1 creation records
  lack a history-generation binding and remain partial when orphaned; they are
  not retroactively adopted. A complete version-2 record left after a store
  stopped before history insertion can qualify, but an intent alone, a partial
  record, a pending history journal, a missing history or changed image does
  not. The existing plan records whether each image is orphaned, keeps the
  history generation unchanged, and rechecks claims and evidence before the
  same durable image start/completion markers and retry path. Pinned live
  entries remain covered by the original explicit confirmation. Existing work
  limits and partial reports remain; ambiguous or interrupted evidence is
  preserved rather than inferred from names, hashes or absence alone.

  `config/history.go`, `config/image.go`, `config/clear.go` and
  `cmd/dragon_clear.go` contain the source change. The system-provider identity
  in `tasks/clipse-preflight.yml` and `tasks/clipse.yml` advances to
  `dragonarchy-clipse-source-v3` because v2's history decoder does not accept
  the new field; an installed v2 provider is preserved and refused, not
  silently adopted or upgraded. The build-cache identity is unchanged.
  Because separate histories may use the same image directory, the v3 image
  store and confirmed clear also take a private image-store lock after the
  history lock and hold it through publication or clear. A missing image store
  is not created by clear; it is rechecked before completion. The new lock
  coordinates v3 participants only, not old binaries or arbitrary writers.
  Random generation tokens and inode checks are a cooperative protocol, not
  authentication against another same-user process copying or changing state.
  This is unbuilt, unqualified source; the exact pinned build, history-format
  compatibility, orphan and referenced-image outcomes, conflicts and
  interruption boundaries still require separately authorized isolated
  qualification before any quiescent host cutover. This continuation used
  Git/source and read-only official upstream source only. No tests, builds,
  lint, syntax checks, fixtures, probes, upstream patch application, downloads,
  product commands, deletion, installation, recovery or live operations ran.

  **Independent generation-bound follow-through, unqualified:** The selected
  `config/clear.go` now counts cleaned and symlink-resolved history image paths,
  so a differently spelled live reference cannot be mistaken for an orphan.
  Relative or inaccessible image references prevent image removal rather than
  guessing. Intent and creation claim paths must use the exact canonical store
  pathname; an alternate spelling is an ambiguous claim, not a separate image.
  Under the store lock, clear also reads other histories named by generation
  receipts or image claims, including v1 claims, and preserves images referenced
  there; inaccessible, changed, journaled or pending known histories make the
  result partial. Retry repeats those checks before image removal. It deliberately does not acquire
  another history lock while holding the store lock: a writer may hold that
  history lock while waiting for the store. Cooperating image stores take the
  locks in history-then-store order, and normal selected history callers do not
  insert arbitrary image paths.

  Generation receipts and claims are not a complete registry of all personal
  or older histories. A legacy/unregistered history, or a noncooperating writer adding
  references or replacing paths during inspection, remains outside this
  guarantee; quiescent cutover and explicit review remain required. Unreadable
  or stale foreign generation receipts can conservatively block image removal.
  The source now re-syncs a recovered clear plan before unlinking and re-syncs
  a recovered history journal before publishing; if history already has the
  after bytes it syncs those bytes and the directory before dropping the plan.
  `cmd/dragon_clear.go` no longer claims unknown personal files were not
  scanned; it clarifies the limited scope of reported unproven images and warns
  that unregistered histories may reference the selected images.
  These are source corrections, not proof of cross-history, interruption,
  patch, build or runtime behavior. Git state and repository source were read
  only; no tests, builds, lint, syntax checks, fixtures, probes, patch
  application, downloads, product commands, deletion, service changes,
  recovery or live operations ran. Next qualify the selected source, especially
  aliased references, shared histories, incomplete journals and interrupted
  fsync/unlink phases, before any separately authorized cutover.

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
  the separate user shell alias `aptu` in `packages/zsh/.config/zsh/profile.zsh`
  still invokes plain `apt upgrade` and is **not protected** by this change.
  Other personal apt commands and unattended upgrades are also outside this
  transaction-local boundary. The existing trusted-administrator, serialized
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

  **Still unsafe / open:** fresh UFW/native actions and the initial local Git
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
  it. Vivaldi, fresh UFW/native package actions, fresh Git deb dependencies,
  `aptu`, unattended upgrades and other out-of-band callers remain unguarded.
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
  sources `profile.zsh`. This includes `microdragon` and `opencode-runtime`,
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
  isolated and native qualification. The four hosts and final revision remain
  unqualified.
* **Deferred test mismatch (row 4):** source inspection of
  `tests/shell/update.bats:217-220` shows it assumes the Debian upgrade block
  contains exactly two `ansible.builtin.command` tasks and expects
  `apt-get upgrade -y`. The current
  `infra/ansible/roles/packages/tasks/upgrade.yml` block instead starts with
  package facts, a set-fact and preflight import, and uses
  `apt-get upgrade -y --no-remove`. This is a source-derived mismatch, not a
  test result. The test and its assertions remain unchanged; test execution
  and resolution are deferred.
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
interrupted-state preservation. Resolve and run the stale upgrade test under
an authorized validation scope without weakening its safety assertions.
Repair and migration of old hard-link or unknown states remain manual review;
no automatic repair or adoption is implemented.
In parallel only as separately bounded row 13 work, independently review and
qualify the source-and-journal transition and establish enforceable target ownership,
writer coordination and recovery before normal apply can safely take over an
existing home. Preserve unsupported journals, unknown targets and personal
state; no automatic adoption or destructive retry.

## Qualification and operating boundary

Completion requires each of the four hosts to function for its declared role
and retained capabilities, independently of legacy provisioning: clean-home
acceptance with Stow absent, Stow-seeded cutover and recovery, repeat
convergence, appropriate native package, boot, user-session and hardware
qualification, and qualification of the final post-deletion revision. A working
desktop, source sync, empty pending tier, static check or legacy-seeded home is
not fleet acceptance. Missing evidence or deferred checks keep the gate open.

Native qualification is **blocked/deferred**. Repository-only changes do not
authorize live host, SSH, native package, VM, service, boot, apply, cutover or
destructive target operations; each needs scoped approval. Do not stage, commit,
push or open a PR without a request.

For this source-ledger restoration only, inspection was limited to repository
source and Git state. No tests, lint, syntax checks, builds, fixtures, runtime
plans, package or service operations, live inspection, SSH, VM, apply or
cutover were run. Current-tree validation of the implementation, real
repeat/upgrade behavior, source and target recovery, clean-home flows and
native four-host qualification remain deferred; earlier reference-checkout
results are historical and are not asserted for this tree.
