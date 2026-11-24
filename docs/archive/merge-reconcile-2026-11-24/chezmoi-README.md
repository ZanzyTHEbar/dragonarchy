# Historical pre-merge reference — not an active contract

This is the destination branch record at 3ad2bad before reconciliation. Later decisions and the current lifecycle ledger supersede its status, providers, examples and capability claims. NetBird was explicitly retired; this historical text does not authorize its operation. OpenFortiVPN was not retired by that decision. No native qualification is implied.

---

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
| `session-core.manifest` | Hyprland, Waybar, Walker, Elephant |
| `session-shell.manifest` | Autostart, Clipse, SwayNC, SwayOSD |
| `session-zsh.manifest` | Zsh config, host-specific overlays |
| `devtools-core.manifest` | nvim, kitty, tmux, zed, lazygit, yazi, alacritty, fastfetch, fcitx5 |
| `git-ssh.manifest` | git, gpg, ssh (public keys only) |

## Sync mechanism

`bin/chezmoi-sync` reads all manifests and syncs the declared source paths into `~/.local/share/chezmoi/` (chezmoi's source directory). It is idempotent and lightweight.

The source journal records paths owned by this sync. New source transactions
write an authoritative v2 journal with source type, mode and SHA-256 content
evidence; an older engine rejects this version. Before replacing or pruning a
v2-owned entry, sync requires its current source type, mode and bytes to match
the recorded evidence. Missing or changed entries stop for inspection. This
does not distinguish a replacement with the same type, mode and bytes, or
track ACLs, ownership or other metadata. It assumes cooperating same-UID
writers and is not authentication against them.

Existing v1 journals remain v1: they have no prior content evidence. Sync
refuses a stale, missing or differing v1-owned entry before staging, even when
the difference is a legitimate desired update. An equal file is left
unverified, not rewritten or proven to have been managed; a v1 directory is
likewise unverified and is not assigned a new mode or pruned. Preserve and
inspect the source and journal before resolving a conflict. There is no
automatic v1 adoption or general migration procedure; new entries beneath an
unverified v1 directory also stop for inspection. A conflicting source
reconciliation can stop an install that invokes it; this is not a blanket
install gate or a target-ownership check.

An existing, unjournaled
file or symlink at an exact manifest source path is a conflict: sync stops
without replacing it. Existing unjournaled directories can be shared; their
permissions and ownership are not adopted by the journal. Resolve a conflict
only after reviewing the personal source entry and choosing how to preserve it.
This rule concerns the chezmoi **source** directory, not existing home targets;
it is not a Stow or target-home cutover procedure. When the desired source uses
`dot_config`, sync also refuses an existing `private_dot_config` directory:
both name `.config` in chezmoi. It does not move or adopt that directory. This
one check is not a general differently encoded alias detector and does not cover
symlink aliases or races with writers outside the sync lock. Some file/directory
transitions are rejected rather than migrated.

Before staging an existing source, sync scans its entire tree without following
symlinks and refuses any regular file with multiple hardlinks, including an
unowned file. Whole-tree copying would otherwise break those relationships. The
error identifies the source path; preserve and review it and its other links
before choosing how to proceed. Unreadable directories and stat errors also
stop sync. This check runs after recovery and before the staging journal; it
does not change file permissions. When no lock exists and there is no
interrupted transaction, a preliminary inspection avoids creating a lock for
an already-conflicting source; sync checks again under the lock. Local preview
checks the original source before copying it, so it does not hide a hardlink
conflict in its scratch copy.
The check assumes cooperating writers: a link added
after inspection or a mount/ancestor replacement can race the check. Older
engines do not have this protection. It does not establish source ownership,
protect personal edits to journal-owned entries, or resolve target aliases.

Sync journals staging before creating it and finalization before removing its
backup. A stage or backup next to an absent or completed journal is not proof
of transaction ownership: sync stops instead of deleting it. This includes
leftovers from older interrupted syncs; inspect and preserve them before any
manual resolution. Recovery assumes no other process changes transaction paths
outside the shared sync lock.

Recovery is attempted before the selected manifest paths and payload are
validated. A v1 or v2 `prepared` or `prepared-new` transaction, a `staging` or
`staging-new` transaction with a stage, or a `finalizing` transaction with a
backup now stops without changing the transaction trees or journal. The journal
cannot prove those trees have not been edited. Stop other writers and
preserve copies of every existing source, journal, stage and backup at the exact
paths printed by the error; compare their contents and modes before choosing a
manual recovery. Do not delete transaction paths or use an older engine to
force a retry. No automatic merge or safe general cleanup procedure is provided.
Recovery can still finish a staging state without a stage or a finalizing state
without a backup. A stopped recovery can leave the source path absent until it
is manually resolved. Inventory host selection and source-path/lock validation
still precede recovery. The
`staging`, `staging-new` and `finalizing` journal states require the current
engine: for a remote retry, use a controller that builds a bundle containing
this engine. A rolled-back controller with an older engine cannot parse those
in-progress states; do not remove transaction files to force it through.
This is bounded process-interruption protection, not a power-loss durability
or uncooperative-writer guarantee. An older engine may perform unsafe v1
recovery or sync. Normal successful sync removes its backup; the shared lock
does not coordinate unrelated writers, and changes after inspection may race.

For an approved remote-host recovery when desired manifest inputs are missing,
`./install --host <inventory-host> --user <managed-user> --recover-user-source`
ships only the current recovery engine and its target-path validator. It
re-resolves the inventory tuple, validates the target paths, and recovers only
the journal-authorized source transaction; it does not build the desired
payload, apply chezmoi targets, bootstrap themes, or run system provisioning.
It is not a dry run or a target-home/Stow cutover. It requires a valid inventory,
an exact host name that is not also a group, the matching non-root remote user
and an authorized SSH connection. Inventory and limit expansion must select
only that host; the play rechecks the selected host set and verifies that the
effective UID is the selected user's UID before recovery staging. It rejects
local/container and mobile-profile recovery. Live execution requires the
separate approval described in the lifecycle contract. No untracked transaction
directory is removed as a workaround. Inventory and target filesystem state can
still change between these checks; they are not locked against outside writers.

The `install` script at the repo root calls `chezmoi-sync` as part of user-state application.
For a local user-state dry run, it snapshots an existing source and its completed
ownership journal under the existing sync lock, then reconciles and diffs only
the temporary copy. It does not create a lock or recover an interrupted source
transaction in the user's home. An in-progress journal, untracked stage/backup,
or completed journal without its source and lock stops the preview; review and
recover the source separately. An unjournaled source is copied without adopting
its entries. The existing lock must be openable read/write, as for a real sync.
Preview does not verify source-parent write permissions or predict later ACL,
filesystem or permission changes; a successful diff is not proof that sync or
apply will succeed. The snapshot assumes writers cooperate with the sync lock
and is not a target-home ownership check or authorization to apply the diff.

The private temporary preview can contain personal source data. Cleanup uses
the recorded temporary-directory identity and descriptor-relative traversal,
does not follow symlinks in the copy, and stops on a different filesystem or
an identity mismatch. The temporary parent is resolved to an existing physical
directory before creation, including when `TMPDIR` is relative or a symlink;
this does not lock its ancestors against later replacement. On Linux cleanup
needs `/proc/self/fd` to repair inaccessible copied
directory modes. A cleanup failure is reported with the private path; a
successful preview becomes a failure, while an earlier failure status is
retained. Inspect any leftover private directory before removing it. Concurrent
uncooperative renames or mounts are outside this cleanup's guarantee, and a
forced termination can leave the temporary copy behind. A termination between
`mktemp` creating the directory and the shell recording its path and identity
can leave an empty directory, before any source data is copied. The shell traps
do not forward signals to child commands or guarantee that they have stopped.

## Existing-home cutover plan (row 13; inspection only)

`install --cutover-plan` is a separate, **read-only product API**, not a dry-run
apply, adoption command, recovery executor or authorization to change a home.
It branches before normal dependency checks, Ansible provisioning, source sync,
preview staging and chezmoi initialization. It launches neither Ansible nor SSH.
There is deliberately **no apply mode**. Normal install/apply is unchanged; this
planner does not make those routes safe for an unreviewed existing home.

The planner requires an explicit offline, complete `ansible-inventory --list`
JSON artifact. Obtain that separately from the declared inventory under approved
controller conditions; Ansible itself can create controller temporary files, so
the planner never invokes it implicitly. Keep the artifact private. For example,
the **separate inventory export** is:

```sh
ansible-inventory -i infra/ansible/inventory/hosts.yml --list > /approved/private/inventory.json
```

After approval to inspect the selected host's actual home, run **on that host**:

```sh
./install --host ubuntu-mobile-dev --user ubuntu --cutover-plan \
  --cutover-inventory /approved/private/inventory.json --offline-local-inspection
```

For a local/container inventory connection, omit `--offline-local-inspection`.
For an inventory SSH connection, that flag explicitly asserts that the local
filesystem belongs to the selected inventory host; it **does not** convert the
inventory profile/connection to local or enable any normal local-apply route.
The planner requires the selected non-root effective UID, passwd home and HOME
to match the declared tuple. It records the kernel hostname but cannot attest
hardware identity or authenticate/freshness-check a supplied inventory artifact.
Do not label a controller's home as another host merely because paths match.
There is no remote status probe, mounted-home remapping or automatic transport.
Without this explicit local-inspection assertion, remote-host plans fail before
home enumeration. `--home`, `--source-dir`, `--target` and `--connection`, if
supplied, must match the artifact's exact managed-user tuple. Host/group aliases
and collisions are rejected, using the existing target-tuple policy validator.

The direct API, equivalent to the canonical route, is:

```sh
bash infra/chezmoi/bin/chezmoi-cutover-plan --host <host> --user <user> \
  --inventory-json /approved/private/inventory.json [--offline-local-inspection]
```

Successful output is one `dragonarchy-cutover-plan-v1` JSON object on stdout;
the caller chooses whether/where to save it (use a private 0700 directory and
0600 file). It contains paths, identities and hashes that can disclose personal
state, but not file contents. Exit 0 means a report was produced, **not** that
cutover is safe. Inspect `blockers`, `desired_semantics_resolved`, `unresolved`
and each target's `category`. Validation/inspection failure emits an error JSON
and exits 2; argument errors may use the CLI's normal stderr diagnostic.

### What the report establishes

- Actual inventory-selected manifest planning reuses `host_selection` and
  `sync_manifest`, including exclusions and host overlays. The ordered static
  name decoder follows chezmoi **2.72.2** `internal/chezmoi/attr.go` and
  `chezmoi.go`, not repeated prefix stripping. It handles `dot_`, `literal_`,
  `.literal`, regular/private/readonly/empty/executable attributes, and symlink
  source contents. Unix link rendering follows `sourcestate.go`'s Go Unicode
  whitespace trim and `path_unix.go`'s unchanged link text. Regular static bytes
  are unchanged; modes use chezmoi's permission masks and the observed inherited
  Linux process umask. Templates (including an engine-encoded `.tmpl` filename),
  encrypted/create/modify/remove/run/exact/external operations, malformed
  attributes, personal chezmoi configuration and source control files **block**
  resolved rendering rather than being evaluated or treated as managed targets.
  This bounded decoder is not a claim of compatibility with every chezmoi
  version/configuration. Source references:
  https://github.com/twpayne/chezmoi/tree/v2.72.2/internal/chezmoi
- `desired` compares declared static targets with current regular files,
  directories and symlinks, retaining device/inode, UID/GID, link count, mode,
  size, mtime/ctime and SHA-256 bytes or raw link text. Redirected or nondirectory
  parents block descendant inspection; special files are never opened. A link
  lexically pointing into this checkout's `packages/` is only a
  `checkout-stow-candidate-not-ownership`: it is not certified Stow provenance,
  nor proof its referent has no personal edits. Matching bytes likewise remain
  `matching-bytes-ownership-unverified`. All historical target ownership is
  explicitly unverified, including where a source journal exists.
- Every path carries authoritative POSIX bytes as `bytes_base64`; JSON `text`
  is display-only (surrogateescaped bytes are ASCII-escaped). Newline and
  non-UTF-8 names are data, never shell commands or line-separated records. NUL
  is invalid in filesystem paths and the existing tuple/manifest validators
  reject it. No `eval`, shell expansion, newline-based file listing or template
  execution is used by the planner.
- The whole existing source and transaction stage/backup trees are inspected
  without intentional symlink traversal. Existing differently encoded aliases,
  including implicit parents such as `private_dot_config`, block resolution.
  Unsupported/template source aliases block globally rather than disappearing
  from the ownership assessment. Unselected source paths and runtime/personal
  exclusions remain preservation obligations, not adopted targets.
- Journal parsing reuses the engine's actual NUL-delimited v1/v2 parser without
  calling `validate`, `recover`, `sync` or `write`. The report includes journal,
  lock, stage and backup paths/topology, old/proposed records and v2 source
  type/mode/content drift. V1 records are always unverified. Neither version
  authorizes home-target replacement. Interrupted or malformed transactions
  remain visible blockers, not invitations to delete stage/backup or invoke an
  older engine.

The planner creates no source/config/controller/lock/journal artifacts, acquires
no locks and issues no requested filesystem writes. Regular-file and directory
reads require Linux `O_NOATIME`; permission failures do not silently downgrade.
Normal kernel read-access effects on symlinks may still occur. This is an
uncoordinated point-in-time observation, **not** a consistent snapshot, an
adversarial-writer defense or a backup. Rename/mount races can invalidate
observations between checks; fingerprints do not establish same-UID authority,
preserve ACLs/xattrs or prove durable restoration. It does not probe active
services, session processes, devices, network or native compatibility.

### Review, backup, service handoff and restore requirements

The JSON `recovery_requirements` is a review checklist with exact
`preserve_paths`, observed target identities, source transaction paths,
exclusions, and selected unit names plus their source-installed target paths.
It performs none of these actions:

1. Review every personal/unknown file, directory child, hardlink and Stow
   candidate; decide explicit keep/merge/replace disposition. Resolve source
   aliases, v1 uncertainty, v2 drift and interrupted topology without losing
   edits. Refresh the declared inventory artifact and review personal chezmoi
   configuration before relying on rendered semantics.
2. Identify actual writers from the selected unit references and session
   autostart/config, including non-unit compositor-launched programs. Inspect
   their effective fragments, drop-ins, dependencies, masks, enabled and active
   state. The report's unit list is **not** a list to stop blindly. Obtain
   approval for exact scoped quiescence and disable only reviewed competing
   activation during the cutover window. Do not use global `pkill`, process-name
   kills, blanket user-manager stops or a generic session restart.
3. Before **any** adoption, Stow unlink, source promotion, configuration/unit
   change or target replacement, obtain real backup authority and independently
   restorable copies. Preserve complete affected directory subtrees (including
   unrelated children), raw link text **and separately resolved link payloads**,
   source/journal/lock/stage/backup together, mutable exclusions, runtime
   generation/selection, unit state, ACLs/xattrs/owners/modes/timestamps and
   hardlink relationships. A checksum, old checkout or transaction hardlink is
   not a backup. Choose/verify the backup destination and restoration access
   with the owner; this planner neither invents nor creates it.
4. A future executor must bind approved identities and coordinate writers,
   record exactly created/replaced paths and provide no-replace publication,
   retained backups and interruption-aware rollback. No such executor or
   rollback authority is supplied by this phase. Replan under approved writer
   quiescence immediately before separately approved mutation.
5. For an approved rollback: first preserve intervening edits and quiesce only
   the approved exact writers. Restore saved target types/bytes/link text and
   metadata; remove newly created paths only with receipt-proven identity and
   no unreviewed children. Restore source/journal/stage/backup to their reviewed
   coherent topology, not by running ambiguous automatic recovery. Restore
   runtime generation/selection and unit fragments/drop-ins/masks/enablement;
   only then perform reviewed daemon-reload and restart the exact previously
   active approved services in dependency order. Verify retained user outcomes.
   Unknown processes/services need a new scoped decision, not blanket cleanup.

These are explicit remaining adoption/backup/recovery requirements, not a claim
of safe cutover or permission to perform them. Clean-home, Stow-seeded,
repeat-convergence, recovery and final four-host native qualification remain
open; legacy migrations and dispatch must not be removed on this report alone.

## Runtime-owned exclusions

These paths are owned by the theme manager / runtime and are excluded from chezmoi manifests:

- `swaync/style.css`
- `clipse/theme.toml`
- `clipse/clipboard_history.json`

See `docs/architecture/theme-manager-contract.md` for the full ownership matrix.

## Desktop MIME preference ownership

`session-core.manifest` delivers only the static policy
`~/.config/dragon/mime-defaults.json` and installed
`~/.local/libexec/dragon/mime-defaults`. Package-role `hyprland_session` selects
imv, mpv and Evince on both desktops. The existing package-root allowlist admits
these two named payloads; no new broad script/root allowlist is needed.

Canonical local `install` and remote user apply invoke this owner alongside the
icon owner, outside theme transactions, **only after desktop chezmoi apply**.
This is a documented missing-only initialization, not continuous ownership of
`mimeapps.list`. Headless selections and dry runs do not invoke it. The legacy
`scripts/install/setup/default-apps.sh` only dispatches to the installed owner;
it has no sudo, `xdg-mime`, `xdg-settings`, database refresh or overwrite fallback.

The helper inserts only absent default keys into the user's config mimeapps
file, preserving original comments/sections/associations. Any explicit default
(even empty/stale) or removed-association key in user config/data mimeapps,
desktop-specific mimeapps or legacy `defaults.list` prevents initialization of
that MIME type. Any browser scheme/HTML preference or nonempty `BROWSER`
preserves the entire browser category. Added associations are not rewritten.
Changing an existing preference requires a separate, explicitly user-invoked
desktop settings/association action; reapply never resets it. Deleting a key
without recording a removal makes it eligible for initialization again.

The owner-selected clean-install browser is **Vivaldi**, supplied by the canonical
desktop package plan (Arch official `vivaldi`; Debian official `vivaldi-stable`).
Both packages ship the verified `vivaldi-stable.desktop`, already first in the
static policy. Existing compatible Firefox/Chromium fallback semantics remain
only for incumbent installations, not as substitute package providers.
Offline desktop-entry inspection
honors first-file precedence/Hidden, requires declared MIME support and available
Exec/TryExec, and never launches/query apps or databases. If no compatible
provider exists for any unprotected category, initialization fails clearly
before changing MIME preferences. This remains missing-only initialization, not
permission to change a current home's browser/defaults, `BROWSER`, profile,
extensions, bookmarks or history. Standard-package lifecycle effects (including
automatic **system** browser alternatives changes and vendor codec downloads) were
explicitly accepted by the owner for future installation; see
`../ansible/roles/packages/README.md` for trust, update and cutover boundaries.
No package installation or native browser qualification is implied. imv/mpv desktop IDs are the
curated installed launchers; official Arch and Ubuntu 26.04 Evince file lists
still ship `org.gnome.Evince.desktop`, not an assumed Papers replacement:
https://archlinux.org/packages/extra/x86_64/evince/files/ and
https://packages.ubuntu.com/resolute/amd64/evince/filelist (inspected 2026-11-09).
Debian metadata was challenge-blocked locally; on-target verification is mandatory.

Run only as the selected nonroot user, with GUI preference editors quiescent.
The owner uses an advisory lock, validates user-owned single-link regular
preference files and nonredirected parents, detects observed concurrent edits,
and publishes a same-directory staged file atomically (exclusive publication if
absent). Existing modes are retained; new files are 0600. Symlinks, hardlinks,
foreign-owned files, malformed files and redirected directories stop for
inspection without adoption/overwrite. Do not remove personal symlinks to force
convergence. The lock is runtime state, not chezmoi input. This is not hostile
same-UID race protection, a backup, a Stow cutover protocol or crash recovery.
For recovery, inspect/preserve the user's file and explicitly remove only newly
initialized keys if reverting is desired; no automatic preference rollback.
Native consumption, clean-home apply/repeat and cutover/recovery remain deferred.

## Independent source snapshot and offline restore (row 13)

Standalone entrypoint (no root-install route, no normal sync/recovery/apply):

```sh
bash infra/chezmoi/bin/chezmoi-source-recovery --help
bash infra/chezmoi/bin/chezmoi-source-recovery snapshot --help
```

**Implementation is not live qualification or execution authority.** Do not run
these examples against a live source or backup store without separately scoped
approval. The caller must first establish runtime/editor/database writer
quiescence; `--writers-quiescent` is an assertion, not automatic service control.
The existing source lock coordinates cooperating sync engines only. Same UID,
checksums and inventory declarations do not authenticate other writers.

After approval, use a caller-prepared, caller-owned **0700** destination parent
outside and nonoverlapping with the declared home/source. Recommended storage
is a separately approved private directory under `/mnt/common/backups/dragonarchy`;
the command never creates that root or adjusts quotas. Every destination leaf
must be absent. The full offline inventory file and exact literal host/user
must be supplied each time (same tuple validator as the cutover planner):

```sh
bash infra/chezmoi/bin/chezmoi-source-recovery snapshot \
  --host HOST --user USER --inventory-json /approved/inventory.json \
  --offline-local-inspection --writers-quiescent \
  --destination /approved/private-parent/snapshot-UNIQUE
bash infra/chezmoi/bin/chezmoi-source-recovery verify \
  --host HOST --user USER --inventory-json /approved/inventory.json \
  --offline-local-inspection --snapshot /approved/private-parent/snapshot-UNIQUE
bash infra/chezmoi/bin/chezmoi-source-recovery restore \
  --host HOST --user USER --inventory-json /approved/inventory.json \
  --offline-local-inspection --snapshot /approved/private-parent/snapshot-UNIQUE \
  --destination /approved/private-parent/inspection-UNIQUE
```

With no subcommand, the entrypoint prints help and performs no operation. Success is exit 0 and a
small JSON status on stdout; refusal is exit 2 with a diagnostic. Preserve and
inspect failed artifacts: retry requires a different fresh destination, not
automatic cleanup, overwrite or removal of a marker. No operation initializes a
source, creates its missing lock, migrates v1 authority, prunes, adopts, enrolls,
publishes to original paths, invokes SSH or launches native helpers/services.

### What is actually preserved

The snapshot enumerates the **entire** exact source tree, including all personal,
unknown, unjournaled and no-longer-selected names, plus exact observed sibling
`Transaction.state`, `.lock`, `.stage` and `.backup` paths. Missing companions
are recorded absent. Source/stage/backup must be directories or absent;
state/lock must be regular files or absent, and an existing owned regular lock
is required. Interrupted stage/backup trees are copied without invoking journal
recovery or interpreting ownership. No arbitrary sibling glob is covered.

The `dragonarchy-source-snapshot-v1` manifest binds host/user/UID/home/source,
profile/connection, kernel hostname, caller inventory path and exact inventory
SHA-256. It records authoritative base64 byte paths, original sibling names,
source inode observations, every regular file's SHA-256 and full-record SHA-256
(including journal bytes' fingerprint). Inventory freshness/provenance and
physical identity remain unverified, as in the planner. Verification requires
the same inventory bytes/path and identity tuple, not a newly substituted file.
This bounded version is not a cross-host/account disaster-recovery tool.

Regular contents are independent streamed byte copies in private 0600
`objects/NUMBER` files, never hardlinks or reflinks to source data. Symlink
objects are actual links with unchanged link text; **their referents are never
read**. Directories and supported original metadata are represented in the
manifest, not imposed on the private backup envelope. Original modes, UID/GID,
nanosecond access/modification times and symlink text are reconstructed by
restore; inode numbers, ctime/birthtime, sparse layout and storage topology are
not promised. Backup-envelope directories are 0700 and controls are 0600.

Snapshot compares no-follow, no-atime scans before/during/after copying and again
before completion, checks per-read identity and pinned directory path binding,
and verifies copied objects before publishing a checksum-bearing `COMPLETE`
marker exclusively. Only matching manifest bytes plus complete object coverage
are accepted. Data, controls and relevant directories are fsynced; marker
publication uses an exclusively linked **control record**, not a hardlinked data
backup. Interrupted pending controls are retained and block acceptance. These
are process/filesystem safeguards, not proven power-loss or storage-failure
recovery. Storage remains on the same host unless independently replicated.

Restore validates **all** manifest bytes/path components, identity and every
object before creating anything. It then exclusively creates a fresh offline
directory containing `source/`, `state`, `lock`, `stage/`, `backup/` as applicable
(not the original sibling layout), restores metadata leaf-first, checks restored
contents/metadata and writes `RESTORED.json` only on success. Missing roots remain
absent. The receipt contains original sibling names for human offline inspection;
there is no publication or restore-in-place API. Failed partial output survives.

### Deliberate refusals and remaining coverage

Linux `/proc`, `O_NOATIME`, no-follow descriptor operations and readable Linux
inode flags are mandatory. ACLs or **any xattrs** (including security labels and
capabilities), special mode bits, foreign-owned entries, groups the caller cannot
preserve, owner-unreadable/unsearchable entries, hardlinked regular files or
symlinks, special files and nested filesystem/bind-mount boundaries are refused.
Nonzero inode flags other than extent-layout representation are refused; an
unsupported flags/xattr/filesystem API is a refusal, not silent metadata loss.
Ancestors must be physical directories without symlink redirection. Existing
destination-parent ACLs/xattrs are refused. These restrictions may require a
different independently reviewed preservation tool for a real source.

SQLite headers and conventional `-wal`/`-shm`/`-journal` companions are refused,
even if claimed quiescent: use the database's online backup API separately. No
generic detection of encrypted/custom databases is claimed; callers must not
snapshot active runtime databases with this tool. Symlink reads may advance
kernel atimes; the first captured times are recorded/restored, but later link
inspection can advance them again. The command does not repair source atimes.

Repeated observations detect observed edits, not adversarial edits reverted
between scans, hostile same-UID writers, all ancestor/mount races, or application
consistency without real quiescence. Never infer writer authentication from the
lock or checksum marker. Private destinations must remain quiescent through
verification/restore. No automatic deletion/pruning or hostile-writer containment
is provided.

**This is source-only preservation, not a target-home backup.** Target personal
files, Stow referents, runtime databases, service/session state and their restore
protocol remain a separate OPEN prerequisite. Both live snapshot/restore
qualification and explicit dispositions for duplicate CSS source spellings,
289 v1-unverified records and 36 now-unselected paths remain OPEN. A successful
snapshot grants no adoption, target overwrite, cutover or fleet-readiness authority.
