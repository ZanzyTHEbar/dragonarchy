# chezmoi Control Plane

This directory is the orchestration layer for chezmoi-managed user state.

It is not the canonical home-directory content tree.

## Canonical ownership

Canonical shared user-state source remains in:

- `packages/`

Canonical host-specific user-state source remains in:

- `hosts/<host>/dotfiles/`

This directory owns:

- build manifests (canonical specification)
- sync tooling (`bin/chezmoi-sync`)
- architecture documentation

This directory does not own:

- `/etc`
- system packages
- system services
- hardware state
- canonical shared package contents
- canonical host dotfile contents
- chezmoi source state (lives in `~/.local/share/chezmoi/`)

## Manifest model

Manifests are the **canonical specification** of what chezmoi manages. They declare the mapping from repo source trees to chezmoi destination paths.

Manifests live in `manifests/` and are permanent. The current set:

| Manifest | Contents |
|----------|----------|
| `session-core.manifest` | Hyprland, Quiet Orbit, Walker, Elephant and desktop helpers |
| `session-shell.manifest` | Autostart, Clipse, SwayOSD and audio helpers |
| `session-autostart-debian.manifest` | Leaves the Arch tray entry out of Debian Hyprland sources |
| `session-notifications-hokum.manifest` | Hokum defaults, service and aggregate notification API |
| `session-notifications-hokum-dbus.manifest` | Hokum D-Bus activation for Hyprland inventory hosts |
| `session-quiet-orbit.manifest` | Manual console toggle for opted-in headless dev-vm |
| `session-battery.manifest` | Battery-capability controls and timer |
| `session-polkit-{arch,debian}.manifest` | Platform-specific polkit agent command |
| `session-zoom.manifest` | Opt-in external Zoom client defaults |
| `session-zsh.manifest` | Zsh config, host-specific overlays |
| `devtools-core.manifest` | Baseline Neovim and tmux; excludes the old OpenCode plugin slots |
| `devtools-desktop.manifest` | Hyprland-selected Kitty and Fcitx5 settings; Kitty is the sole managed desktop terminal |
| `app-*.manifest` | Inventory-selected app configuration and the explicit OpenCode activation record |
| `git-ssh.manifest` | git, gpg, ssh (public keys only) |

Alacritty configuration and font defaults are no longer selected on desktops.
Reconciliation can prune unchanged journal-owned entries from a prior source
tree; it does not delete the corresponding home files. Drift blocks
reconciliation. Unjournaled source files remain and may still be applied by
chezmoi outside the guarded paths. This is not an existing-home cleanup
or adoption path.

### Core `.zshrc` and `.zshenv` publication

The shared local and SSH guard requires the journaled, hidden inputs
`.dragonarchy-zshrc.zsh` and `.dragonarchy-zshenv.zsh` on every profile.
Managed bulk apply does not write either startup file. The guard refuses bulk
source mappings for either public file, its private publisher slot, or its
input name translated into a home path. Reconciliation may prune unchanged,
journal-owned `dot_zshrc` and `dot_zshenv` source entries. It does not delete
unjournaled entries or adopt or delete existing home startup files.

An occupied startup path without a valid publication receipt blocks before
chezmoi or post-hooks, even if the bytes match the checkout. The guard checks
all selected inputs and publication slots before dispatch. After bulk apply
succeeds, each absent startup file is created without replacing any occupant:
`~/.zshrc` links to `.dragonarchy-zshrc/zshrc` and `~/.zshenv` links to
`.dragonarchy-zshenv/zshenv`, both relative to `$HOME`. There is no shell
wrapper: Zsh opens the usual paths, including `.zshenv` for noninteractive
startup, and explicit dot-sourcing still runs in the caller's shell and
working directory. Resolving the links explicitly (e.g. `realpath`) yields the
private paths. Zsh modules and host overlays keep their existing mappings.
The guard does not manage alternate `ZDOTDIR` startup paths or personal `.zwc`
files.

Repeats and updates verify the original link, private payload and receipt;
an update replaces only the payload and receipt inside the private mode-`0700`
slot. Preserve unknown or interrupted state for review. There is no adoption,
backup, or target recovery command. The source lock serializes supported
writers, not arbitrary same-user processes or namespace changes. Bulk apply,
publication and hooks are not one transaction; a late refusal does not roll
back earlier work.

