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
| `session-notifications-hokum.manifest` | Hokum defaults, service and aggregate notification API |
| `session-battery.manifest` | Battery-capability controls and timer |
| `session-polkit-{arch,debian}.manifest` | Platform-specific polkit agent command |
| `session-zoom.manifest` | Opt-in external Zoom client defaults |
| `session-zsh.manifest` | Zsh config, host-specific overlays |
| `devtools-core.manifest` | nvim, opencode, tmux, lazygit, yazi, fastfetch |
| `devtools-desktop.manifest` | Hyprland-selected Kitty, Zed, Alacritty and Fcitx5 settings |
| `git-ssh.manifest` | git, gpg, ssh (public keys only) |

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
The shared apply/exchange lock refuses any intent alongside its established
empty lock. The independent source snapshot also refuses that name because its
snapshot format does not include it. All unknown names remain untouched.

If a competing creator observes no lock and creates a new intent just after
another creator has completed and published its different lock, publication
refuses the conflict and can leave that new intent for inspection. A concurrent
initializer can also observe a partially written record and refuse; retries
are not guaranteed to succeed until initialization finishes. These are not
permission to remove either name.

Normal local and remote user convergence still invokes unrestricted
`chezmoi apply`. The caller now holds the source lock across apply and its
post-apply helpers, and refuses pending source or explicit target exchanges.
It also requires a readable complete v2 journal and no stage or backup before
apply, rather than accepting an unjournaled empty lock.
Both callers check the same account, UID, passwd home, `HOME`, source and
selected apply options before normal source sync; the wrapper repeats that
check after acquiring the lock. Dry-run and source-recovery flows do not use
this apply preflight. Acquiring the existing lock pins its parent with no-follow
`O_PATH`; the lock-held target-marker absence barrier additionally requires a
readable directory descriptor and working directory fsync, but not `O_NOATIME`
ownership of that parent. Actual snapshot and exchange operations retain their
stronger metadata requirements.
The barrier also applies when the sync engine operates on disposable sources.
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
state or bypass the wrapper with raw `chezmoi apply`. This is a guard for
these withdrawn mappings, not a general source-alias or target-adoption check.
Sync releases its lock before this apply wrapper acquires it; a complete
intervening source transition can therefore change what apply reads.
Review conflicts and arrange separately verified backups before any approved
cutover; the caller does not enforce that review or provide identity-bound
target ownership and rollback. Sync and preview now refuse rather than wait
when this lock is held. Arbitrary source scripts or post-apply programs must
not block waiting for the same lock while apply holds it.

For ordinary remote sync, the controller bundle builder requires the explicit
`--inventory` supplied by `install` and resolves the selected host from that
inventory. It does not use ambient `INVENTORY_JSON`, and refuses any
checkout-local `infra/chezmoi/host-selection.json` rather than adopting or
removing it. The generated bundle contains a new frozen selection; target-side
sync uses that selection and remote post-apply options come from the same
bundle. Local sync's existing selection rules are unchanged. The separate
reviewed-bundle mode still requires its full offline inventory and its own
receipt checks. Inventory is resolved at more than one point during an install;
operators must keep it stable. The selection is not host authentication.

## Runtime MIME preference recovery

The Hyprland post-apply `mime-defaults` helper initializes only associations
missing from the inspected user MIME preference files. Existing default and
removal keys, other preference bytes and the first-existing desktop-ID policy
remain in effect. MIME preferences remain runtime/user state, not target
ownership granted by a source manifest.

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

These paths are owned by the theme manager / runtime and are excluded from chezmoi manifests:

- `quiet-orbit/palette.plm`
- `hokum/` native mutable preferences
- incumbent `waybar/` and `swaync/` inputs are excluded, not automatically removed
- `clipse/theme.toml`
- `clipse/clipboard_history.json`

See `docs/architecture/theme-manager-contract.md` for the full ownership matrix.

## Explicit offline conflict review

### Separately retained remote review bundle

The ordinary remote sync bundle is temporary and is cleaned after its normal
apply; it is **not** a reviewed adoption bundle. For a separately approved
review, a non-root operator can instead build a retained bundle from the
canonical checkout and a separately supplied **full offline inventory JSON**:

```sh
python3 -B scripts/lib/remote-sync.py --host HOST \
  --review-bundle /private-parent/new-reviewed-bundle \
  --review-inventory-json /other-private-parent/full-inventory.json
```

The destination must be absent, outside the checkout, under an existing
caller-owned 0700 parent. The inventory must be a user-owned private regular
file with one link, under a user-owned private parent and outside the checkout.
The builder never invokes Ansible or SSH, never copies the inventory, and
retains partial output on failure. It compares selected manifest and rendered
payload paths, types, modes, file digests and link text before/after copying.
Both ordinary and reviewed builders copy only effective planned source entries:
an excluded destination mapping or a mapping superseded by a host override
does not by itself transport that source. Exclusions apply to destination
mappings, not globally to physical inputs: a source independently selected at
another destination is still transported. For example, Kitty's `font.conf`
and Alacritty's `font.toml` are excluded from their native config destinations
but separately selected as Dragon defaults. Required selected directories,
symlinks and modes remain; if an excluded required source cannot be
represented without copying it, building refuses rather than adding an
unreviewed payload.

The Python modules, entrypoints and tuple resolver are explicit per-mode
allowlists, not a `*.py` scan. Their source files and ancestors must be
regular/no-follow paths, and copies are checked by content and mode. The
reviewed v2 receipt additionally records the exact copied bundle inventory,
including entrypoints and executable dependencies, selected manifests, frozen
selection and full inventory digest. Verification rejects missing or extra
bundle names and changed recorded contents/modes. A v1 reviewed receipt lacks
this inventory and is refused; retain it and build a fresh bundle, never
silently upgrade it. Selected payloads or components with ACLs/xattrs are
refused rather than silently normalized. Physical layout and other
filesystem-specific metadata are not proven. Keep the bundle private: its
inventory fingerprint and selected payload are not authorization or host
authentication.

Under separate authorization, arrange a protected, durable copy of that bundle
on the **selected target**; both the bundle directory and its parent must be
owned by the selected user and mode 0700. Supply the exact same full inventory bytes as a
separate private file outside the bundle and any temporary cleanup directory.
The inventory can contain unrelated hostvars or sensitive values: do not place
it in the bundle, repository, ordinary sync stage, logs or a committed artifact;
do not let a cleanup step delete it. The reviewed entrypoints do not copy,
transport or clean it. Retain the bundle at the same path for the entire review
and exchange, because reports bind observed payload paths and inode identities.

On the target, as the selected non-root account with its passwd home and
`HOME`, the existing commands are available inside the bundle. For example,
with private report/backup locations chosen separately:

```sh
BUNDLE=/private-parent/reviewed-bundle
INV=/other-private-parent/full-inventory.json
common=(--host HOST --user USER --inventory-json "$INV" --offline-local-inspection)
bash "$BUNDLE/infra/chezmoi/bin/chezmoi-cutover-plan" "${common[@]}" > /private-parent/plan.json
bash "$BUNDLE/infra/chezmoi/bin/chezmoi-cutover-review" \
  --plan /private-parent/plan.json > /private-parent/decisions.json
# Review and explicitly edit every decision; retain a separate backup for replacement.
bash "$BUNDLE/infra/chezmoi/bin/chezmoi-source-recovery" snapshot "${common[@]}" \
  --writers-quiescent --destination /private-parent/new-source-snapshot
bash "$BUNDLE/infra/chezmoi/bin/chezmoi-target-recovery" snapshot "${common[@]}" \
  --writers-quiescent --plan /private-parent/plan.json \
  --target-base64 BASE64_FROM_REPORT --destination /private-parent/new-target-snapshot
```

Use a restrictive umask and follow the existing reviewed exchange commands
below with the bundled `chezmoi-target-exchange` entrypoint, the same inventory
path and bytes, reviewed plan/decisions, explicit authorization and quiescence
assertions. The bundle also includes the existing render, candidate, merge and
source-transition entrypoints; their documented restrictions and separate
authorizations still apply. Backup/snapshot destinations must meet each tool's
existing outside-home/source and private-parent requirements.

