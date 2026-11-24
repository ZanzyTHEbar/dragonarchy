# SDDM ownership boundary

The inventory variable `sddm_theme` selects one of the six bundled theme
directories. The default is `catppuccin-mocha-sky-sddm`. The canonical site
playbook invokes this role for hosts whose `display_manager` is `sddm`.
An operator may opt a host into persistent controller choice by declaring the
non-secret boolean `sddm_controller_selection_required: true`. The selector
requires this opt-in; the role fails if the opted-in choice is missing. Without
it the existing inventory `sddm_theme` or role default is used.

Set `DRAGONARCHY_SDDM_STATE_HOME` to the exact absolute `XDG_STATE_HOME`, or
`$HOME/.local/state` when XDG is unset, in both selector and Ansible controller
environments. Then `python3 -B scripts/sddm-selection select --inventory
<file> --host <host> [--theme <name>]` records the choice. Omitting `--theme`
opens a terminal picker. Selection itself does not run a playbook or apply the
host; it resolves an explicitly named static YAML/JSON inventory using
`ansible-inventory`. `install --update` does not change the SDDM selection.
This source is not yet qualified for production use.

Controller state lives under the user-owned XDG state home in
`dragonarchy-sddm-selection`, never intentionally in a checkout. Existing XDG
parents are not modified; unsafe symlinks, writable parents, repository paths
and foreign state collisions are refused. Root, inventory and host owners
are built as exclusive private candidates and atomically published with
`renameat2(RENAME_NOREPLACE)` after their children and bound owner records
are synced. The root includes its identity-bound cooperative lock before
publication; inventory and host bootstrap run under that lock. Interrupted or
losing candidates are retained, and a retry uses a fresh name. Foreign or
incomplete final owners are refused, not adopted. Per-inventory
path/device/inode and host bindings, immutable choice records, and anchored
current symlinks are retained. If publication of the first choice is
interrupted, unreferenced records and anchors are preserved and a new choice
may be published without trusting them. A missing current pointer cannot
distinguish first-publication interruption from its subsequent deletion; reads
still fail without a published choice. No prior state is migrated.
Inventory `sddm_theme` and the controller
choice must agree; neither is overwritten. An absent or mismatched expected
environment, missing opted-in state, changed UID or inventory identity fails.
Explicitly reconfiguring both environment variables to a different valid state
home is an operator action, not automatic migration. Back up controller
state and serialize selection changes with complete playbook runs; the lock is
released before target publication. Controller safety assumes a trusted UID,
cooperating writers, stable parent and mount identities, and filesystem
support for fsync, hard links to symlinks and no-replace rename. Hostile
same-UID or root processes, bind-mounted repository aliases, mount races and
storage failures are outside that boundary. Orphan candidates and records
require explicit administration.

The theme publisher and the configuration publisher each keep root-protected
state and a separate lock on their respective filesystems. Each constructs a
complete owner, including its lock and identity-bound record, in an exclusive
private same-filesystem candidate before publishing the owner root with
`renameat2(RENAME_NOREPLACE)`. An interrupted unpublished candidate is never
adopted or deleted; a later bootstrap uses a new name. A competing publication
or foreign final root is checked rather than replaced. Successful theme
bootstrap also leaves its private candidate container behind.

The theme root `/usr/share/sddm/.dragon-theme-owner` and its `generations`
child are root-owned 0755 so SDDM/Qt can traverse published theme links; its
`state` child is 0700. Public links resolve from `themes/` to exact generation
paths under that root. The configuration root `/etc/.dragon-sddm-config` is
0700. Neither owner migrates or adopts earlier experimental owner layouts.
The configuration
owner manages only `/etc/sddm.conf.d/10-theme.conf`; it does not adopt an
existing file or link, even if its contents match. Foreign `Current` or
`ThemeDir` settings in administrator configuration, symlinked or unsupported
drop-ins, and ambiguous ownership are refused without deleting those objects.
The configuration scanner accepts only bounded ASCII files and follows SDDM
0.21's assignment and section rules; it is not evidence of target-version
compatibility. It checks the standard `/usr/lib` and `/usr/local/lib` SDDM
system drop-in directories, allowing vendor `Current` and an explicit
`ThemeDir=/usr/share/sddm/themes` but refusing any conflicting `ThemeDir`.
SDDM's build-time paths are configurable: these checks cannot prove the actual
compiled system directory or default `ThemeDir` on an unqualified target.

Check mode uses read-only controller source hashing and target owner inspection.
It does not bootstrap, recover journals, stage, sync files or invoke services;
pending journals and ambiguous ownership stop with a diagnostic. A matching
owned tree is reported as a **potential** change because filesystem metadata
of a future stage cannot be predicted without creating it. Package/service
state and any exact diff are not predicted. The inspectors use nonblocking
shared locks only when complete owner state already exists. Other playbook
roles and the Ansible transport have their own check-mode behavior; ordinary
filesystem reads can update access times depending on mount settings.

The two publications are **not one atomic transaction**. Configuration is
preflighted before theme mutation and checked again under its lock when
published. Each publisher writes a durable pending token before switching an
object; after both owners verify, the role restarts SDDM if either token exists
and acknowledges each exact observed token only after success. A failed or
interrupted restart leaves a token for the next convergence. A crash before
publication can cause an unnecessary retry. An SDDM restart ends login sessions.

Locks are not nested: config preflight, theme publication, config publication,
and the token operations acquire and release their own locks in that order.
Administrators must serialize whole role runs and exclude legacy or other
privileged writers; the two locks do not serialize the Ansible upload phase or
provide a cross-filesystem transaction. The token check avoids acknowledging
a different pending token, not all effects of concurrent role runs. Trusted
root, stable mount/parent identities, and cooperating writers are assumptions,
not protection against hostile root or concurrent mount changes.

Public objects are bound to retained inode anchors, not adopted by content.
Full theme-tree verification refuses modified files or additions including a
personal `theme.conf.user` before switching. Neither owner deletes old
generations or unknown files. Foreign or incomplete final owner state and
ambiguous journals require explicit evidence-preserving inspection; they are
not automatically repaired or cleaned up. Failed bootstrap candidates, staging and
unpublished generations can remain and retained generations consume space.
The filesystems must support the operations requested by the publishers,
including fsync, xattrs, hard links, Linux mount IDs and
`renameat2(RENAME_NOREPLACE)`; themes also require hard links to symlinks.
Relabeling or device
identity changes may cause a safe refusal.

The legacy direct SDDM writers and installer dispatch have been removed.
Archived hosts are retained as historical source and may still refer to those
removed paths. Target SDDM/Qt and filesystem behavior, crash/restart recovery,
operator selection and native cutover/repeat qualification remain open.
