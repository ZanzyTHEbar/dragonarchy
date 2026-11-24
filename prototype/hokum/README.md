# Hokum's in-process history — uninstalled prototype

`history-v0.1.3.patch` applies to official
[Hokum v0.1.3](https://github.com/anomalyco/hokum/tree/541ce948545c3084dd84dbb3c4b9f694b90ef4dc)
(commit `541ce948545c3084dd84dbb3c4b9f694b90ef4dc`). It is not an installed
configuration, provider, session cutover or parity claim. Apply
`status-v0.1.3.patch` **after** the history patch; it adds only aggregate
status and the candidate CLI described below. The optional
`absent-action-v0.1.3.patch` applies after those two and prevents action
dispatch when the notification ID is no longer live. Its original revision could
still request a Wayland activation token before that check; the current revision
checks presence before requesting one in the public button and body paths. This
is a source-level boundary, not native compositor proof. The later epoch and
lineage candidates have been withdrawn; neither is part of this baseline.
The optional `suppressed-close-v0.1.3.patch` applies after those three; it
invalidates a matching live ID before signaling a rejected update as expired.
The optional `exact-id-v0.1.3.patch` applies after all four and chooses an
existing exact ID before falling back to the existing app-and-tag match.
The optional `history-input-v0.1.3.patch` applies after all five. It binds
History controls to their displayed model snapshot using existing pinned Rune
keys and immediate subtree changes; it does not patch Rune or change its pin.

## Intended interaction

The patch adds a History page to Hokum's existing settings window. History is
off at each process start; the person using the window must choose **Start
keeping notifications**. Each `Notify` handler snapshots whether retention is
enabled and its retention generation before queuing its update. One sampled
while off cannot insert or remove history later. Clear, stop and a transition
from stopped to started advance the generation; earlier queued work cannot
insert or remove history in a later generation. Live-card processing is not
cancelled by this retention-only barrier.
The page lists kept notifications and offers
**Mark listed read**, **Clear history**, and **Stop and clear**. Stopping or
clearing does not dismiss live popups. Retention lasts only in memory while the
process runs; this is an illustrative policy, not a claim of SwayNC parity.

The model holds at most 100 entries, with each text field capped at 280 Unicode
scalar values. Script-filtered and theme-hidden notifications are not kept;
non-transient DND-suppressed entries are kept. `transient=true`, Hokum's own
welcome/update cards and settings preview cards are excluded. Updates attempt to
invalidate history for the same ID or a matching active tagged card, even if the
new update is transient, filtered or hidden; the limitations below still apply.
Matching normally uses the app after a
successful script rewrite, like live-card replacement; a script-filtered
update instead invalidates the raw match. Hidden or filtered updates do not
replace the live card. With the optional suppression patch, a rejected update
instead closes an existing card with the same ID; a different-ID tagged card
remains live. Tagged updates after the prior card expires can be
separate entries. With the optional exact-ID patch, history invalidation and
live replacement select an exact live ID first, then the first matching live tag;
they still cannot reliably associate history after intervening live ID changes. There
is no historical action: an expired, dismissed or
DND-suppressed notification cannot safely acquire an invented action.

Marking is an explicit user action, not an automatic acknowledgment on opening
the page. Each **callback** captures the unread revisions in the list used to
build it, and only marks still-present matching revisions. Start, clear and stop
callbacks have no generation guard. This revision check is **stale mark callback
protection, not stale pointer-press protection**: Rune can resolve a held press against the new callback after a
redraw. Software Rune/Ui scenarios on the now-withdrawn epoch candidate observed
an old held Mark-read press marking a newly arrived entry and an old held Clear
press clearing a later epoch. Do
not rely on callback guards to bind the user's earlier press. Entry-revision or retention-generation
exhaustion disables collection, clears entries and requires a
restart. A poisoned mutex makes history unavailable rather than recovering it.

With the optional history-input patch, Start and the Mark/Clear/Stop control
group have snapshot-keyed ancestor paths. The snapshot contains the retention
generation, next entry revision, enabled state and ordered entry revisions/read
flags, never notification text. Rune captures the old path at pointer-down;
after a different snapshot is reconciled, release cannot resolve that path to
the new controls. The callback also compares the exact snapshot under the model
mutex and requires the History page still to be active, covering a model change
or page reset before reconciliation. This comparison alone is not press proof.
Any intervening history change conservatively cancels the old action; use the
freshly displayed control again. Fresh Start, Mark, Clear and Stop remain enabled.
History-page content changes land immediately with Rune's `instant_changes`, so
old/new lists and control geometry do not crossfade. Other settings pages and
live-card replacement transitions are unchanged. This is a bounded source and
software-runtime candidate, not native input or privacy qualification.

## Privacy boundary and limitations

History text, read and clear operations **are not exported as D-Bus methods**.
The shared history model and the page live inside the existing Hokum process;
there is no second notification-server owner, history socket or file. Starting
retention is a user-visible choice, not an authorization mechanism. Normal
notification `Notify` traffic and upstream D-Bus APIs remain. The old
experimental `History`, `ReadHistory`/`AcknowledgeHistory` and `ClearHistory`
public methods and their environment switch were removed from this patch.

The public upstream settings activation and the welcome card now use the same
queued in-process switch away from History before requesting the window open;
closing or losing focus also switches away. That is a source-level precaution,
**not a verified lock-screen
or compositor privacy guarantee**. Display contents may still be visible to
screen capture, accessibility facilities, the compositor, local observers or
process-inspection privileges; this is not isolation from a compromised user
session. Memory copies can outlive clearing temporarily; no zeroization is
claimed. Both open paths now depend on the UI loop processing their queued
request; if it is stalled neither directly opens the window. The welcome card
still dismisses and emits its existing close event; nonempty activation tokens
are forwarded, and a missing or empty token requests an ordinary open. Other
settings pages are not switched by the reset.

### Additional unclosed source boundaries

The welcome card previously bypassed the public activation's queued reset. Both
paths now call `settings::open_window`, which resets History inside the settings
update before asking the same handle to open. This closes the source-level
bypass only: focus-loss and close callback ordering, the first displayed frame,
and compositor and lock behavior remain unverified.

`Notify` snapshots enabled state and generation under the shared history mutex
at handler entry; a poisoned mutex yields no retention snapshot. Both replacement
removal and insertion check enabled state and the sampled generation under that
same mutex at mutation time, including the filtered and hidden paths. Clear and
stop advance with checked addition, clearing entries; start advances only when
transitioning from off to on. Generation exhaustion is permanent for the process,
never wraps, and makes the History page unavailable until restart. A redundant
start while already enabled is not a barrier. Transient, filtered and hidden
updates sampled in the current generation may still invalidate entries without
adding one. Accepted scripts use rewritten matching identity; filtered updates
use the raw match. The two history lock acquisitions do not make replacement
removal and insertion atomic together, but a barrier between them prevents the
later insertion. Live-card replacement, suppression and app-name persistence
continue even for stale retention snapshots. Neither bus arrival ordering nor
native interaction behavior is established.

The withdrawn epoch and lineage candidates attempted stronger ordering and association,
but were withdrawn after a further source-derived DND/ID scenario exposed an
unresolved association gap. The exact cross-epoch enqueue timing is not proven:
Rune applies already-enqueued overlay updates in call order. A coherent design
must account for identity assignment, suppression, ID reuse, queue ordering and
live replacement without conflating expired or independently suppressed entries.
The present generation-only barrier does not restore their association logic.
The separate identity work still needs feasible scheduling and a single
lifecycle/identity contract; native qualification remains blocked.
Details and limits: `/mnt/common/hokum-association-withdrawal.6gMr2sG3/result.md`.

Without the optional exact-ID patch, the upstream ID-or-tag match takes the
first match, so an earlier tag match can win over a later exact ID and leave
duplicate live IDs or invalidate the wrong matching history. With the patch,
an exact ID keeps its own slot and the other matching-tag card stays live; when
no ID matches, the existing first app-and-tag match and close signal remain.
Two live cards can then share a tag, and a later tag-only update still chooses
the first one. The patch does not repair IDs already duplicated, establish
bus/GUI ordering, or resolve broader tag policy. Evidence:
`/mnt/common/hokum-exact-id.W3PVfQqT/result.md`.

ID allocation remains an independent upstream risk. New IDs use a wrapping
`AtomicU32` counter without excluding the welcome/update reserved IDs, zero
after wrap, or active IDs; a caller-supplied nonzero ID is accepted verbatim.
An ID collision can therefore still affect an internal or other live card.
The exact-ID patch does not change allocation, identify ownership, or claim
complete freedesktop notification identity semantics.

Without the optional suppression patch, a filtered, hidden or DND-suppressed
same-ID update can emit `NotificationClosed` while the old card remains live
and actionable. With it, rejection removes all currently live notes with that
exact ID and then emits one expired close, or emits one expired close if none
was live. It leaves different-ID tagged cards alone and keeps the existing
filtered/hidden history exclusion and DND retention behavior. The existing
history invalidation can still remove a different-ID tagged card's entry even
though that card stays live. Removal uses the
normal close path, including timer rescheduling and update-card bookkeeping;
a resident card remains resident on action, but can still be closed by a
rejected same-ID update. This changes suppression of an existing same-ID
internal card as well. It
does not resolve ID reuse or an already queued or transferred press. Private
non-service evidence: `/mnt/common/hokum-suppressed-close.eywqB1No/result.md`.

The optional absent-action patch prevents an `ActionInvoked` from being queued
when no live note with that ID exists, including after a normal close, and checks
presence before requesting a press activation token from either public card path.
It keeps
the normal live-note, welcome, update and CLI paths; by itself it does not prevent action
dispatch when a supposedly closed card is still live, when an ID has been reused,
or when a held press is transferred to a replacement. It does not validate an
action key or establish pointer provenance. A non-service in-process scenario
and exact limitations are in `/mnt/common/hokum-absent-action.fmTb9WwO/result.md`;
the token-guard follow-up is in `/mnt/common/hokum-token-guard.nptCZEf5/result.md`.

**Live action provenance remains unresolved.** Rune captures a pressed node
path and resolves its handler later; an ID or callback identity check alone
does not stop a held press from transferring to a replacement handler. An
experimental action patch using revision-keyed descendants and current-note
checks blocked both previously observed stale-input sequences, but it has been
withdrawn. During an animated replacement its new button could accept a click
while the old button label was still visible; its new body target also followed
the target size rather than the outer card's animated size. An independent
review identified both regressions, and real software Rune/Ui scenarios
reproduced the misleading action, an expansion hit outside the visible card,
and a dead strip inside a shrinking card.

A private experiment with Rune's immediate changes for the actions row and a
card clip removed the sampled crossfade and outside expansion hit, but left the
shrinking card's visible strip non-clickable. It was not retained; clipping may
also change visual behavior. A replacement must bind press origin across
reconciliation while synchronizing displayed action and input geometry with the
actual presented card, without losing the retained replacement transitions or
changing internal welcome/update and CLI behavior. No historical actions are
exposed. The sampled upstream action button was not keyboard-focusable; no
keyboard accessibility fix is claimed. Exact reproduction and limits:
`/mnt/common/hokum-geometry.UiJBEeRV/result.md`; earlier experiments and
protocol trace: `/mnt/common/hokum-origin.RsKCpeWp/result.md` and
`/mnt/common/hokum-action.DuPczzYZ/result.md`.

The pinned Rune `Scene::unmount` can detach a node and its entire subtree
immediately, but Hokum has no existing per-removed-action API for it. Rune's
`instant_changes` instead applies to layout and descendants, and a removed
action's ancestor may itself have disappeared. A scoped Rune change would need
to distinguish replacement from a card's normal exit and handle paths reused
by a different template node; unmounting an ancestor indiscriminately could
also remove non-action visuals. The source-level option has not been built or
validated, so no Rune or Hokum press-origin patch is retained. Details and next
verification boundary: `/mnt/common/hokum-detach-source.NPQxNDts/result.md`.

### Aggregate status candidate

The second patch adds `Status` to `app.hokum.Daemon` on the existing notification
owner. Its D-Bus return tuple is `(history_enabled, unread_count, dnd)`; it reads
the overlay state and never returns notification text, application names,
actions or identifiers. **Counts, DND, availability and their timing are still
observable metadata** for any caller allowed on the session bus, not a privacy
boundary or a guarantee that all notification activity is hidden.

`hokum status` prints one JSON line; `hokum status --watch` polls once per
second and prints on change. When enabled it emits Waybar-compatible `text`,
`alt`, `class`, and `tooltip` fields, with `alt` among `none`, `notification`,
`dnd-none`, and `dnd-notification`; it also emits `history_enabled`, `unread`
and `dnd`. When history is off, it emits `unread: null`, `text: "?"` and
`alt`/`class: "history-disabled"`, rather than claiming there are no unread
notifications. The existing Waybar config has no `history-disabled` icon, so
it must not be pointed at this candidate unchanged. The program resolves the
current notification owner first, addresses that unique owner without starting
another service, and checks the well-known name both before and after each
`Status` call. It exits without publishing that reply if either check finds a
missing or different owner, or if a call fails. This narrows, but does not close,
the ownership race: a change away and back between checks, or a change after the
post-check, can still be missed. The watcher checks again at the next poll; it
does not monitor owner-change signals.

This is a sampled state stream, not an event stream: changes that begin and end
within a polling interval may be missed. The inspected
[SwayNC client](https://github.com/ErikReider/SwayNotificationCenter/blob/b8017a4d1a53debdf0e8766628fb80357eae31e7/src/client.vala)
emits count-based `text`, `alt`, `tooltip`, and `class` on subscription; its
count is not this bounded, optional, explicitly-read unread count. `cc-open`,
inhibitors, the absent-history icon, stream recovery and loss behavior do not
match. Neither format similarity nor compilation proves `-swb` parity.

An event-driven replacement remains open: the history model is mutated by both
the settings window and overlay, and the existing outbound channel has no
history-change event. The overlay also sends `Out::Dnd` before assigning its
new settings, while the signal emitter runs on another thread. Simply waking a
client on that existing signal and querying `Status` would not establish an
ordered snapshot or cover history changes. No extra D-Bus interface or history
content was added by this follow-up.

**Center toggle remains blocked.** The source provides no verified lock-state
authority or proven ordering between redaction, window recreation, focus and
the compositor's first displayed frame. A public toggle that reopens the
settings window could reveal a retained History frame during lock, focus loss
or activation. This patch therefore does not add a public toggle or claim one
works; a real redacted surface with a proven lock/focus/reopen boundary is
needed before exposing it. Existing settings activation is not a toggle.

Upstream `src/apps.rs` is unchanged and persists recently seen app names at
`$XDG_STATE_HOME/hokum/apps`, including when this new history is off. This
preserves per-app settings suggestions but is persistent notification metadata,
so there is no blanket no-logs claim. Other upstream writes and user scripts
have not been comprehensively audited.

## Verification and remaining work

The retained two-patch baseline is source-compiled, **not visually or
interactively qualified**. No real Hokum service, host session bus, GUI, display or compositor ran in this follow-up. Existing
upstream tests do not cover the new page, history flow, public-interface absence
or activation ordering. A disposable, isolated real application/session test is
needed to verify the full `Notify` → center → mark/clear flow, D-Bus
introspection and denial of external history access, focus and lock behavior,
keyboard accessibility, long text, layout, and stale-control races. User
interaction, repaint behavior and the safety of automatic focus reset remain
unproven. No fabricated screenshot or mock service was used.

This page is not the required center toggle or a verified `swaync-client -swb`
replacement. There is no history action dispatch, event-driven status stream, center
shortcut, `-d`, `-rs`, `-R`, or `theme-next -n` migration. A complete replacement
still needs those verified equivalents, real providers, activation, recovery,
and native qualification. Never start Pleamar's notification service alongside
Hokum.

Official tag API and HTTPS archive are provenance, not an independent signature.
The archive SHA-256 is
`5157b8cb1eb14014d6d79bc9c674f8a4a3e1712602ee9de50abaf2f5b32a119f`;
upstream `Cargo.lock` SHA-256 is
`f07ff3d28c4dee0ec5541ffbc2e669d084c95477a9c36176a3817e6faaf3d0fe`;
the history patch SHA-256 is
`89f154cf5eed0d8fd0793c9e5734ba2e0789f80e6d7ad03c4587e8c098a222a0`.
The status patch SHA-256 is
`4cf3b77d0df76268f4befd3ceffd88ea73c0a6927624714462b972841b3880b5`.
The optional absent-action patch SHA-256 is
`c4ca704ca54206c3f2be2991d43c9b7330c3e5ed7f58d8dfc08d8e433a647a9a`.
The optional suppression-close patch SHA-256 is
`20d3447797d29e43cee4503450c3db6f9ade42f9d4e29cfc263f74aac602a5e0`.
The optional exact-ID patch SHA-256 is
`ea285a046bfd4c688c9f41d56b176871f6dc9b90a2b7c674ed6afeb798a1f2e7`.
The status patch's context was rebased to the updated history patch; its status code is
unchanged. The two retained patches applied in order without fuzz to that archive; unchanged
`apps.rs` matched upstream.
The 2026-11-09 generation follow-up rebases all four downstream patches without
changing their behavior. The full five-patch stack applies without offsets or
fuzz, and `apps.rs` and `Cargo.lock` remain byte-identical to official source.
Offline locked `cargo check` and the existing card replacement **3/3** and bus
parser **3/3** checks pass. One private integration scenario uses the real
`Server::notify`, Rune request queue and history/live model, with only a private
queue constructor/drainer (no Rune Runtime, Alarm, app startup or subscriptions).
It checks off-sampled removal exclusion, delayed work across clear and stop/start,
current-generation transient invalidation and retention, continued live presence,
app-name persistence and fail-closed generation overflow. It passes **1/1**; a
prior fixture-only compile failed due to a missing closing brace, corrected before
execution. No display, bus, input, network or native window was used. This is not
an actual bus scheduling, settings-input or stale held-press test; the documented
Rune callback-transfer observation remains unresolved. Receipt and exact commands:
`/mnt/common/tmp-ubuntu/opencode/hokum-retention.bOGBVJvq/result.md`.
That statement describes the five-patch baseline without history-input. The
2026-11-09 optional history-input candidate addresses the specific history-control
transfer using pinned Rune `c1fd012dd191ea8cc3d4d1c038be455fe4f72298` as-is.
Its SHA-256 is
`1158fcb11a4f56d28ddf5bf7f6853a9fef5b81ad2d29653ce477b3cfc32541a8`.
All six patches apply to the official archive without fuzz or offsets; the five
earlier patches, `apps.rs`, and `Cargo.lock` are unchanged. Offline locked
`cargo check`, existing card replacement **3/3** and bus parser **3/3** pass.
One private software scenario uses real settings `content`/`history_page`,
Rune-kit buttons and Rune Runtime's path capture, reconciliation and release;
only history arrivals and barriers are supplied directly to the real model.
The baseline fails when held Mark operates on the rebuilt list; the candidate
passes **1/1**, also checking Clear/Start across generation changes, a
pre-redraw model change and fresh actions. An initial fixture failed on unsettled
exit visuals; an initial treatment run reused that baseline binary because the
mapped source path and cached timestamps matched. Neither was passing evidence;
the corrected scenario settles initial controls and each comparison explicitly
touches settings source to force compilation. No Rune dependency hook was used.
The sandbox unshares network and exposes no host session sockets or pointer
device. There was no real application, GUI, input injection, bus or compositor.
Native scheduling, lock/focus privacy, live-action provenance and the other
retirement gates remain open. Exact source, commands, failures and limits:
`/mnt/common/tmp-ubuntu/opencode/hokum-history-input.R4glzDvG/result.md`.
The retained baseline passed offline locked check/build, existing card
replacement tests **3/3**, bus tests **3/3**, and settings navigation **1/1**. The card tests use
the non-bus `upsert` path and do not exercise the new Notify consent snapshot.
Earlier private experiments on subsequently withdrawn candidates do not establish
the current generation barrier or repair history association.
The prior welcome revision passed its existing welcome card test **1/1**; it has
no window handle and does not exercise the reset/open path. An earlier revision
also passed existing cards **10/10** and settings **1/1** tests.
On an isolated private D-Bus
with no notification owner, the earlier built `hokum status --watch` exited 1
with `NameHasNoOwner` and no stdout. This only checks the missing-owner boundary,
not a live Hokum status stream or UI. Exact
commands, two corrected fixture setup failures, and limitations for the earlier
revision: `/tmp/opencode/hokum-extension.yy7WxJHp/status-result.md`. The current
status revision's fresh offline build, parser and no-bus boundary are documented
in `/mnt/common/hokum-status.p0lXvmzQ/result.md`. The welcome follow-up's exact
commands and limits are in `/mnt/common/hokum-welcome.2jAzI6IJ/result.md`; this
consent follow-up is in `/mnt/common/hokum-consent.1u67FvLs/result.md`; this
replacement follow-up is in `/mnt/common/hokum-replacement.ZO7kZn9t/result.md`.
No live bus was started for those follow-ups, so a successful status reply or an
owner change during it was not exercised.