Each identity-sensitive command resolves the exact host/user/home/source from
the full inventory, checks local passwd/UID/`HOME`, compares the frozen
selection with an independent inventory-derived selection, and checks the
inventory digest against the bundle receipt. Planner/render/candidate/merge
also recheck selected bundle manifests and payload against that receipt.
Source and target lock and opaque-journal restrictions are unchanged. These
checks detect mismatches, not a malicious same-UID actor or altered code and
receipt; the operator must protect and review the bundle and inventory. In
particular, bundled Python entrypoint/import code and the tuple resolver run
before the planner's full receipt check: the receipt is not a trusted
bootstrap or authentication of those executables. Preservation-only recovery
operations retain their own evidence checks and do not claim that planner
receipt verification preceded execution.
They do not verify physical host identity, authenticate the inventory, grant
adoption, resolve unsupported source semantics, or make ordinary apply safe.
Neither this workflow nor its transport or crash behavior has been run or
qualified. Do not place review artifacts in normal remote sync's automatically
removed stage.

After separately approving and generating a private `--cutover-plan` report,
the following commands work only with that report and a private decision file;
they do not inspect the home or modify a target. Keep all outputs private
(`umask 077`), including the plan, which may contain personal path metadata.

```sh
bash infra/chezmoi/bin/chezmoi-cutover-review \
  --plan /absolute/reviewed-plan.json > /private/decisions.json
# Edit every null action: preserve, create (only absent), or replace (only an
# existing regular file or symlink). Match byte paths to the original report.
bash infra/chezmoi/bin/chezmoi-cutover-review \
  --plan /absolute/reviewed-plan.json --decisions /private/decisions.json \
  > /private/review.json
```

No action is filled in from matching bytes. Every reported target, including
shared directories, needs a choice; existing directories, special files and
blocked ancestors can only be marked `preserve`. Duplicate target paths refuse
review until their alias is resolved. The decision file binds the exact report
bytes by SHA-256, and the review repeats the reported identity, observations
and blockers. Neither file authenticates the operator, verifies current
identity/freshness, resolves source aliases or opaque journals, grants adoption
authority, or enables apply. A `replace` choice is review intent, not permission
for this tool or any existing caller to replace a target. Completion of target
choices does not mark the overall source, target and writer review complete.

## Explicit single-file target exchange

`bash infra/chezmoi/bin/chezmoi-target-exchange` is a separate, operator-driven
route for **one regular desired file**: an explicitly reviewed `replace` of an
existing regular file or symlink, or an explicitly reviewed `create` at an
absent leaf whose parent already exists. It is not called by `install` or
remote sync. The separate bounded baseline enrollment below does not implement
successor updates or whole-home ownership.
This implementation has not yet been runtime- or crash-qualified; obtain
independent review and separate operational approval before using it on a home.
First generate and review the cutover report and decisions, then make and
for replacement make and verify the independent target-leaf snapshot described
below. The snapshot must bind the same plan and exact target identity. Creation
has no original leaf to snapshot. Matching bytes alone never authorize replacement.

Run on the selected host as the selected non-root account, using the same
offline inventory artifact as the report and snapshot. Remote tuples require
`--offline-local-inspection`; the command does not initiate SSH. For each
mutating step, the operator must explicitly authorize this replacement and
assert both that **all relevant writers are quiescent** and that the account's
UID and mount/ancestor namespace are trusted and stable. The existing source
sync lock must already exist; mutating steps acquire it exclusively, but editors,
services, older tools and raw chezmoi do **not** necessarily honor it.
Private same-UID files and the offline inventory are not authentication or
physical-host attestation. Do not run this while any affected writer can act.
For this exchange route, the held source lock and source-marker parent must be
on the same mount. `prepare` pins and verifies that binding before creating
the transaction or stage, and rechecks it during preparation; commit, rollback
and finish also pin and recheck it before their mutations. A changed binding
or unsupported mount is refused, and any already-created artifacts are retained
for inspection. This exchange-specific rule does not require the general
source-sync absence barrier to reject a lock on a different mount.

Choose a fresh transaction path directly inside the target's existing parent,
named `.dragonarchy-cutover-` followed by 8–64 ASCII letters, digits, `_` or
`-`. It is created exclusively with mode 0700. For example, after replacing
the placeholders with the reviewed values:

```sh
common=(--host HOST --user USER --inventory-json /absolute/inventory.json \
        --offline-local-inspection --transaction /target/parent/.dragonarchy-cutover-UNIQUEID)
consent=(--writers-quiescent --trusted-uid-stable-mount --authorize-replace)
bash infra/chezmoi/bin/chezmoi-target-exchange prepare "${common[@]}" "${consent[@]}" \
  --plan /absolute/plan.json --decisions /absolute/decisions.json \
  --target-base64 BASE64_FROM_REPORT --backup /private-parent/verified-snapshot
bash infra/chezmoi/bin/chezmoi-target-exchange inspect "${common[@]}"
bash infra/chezmoi/bin/chezmoi-target-exchange commit "${common[@]}" "${consent[@]}"
bash infra/chezmoi/bin/chezmoi-target-exchange finish "${common[@]}" "${consent[@]}"
# To restore the original inode after a commit or interrupted commit:
bash infra/chezmoi/bin/chezmoi-target-exchange rollback "${common[@]}" "${consent[@]}"
bash infra/chezmoi/bin/chezmoi-target-exchange finish "${common[@]}" "${consent[@]}"
```

Before a target exchange, commit or rollback creates an exclusive pending
marker beside the source lock, bound to this inventory identity, transaction
path and intent hash. Cooperating sync, source transition and normal apply
refuse while it exists. `finish` verifies the target, review and recorded inode
topology, plus the retained original and backup for replacement, and moves that
exact marker to a distinct retained name without
replacement. It does not grant target ownership. A partial or unknown pending
marker blocks cooperating work and is retained for inspection. Unexpected
topology, missing backup or an I/O failure is reported and all names retained;
an already archived pending name is no longer a visible blocker. Older transactions created before this marker
protocol must be reviewed and resumed under the new protocol before finish.
Commit and rollback check that any pending marker is absent or belongs to
the same transaction before writing a local intent, then recheck or create
the exclusive marker before exchange. Completed marker names are also retained.
After finish, normal apply remains unrestricted and can invalidate a later
rollback. Quiescence of raw apply, editors and other noncooperating readers
and writers remains an operator responsibility throughout the transaction.
The locking and marker protocol is source-level work, not runtime or
power-loss qualification.

A separate read-only verification of a completed reviewed leaf publication is
available for either supported operation:

```sh
bash infra/chezmoi/bin/chezmoi-target-exchange verify-commit "${common[@]}" \
  --writers-quiescent --trusted-uid-stable-mount
```

Unlike `inspect`, this acquires the existing cooperative source lock and checks
the committed markers, reviewed plan and decision, and target inode evidence;
for replacement it also checks the retained original and independent backup.
It refuses incomplete or rolled-back transactions, changed leaves and unknown
artifacts. It
does not check the current source journal or desired configuration, establish
ongoing managed ownership, or authorize normal apply. Quiescence remains an
operator assertion; raw chezmoi and other writers need not honor the lock.

Omit `--offline-local-inspection` for a local tuple. Preparation copies the
reviewed regular payload into the fresh transaction directory, verifies the
target and backup, and records intent; it does not replace the target. Commit
rechecks the report, selected target, source observations and backup, then uses
Linux `renameat2(RENAME_EXCHANGE)` to exchange the target with the staged
file. Rollback uses the same exchange after recording rollback intent and
checking both recorded inodes and the independent backup. Both names and the
backup are retained, including after success. Repeating the same command can
finish a recognized interrupted operation; `inspect` reports topology and
artifacts without acquiring the lock or changing either target or stage. Its
observations are not an atomic snapshot. Inspection output can include the
reviewed raw link bytes in base64 and should be kept private.