### Check an existing `.zshrc` without applying

From a trusted checkout, run as the intended home directory owner:

```sh
python3 -IB infra/chezmoi/lib/check-zshrc-conflict.py --home "$HOME"
```

`--home` is required and must be an existing, canonical absolute path that
matches `HOME` exactly. Verify that `HOME` is the one you intend to inspect.
The command does not infer the target from inventory or look up the account.
There is no source override: it checks the checkout's plain `packages/zsh/.zshrc`
mapping to `.dragonarchy-zshrc.zsh` in `session-zsh.manifest` and observes the
home leaf. It does not inspect the generated source, effective configuration,
other home files, or the publication receipt.

| Output | Exit | Meaning |
| --- | ---: | --- |
| `zshrc: absent` | 0 | No entry was observed at `.zshrc`. |
| `zshrc: unknown-equal` | 1 | An existing regular file has the same bytes. Its provenance is unproven. |
| `zshrc: unknown-differing` | 1 | An existing regular file has different bytes. Its provenance is unproven. |
| `zshrc: symlink-unverified` | 2 | The leaf is a two-link symlink, the shape used by the publisher. The diagnostic does not verify ownership or follow the link. |
| `zshrc: unsafe-type` | 2 | The leaf is another nonregular or multiply linked entry. No bytes were read from it. |
| `zshrc: refused (wrong, unsafe, unreadable, or changed source/home)` (stderr) | 2 | The source or home could not be safely checked. |

The Linux diagnostic opens no user-supplied symlinks, requests `O_NOATIME` for
content reads without falling back, and emits no contents or digests. It
creates no locks, directories, or receipts. The result is a point-in-time
observation, not proof of ownership or permission to overwrite, even when
the bytes match or the path is absent. Local and SSH apply use the separate
receipt-verifying guard above, not this diagnostic. See
[offline evidence](../../docs/architecture/zshrc-conflict-evidence.md).

### Optional app configuration

Declare `host_config_opt_ins` as a list in inventory. An omitted list is empty.
Names are case-sensitive; unknown and repeated names fail selection. For
example, a Hyprland host can select:

```yaml
host_config_opt_ins: [opencode, zed, typora, xournalpp]
```

| Name | Managed configuration |
| --- | --- |
| `opencode` | OpenCode config, Zsh integration and Neovim OpenCode/CodeCompanion specs. The Neovim specs also require an `opencode` executable on `PATH`. The `dev_vm_toolchain` package profile implies this config choice regardless of hostname. |
| `zed` | Zed settings with `disable_ai: true` and edit predictions off. Hyprland only. |
| `zed-ai` | Switches the managed Zed settings to the AI variant. Requires explicit `zed`; does not select standalone OpenCode configuration. |
| `typora` | The self-contained light CSS theme under `~/.config/Typora/themes`; the night theme references missing assets and is not selected. Hyprland only. |
| `xournalpp` | A reference XML under `~/.config/dragon/defaults/xournalpp`; it is not loaded or copied into live preferences by Dragonarchy. Hyprland only. |

