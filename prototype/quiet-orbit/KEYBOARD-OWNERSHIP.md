# Focused keyboard ownership: source-level design boundary

This is a **design and blocker**, not an implemented Pleamar API, patch, or
native acceptance result. It concerns the unselected seven-patch Pleamar
v0.4.31 source at upstream `f2689bb76906ba3e0b8f279fd196640a0cf9b600`, in
`/mnt/common/quiet-orbit-build.smAv26Rk/popup-order.FSRd24Lu/fresh/pleamar-f2689bb76906ba3e0b8f279fd196640a0cf9b600`.
Paths and line numbers below refer to that source. The retained outcomes are
keyboard-accessible desktop actions and the Waybar session, idle, audio,
keyboard and Bluetooth actions, not simply a new visible status. Quiet Orbit
currently owns none of their keyboard/session lifecycle.

## What the patched source actually does

* `src/platform/wayland.rs:968-1018,1751-1793` creates a layer per placed
  output and publishes `NewSheet` only on configure. `Placed` knows its
  `wl_surface`, process-local `id`, output and `which` surface; `NewSheet`
  contains the id and `View.surface`. The renderer maps that index through
  `Scene.surfaces` to the copy and increments `screen.N.generation` when a
  main sheet arrives or its final owner goes (`src/render.rs:981-999,1088-1101`).
  The screen generation is a scene **f32 fact**, not a cross-thread Wayland
  identity. Surface IDs use unchecked `AtomicU32::fetch_add`
  (`wayland.rs:555-563`); wrap is not a proven lifetime guarantee.
* Keyboard enter/leave has the actual `wl_surface` argument but discards it;
  key messages carry neither surface nor seat (`wayland.rs:2163-2199`,
  `scene.rs:2353-2358`). The current platform keeps one keyboard and shared
  modifiers, and seat/capability removal callbacks are empty (`wayland.rs:827-850,2202-2237`).
  Focus is not reliably attributable to a copy from these messages.
* Merely adding an ID to the messages is insufficient. In a renderer round
  `ToRender::Key`, release and focus become separate vectors
  (`render.rs:1394-1419`); presses and repeats are processed before releases,
  and all focus changes afterward (`render.rs:1993-2112`). `keys` is then
  matched by every awake rule (`render.rs:2721-2844`), and global Luau
  `Event::Key`, `KeyDown`, `KeyUp` and `Focus` contain no owner
  (`scene.rs:2658-2676`, `logic_luau.rs:1459-1493`). An enter A, key A,
  leave A, enter B and key B in one batch cannot be routed safely by checking
  only the last focus. Repeat, held keys and editing/parked fields are also
  global (`render.rs:560-576,1993-2112`).
  Agent `Step::Key` also inserts into the same key queue with code zero
  (`render.rs:1957-1968`); it is not evidence of compositor focus.
* The compiler expands main `screens: each` into separate surfaces and
  `Scene.spans`, including the actual rule ranges for each copy
  (`language/compiler.rs:542-594,616-635`, `scene.rs:2007-2018,2027-2033`).
  `Trigger::Key` itself carries only the key (`compiler.rs:7533-7540`).
  Awake-copy filtering is not focus filtering; notably the first copy is
  normally considered awake even with no sheet (`render.rs:2669-2690`).
  `twin_of` merges identical rules for shared state (`compiler.rs:7847-7866`);
  signal-rule dispatch separately skips non-first twins (`render.rs:3157-3204`).
  Scoped input needs to choose the correct copy **before** deduplication and
  account for later signals and Luau, not just guard one `on key` rule.
* On output loss and layer close the Wayland thread sends `SheetGone` and
  removes `Placed` (`wayland.rs:1024-1040,1737-1746,2305-2308`). Renderer
  removes the sheet and advances the copy fact (`render.rs:1088-1101`), but
  that is not a keyboard-owner invalidation protocol. Scene reload preserves
  facts by name and replaces rules and scene surfaces (`render.rs:867-948`);
  the file watcher independently sends `NewScene` to logic and `Scene` to the
  renderer (`scenes/from_file.rs:282-292`). A surface index or a queued Luau
  signal alone cannot prove that its old compiled component still exists.
* The existing actual popup is not a per-copy child. Its parent is cached
  from the last pointer surface, while seat and press serial are separately
  cached (`wayland.rs:1048-1080,1869-1900`). Opening uses those globals
  (`wayland.rs:1498-1544`), and popup `NewSheet` carries `popup: Some(k)` and
  `surface: 0`, not the parent copy or popup instance (`wayland.rs:1594-1617`).
  The seventh patch qualifies `done`, not the queued sheet; parent loss and
  renderer/Wayland role destruction ordering remain open as described in
  `README.md`. The popup window has no layer keyboard setter
  (`wayland.rs:565-573`). An assumed parent focus or an old pointer serial
  cannot establish a popup keyboard grab.

## Smallest useful implementation boundary