For commit and rollback, the recognized pre-move orientation may proceed only
after the existing intent, review and pending-marker checks; the recognized
post-move orientation is not moved again. In either case the command checks
the recorded leaf inodes and contents, parent and transaction bindings and
mount, fsyncs both affected directories, and checks the same topology again
before creating or accepting the completion marker. Existing intent and
completion markers and the pending marker are also re-fsynced on retry.
`finish` rechecks the completed topology and re-fsyncs both leaf directories
before archiving the pending marker. If the archive rename already occurred,
`finish` pins and checks the observed archived marker and repeats the source
parent fsync; it refuses conflicting pending and archive names. A marker inode
is checked at its observed name before and after these operations; rename can
change ctime. The source-marker parent must still contain the held lock inode
on that same mount. Replacement still rechecks the independently retained backup.

Any rename or fsync error can leave the outcome or durability uncertain.
Keep all names, the independent backup and writers quiescent; inspect before
explicitly retrying the same action. A partial or contradictory control, edited
leaf, changed parent or mount, or unknown name is not a retryable topology.
In particular, if archiving succeeded but its parent fsync or a later check
failed, the pending name may already be absent even though `finish` reported
failure. Before cooperating source or target mutations that require no target
pending marker, the current code holds the existing source lock, pins and
revalidates the marker parent, mount and held lock, checks the name without
following it, fsyncs the parent, and rechecks binding and absence. It refuses
any error, including an unsupported directory fsync, without deleting state.
This applies to normal/fresh source sync and recovery, guarded local/remote
apply and post-actions, source transition and same-filesystem source staging,
and target-exchange prepare. Commit, rollback and finish use the barrier when
the name is absent, but preserve a present marker for their existing
owner-specific validation and recovery. Lock-held source snapshots and previews
also use it. A lockless preview or a recover-only no-op with no lock does not
mutate the live source and cannot make this lock-held guarantee; initial source
lock creation can itself precede the barrier.

The barrier can make the **observed absence** durable before a cooperating
mutation, assuming the filesystem honors fsync. It does not prove an
interrupted finish was inspected or all its post-rename checks succeeded, and
does not prevent a later cooperating operation from invalidating rollback.
Continue to retain all names, keep writers quiescent, and inspect and resolve
an interrupted finish before resuming other work. Raw chezmoi, older code and
other noncooperating writers do not honor this barrier. It does not establish
power-loss guarantees on an unqualified filesystem.

The local wrapper invokes the adjacent module directly. A newly built retained
reviewed remote bundle includes that wrapper and module in its v2 transport
receipt; an already retained bundle still contains its old code. Do not edit a
retained bundle or its receipt to introduce this correction. Its receipt is
consistency evidence, not an authenticated executable bootstrap.

For a symlink, the snapshot must contain that exact symlink, and the exchange
checks its inode, ownership, type, single-link count and raw link bytes without
following the referent. Rollback exchanges the retained original symlink inode
back; it does not create a new link from its text. Neither the backup nor the
exchange reads, backs up or modifies the referent or any personal edits there;
review and preserve those separately. Reading symlink text can advance its
access time, and exchange can change ctime. The route refuses links whose
reported size is zero or differs from the returned raw-byte length; this avoids
accepting a potentially truncated `readlink` result.

If another entry wins a race at exchange, it is displaced into the private
stage name rather than deleted. An identity/type/content mismatch stops and
reports the observed topology; retain **both** names and the backup and inspect
before deciding how to recover. Never manually delete the transaction as a
retry. Unexpected or incomplete records are not automatically reconciled.
This deliberately does not support symlink **replacements**,
directories, hardlinked files or symlinks, unsupported ACLs/xattrs, source
aliases, unselected source targets or unresolved rendering semantics. An opaque,
v1, interrupted or otherwise blocked source journal and all other unresolved
plan blockers require separate disposition before prepare or a new commit
exchange; an
existing-home target-review blocker is handled only for the explicitly chosen
leaf. Inspection, completion of a post-exchange marker and rollback do not
revalidate or adopt a source journal; their output says so.
It does not stop services, integrate target ownership with normal apply,
transition opaque journals, or provide multi-file atomicity.
Exchange changes inode ctime; exact ctime/inode recreation is not claimed.
Kernel/filesystem exchange support, directory fsync and crash durability are
not qualified. In particular, filesystem/network failures can leave an
uncertain result; inspect and retain all artifacts rather than assuming failure
means no exchange occurred.

There is currently **no owned-target successor publication or convergence command**.
Without the optional baseline enrollment below, a later separately reviewed replacement
can use this same one-leaf procedure with a fresh plan, explicit replacement
decision, authorization and independent backup, but that is a new adoption
decision, not an update authorized by the earlier commit. In particular, do
not infer ownership from matching content, a finished marker or the source
journal. A later exchange moves the previously published inode away from the
target, so the earlier transaction's `verify-commit` no longer verifies its
committed topology. Finishing a commit does not retire that transaction's
separate rollback path. A future ownership protocol must coordinate its
history, both transactions and rollback before treating either as authority.
Without enrollment, normal local and remote guarded apply still run
unrestricted chezmoi and post-actions and can change a previously reviewed
target; they are not qualified as safe target convergence.

### Explicit baseline enrollment, restoration and release (no successor)

This source-only subset is **not runtime- or crash-qualified**. Obtain
independent review and separately scoped operational approval first. It
enrolls exactly one previously reviewed, committed **and finished** regular
desired leaf per source, then permits an explicitly authorized restoration of
that unchanged enrolled publication to its retained original inode or reviewed
absence. A separately authorized release archives that completed baseline.
It cannot publish a successor or update that leaf.
The operator must keep all relevant writers quiescent and the same trusted UID,
mount namespace, inventory, transaction, independent backup and bundle stable.

With the same `common` tuple and transaction as above, after successful
`commit` and `finish`:

```sh
assertions=(--writers-quiescent --trusted-uid-stable-mount)
bash infra/chezmoi/bin/chezmoi-target-exchange enroll "${common[@]}" \
  "${assertions[@]}" --authorize-enroll
bash infra/chezmoi/bin/chezmoi-target-exchange inspect-ownership "${common[@]}" \
  "${assertions[@]}"
# Only after separately approving restoration of this unchanged baseline:
bash infra/chezmoi/bin/chezmoi-target-exchange restore-ownership "${common[@]}" \
  "${assertions[@]}" --authorize-restore
# After separately approving release of the fully restored baseline:
bash infra/chezmoi/bin/chezmoi-target-exchange release-ownership "${common[@]}" \
  "${assertions[@]}" --authorize-release
```

For a remote tuple, run the same commands on the selected host through the
retained reviewed bundle's `chezmoi-target-exchange` wrapper, using the same
separate full offline inventory and reviewed bundle. Newly built reviewed
bundles include the changed module in their transport receipt; previously
retained bundles contain older code. Neither the receipt nor same-UID records
authenticate the operator or executable.

Enrollment revalidates the explicit reviewed plan and decisions, committed
inode topology, finished-commit marker and, for replacement, original inode and
independent backup. It also requires a current complete v2 source journal
whose exact selected regular source leaf has a matching recorded file entry,
observed content and mode, and reviewed payload and semantics. An empty journal,
an absent or unjournaled source leaf, and drift are refused. The
record binds the selected tuple, lock, source parent and mount, exact target
bytes, transaction intent and retained provenance; matching contents or a
finished marker alone cannot enroll. Creation records reviewed absence; a
replaced symlink is retained without following its referent.

The fixed private `SOURCE.chezmoi-sync-target-ownership` directory is created
exclusively and its parent fsynced under the source lock. Its **mere presence**,
including an unknown entry, symlink or incomplete root, blocks cooperating
source sync/recovery, source transition/staging, guarded apply and legacy
target-exchange mutations, even for transactions prepared before enrollment.
It also blocks cooperating source snapshots and previews. This is deliberately
source-wide, not just leaf-wide, and remains in effect after restoration until
the explicit release completes. The separate
`SOURCE.chezmoi-sync-target-release` marker also blocks those cooperating
paths, including if it is unknown or incomplete. Normal users without either
name keep the previous workflow. Raw chezmoi, older bundles/code and
uncooperative writers bypass the gate.

