# Desktop source checkpoints — archived 2026-11-24

Historical source evidence extracted from the
[managed lifecycle ledger](../architecture/managed-lifecycle.md#desktop-capabilities-and-ownership)
at `1553ad9`. This is not a new work ledger or native qualification. The
entries preserve their original wording, paths, links and progression.
Earlier statements, including the initially blocked Clipse clear and the
original power receipt behavior, can be superseded by later entries or by
subsequent reconciliation. Refer to the current ledger for decisions and
open gates.

## Power, monitors and window shortcuts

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

## Hokum, Quiet Orbit and theme recovery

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

## Waybar and SwayNC fallback retirement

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

## Media keys and Clipse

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