A private `dev-vm` inventory overlay can set
`host_config_opt_ins: [opencode-v2, quiet-orbit]`. Quiet Orbit requires the
headless Debian server profile with `display_manager: none`. It selects the
shared Hyprland and Quiet Orbit user files and `~/.local/bin/dragonarchy-desktop`
at `0755`. The headless apply skips desktop post-hooks and omits the Hokum
D-Bus activation entry; `dragon-desktop-session` requests Hokum from the
graphical session. The console toggle still requires the separate package
providers, root enrollment, system keyboard input, and the palette and personal
Lua inputs prepared by `theme-bootstrap`. Follow the
[VM103 enrollment and offline bootstrap sequence](../../docs/runbooks/dev-vm.md#optional-manual-quiet-orbit-on-vm103).

These options select configuration, not package providers. The empty LazyGit
default follows Arch `core_cli` or Debian `dev`; an existing nonempty home
config blocks guarded apply rather than being truncated. Yazi settings and the
Fastfetch input are desktop-only and require the relevant package profile.
Fastfetch's canonical payload is staged as a hidden source-only file. On a
selected clean home, guarded apply publishes `~/.config/fastfetch/config.jsonc`
as a symlink to `.dragonarchy/fastfetch.jsonc` within that directory. It never
replaces the default link. Repeats and updates require the publisher's receipt
and original link inode, even if the bytes match. Deselection leaves the last
published config readable and stops updating it. Removing the publisher
directory by hand can leave a dangling default; deselection does not repair
missing state. The separate About config is unchanged. SSH bundles carry
explicit normalized app and package-config
selections; old or incomplete snapshots must be rebuilt from inventory.

Both selected Yazi TOML files are hidden source-only inputs. Guarded apply
publishes `keymap.toml` and `yazi.toml` in `~/.config/yazi` as relative symlinks
to `.dragonarchy/keymap.toml` and `.dragonarchy-config/yazi.toml`, respectively.
Each has its own receipt; an existing file without a valid receipt blocks
selected apply even if its bytes match. Deselection leaves the links and
private inputs in place without inspecting or updating them.

On every fleet profile, the selected OpenCode manifest owns one non-executable
record at `~/.config/dragon/activation/opencode`. The managed Zsh and Neovim
loaders require its exact enabled value. They skip the former shipped
autoload slots even if their files remain in the home. Missing, malformed or
symlinked records are not opt-in. Disabling these integrations neither
uninstalls OpenCode nor stops an existing session or changes what a separately
launched app reads from personal or earlier home files.

Guarded apply checks the exact reconciled generation's journal under the
source lock. It refuses unowned or alternate app source mappings and
conflicting existing external-app preferences rather than taking them over.
That can block a change between settings variants or versions when the old
home file differs. It leaves those source and home files in place; an older
home layout may require separate manual review. Raw chezmoi and preview do not
provide the same apply guard.

Even with Fastfetch or Yazi deselected, bulk apply refuses source actions for
their published leaves, private publisher directories, the withdrawn
Fastfetch named input and unsafe ancestors. A selected apply refuses an
existing default without a receipt or an unknown or interrupted slot. Do not
delete or recreate individual publisher files to make a repeat pass. Preserve
the default and state for manual inspection. There is no adoption or recovery
command. The publisher serializes supported writers with the source lock and
updates only its own mode-`0700` directory; it cannot serialize other processes
running as the same user. All selected slots are inspected before bulk apply,
but bulk apply and the subsequent publications are not a single transaction.
Reconciliation can prune prior journal-owned source
mappings; it does not remove the old home files.

The shared local and SSH guard also refuses an effective-source selector
(`.chezmoiroot` at the source root), ignore and removal controls (including
their `.tmpl` forms), JSON/TOML/YAML external declarations (including their
`.tmpl` forms), and `.chezmoiexternals` or `.chezmoiscripts` at any scanned
source depth. Before dispatch it also refuses non-directory entries with the
leading `run_` source attribute, including nested, templated and symlink
entries. A literal name such as `literal_run_note` is not a script. The guard
does not interpret control or script contents or follow links during this
check, and leaves entries in place for review. The checkout's
`infra/chezmoi/.chezmoiignore` is not part of the generated source. This is not
a general source semantics or destination ownership check.

### Effective config for managed apply

The shared guard runs chezmoi with an explicit empty TOML config (`/dev/null`),
the selected source and destination, and the selected home's usual state path
(`~/.config/chezmoi/chezmoistate.boltdb`). It does not load operator configs
through chezmoi, including configs discovered through XDG. It does not edit or
move those files to disable them. The local launcher's separate source-path
sanity check still applies. In both guard phases, a nonempty
`CHEZMOI_CONFIG_FILE` or a `CHEZMOI_SOURCE_DIR` that disagrees with the selected
source blocks before any child runs. The chezmoi child receives no `CHEZMOI_*`
environment variables; the post-hook environments are unchanged.

The manifest-selected payloads in this checkout do not need operator config
data, hooks, or configuration templates. Operator settings are not part of
the managed apply contract. In particular, this does not qualify personal
source templates that depend on those settings, constrain all template
behavior, or provide a process sandbox. Raw chezmoi and preview are unchanged
and may use operator config; they do not provide this apply boundary.

## Sync mechanism

`bin/chezmoi-sync` reads the selected manifests and reconciles their declared
entries into the chezmoi source directory. The root `install` script calls it
before applying user state. The source journal accepts v2 evidence only;
unsupported journals are refused rather than decoded or adopted.

For an existing source, sync observes no-follow entry identity, uid, gid, mode,
type and contents before staging. After `copytree`, it restores staged ownership
and mode, including supplemental groups, setgid directories and symlinks without
following their referents; after managed changes it compares retained unowned
entries and shared directories before promotion. After managed writes it
restores and verifies the original mtime of the source root and retained
unowned/shared directories, including previously managed directories that
remain after stale pruning. Selected manifest-owned directories retain their
managed mode and do not have their original mtime restored. Both fresh and
existing final stages are scanned before preparation. Manifest-selected
checkout inputs may carry POSIX access ACLs and directories may also carry
default ACLs; these control checkout access and are not copied into managed
source, rendered source or bundles. An access ACL whose mask would grant the
owning group more permissions after removal is refused, as are other checkout
xattrs.
This assumes the checkout and everyone its permissions or ACLs permit to
modify it are trusted and quiescent: manifest selection is not proof that
inputs are Git-tracked or authenticated. ACLs on an incumbent source tree
remain unsupported and are refused rather than discarded.
This is source-level implementation, not runtime qualification. Unsupported foreign ownership,
unrestorable groups, hardlinks, special files, source mount boundaries,
ACLs/xattrs or other inode flags are refused rather than silently normalized.
The extent-layout flag is allowed, as is the kernel's index-layout flag on
directories only. This does not reproduce filesystem layout. Source metadata
inspection is restricted to 64-bit Linux x86_64 and aarch64, and requires
`/proc`, no-follow/no-atime opens, FS_IOC_GETFLAGS and FS_IOC_FSGETXATTR.
Nonzero project IDs, extended inode flags and extent-size hints are refused;
filesystems that cannot report these fields are refused.
Link inspection can change symlink atime; atime, ctime, ACL/xattr and crash
preservation are not claimed. Symlink inode flags and some other
filesystem-specific metadata are not inspected.
Sync assumes a trusted stable UID and namespace,
the cooperative lock and quiescent writers; it does not exclude a hostile
same-UID process or root.

Unsupported conditions found before staging refuse before the staging journal.
If copying or comparison fails after the staging intent, the original source
is not promoted or removed, but the staging journal and partial stage may
remain. Retain source, journal and stage for inspection; do not automatically
clean up or retry. Local preview uses the same ownership correction and checks.
The v2 journal format and the meaning of managed ownership are unchanged.
For a fresh source, manifest selection and desired-input planning run before
lock creation even if the source parent already exists, and run again under
the lock. A missing lock is initialized through an exclusively created
`SOURCE.chezmoi-sync-lock-intent`: a private 0600 file records its own inode,
UID, source path and a nonce, then is hard-linked without replacement to the
normal lock name. The lock remains nonempty and has two links until a complete
v2 journal exists. After completion, sync drops only the proved intent link and
empties the still-locked inode; normal apply and existing snapshot tools then
see the usual empty single-link 0600 lock. A retry can resume a complete
self-bound intent before the journal, and can finish lock initialization after
a complete journal. Competing first creators use the same inode or refuse;
an unrelated pre-existing lock is never chmodded or removed.

An incomplete or unrecognized intent, an unjournaled lock without the proved
intent link, unknown additional links or a conflicting name is retained for
inspection. In particular, a crash before the exclusive intent's record is
complete is indistinguishable from an unrelated file and can require manual
review. Existing journal-paired empty locks remain accepted subject to their
owner, type, mode and link checks. These records and the cooperative lock are
not authentication against a hostile same-UID process; a deliberately
self-consistent unrelated record is indistinguishable under this model.
`--recover-only` with neither journal nor lock/intent creates no lock; with a
recognized unfinished intent it may publish the lock and retain the intent for
the next sync. Power-loss persistence and directory fsync behavior remain
unqualified; an unexpected topology is preserved rather than cleaned up.

Under the nonblocking source lock, sync rereads the v2 journal before
classifying an established single-link lock; a pre-lock observation cannot
reject a lock another creator has just completed. A single-link lock also
requires the intent name to be absent, including dangling symlinks. A
two-link initialization must have a valid record and matching intent link.
Preview checks this topology under an existing lock; without a lock it refuses
any intent before and after its copy, without creating or repairing it.
The shared apply lock refuses any intent alongside its established
empty lock. All unknown names remain untouched.

If a competing creator observes no lock and creates a new intent just after
another creator has completed and published its different lock, publication
refuses the conflict and can leave that new intent for inspection. A concurrent
initializer can also observe a partially written record and refuse; retries
are not guaranteed to succeed until initialization finishes. These are not
permission to remove either name.

Normal local and remote user convergence still invokes bulk `chezmoi apply`
with the [explicit config above](#effective-config-for-managed-apply). The
caller holds the source lock across apply and its
post-apply helpers, and refuses pending managed source work or foreign
transaction state.
It also requires a readable complete v2 journal and no stage or backup before
apply, rather than accepting an unjournaled empty lock.
Both callers check the same account, UID, passwd home, `HOME`, source and
selected apply options before normal source sync; the wrapper repeats that
check after acquiring the lock. Dry-run and source-recovery flows do not use
this apply preflight. Acquiring the existing lock pins its parent with no-follow
`O_PATH`; the lock-held foreign-state absence barrier additionally requires a
readable directory descriptor and working directory fsync, but not `O_NOATIME`
ownership of that parent. The barrier also applies to disposable sources.
Ordinary remote sync first runs fresh source validation on the controller in
its `dotfiles-remote-` temporary directory, before archiving or contacting the
target. The builder selects `/tmp/opencode` when that directory exists;
otherwise Python's temporary-directory selection applies. Local `install
--dry-run` snapshots into a private directory under `TMPDIR` (default `/tmp`)
and then runs sync against that temporary source. Both temporary filesystems
must permit the directory open and fsync used by the barrier; a failure stops
that path under its existing temporary cleanup behavior. This is separate from
the live-source barrier: a lockless source preview still does not take a live
lock or establish durable live-marker absence. Remote install dry-run does
not run the normal remote sync or this controller validation.
This serializes cooperating processes; it does not authorize existing targets
or stop raw chezmoi and other writers. Neither the source journal nor matching
bytes authorize taking over an existing home.

The session manifest excludes the legacy `~/.config/fontconfig/fonts.conf`
and the personal `~/.local/share/applications/nvim.desktop`. Source sync prunes
an old journal-owned copy only if it matches its recorded evidence; edited or
missing owned entries stop sync, and unowned entries are preserved. The normal
apply wrapper refuses the old plain source spellings (including a leftover
`dot_config/fontconfig` directory, which can replace a folded Stow link even
when empty) and non-directory ancestors it would otherwise manage. If blocked,
stop and review the source, journal and target layout. Do not delete journal
state or bypass the wrapper with raw `chezmoi apply`. This guard is specific
to the withdrawn mappings; use an empty managed home for onboarding.
Sync releases its lock before the apply wrapper acquires it. Both local and
SSH callers pass the completed source generation receipt; the wrapper
recomputes it under lock and refuses changes. The receipt is not proof of
home target ownership.
There is no built-in existing-home onboarding or target rollback. Sync and
preview refuse rather than wait when this lock is held. Arbitrary source
scripts or post-apply programs must
not block waiting for the same lock while apply holds it.

For ordinary remote sync, the controller bundle builder requires the explicit
`--inventory` supplied by `install` and resolves the selected host from that
inventory. It does not use ambient `INVENTORY_JSON`, and refuses any
checkout-local `infra/chezmoi/host-selection.json` rather than adopting or
removing it. The generated bundle contains a new frozen selection; target-side
sync uses that selection and remote post-apply options come from the same
bundle. Local sync uses the same manifest selection logic.
Inventory is resolved at more than one point during an install;
operators must keep it stable. The selection is not host authentication.

## Managed source recovery

Recover only a recognized interrupted managed source transaction, on the
original declared host, managed user and source directory. Stop cooperating
writers first and preserve the source, journal, lock, stage and backup. Obtain
separate authorization before running recovery on a target.

For an inventory-declared SSH target, run from the controller checkout:

```bash
./install --host HOST --user USER --recover-user-source
```

For a local target, run from the checkout as the declared non-root managed
user. Provide the exact home and source paths from the checkout inventory
(`infra/ansible/inventory/hosts.yml`):

```bash
infra/chezmoi/bin/chezmoi-sync --host HOST --user USER --home /abs/home \
  --source-dir /abs/home/.local/share/chezmoi --recover-only
```

The effective account name and account database home must match the declared
tuple; `HOME` and ambient inventory JSON do not authorize recovery. On SSH
targets the same account and path checks use the tuple frozen into the recovery
bundle by the controller. Neither path accepts an alternate or symlinked source.

Recovery reconciles source transaction state only. It does not apply dotfiles,
undo changes to home targets, run system provisioning or adopt another source.
If evidence is unknown or recovery refuses, retain it for inspection. Do not
remove the journal or retry with raw `chezmoi apply`. Native interruption and
power-loss behavior remain unqualified.

## Runtime MIME preference recovery

The Hyprland post-apply `mime-defaults` helper initializes only associations
missing from the inspected user MIME preference files. Existing default and
removal keys, other preference bytes and the first-existing desktop-ID policy
remain in effect. MIME preferences remain runtime/user state, not target
ownership granted by a source manifest.

After source reconciliation but before invoking chezmoi, the desktop apply
guard refuses static source entries mapping `mimeapps.list`, `defaults.list`
or `*-mimeapps.list` in `~/.config` or `~/.local/share/applications`. It also
refuses alternate or non-directory source ancestors that could replace their
containers. Manifest exclusions alone do not protect these preferences from
retained unjournaled source. The refusal keeps chezmoi from changing the
baseline before `mime-defaults` can inspect it. This is not a general audit of
arbitrary chezmoi control files or of other existing-home targets.

For each actual update the helper creates a private transaction under
`$HOME/.local/state/dragon/mime-defaults` (the guarded local and remote callers
set this state home explicitly). It fsyncs the staged result and existing
target, records inode/metadata/content evidence and publishes a pending
record before changing the target. An absent target is installed with a
no-replace rename. An existing regular file is exchanged with the staged
inode, retaining the original inode in the private transaction directory.
The helper prints a transaction ID, never preference contents. No additions
means no new transaction. Retained files contain personal preferences: keep
the state directory private, out of the repository and protected by appropriate
backups and retention policy; it is not an independent off-filesystem backup.

An interrupted transaction blocks later MIME updates until inspected.
With personal writers quiescent, as the selected user on the selected host,
use the printed ID. If output was lost, list the private `tx-*` names in that
state directory; an incomplete or unknown name must be retained for review.
Do not print or share its staged preference file.

```sh
TX=tx-REPLACE_WITH_THE_PRINTED_HEX_ID
export XDG_CONFIG_HOME="$HOME/.config" XDG_DATA_HOME="$HOME/.local/share"
export XDG_STATE_HOME="$HOME/.local/state"
"$HOME/.local/libexec/dragon/mime-defaults" inspect "$TX"
# Only when inspect reports pending=publish and topology=published:
"$HOME/.local/libexec/dragon/mime-defaults" resume "$TX"
# Or restore the retained original / prior absence if the published inode is unchanged:
"$HOME/.local/libexec/dragon/mime-defaults" rollback "$TX"
```

`inspect` reports topology and marker presence, not preference bytes.
`resume` finishes an already-published pending update; it does not publish an
unapplied plan. `rollback` cancels a still-pending pre-publication update or
reverses an unchanged publication, retaining the displaced new inode. A
rollback may be retried after an interruption. Changed content, inode, owner,
group, mode, link count or retained inode refuses rollback; do not overwrite
or remove the changed personal data. A later normal apply may initialize
missing associations again. Partially written or unknown controls and
unexpected names are retained, not repaired automatically.

Before another MIME update, the helper also checks retained transaction
directories even when no pending marker exists. Recognized completed
publications, rollbacks and cancellations do not block; incomplete or unknown
names and changed retained inodes do. A complete intent and stage interrupted
before the pending marker can be explicitly cancelled with `rollback TX`
only while the target remains in the recorded prior orientation. A partial
directory or intent is not automatically adopted or deleted and needs manual
inspection. A no-additions run does not create a new transaction.
Completed history remains bound to the same config-directory device, inode
and user, but does not require its historical mode or group to remain
unchanged. Active publication and recovery still require the full recorded
directory identity, including mode and group; after such a change an old
transaction may therefore need inspection rather than rollback. Root and
transaction identity, marker, artifact-name and retained-content checks remain.

Publication requires a user-owned non-symlink regular target with one link,
no ACLs/xattrs, unpreservable inode flags, extended inode attributes or special
mode bits, or an absent target. Existing uid, gid and
mode are retained; an absent target uses mode 0600 and the config directory's
setgid group or the user's effective group. Unsupported metadata and groups
are refused. The private state root and its parent must be user-owned and
protected; the root is mode 0700 and ACL/xattr-bearing state directories are
refused. State and config must be on the same filesystem, and Linux
`renameat2` must support no-replace and exchange; cross-mount failures are
retained rather than copied over. Directory timestamps can change; exact
ctime and atime preservation is not claimed.

File and staged-file metadata inspection uses the source engine's Linux
x86_64/aarch64 64-bit ioctl contract: `FS_IOC_GETFLAGS` allows only the
extent-layout flag, and `FS_IOC_FSGETXATTR` rejects nonzero xflags, project ID
and extent/CoW hints. Unsupported or unreportable ioctl metadata refuses the
update or recovery. Filesystem-specific metadata not exposed by those
interfaces and physical layout are not preserved or qualified.

Provider selection follows the first matching desktop ID, including a hidden
user override, and checks `TryExec` after decoding Desktop Entry string
escapes as a literal executable path or name, without shell or field-code
expansion. Malformed escapes refuse that entry. Its conservative desktop `Exec` parser
supports direct programs and `env` followed by literal assignments and a
program; it verifies both `env` and the invoked program. `env` options,
PATH assignments, shell launchers, known indirect launchers, D-Bus activation
and unsupported quoting/field codes are not inferred. Executable presence is
not proof that an application will actually start. Missing-provider diagnostics
report the known policy category and recognized candidate IDs, not preference
contents or arbitrary policy values.

The helper's MIME lock is acquired inside the existing source lock on normal
apply; explicit recovery takes only the MIME lock. Other desktop editors do not
necessarily honor either lock. The protocol assumes trusted stable UID and
namespace and quiescent personal writers. Filesystem, crash and power-loss
durability have not been qualified; never infer that an error means no rename
occurred. This does not make the surrounding unrestricted apply or other
post-actions safe for an existing home.

## Runtime-owned exclusions

On normal guarded local and SSH apply, the Hyprland selection refuses retained
source entries that map paths `theme-bootstrap` reads, preserves or publishes.
External Zoom adds the same check for `zoomus.conf`, both `Zoom.desktop` and
`zoom.desktop` under `.local/share/applications`, and the Zoom runtime lock.
This happens before chezmoi or any post-apply helper runs, even if the source
and home contents match. The guard also refuses a destructive or non-directory
source ancestor, or a redirected/non-directory home ancestor that a mapped
source directory could replace. Template, removal and other source spellings
are checked against the paths they map.

Named defaults, shipped theme inputs and helpers remain static. This check
does not claim ownership of the home, ban unrelated personal source, or
inspect private Zoom account trees, arbitrary external theme selections,
interactive-only theme state or arbitrary chezmoi controls. A refusal does
not undo earlier source reconciliation or system work.

These paths are owned by the theme manager / runtime and are excluded from chezmoi manifests:

- `quiet-orbit/palette.plm`
- `hokum/` native mutable preferences
- incumbent `waybar/` and `swaync/` inputs are excluded, not automatically removed
- `clipse/theme.toml`
- `clipse/clipboard_history.json`

See the [theme manager contract](../../docs/architecture/theme-manager-contract.md) for the full ownership matrix.