`inspect-ownership` takes the source lock and reports verified baseline,
restore-pending or restored state and the leaf topology. If the private root is
incomplete or unrecognized it reports only unverified artifact names and an
error; retain them and do not infer authority. Baseline loading separately checks
the retained transaction's identity, reviewed plan/decisions, original backup
where applicable, finished marker and, for a frozen replacement, the retained pre-enrollment inode
without requiring the published target to be at a particular name. It then still
requires the existing live target topology; the separate history check alone does
not grant ownership or enable a successor. During restoration the existing
orientation verifier remains responsible for the moving original inode.
Restoration first persists an
exclusive, self-bound restore intent, then uses the recorded transaction's
existing identity-checked rollback and finish under the same lock. A retry
resumes recognized pre- or post-leaf states and an already archived rollback
marker, retaining the displaced published inode and any original backup.
Only after the restored topology and finished marker verify is a retained
completion record created. Partial controls, conflicting markers, changed
inodes, edits, unsupported metadata or unexpected names refuse; no artifact
is automatically deleted. A crash during root or control creation can leave
an incomplete gated root requiring separate manual review. A failed fsync or
rename has an uncertain outcome; inspect and retain all names.

On a recognized restoration retry, the completion record, ownership directory,
archived rollback marker and source parent are rechecked and fsynced before
success is reported. `release-ownership` first revalidates and synchronizes
that completed restoration, its backup and exact control identities. It writes
and fsyncs a release intent and an exclusive source-sibling release gate, then
moves the ownership directory without replacement to the printed
`SOURCE.chezmoi-sync-target-released-<transaction-intent-sha256>` name.
The gate is hard-linked into that archive and the archive fsynced before
the verified source-side gate link is unlinked; the retained archived link is
not deleted. The source parent and archive are fsynced and rechecked.
Cooperating mutation paths check both gate names and sync their observed
absence under the same lock before proceeding. Existing archives, conflicting
links or unknown artifacts are never replaced or cleaned up.

If release is interrupted, keep the same transaction, inventory and
authorization and retry `release-ownership`: it recognizes the original root
and gate, archived root with gate, two proved links, or archived gate with the
source-side name absent, and repeats the applicable fsyncs. Once the root has
been archived, `inspect-ownership` does not inspect that archive; use the
release retry and retain the printed/deterministic archive. A partial intent
or marker, missing or conflicting link, changed target, backup, parent or
metadata refuses and may require manual review. A retry after other work has
changed the restored target can also refuse. After successful release,
cooperating sync can resume, but ordinary unrestricted apply is not thereby
authorized or safe for an existing home. Release requires same-filesystem
hard-link support in addition to no-replace rename and directory fsync; a
filesystem that refuses these operations can leave a gated archive for review.

This is a frozen baseline plus one restoration, **not an ongoing version
chain**: it has no mutable HEAD, successor publication or rollback across
successors. Source/target aliases, shared parents, removals, templates, scripts
and post-apply effects remain outside it. Filesystem rename/fsync and power-loss
behavior remain unqualified; a private same-UID journal is cooperative
provenance, not protection against hostile same-UID code or root.

### Preserve an enrolled baseline without releasing it

The source-only `snapshot-ownership` command preserves the current source and
unchanged enrolled target under the existing source lock while the
ownership gate remains present. It does **not** prepare or publish a successor,
change HEAD, authorize apply, or replace restoration/release. It has not been
runtime- or crash-qualified; obtain independent review and separately scoped
operational approval before use. Keep all affected writers quiescent and the UID
and mount namespace stable. The plan must be a fresh private cutover plan whose
observation of the enrolled target is current and whose selected source path is
the same as the enrollment. The target snapshot records that plan's digest; it
is preservation evidence, not a replacement decision.

With the same `common` tuple and transaction used for enrollment, generate the
fresh plan with the `chezmoi-cutover-plan` command above, then choose two fresh,
nonoverlapping absolute destinations outside the home, source, repository and
retained target backup, each under an existing user-owned 0700 parent without
ACLs or xattrs. Both names are checked before copying, but exclusive creation
still decides whether either remains available:

```sh
bash infra/chezmoi/bin/chezmoi-target-exchange snapshot-ownership "${common[@]}" \
  --writers-quiescent --trusted-uid-stable-mount --authorize-snapshot \
  --plan /private-parent/current-plan.json \
  --source-destination /private-parent/new-owned-source-snapshot \
  --target-destination /private-parent/new-owned-target-snapshot
```

For a remote tuple, invoke the wrapper from a newly built reviewed bundle on
the selected host; old retained bundles are not upgraded. The operation checks
the enrolled transaction, original backup and target inode, the complete v2
journal's enrolled leaf and the source snapshot's root, journal and selected
leaf against the enrolled observations. It compares the supplied plan with
fresh current observations before copying and again afterward, verifies both
completed snapshot envelopes and rechecks the source and baseline ownership.
Any observed plan field changing, including an unrelated desired target, requires
a new plan; the plan is still not host authentication or apply authority. Other
source entries are copied as observed, not certified unchanged since enrollment.
The snapshots are separate copies, not an atomic backup pair or independent
storage by themselves. Arrange separately protected durable storage. If any
step fails, retain any complete or partial output and all ownership artifacts for review;
completion of either individual snapshot does not prove this command succeeded.
The existing snapshot restrictions, including unsupported metadata and SQLite,
apply. Raw chezmoi, older code and noncooperating writers bypass the lock and
gate; matching bytes do not grant ownership. Existing baseline restoration and
release retain their documented limits. Normal snapshot commands still refuse
the active ownership root.

### Prepare one owned successor source (no publication)

`prepare-successor` is a source-only preparation route, **not** an update or
permission to apply. It has not been runtime- or crash-qualified; obtain
independent review and separate operational approval first. It keeps the
baseline ownership root present and uses its source lock throughout. All live
readers and writers, the repository, inventory, snapshots, candidate, merge,
plans and decisions must remain quiescent and the UID and mount namespace
trusted and stable. This is not protection against root, same-UID interference,
raw chezmoi, older code or noncooperating writers.

With the desired repository payload changed, first create a fresh cutover plan,
complete its target decisions with `replace` for the enrolled leaf, and use
`snapshot-ownership` above with that **same plan** to obtain source and target
snapshots. Follow the offline candidate and reviewed merge instructions below
using that source snapshot, completing all source decisions and creating the
merged output. Retain all these independent inputs. Then, with `common` still
pointing at the enrolled baseline transaction:

```sh
bash infra/chezmoi/bin/chezmoi-target-exchange prepare-successor "${common[@]}" \
  --plan /private-parent/current-plan.json \
  --target-decisions /private-parent/target-decisions.json \
  --target-snapshot /private-parent/new-owned-target-snapshot \
  --source-snapshot /private-parent/new-owned-source-snapshot \
  --candidate /private-parent/new-candidate \
  --source-decisions /private-parent/source-decisions.json \
  --merged /private-parent/new-merged \
  --stage /source/parent/.dragonarchy-source-stage-UNIQUEID \
  --inputs-quiescent --writers-quiescent --trusted-uid-stable-mount --authorize-stage

bash infra/chezmoi/bin/chezmoi-target-exchange inspect-successor "${common[@]}" \
  --writers-quiescent --trusted-uid-stable-mount
# Only after separately authorizing cancellation of the unchanged preparation:
bash infra/chezmoi/bin/chezmoi-target-exchange cancel-successor "${common[@]}" \
  --writers-quiescent --trusted-uid-stable-mount --authorize-cancel
```