First target **one compositor-reported keyboard on an unnamed main per-output
layer and an in-surface panel**; do not call that popup support or claim a
keyboard-only opener. The bar currently requests no keyboard. An on-demand
layer may get focus through a compositor-supported interaction, but the source
does not prove how a shortcut opens and focuses the intended copy. A real
keyboard-only entry mechanism needs a separately established protocol/compositor
contract; neither an artificially focused field, pointer position, geometry,
nor exclusive focus on every copy is an ownership proof.

1. At the Wayland boundary, resolve the surface in each actual keyboard enter
   to a **live registered** layer, together with the keyboard/seat and a
   checked, non-reused internal surface-lifetime token. Keep the focused token
   for that keyboard; stamp each real key, release, and focus transition with
   it. Unknown surfaces fail closed. A matching leave revokes only that owner;
   an older leave must not revoke a newer enter. Handle seat/capability removal,
   output removal, layer close and disconnect as explicit revocation, even if
   no leave is delivered. A new token must not be derived solely from reusable
   object IDs, an output name, surface index, or the f32 scene generation.
2. Renderer ownership must bind that token to the **current live sheet** and
   its current compiled `Scene.spans` copy, not a guessed monitor. If enter
   precedes usable sheet registration, retain only the observed pending focus
   while it remains current; do not deliver keys before registration or replay
   them later. Unknown, retired or replaced tokens and stale generations are
   rejected. Define a checked scene epoch and invalidate or rebind only after
   explicitly verifying the same sheet-to-copy association on reload; do not
   silently reuse rule indexes or a matching component name. Handle first-copy,
   unmapped output and ID exhaustion explicitly.
3. Preserve the ordering of key, release, enter, leave, sheet removal and
   reload through dispatch, not the existing separate vectors. Either process
   each ordered input and its rule effects to a defined boundary before the
   next transition, or reject an input whose owner/scene is no longer current
   before any effect. The contract must specify which choice is observable;
   a valid press accepted before focus loss may already have an effect, and
   cannot be retroactively undone. Repeat and held-key releases must be bound
   to the same owner/seat and cancelled on revocation. Bind editor selection,
   submit and focus/blur to that owner too, or exclude them from this first
   scoped path. A scene reload must not reinterpret a queued old key as a new
   rule. Compatibility for existing scene-global key/logic behavior needs an
   explicit opt-in boundary, not a silent public contract change.
4. For a scoped key/focus event, select rules in the matching span, evaluate
   that copy's guards and effects, then apply twin deduplication within the
   selected semantics; do not deliver an unqualified global Luau key as a
   substitute. Any action forwarded asynchronously to Luau must carry the
   owner and scene epoch as typed internal metadata, with an ordered acceptance
   and cancellation policy across renderer/logic queues. Recheck immediately
   before accepting a command where revocation must prevent it; do not claim
   that an already started external operation can be cancelled. Command
   permissions, confirmation and the retained power/session owner are separate
   design decisions, not solved by keyboard routing. Preserve a distinct,
   explicitly authorized agent/IPC path; a synthetic key or caller-supplied
   copy/epoch must not impersonate compositor-delivered focus. Determine its
   access policy separately rather than disabling existing scene-global agent
   behavior silently.

For **actual popup** support, the next layer must explicitly bind each popup
instance and its live sheet to its parent sheet token and copy; use the correct
seat and compositor-valid triggering serial; qualify configure, sheet, done and
close by instance; invalidate before parent loss, synchronize against in-flight
open, and retire renderer GPU surfaces before destroying their Wayland roles and
parent. A renderer acknowledgement and lock/order protocol must also handle
reload and multiple live popups. `PopupInstanceClosed` alone does not do this.
Only then can genuine popup keyboard focus be mapped to that popup and its
parent copy. Whether an xdg popup grab and a shortcut-driven opener are usable
on the target compositor remains a native protocol/behavior question, not an
assumption that an exclusive keyboard loan supplies a valid serial.

## Gate and safe future evidence

### Main-layer opt-in feasibility assessment

The proposed narrower first slice excludes popup keys, editor/submit handling,
asynchronous Luau actions and a keyboard-only opener. Even then it is not a
small token-only patch. A focused `Escape` that closes only the existing
in-surface date card is the smallest concrete effect; the current scene has no
keyboard declaration or such rule (`orbit.plm:40-47,113-120`). It would not
by itself implement the retained session or command actions.

In one renderer round, the ordered channel is drained into `incoming`
(`src/render.rs:685-700,718-794`). The loop applies `Scene` and `SheetGone`
immediately but queues keys and focus changes (`render.rs:835-848,867-948,
1088-1101,1394-1419`). Key processing is later than all of those messages,
and key rules are later still: `keys` is a list of names and each rule tests
`any` rather than firing per key (`render.rs:1993-2112,2721-2844`). Thus a
key queued before a reload can be interpreted using the replacement scene, and
the same key on A and B in one round cannot be reconstructed as two ordered
per-copy actions from `keys`. Merely adding a current-owner guard, including a
guard based on a scene fact, cannot repair this. `late_signals` and deferred
effects also need an explicit policy (`render.rs:532-533,713-715,2847-2885,
3157-3204`); old signals cannot be assumed scoped simply because their
originating key was. Agent `Step::Key` is a separate synthetic path, not a
Wayland focus notification.