The named stage must be a fresh direct child of the source parent, not overlap
the repository, and meet the same naming and noatime/same-mount, metadata and
no-symlink restrictions as same-filesystem staging below. A new reviewed remote
bundle includes the merge and candidate import closure; old retained bundles
are not changed. The owner
route reconstructs the already reviewed merge under the held lock, rechecks the
whole current plan and explicit target decision and verifies both baseline snapshots.
Any changed plan observation requires a fresh plan and target snapshot.
It accepts only one enrolled, manifest-selected regular leaf with changed bytes,
exactly that v2 journal entry changing, no added/removed source entries, no
other content or metadata change, and no unresolved aliases or plan blockers.
Shared directories omitted from the merged journal therefore cause refusal if
they would remove existing journal ownership. Existing source/target backups and
baseline inode evidence are required; matching bytes never confer ownership.

Before creating the stage, the owner route now writes and fsyncs an exclusive,
self-inode-bound `SUCCESSOR-RESERVATION.json` in the ownership root. It binds
the enrolled baseline, intended stage path, selected identity, old snapshots,
plan and reviewed-input fingerprints. The stage-name absence check is not an
exclusive reservation of that name: an unexpected entry that wins the race is
never adopted or removed. A successfully built private stage holds a source
tree, v2 journal and `STAGED.json`. The subsequently written
`SUCCESSOR-PENDING.json` binds the exact reservation and stage inode as well as
the baseline, snapshots, plan, decisions and candidate/merge evidence. These
are **preparation controls**, not a publication intent, successor HEAD or proof
of independently backed-up new artifacts.

The reservation blocks another preparation and baseline restoration/release.
`inspect-ownership` reports the control state. If only the complete reservation
exists, `inspect-successor` reports `successor-reservation-incomplete` and the
observed kind of the stage name; it does not open, verify, adopt or delete that
entry, and it does not revalidate the live source. With separate authorization,
`cancel-successor` records and fsyncs `SUCCESSOR-ABORTED.json` bound to that
exact reservation. This abort changes neither live source nor target and retains
any partial or complete stage for separate review; the stage's ownership is not
inferred. The same cancellation command can retry a recognized complete abort.
After an abort is synchronized, baseline restoration and release may be
separately authorized. The abort and reservation remain in the ownership root
and are included in the eventual release archive.

When a pending control is present, `inspect-successor` checks the enrolled
target and staged tree, journal, receipt and inode. Inspection and cancellation
do not revalidate the live source or all original input artifacts, or authorize
publication. An uncancelled pending control can have been written before the
preparation's final checks failed; inspection reports `successor-stage-verified`
with `preparation_completion_verified: false`, not proof that the original
command completed. The pending control must also agree with its reservation's
review fingerprints. `cancel-successor` retains the pending control and stage
and exclusively writes a self-bound `SUCCESSOR-CANCELLED.json` in the ownership
root. A recognized cancellation must bind that exact pending control and be
fsynced before separately authorized baseline restoration. If target preparation
was reserved, cancellation also binds its exact reservation and any completed
target evidence. A reservation without completed target evidence is retained
without claiming or opening either named output. When completed evidence exists,
inspection and cancellation verify the recorded target stage and image; changed
or unknown artifacts are retained and refused. The source and target controls
and cancellation are retained in the eventual release archive.
Older pending preparations without a reservation remain recognized under their
existing rules; they are not silently upgraded. This bounded implementation
does not support another preparation on a baseline after abort or cancellation.

Completion results for the target exchange and ownership operations are emitted
only after their lock and source-parent context checks finish. Initializing
messages are progress reports, not successful completion.

Keep every name on error. A crash during creation of the reservation, pending
control, abort or cancellation can leave an incomplete record that must be
retained for manual review; no incomplete record is automatically repaired.
An earlier implementation could create a stage before its pending reservation or
move a pending control into the stage; those unreserved or moved artifacts are
not adopted automatically. A reported error can follow successful creation or
fsync, so inspect the controls and retain all stage names. Neither old
source-transition commands nor manual promotion may publish this stage.
Coordinated source/journal/target/HEAD commit, generation history and
head-only rollback remain unimplemented; normal apply remains blocked and unauthorized.

### Preserve a prepared successor target image (no publication)

After an uncancelled `prepare-successor`, a separately authorized operator can
materialize the reviewed regular target in a new private stage and copy that
exact staged inode's bytes to a separate target snapshot envelope:

```sh
bash infra/chezmoi/bin/chezmoi-target-exchange prepare-successor-target "${common[@]}" \
  --writers-quiescent --trusted-uid-stable-mount --authorize-target-stage \
  --target-stage /source/parent/.dragonarchy-target-stage-UNIQUEID \
  --target-image /private-parent/new-successor-target-image

# Verify the separate image envelope; this does not verify ownership or publish it:
bash infra/chezmoi/bin/chezmoi-target-recovery verify \
  --host HOST --user USER --inventory-json /absolute/inventory.json \
  --offline-local-inspection --snapshot /private-parent/new-successor-target-image
```

Use the same selected host, user, inventory and baseline transaction. The stage
must be a fresh direct child of the source parent with the indicated prefix and
8–64 letters, digits, `_` or `-`; that parent and the existing target parent must
be on the same mount. The independent image must be fresh, outside and
nonoverlapping with the home, source, checkout, predecessor backups, candidate
and merged input, under a user-owned private 0700 parent without ACLs/xattrs.
A separate path is not proof of independent storage: arrange suitable durable
storage independently. Omit `--offline-local-inspection` for a local tuple.
New reviewed remote bundles include the existing source-merge and target-recovery
imports; older retained bundles are not upgraded.

The command holds the owner lock and requires an uncancelled prepared baseline.
It rechecks the complete current plan, explicit target decision, predecessor target
backup, source snapshot and live source, and the prepared source stage; it copies
the selected regular source leaf to a fresh target inode using the reviewed target
mode and prior target group. It independently copies that inode into a verified
snapshot envelope, and retains a self-inode-bound `TARGET.json` in the target
stage binding the enrollment, pending control, staged inode and image. Before
creating either output, it writes and fsyncs one exclusive
`SUCCESSOR-TARGET-RESERVATION.json` in the ownership root, binding both names,
their parent identities and the existing pending generation. After the copy and
review rechecks, `SUCCESSOR-TARGET-READY.json` binds the reservation, target
stage and image directory inodes, target inode, control and image fingerprints.
No second target preparation is accepted for that pending generation. It
rechecks these inputs and the old target before reporting success. It does not itself create a new-source snapshot, switch any live name,
establish HEAD, or authorize publication or apply. Image verification alone does not prove
that the original preparation completed or authorize ownership. Matching bytes
never confer ownership.

This is unexecuted source implementation, not runtime or crash qualification.
Keep the UID and mount namespace stable and all readers and writers quiescent;
raw chezmoi, older code and uncooperative same-UID/root processes bypass the
cooperative lock. A failure can retain a partial target stage, an incomplete or
complete image, or both; never infer ownership from their names or delete them
as a retry. `inspect-ownership` reports whether target controls exist but does
not verify their artifacts. `inspect-successor` reports a reservation without
claiming its output names; with complete target evidence it verifies the bound
stage and image but cannot prove that the original command completed after all
context-exit checks. `cancel-successor` retains and binds those controls and
outputs; it does not delete them. A partial control or changed completed stage
or image refuses and may require manual review. The reservation does not
exclusively reserve either filesystem name: a conflicting entry is not adopted.
Earlier unreserved target stages are not discovered or adopted automatically;
retain and review them separately. Retain all output and do not manually promote
any stage. A separate future protocol must add generation history and coordinated
publication and head-only rollback.

### Preserve the prepared successor source and journal

After a completed source preparation and target stage/image preparation, the
same owner can copy the prepared source tree and its v2 journal into a separate
private image. This command does **not** exchange the source, journal, target or
HEAD and does not authorize publication:

```sh
bash infra/chezmoi/bin/chezmoi-target-exchange snapshot-successor-source "${common[@]}" \
  --writers-quiescent --trusted-uid-stable-mount --authorize-source-image \
  --destination /private-parent/new-successor-source-image

bash infra/chezmoi/bin/chezmoi-target-exchange verify-successor-source "${common[@]}" \
  --writers-quiescent --trusted-uid-stable-mount \
  --snapshot /private-parent/new-successor-source-image
```

Run on the selected host with the same inventory and baseline transaction. The
fresh image destination must be outside and nonoverlapping with the home,
source, checkout, predecessor backups, candidate, merged output and target
image, under an existing caller-owned private 0700 parent without ACLs/xattrs.
The command requires an uncancelled pending preparation with completed target
stage evidence. Under the existing source lock it rechecks the baseline and
current plan, predecessor source and target backups, live source, prepared source
and journal, and the target stage and target image. It copies the staged source
and journal into an object envelope and verifies each copied regular file,
metadata evidence, inode bindings, exact artifact set and completion marker.
The source stage and source parent retain the existing noatime, same-mount,
metadata and no-symlink limitations. A source image is a separate copy, not
proof of independent storage; arrange suitable durable storage separately.

The image uses a distinct format, not the ordinary source-recovery snapshot
format. Before creating it, the command exclusively writes and fsyncs
`SUCCESSOR-IMAGE-RESERVATION.json` in the ownership root, binding the
destination, parent inode and mount to the enrollment, pending source stage and
target-ready evidence. After copying and verifying, it writes and fsyncs
`SUCCESSOR-IMAGE-READY.json`, binding the image root inode and mount and exact
manifest and record fingerprints. A second or different image is refused.
An existing reservation may be retried only with the same destination and
unchanged parent while the destination name is absent. The reservation does not
exclusively reserve that filesystem name; an existing or raced-in entry is never
adopted or deleted. If creation leaves a partial or complete image without ready
evidence, retain it for review rather than retrying over it.

`inspect-ownership` reports control presence only. `inspect-successor` verifies
a bound completed image against the pinned source stage and journal, but cannot
prove the original command completed its context-exit checks; with only a
reservation it reports the name without claiming the entry. Cancellation
retains and binds the source image controls, and verifies a completed image before
cancelling; incomplete controls or changed completed artifacts refuse. A
reservation-only cancellation preserves any output without claiming it. The
controls remain with baseline restoration and are included in the release
archive. Earlier unreserved images are not adopted or discovered automatically.

Verification requires the same uncancelled preparation, target evidence,
live predecessor source and current review to remain available and unchanged;
it is not a general offline restore tool and refuses after cancellation or source
drift. A completion marker alone does not establish successful command completion.
The source and target gates remain in place; raw chezmoi and noncooperating
writers can bypass them. This source implementation has not been runtime- or
crash-qualified. There is still no successor publication or rollback command.

### Reviewed creation of one absent regular leaf

Use the same plan, full explicit decision file, selected identity, existing
source lock, quiescence and stable-namespace assertions as above. Select
`create` for the absent leaf, omit `--backup`, and use a fresh transaction in
its **already existing** parent:

```sh
consent=(--writers-quiescent --trusted-uid-stable-mount --authorize-create)
bash infra/chezmoi/bin/chezmoi-target-exchange prepare "${common[@]}" "${consent[@]}" \
  --plan /absolute/plan.json --decisions /absolute/decisions.json \
  --target-base64 BASE64_FROM_REPORT
bash infra/chezmoi/bin/chezmoi-target-exchange inspect "${common[@]}"
bash infra/chezmoi/bin/chezmoi-target-exchange commit "${common[@]}" "${consent[@]}"
bash infra/chezmoi/bin/chezmoi-target-exchange finish "${common[@]}" "${consent[@]}"
# If the published inode is still unchanged, retain it in stage and restore absence:
bash infra/chezmoi/bin/chezmoi-target-exchange rollback "${common[@]}" "${consent[@]}"
bash infra/chezmoi/bin/chezmoi-target-exchange finish "${common[@]}" "${consent[@]}"
```

Preparation records the reviewed identity, decision, mode and staged inode.
Commit uses `renameat2(RENAME_NOREPLACE)` to publish only into an absent name;
rollback uses the same no-replace operation to move the unchanged inode back
to `stage`, rather than unlinking it. Recognized pre- and post-move topologies
can resume after an interruption; an unexpected target or stage is retained and
refused. Shared parent modes and existing children are not deliberately changed,
but creating the transaction and moving a leaf changes directory metadata,
including mtime/ctime. No parent directories are created, symlink desired
targets are not published, and a retained stage is not a durable backup of
later edits. This operation is not a whole fresh-home installation, and
without enrollment, ordinary guarded apply can subsequently change the file.

## Isolated desired-source rendering

After separate approval to use the selected inventory and private output
location, render the current manifest selection without reconciling the user's
source or applying to the home:

```sh
bash infra/chezmoi/bin/chezmoi-source-render \
  --host HOST --user USER --inventory-json /absolute/inventory.json \
  --offline-local-inspection --destination /private-parent/new-render
```

Omit `--offline-local-inspection` for a local inventory tuple. For a remote
tuple, run on the selected host as the selected non-root user; no SSH is
initiated. The destination must be a fresh absolute directory below an existing
caller-owned 0700 parent, outside and nonoverlapping with the selected home,
source and repository. The command creates `source` and `RENDERED.json` within
that private envelope. It uses the selected manifests and source encoding,
creates entries exclusively, and never writes a source ownership journal or
publishes to the home. It retains incomplete artifacts on error.

This render is an offline review input, not a backup, an enrollment, a
consistent repository snapshot or evidence of target ownership. It does not
execute chezmoi templates, prove rendered target behavior, verify concurrent
writers, or authorize apply. Repository input and private output must remain
quiescent; path/mount races and same-UID interference are not authenticated.
The output is not qualified for replacing the normal source transaction.

## Offline source cutover candidate

`bash infra/chezmoi/bin/chezmoi-source-candidate` builds a **non-publishable**
candidate from a separately created, verified source snapshot. It has not been
runtime- or crash-qualified. Obtain independent review and separate operational
approval before using it on real data.

After separately authorizing preservation and actually quiescing source writers,
create the independent snapshot with
`bash infra/chezmoi/bin/chezmoi-source-recovery snapshot --host HOST --user USER
--inventory-json /absolute/inventory.json --offline-local-inspection
--writers-quiescent --destination /private-parent/new-snapshot`.
Then, with the same inventory artifact:

```sh
bash infra/chezmoi/bin/chezmoi-source-candidate \
  --host HOST --user USER --inventory-json /absolute/inventory.json \
  --offline-local-inspection --snapshot /private-parent/new-snapshot \
  --destination /private-parent/new-candidate --acknowledge-unmerged
```

Omit `--offline-local-inspection` for a local inventory tuple; for a remote
tuple run on that host as the selected account. The output must be a fresh
absolute directory below an existing caller-owned 0700 parent, outside and
nonoverlapping with home, source, snapshot and repository. Partial artifacts
are retained.

The `baseline` subdirectory is an offline restoration of **all** snapshot slots:
source, opaque journal, lock, stage and backup, with its own restoration
receipt. It never decodes or upgrades the old journal. Separately,
`candidate/source` contains only current manifest-selected desired entries;
its fresh sibling v2 journal records only those newly rendered entries.
`CANDIDATE.json` lists exact source-name collisions and old unselected source
entries for review, using byte-path base64. It does **not** detect aliases or
provide dispositions. Keep all output private.

**Do not publish or apply this candidate.** Old source entries are retained in
the separate baseline, **not merged into the candidate**; moving it into the
home would omit personal data. Its fresh journal does not establish historical
ownership, and the output does not authorize adoption, revalidate the live
source, preserve target-home files, or prove repository snapshot consistency.
The existing snapshot's restrictions apply, including refusal of hardlinks,
ACLs/xattrs, special files, unsupported flags/mounts and SQLite data. Candidate
inspection similarly refuses unsupported metadata. Same-UID writers and mount
races are not authenticated; the private snapshot/output must remain
quiescent. This candidate is not itself a source/journal publisher.

## Reviewed offline source merge