For a coherent opt-in implementation, first define the exact opt-in contract
and reject unsupported effects, editors and scoped signal/logic handoffs rather
than quietly falling back to global dispatch. Then introduce checked
non-reused layer lifetime IDs and seat-qualified revocation, and change the
renderer to resolve and apply each accepted input and its allowed local effects
in channel order, selecting the current live sheet's rule span before twin
deduplication. Scene replacement and sheet invalidation must be ordered
barriers; old events must never reach new rules or new sheet occupants. Keep
the existing global path for scenes that do not opt in. This still requires a
defined mapping for keyboard capability removal, seat removal, output loss,
reload and ID exhaustion, and an explicit behavior when a focused surface has
not yet produced its sheet. Preserving existing repeat and focus behavior in
non-opt-in scenes is part of the compatibility contract. It is too invasive to
ship as a speculative prerequisite without the controlled renderer boundary and
later native focus acceptance, so no runtime patch is added.

One real non-keyboard candidate is the retained Waybar audio **left click**:
`packages/hyprland/.config/waybar/config.jsonc:187-190` launches
`kitty --class=Wiremix --title=Wiremix wiremix`, and the Hyprland keybinding
also opens Wiremix (`keybinds.conf:47-52`). It is not implemented here. The
manifest lists `wiremix` in Arch's `hyprland_aur`, not the selected
`hyprland_session` tiers (`scripts/install/deps.manifest.toml:198-235,247-277,
399-419`). As of 2026-10-29, [Arch Extra](https://archlinux.org/packages/extra/x86_64/wiremix/)
does publish `wiremix` 0.11.0-1 for x86_64, with `/usr/bin/wiremix`;
the selected host's architecture and actual repository state remain unqualified.
This replaces the earlier assumption that only an AUR mapping had been found.
The [Debian tracker](https://tracker.debian.org/pkg/wiremix) reports an unstable
0.7.0-1 source with no binaries and blocked migration; Ubuntu's official
[primary archive binary search](https://api.launchpad.net/1.0/ubuntu/+archive/primary?ws.op=getPublishedBinaries&binary_name=wiremix&exact_match=true&status=Published)
returned zero published exact-name binaries. These are point-in-time archive
observations, not a statement about every third-party source or an identified
target release. No Debian-family clean-home provider is established. Pleamar's
`run` is a permission-checked asynchronous process launch, with argument-prefix
rather than exact-argument permissions (`src/logic_luau.rs:277-304,1036-1108`),
and external `emit` can enter the same signal processing path (`src/lib.rs:439`,
`src/render.rs:1316-1326,3157-3204`). Before wiring a command, establish the
retained provider for both desktops and distinguish actual press, external
event and lifecycle/failure behavior; do not assume an externally emitted
signal proves a user click. This candidate is an actionable integration gap,
not evidence that a click or provider works.

For a future renderer fixture, inspect the **actual fixture entry and every
scene/effect it executes** before running it. `Texts::open` starts a workshop
whose `FontSystem::new()` reads system fonts (`src/text.rs:238-243,742-758`);
the renderer can start a nested compositor when the scene asks for one
(`src/render.rs:950-954`), call clipboard code on key paths (`render.rs:2003-2010`),
and call popup/lock platform code for scenes that declare those features
(`render.rs:3549-3600`). Merely omitting `Alarm("start")` does not prove a
particular renderer fixture cannot start a service or access a socket/device.
No such fixture was executed for this assessment.

No runtime change is proposed now: the ordering, cross-thread lifetime,
compatibility, and popup ownership boundaries above are interdependent, and
cannot be proven end-to-end without actual native input. Separately authorized
qualification must cover real focus and key delivery, A-to-B switches within
one renderer round, repeat/held release, removed and recreated outputs, stale
queued events, scene/logic reload, editor focus, popup parent/child teardown,
seat loss, and prevention of unintended commands. Source-level tests could
check a narrowly isolated ordered state transition, but would not demonstrate
compositor focus or popup protocol behavior.

The previous workspace fixture violated the no-service instruction by sending
`Event::Alarm("start")`; this started in-process subscriptions and its battery
backend attempted a kernel netlink socket. For this investigation **no Pleamar
fixture or binary was executed**. Do not treat `scene()` or `load_script()` as
universally inert: `scene()` can start plugin threads (`logic_luau.rs:1417-1429`),
script loading executes Luau with `sys.watch`, `sys.call`, `run` and `spawn`
available subject to permissions (`logic_luau.rs:684-709,1032-1055,1115-1128,1256-1282`),
and `Alarm("start")`, `ReloadLogic` and `NewScene` can subscribe services
(`logic_luau.rs:1452-1457,1549-1602`; `logic.rs:112-117`). Declarative service
startup reaches `platform/mod.rs:101-148`, including `system.rs:232-240,282-309`
for battery netlink and a thread. `FromFile::grow_if_needed` can also send start
(`scenes/from_file.rs:48-68`); normal app startup creates workers and a Wayland
loop (`lib.rs:314-364,548`; `wayland.rs:1632-1638`). No fixture is approved by
this document: trace its complete entry point and transitive paths first, and
do not execute it if service, socket or netlink absence cannot be proved.