`chezmoi-source-merge` builds a **separate, non-publishable** merged source from
the independent snapshot and the candidate above. This code has not been
runtime- or crash-qualified; obtain independent review and separate approval
before operating on real data. Keep the snapshot, candidate, inventory,
repository, decisions and outputs private and quiescent throughout both
commands. `--inputs-quiescent` is an operator assertion, not a lock or proof.
The old snapshot and baseline remain the independent recovery material: the
merge does not decode the old journal or change the live source.

First create a private decisions file from the template (use the same inventory,
snapshot and candidate for both commands):

```sh
( umask 077; set -C
  bash infra/chezmoi/bin/chezmoi-source-merge \
  --host HOST --user USER --inventory-json /absolute/inventory.json \
  --offline-local-inspection --snapshot /private-parent/new-snapshot \
  --candidate /private-parent/new-candidate --inputs-quiescent \
  > /private-parent/source-decisions.json
)
```

Review **every** record, including the root directory. Paths and decoded targets
are base64-encoded raw bytes; a null decoded target denotes a hidden/ignored
path or the source root, not proof of safety. Each record contains old and
desired metadata and hashes where applicable. The only supported action is the
listed `required_action`: `share-directory` keeps the old directory metadata,
`retain-unowned` copies the old unselected entry, and `use-desired` replaces an
exact regular-file collision in the *offline output* with the selected file.
Explicitly set `action` to that value for every entry after review. Do not treat
matching bytes or a backup as proof of ownership; the original remains in the
independent snapshot. If a proposed action is unacceptable, do not proceed.
This source decision file is separate from target-leaf cutover decisions.

```sh
bash infra/chezmoi/bin/chezmoi-source-merge \
  --host HOST --user USER --inventory-json /absolute/inventory.json \
  --offline-local-inspection --snapshot /private-parent/new-snapshot \
  --candidate /private-parent/new-candidate --inputs-quiescent \
  --decisions /private-parent/source-decisions.json \
  --destination /private-parent/new-merged
```

Omit `--offline-local-inspection` for a local inventory tuple. The destination
must be fresh, outside and nonoverlapping with home, source, snapshot, candidate
and repository, under an existing caller-owned 0700 parent without ACLs/xattrs.
Incomplete artifacts are retained, not automatically removed or retried.
The template binds the snapshot, selected candidate, manifest inputs and exact
source observations; changing inputs requires a new review. The offline output
contains `source`, a fresh sibling v2 state and lock, and `MERGED.json`. Shared
old directories and retained old entries remain unowned; only selected entries
actually rendered into the output are journaled. A selected shared directory is
refused if retaining its mode would change the selected outcome.

New `MERGED.json` receipts record that a separate reviewed source and journal
transition is required. Existing v1 receipts can instead contain the historical
blocker `source and journal publication and rollback not implemented`; that is
a claim recorded in the artifact, not a statement about the current
implementation. Verification recognizes either exact blocker list without
rewriting the receipt, while still checking every other receipt field and the
reconstructed output. Other receipt variations are refused. Older verifier
versions expecting only the historical list will refuse new receipts; preserve
the artifact and use the updated verifier rather than editing it. Neither receipt
authorizes publication; the separately staged and authorized transition below
is implemented in source but remains unexecuted and unqualified.

To independently check the existing output against the snapshot, candidate,
current selected manifests and the same completed source decisions:

```sh
bash infra/chezmoi/bin/chezmoi-source-merge \
  --host HOST --user USER --inventory-json /absolute/inventory.json \
  --offline-local-inspection --snapshot /private-parent/new-snapshot \
  --candidate /private-parent/new-candidate --inputs-quiescent \
  --decisions /private-parent/source-decisions.json \
  --verify-merged /private-parent/new-merged
```

This checks the private output's exact entry set, supported metadata, file and
link contents, and v2 journal against the reconstructed reviewed merge, rather
than treating `MERGED.json` or matching bytes as authorization. Verification
does not write the output or inspect the live source. The merged output requires
a noatime mount: otherwise inspecting even an unexpected symlink could modify
its atime. The snapshot, candidate, merged output, decisions and repository must
remain quiescent; the result is not an authenticated or atomic snapshot and
does not bind future inode identities.

### Same-filesystem source staging (no publication)

The same command can explicitly build a **separate** staged source and v2
journal beside the existing source. This implementation has not been runtime-
or crash-qualified; obtain independent review and separate operational
approval before using it on real data. It does not publish, exchange, rename,
or roll back the live source or its journal and is not called by install.

After the independent snapshot, merge and decisions above, actually stop all
source, editor, service and chezmoi writers and keep the snapshot, candidate,
merged output, decisions and repository quiescent. On the selected host as the
selected account, choose a fresh direct child of the live source's parent,
named `.dragonarchy-source-stage-` followed by 8–64 letters, digits, `_` or `-`:

```sh
bash infra/chezmoi/bin/chezmoi-source-merge \
  --host HOST --user USER --inventory-json /absolute/inventory.json \
  --offline-local-inspection --snapshot /private-parent/new-snapshot \
  --candidate /private-parent/new-candidate --inputs-quiescent \
  --decisions /private-parent/source-decisions.json \
  --verify-merged /private-parent/new-merged \
  --stage-at /source/parent/.dragonarchy-source-stage-UNIQUEID \
  --authorize-stage --writers-quiescent --trusted-uid-stable-mount
```

Omit `--offline-local-inspection` for a local tuple. The route takes a
nonblocking exclusive flock on the existing owned single-link 0600 source-sync
lock. Under that lock it compares the live source and all exact transaction
companions to the independent snapshot, pins the live source root and opaque
journal while staging, and rechecks the inventory, decision, snapshot,
selected candidate and merged output. It creates a private directory
exclusively and reconstructs the reviewed source and its v2 journal on the
same mount, recording observed identities and hashes in `STAGED.json` after
rechecks. The receipt explicitly says publication is not authorized. It does
not decode the old journal or use matching bytes as ownership authority.

This subset requires an existing source directory, regular journal and lock,
absent normal sync stage/backup and cutover marker, a source parent owned by
the selected account without group/world write or ACLs/xattrs, and a noatime
source-parent mount. It refuses snapshots or merged recipes containing actual
symlinks; all other snapshot/merge limitations above still apply. A failed or
interrupted operation can leave a partial private stage: retain it for
inspection; this route never automatically deletes or retries it. It does not
create a pending-cutover marker because it performs no namespace switch.
Normal sync/apply is **not** blocked after the lock is released, so a staged
copy and its observed inode identities can immediately become stale.

**Do not manually promote this stage.** The separate explicit transition below
is source-level implementation, not operational approval or qualification.
The flock is advisory; UID and mount stability and quiescence are operator
assertions, not protection against noncooperating writers or raw `chezmoi apply`.

### Explicit source/journal transition

`bash infra/chezmoi/bin/chezmoi-source-transition` implements a bounded
publisher and rollback for the already-reviewed stage, not target apply.
It has not been executed or crash-qualified. Obtain independent review and
separate operational approval before using it on real data. The operator must
stop **all** relevant source readers and writers, including raw chezmoi apply,
throughout begin, commit or rollback, finish, and any interruption. The source
lock alone does not stop them. The independent snapshot, stage and inventory
must remain intact and quiescent. Run on the selected host as the selected user:

```sh
bash infra/chezmoi/bin/chezmoi-source-transition begin \
  --host HOST --user USER --inventory-json /absolute/inventory.json \
  --offline-local-inspection --stage /source/parent/.dragonarchy-source-stage-UNIQUEID \
  --snapshot /private-parent/new-snapshot --authorize-transition \
  --readers-writers-quiescent --trusted-uid-stable-mount
```

Omit `--offline-local-inspection` for a local tuple. Repeat the same identity,
stage and three assertion flags with `inspect`, `commit`, `rollback` or `finish`
instead of `begin`; only `begin` takes `--snapshot`. `begin` rechecks the
snapshot and stage receipt under the existing lock, writes and fsyncs exclusive
intent in the stage, then hard-links it exclusively as the sibling
`SOURCE.chezmoi-sync-cutover` pending marker. No source or journal is exchanged
by begin. `commit` exchanges source first and journal second; `rollback`
exchanges journal first and source second. Each uses `renameat2` exchange,
retains both displaced inodes inside the stage, and fsyncs both directories.
`inspect` identifies known old/old, new/old and new/new orientations; unknown
topologies are reported and retained. Commands can be repeated after recognized
interruptions. A complete intent with no marker and old/old topology can be
resumed by commit or rollback. Incomplete intent or unknown names require manual
inspection, not automatic cleanup.

`finish` checks both complete trees and journals. Before moving the pending link
without replacement into a retained stage name, it exclusively hard-links the
bound transition intent as `SOURCE.chezmoi-sync-source-release` and fsyncs the
source parent. This source-side link is the release intent and gate. It remains
present through revalidation and fsync of the retained release marker and stage.
The command then links the intent under a retained `RELEASE-GATE-COMMIT` or
`RELEASE-GATE-ROLLBACK` stage name, rechecks and fsyncs, and unlinks only the
recognized source-side gate. It rechecks and fsyncs the resulting absence.
Unknown names, identities, links, or topologies are retained and refused.

Use `inspect` with the same stage and assertions after interruption; it reports
both `pending` and `release_gate`. Repeat the authorized `finish` for a
recognized pending-plus-gate state or a released-marker-plus-gate state. If
the gate unlink occurred but its subsequent fsync or checks failed, the gate
may already be absent: the retained stage release and gate markers were
revalidated and fsynced before unlink. A later cooperating operation fsyncs
and rechecks the source-side absence under the lock before proceeding. Such an
operation may change the source before a later `finish` retry, which can then
refuse its original topology; retain the reports and all artifacts. An absent
gate alone is not proof that `finish` reported success or was inspected.

Rollback after a completed release reacquires the pending marker only if both
retained trees and journals still match; any subsequent sync or editing can
make rollback refuse. Old opaque journal bytes are never parsed by this
transition. A rollback to an opaque journal does not make normal v2 sync accept
it. Current cooperating sync/recovery, source staging and snapshot/preview,
guarded apply, and target exchange check the gate; their lock-held absence
barrier fsyncs and rechecks it before mutation. Normal and recovery remote
bundles include the engine; newly built retained reviewed bundles also include
the transition, staging and their imports. Previously built bundles and older
code do not enforce the new gate, including when completing an older
transition. Raw chezmoi and noncooperating readers/writers also bypass it.
Quiescence throughout interruption and inspection remains mandatory.

For commit and rollback retries, the transition rechecks and fsyncs the
pinned intent, recognized links, both directories and exact marker-absent
source/journal topology *before* relinking a pending marker after a partial
begin or released commit. It also rechecks the pinned intent
inode, all recognized marker links, source/journal topology, parent and stage
bindings, and fsyncs the intent and both directories before proceeding from
an observed orientation. It repeats those checks and fsyncs before accepting a
completion marker, including when a prior exchange succeeded but its fsync
failed. A `finish` retry that finds the recognized released marker likewise
rechecks and fsyncs the intent and both directories before reporting success.
Inspection remains read-only. An error can still mean a rename or link
occurred: retain everything and inspect before repeating the authorized action.
The source pending name can be absent during a gated finish; its absence alone
does not prove release completed. Keep all readers and writers quiescent until
the explicit finish is inspected and resolved. These checks do not make
the separate source transition usable while a target ownership root is active,
and do not implement a target successor or a combined source/target commit.

The route inherits stage limitations, including no symlinks, supported metadata
only (including refusal of setuid, setgid and sticky bits), the noatime
same-mount requirement, and existing source/journal/lock.
It assumes a trusted stable UID and mount namespace and cooperative lock. It
does not authenticate hostile same-UID/root actors or preserve uninspected
filesystem-specific metadata. Nonzero project IDs and other reported extended
inode attributes are refused. Directory fsync and exclusive links are requested,
but power-loss behavior depends on the filesystem honoring them; unexpected
reboot or I/O-error states must remain blocked and be inspected. If the
filesystem loses an already-fsynced pending marker, the gate cannot detect that
loss. No target ownership, safe normal apply, fleet or crash qualification is
claimed.

This is a deliberately limited static interpretation, not a full chezmoi
simulation. It refuses decoded aliases, visible source symlinks, templates,
unsupported attributes/control files, empty/removal ambiguity, differing types
at exact collisions and interrupted snapshot stage/backup trees. Hardlinks,
xattrs/ACLs, special files, foreign owners, unsupported flags/mounts and SQLite
remain unsupported by snapshot/scan. Refusal names the first blocker; it does
not silently drop it. Symlink bytes are copied without following them where
supported (for example under ignored paths). Because `readlink` can update a
link's access time, a snapshot containing any symlink requires a noatime mount
for the snapshot and its object links; otherwise the merge refuses before
verifying those links. The merged output's link atimes are restored after its
last scan. Timestamp/identity
checks are not protection against same-UID or mount manipulation; quiescence
and a trusted private parent are required.

**Do not directly publish, sync or apply the merged output.** Its historical
receipt correctly describes that offline output, not authorization for the
separate staged transition. Source/journal switching remains multi-name and
non-atomic, and target-home review and runtime/crash qualification remain
unresolved. Normal local and remote install behavior is unchanged and is not
safe existing-home adoption.

## Reviewed target-leaf preservation

`bash infra/chezmoi/bin/chezmoi-target-recovery` provides a bounded,
independent backup of **one** explicitly selected existing target regular file
or symlink from a previously generated `./install --cutover-plan` JSON report.
It does not adopt anything or publish a restore into the home. For a remote
inventory tuple run it on the selected host, as that host's selected non-root
user, with `--offline-local-inspection`; it does not initiate SSH. Each command
requires `--host`, `--user` and the same `--inventory-json` artifact used for
the report. Keep the report, inventory and backups private.

After separately obtaining permission to inspect and preserve the target, review
the report's `desired` conflicts, aliases, exclusions and writer requirements.
For an individual desired target, copy its exact `target_path.bytes_base64`
value (not its display text). With the relevant writers actually quiescent:

```sh
bash infra/chezmoi/bin/chezmoi-target-recovery snapshot \
  --host HOST --user USER --inventory-json /absolute/inventory.json \
  --offline-local-inspection --plan /absolute/reviewed-plan.json \
  --target-base64 BASE64_FROM_REPORT --writers-quiescent \
  --destination /private-parent/new-snapshot
bash infra/chezmoi/bin/chezmoi-target-recovery verify \
  --host HOST --user USER --inventory-json /absolute/inventory.json \
  --offline-local-inspection --snapshot /private-parent/new-snapshot
bash infra/chezmoi/bin/chezmoi-target-recovery restore \
  --host HOST --user USER --inventory-json /absolute/inventory.json \
  --offline-local-inspection --snapshot /private-parent/new-snapshot \
  --destination /private-parent/new-offline-restore
```

Omit `--offline-local-inspection` for a local inventory tuple. Destination
parents must already be caller-owned, mode 0700, without ACLs/xattrs, and
outside/nonoverlapping with the selected home and source. Destinations must be
new; restore creates an offline `target` plus `RESTORED.json`, never the
original path. A failed operation retains partial artifacts for inspection.
Snapshot compares the selected target's type, identity and content/link text to
the report and refuses changed observations. Matching bytes, a report or a
backup do not establish historical ownership or authorize replacement.

This tool refuses directories, absent targets, special files, hardlinked leaves,
mount boundaries, foreign ownership, ACLs/xattrs, unsupported inode flags and
SQLite files/possible sidecars. It does not follow a symlink or back up its
referent, shared directories, unrelated children, source/journal, service state
or runtime data. Use a separately qualified preservation method for those.
It requires Linux no-follow/no-atime and `/proc` facilities. Quiescence is an
operator assertion, not a lock on editors or authentication; same-UID changes,
rename/mount races, symlink atime and crash durability remain limitations.
No in-place restore, rollback, journal transition, target adoption or safe
general apply is provided. Normal local and remote callers still invoke raw
`chezmoi apply`; they do not enforce this review or protect existing targets.
