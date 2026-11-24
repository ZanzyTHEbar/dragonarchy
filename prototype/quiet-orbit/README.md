# Quiet Orbit — source-only prototype

This unselected scene explores the explicitly chosen Pleamar/Hokum replacement;
it is **not a cutover**, an installed configuration, or evidence of parity. No
autostart, service, host configuration, package plan, or user state is changed.
`orbit.luau` maps Pleamar's workspace and focused-window reports to monitor
copies by output name; a missing report leaves no active pill or title. The
five persistent workspace pills and, at widths of at least 720 logical pixels,
pills for reported workspaces 6–10 on that output request `workspaces.focus` by
numeric selector when the service is available. This follows the retained
Waybar/Wayle action rather than targeting the clicked bar's connector. Reported
workspaces above 10 are shown only as an active number, not selectable; 6–10
are hidden on narrower outputs. The list and availability can go stale after a
watcher disconnect; controls are disabled when the initial subscription is
unavailable. The audio control requests Pleamar's output mute on right-click and 5% steps on
scroll (at most 15% per event); it is disabled until an audio volume is known.
Clock, battery, network and Bluetooth are read-only. None has been run, so availability,
workspace/audio actions and output are not verified. `--` means
unknown or unavailable; for battery it includes machines without a battery.
The network label distinguishes an initial/unknown state (`NET --`) from the
service-reported offline state (`NET offline`). It reflects Pleamar's selected
backend rather than proving end-to-end Internet reachability; a stopped watcher
can leave its last reported value visible.
At widths of at least 800 logical pixels each copy shows `BT --` when no
adapter report is available, `BT off` when the reported first adapter is off,
`BT on` when it is on without a reported linked device, and `BT linked` when
the first reported device is connected. This is a bounded indicator, not the
Waybar Bluetooth manager or a device count. Pleamar's BlueZ backend sorts
connected devices first and omits unnamed, unpaired devices, so `BT on` does
not prove there are no connections. The scene model keeps only the first
device's connected flag; the upstream service itself receives and caches its
full device metadata in process. No Bluetooth command or pairing permission is
requested.

Pleamar only starts its Bluetooth watcher if BlueZ and an adapter are available
at subscription time; otherwise the indicator remains `BT --` until a new
subscription. The backend batches BlueZ signals and also refreshes BlueZ's
managed objects every 30 seconds; this scene adds no polling. A query failure
is also represented as unavailable, and a stopped watcher can leave a stale
value. Bluetooth availability, updates and multi-output layout remain
unverified in a native session.
The fifth source patch adapts `workspaces.focus` to Hyprland's Lua and legacy
IPC dispatchers as described below; neither request carries the clicked monitor
or guarantees owner-bound activation. A watcher that disconnects after a
successful subscription can leave availability stale.

`orbit.plm` sketches a 38px inset bar, workspace pills and a compact status
line. Its unnamed main `screens: each` surface instantiates a component with
separate state and springs. In v0.4.31 the renderer fills `screen.N.name` and
`screen.N.width` only for unnamed main-surface copies. The previous named-only
scene could receive zero widths and no monitor names.

This candidate uses native per-copy edge and bar hover, a short hide delay, and
an explicit per-copy date-card hold rather than polling global pointer geometry.
Clicking the clock toggles the date card; its close button releases the hold.
The card stays open while the pointer is elsewhere; the former one-second
pointer-away dismissal has been removed. It is not a Wayle popover and does not
yet close when another application is clicked.
For widths from 340 through 639 logical pixels the clock/date control remains
available and the network/battery labels are hidden to leave room for audio;
Bluetooth is hidden below 800. Below 340 the clock control is hidden. This compact layout is source-checked,
not visually qualified.
The initial edge width and delay are prototype choices, not requirements.
Only the edge, visible bar and visible card are intended to receive input; the
extra surface height is not itself an input region. Workspace pills, the date
button, card and close button carry explicit per-copy activity conditions,
so a fading or hidden group is not relied upon as the sole input guard. Pleamar
expands input rectangles by three logical pixels, so the edge is not exactly
the visible two-pixel zone. The card is deliberately
an in-surface panel, not an `xdg_popup` or a full calendar. It does not yet
dismiss on outside click or provide keyboard navigation. Interactions, scale,
rotation, hotplug, fullscreen and transparent-region behavior are **unverified**
in a real session; tray popups remain unimplemented.

The pill range is `1..6`: Pleamar's repeat upper bound is exclusive, so the
previous `1..5` compiled only four controls even though the activation handler
and labels expected five.

`python3 prototype/quiet-orbit/peek-focused.py` is an **uninstalled** shortcut
candidate. It asks `hyprctl monitors -j` once, requires exactly one focused
connector with a conservative ASCII name, and sends it in one Pleamar
`--say orbit "text peek_target CONNECTOR"` command without a shell. Scene logic
matches that name uniquely against the current copy-name notifications, then
sends a numeric copy-and-generation token; the target copy checks its current
generation before toggling its pin. A pinned copy is explicitly hidden on the
next toggle; ordinary hover still auto-hides. Unknown, ambiguous, absent or
exhausted-generation mappings are ignored. Connector names outside the helper's
allowed character set are rejected with an error, not silently remapped.

The focus is a **snapshot at the Hyprland query**, not an atomic transaction
with the later Pleamar update; focus can move meanwhile. This command means
“toggle the latest copy currently mapped to this connector name.” If an output
is removed and another appears with the same name before Luau resolves the
request, it can target the replacement. A generation token protects only the
interval **after** Luau has resolved the name; it is not an end-to-end physical
output identity or an atomic compositor snapshot. The IPC success code
means the command was sent, not that a copy accepted it. A disconnected or
unavailable scene, watcher/logic reload, concurrent hotplug, generation guard,
rapid repeated toggles and the final user binding require native qualification.
No keybinding is installed and no keyboard focus is requested by the bar.

The scene explicitly requests eight monitor copies, Pleamar v0.4.31's maximum
for `screens: each`; its model and name subscriptions match that bound. More
than eight outputs cannot be represented by this prototype. The patched runtime
reports an output without a numbered slot, but a future session owner still
needs to surface that warning and gate readiness; `screens.count` counts shown
copies, not necessarily every connected output. No deployment gate exists yet.

## Compatibility evidence and remaining work

- Source reference: [Pleamar v0.4.31 language reference](https://github.com/k4ditano/pleamar/blob/v0.4.31/docs/11-language-reference.md), [per-screen example](https://github.com/k4ditano/pleamar/blob/v0.4.31/tests/one-per-screen.plm), and [declared services example](https://github.com/k4ditano/pleamar/blob/v0.4.31/tests/declared-services.plm). A private parser built with the lifecycle patch below accepts this scene with both its illustrative and generated Tokyo Night imports. It has **not** been launched, rendered or visually reviewed; interaction and services remain unverified.
- Pleamar's [input regions follow active zones](https://github.com/k4ditano/pleamar/blob/f2689bb76906ba3e0b8f279fd196640a0cf9b600/docs/02-how-it-works.md#L103) and [per-screen components own their state](https://github.com/k4ditano/pleamar/blob/f2689bb76906ba3e0b8f279fd196640a0cf9b600/docs/11-language-reference.md#L438-L450). No global cursor or Hyprland IPC is used for this scene's hover policy. The prior cursor-sampling patch has been withdrawn rather than retaining a Waybar-specific geometry workaround.
- `orbit.plm` imports an illustrative `palette.plm`, not a published runtime palette. The uninstalled `render-selected-palette.py` can read a managed selected-theme snapshot and send the canonical renderer's output to stdout; it does not update this import or a running bar. Pleamar colors are RGB, so palette alpha is dropped. Derived roles and contrast remain unqualified.
- Hokum remains the intended notification owner. Its inspected v0.1.3 source has DND, dismiss, invoke and reload operations, but does not establish the history/unread/center-toggle interface needed here. A maintained Hokum-owned extension must define those semantics, including privacy and the fact that expired or DND-suppressed live actions may no longer be invokable. Do not instantiate Pleamar's notification service alongside Hokum: it would contend for `org.freedesktop.Notifications`.
- Before retiring SwayNC, migrate all callers of `swaync-client -swb` (status/unread stream), `-t` (center toggle), `-d` (DND), `-rs` (style reload), and `-R` (config reload) to verified Hokum-owned equivalents; none is implemented by this prototype. `scripts/theme-manager/theme-next` also uses `-n` to submit a notification and needs a separately verified replacement. Verify behavior and recovery rather than assuming names or equivalence.
- Workspace activation is source-only selector-based behavior and requires native verification. The read-only Bluetooth indicator does not implement the existing manager action or exact connected count. VPN, media, updates, tray, notifications, real popup interactions and the existing command/keybinding outcomes remain to be implemented. Workspace/title reports, other status declarations and all interactions still require qualification. Walker/Elephant remain the launcher; this prototype does not depend on Copilot.

### Native interaction and lifecycle limits

Keyboard command/session UI is not implemented. In the exact seven-patch
runtime, Wayland's keyboard enter/leave discards the surface, `ToRender::Key`
and `KeyboardFocus` carry no output identity, and the renderer evaluates key
rules across the scene. An open copy or a simulated field focus therefore does
not prove which copy received the key. The next implementation decision is a
cross-layer focused-surface identity and generation contract, including focus
loss, surface removal and reload ordering, before wiring key rules or commands;
it also needs separately authorized native focus/input qualification. Do not
infer ownership from hover, request exclusive focus on all copies, or spoof
focus. Waybar's session, idle, keyboard, audio and Bluetooth actions and
Hyprland's existing lock, launcher and keyboard bindings remain distinct
retained outcomes, not implied by a new shortcut. Pleamar's real `run` permission
authorizes executable and optional argument prefixes, not an invented shell
permission; no command execution permission is added here.
The source-level ordering, live-sheet, per-copy rule and popup lifetime design,
including the prior fixture's no-service violation and the strict future
execution gate, is recorded in [KEYBOARD-OWNERSHIP.md](KEYBOARD-OWNERSHIP.md).

Read-only reference: `/mnt/common/projects/tools/wayle/crates/wayle-shell/src/shell/bar/autohide/{mod.rs,state.rs}`
uses a per-monitor edge surface, bar enter/leave state, a cancellable timer and
mapped-popover holds; no compositor cursor polling. Its shell IPC
`services/shell_ipc/bar.rs` implements connector-validated hide/show/toggle,
not a demonstrated focused-monitor peek. Wayle's behavior is evidence, not an
installed dependency or proof of this prototype.

Pleamar v0.4.31's actual `popup` is a scene-level child whose parent is the
surface where the mouse was last seen; its own limitations explicitly say
keyboard support and real-mouse outside dismissal/scaled positioning remain
unqualified ([limitations S7/S11](https://github.com/k4ditano/pleamar/blob/f2689bb76906ba3e0b8f279fd196640a0cf9b600/docs/08-limitations.md#L117-L118),
[compiler](https://github.com/k4ditano/pleamar/blob/f2689bb76906ba3e0b8f279fd196640a0cf9b600/src/language/compiler.rs#L3030-L3062)).
The in-surface date card makes its ownership explicit per copy without assuming
those popup behaviors. It closes via its close button, clock toggle or explicit
hide: outside-click dismissal and keyboard/Escape are still missing. Its hold
is deliberately persistent until then, rather than silently closing while read.
Other popovers, submenu nesting, focus and accessibility need a coherent native
owner and real acceptance, not a synthetic geometry radius.

Parent-loss teardown is also unresolved. In the patched source, output and
layer removal send `SheetGone` for the parent but do not retire its popup;
the cached popup parent can still refer to that layer. Popup creation runs on
the render thread, while removal and configure/done events run on the Wayland
thread. A safe replacement must synchronize invalidation with in-flight opens,
release the renderer's child surface before its Wayland role and parent, and
identify the specific popup instance in delayed close/configure messages so an
old close cannot dismiss a replacement. The seventh patch qualifies Wayland
dismissal by instance, but it does not qualify queued sheets. Also, the saved
press serial and selected seat are
global rather than bound to the triggering surface and seat. A simple
`SheetGone`/`PopupClosed` dispatch or clearing the cached parent does not close
these races. Protocol-correct ordering and native behavior remain unqualified;
no parent-loss patch is claimed. See the private investigation at
`/mnt/common/quiet-orbit-build.smAv26Rk/popup-parent-investigation.md`.

The seven unselected patches are for
upstream commit `f2689bb76906ba3e0b8f279fd196640a0cf9b600`. The first adds a
per-copy `screen.generation` fact incremented when an unnamed main sheet is
created or removed. The scene binds its effective visibility and input state to
the generation that owns it; stale stored pin/card/hover values are inert on a
new generation even if the copy slept through a reload. The next interaction
initializes that copy's state. This does not require an `on change` rule to
have observed the previous owner. Hotplug and renderer scheduling still require
native qualification; it is not an installed build or recovery guarantee.

Apply `patches/pleamar-v0.4.31-screen-generation.patch`, then
`patches/pleamar-v0.4.31-peek-identity.patch`, then
`patches/pleamar-v0.4.31-stable-screen-slots.patch`, then
`patches/pleamar-v0.4.31-screen-cli-name.patch`, then
`patches/pleamar-v0.4.31-workspace-focus.patch`, then
`patches/pleamar-v0.4.31-popup-open-failure.patch`, then
`patches/pleamar-v0.4.31-popup-instance-close.patch`. The second reports copy-generation
changes to Luau, clears a copy's name on sheet creation/removal, and extends
Luau `emit` with an optional finite numeric payload; existing no-payload calls
retain their behavior. The scene refuses counters above one million so its
packed integer stays exact in the renderer's f32. The third assigns an unused
slot to a new Wayland output while keeping existing live numbered slots, only
when the scene uses the new `screen.generation` interface and does not clear a
surviving owner when another sheet is removed. The fourth preserves numbered
copies for `--screen all`; named `--screen` overrides on generation-aware scenes
are explicitly rejected with exit status 2 rather than misrouting copies. It
defers each generation-aware copy until a nonempty output name is available.
It warns once per affected `wl_output` ID while the name is missing, and reports
when a name arrives without claiming that its bar is ready. If the compositor
never supplies one, that output will have no copy. It also warns once per
affected output when no numbered slot exists, including its connector name and
the need to reconcile and restart if it remains missing; an output-info update
can trigger another placement attempt but slot release alone does not guarantee
one. These are runtime diagnostics, not a readiness gate. A duplicate
live sheet for a slot now terminates the process with an error instead of
silently losing an unretryable bar. Existing scenes that do not use that
interface retain upstream CLI and placement behavior. A later change of an
already published connector name is not handled by this patch. More than eight
outputs remain unsupported; automatic promotion after a slot opens is not guaranteed.
These patches are not installed or runtime-qualified. Review follow-up and
headless evidence: `/mnt/common/quiet-orbit-build.smAv26Rk/result.md`,
`/mnt/common/quiet-orbit-build.smAv26Rk/followup-result.md` and
`/mnt/common/quiet-orbit-build.smAv26Rk/diagnostics-result.md`.

The sixth patch is a narrow popup lifecycle prerequisite, not the native popup
replacement. If a popup open is attempted while sheets exist but the local
popup backend, parent or local surface creation is unavailable, the platform
reports failure and the renderer clears the popup's open fact, notifies
logic and stays awake for another rule/binding pass rather than retaining a
phantom open state. This changes the failure path
for other scenes as well; successful local creation retains upstream behavior.
Local acceptance does **not** mean the compositor mapped a popup. The patch does
not handle a request while no sheets exist, delayed compositor refusal, stale
parents/serials, per-output ownership, focus, Escape or outside dismissal. The
Quiet Orbit date card still uses its in-surface hold and does not use this
popup API. A private software-Vulkan fixture ran the actual renderer loop with
an in-memory sheet and unavailable popup backend: an `on change` rule released
its hold without another external wake. The same fixture without the scheduling
fix needed a wake. It is not a compositor or native popup test; see
`/mnt/common/quiet-orbit-build.smAv26Rk/popup-wake.eSbN9Y5k/result.md`.

The seventh patch gives each locally created Wayland popup a checked,
process-wide instance ID and sends qualified dismissals on the renderer's
ordered event channel. The renderer ignores a dismissal for an older instance.
It retains the original unqualified `ToRender::PopupClosed` variant but adds
`PopupInstanceClosed` to the public Rust enum: downstream exhaustive matches
must be updated. Registration and initial commit now run while holding the
same lock used by the configure/done handlers; local construction failure
does not register an instance. This is not a parent-lifetime lock. A private
software-Vulkan fixture exercised the real renderer with a controlled popup-open
boundary: dismissal followed by reopen and query preserved their order; an old
dismissal did not close the replacement, and a matching one released a hold.
It did not create a Wayland popup or exercise the registration race. This
prerequisite does not qualify queued popup sheets, scene
reload, parent removal, role destruction, seat/serial, popup stacking or native
input; do not use it as a parent-loss safety or native-parity claim. Evidence:
`/mnt/common/quiet-orbit-build.smAv26Rk/popup-order.FSRd24Lu/result.md`.

A later private renderer fixture observed that an index-only popup sheet arriving
after replacement is retained, and another is retained after reloading to a
scene with no popup. Its platform supplied in-memory frames, not Wayland roles.
Rejecting those sheets by instance is not sufficient on its own: a queued GPU
surface can still reference a role already destroyed by `popup(k, None)`.
Safe retirement also needs a renderer acknowledgement after earlier queued
surfaces are released, plus ordering against other live popup roles. No partial
sheet/reload patch was added; see
`/mnt/common/quiet-orbit-build.smAv26Rk/popup-sheet.q7NLyER3/result.md`.

For workspace focus, Pleamar's original Lua dispatch is rejected by the
installed Hyprland 0.53.3's [dispatcher lookup](https://github.com/hyprwm/Hyprland/blob/dd220efe7b1e292415bd0ea7161f63df9c95bfd3/src/debug/HyprCtl.cpp#L1248-L1266).
The fifth patch first sends the upstream Lua request, then sends the legacy
`dispatch workspace N` only after the exact `Invalid dispatcher` response, which
that source returns before invoking any dispatcher. Other errors and empty
replies fail closed without retry; IDs must be positive integral signed-32-bit
values. It does not choose by assumed version or run a shell. The 0.53.3
[`workspace` dispatcher](https://github.com/hyprwm/Hyprland/blob/dd220efe7b1e292415bd0ea7161f63df9c95bfd3/src/managers/KeybindManager.cpp#L1212-L1274)
uses the focused monitor for a new workspace and follows an existing workspace's
owner; it does not mean “switch on the clicked bar's monitor.” A private socket
peer checked the real Pleamar command path and error handling, not real Hyprland
or interactive focus. Further evidence and limitations are in
`/mnt/common/quiet-orbit-build.smAv26Rk/workspace-result.md`.

The incumbent Waybar configuration displays persistent workspaces 1–5 on each
bar; its upstream 0.15.0 click path and Wayle's Hyprland module dispatch by
workspace selector without a clicked-output argument. Hyprland 0.53.3's
`focusworkspaceoncurrentmonitor` can move or swap workspaces, and the newer Lua
`on_current_monitor` option likewise does not accept a target connector. Newer
Hyprland's [`monitor:set_workspace`](https://github.com/hyprwm/Hyprland/blob/0aa6745f705f2c4b0a5004eb019ef76e5bbdb426/src/config/lua/objects/LuaMonitor.cpp#L37-L55)
does target a monitor, but explicitly moves the workspace there. No safe atomic
“activate on this clicked connector without moving workspaces” API was established
across the inspected implementations. Reading focus/ownership and issuing a
later command, or sending multiple focus commands, would race. Following the
owner's clarification that selector-based activation is the retained outcome,
the scene restores that action without pretending it targets the clicked
connector; it does not add focus-monitor or move commands. Source analysis and
compiled-boundary evidence: `/mnt/common/quiet-orbit-build.smAv26Rk/owner-result.md`
(historical view-only candidate) and the later `restore-result.md`.

The headless compiled-zone probe described in
`/tmp/opencode/orbit-cursor.vntUNw5r/panel-result.md` evaluates actual Pleamar
zone expressions and hit geometry for fixture states on two copies. It does
not run the renderer, timers, input-region commits, Wayland focus or compositor.
In v0.4.31 keyboard focus events carry only a boolean, not the sheet or monitor
([Wayland handler](https://github.com/k4ditano/pleamar/blob/f2689bb76906ba3e0b8f279fd196640a0cf9b600/src/platform/wayland.rs#L2073-L2085)),
and the [`keyboard: ... while` condition is scene-wide](https://github.com/k4ditano/pleamar/blob/f2689bb76906ba3e0b8f279fd196640a0cf9b600/src/render.rs#L2526-L2606).
Enabling it blindly would request keyboard access for all open copies, while a
focus-loss rule cannot identify which one lost focus. A real popover owner needs
per-surface focus identity and an outside-dismiss lifecycle; closing every copy
or claiming that hover dismissal is an outside click would be incorrect.

The [Wayland popup path](https://github.com/k4ditano/pleamar/blob/f2689bb76906ba3e0b8f279fd196640a0cf9b600/src/platform/wayland.rs#L1435-L1485)
uses one mutable last-pointer parent and one recent press serial, not an
owner-bound serial; an open can return without a sheet or failure event. A
cohesive replacement must bind the initiating seat/serial and live parent to
the intended copy, release holds when creation fails or the parent disappears,
and route focus/Escape/dismiss to that owner. Simply enabling scene-wide
on-demand keyboard or wrapping the existing popup in another component does not
provide those guarantees. The constraints and next qualification are recorded in
`/tmp/opencode/orbit-cursor.vntUNw5r/ownership-result.md`.

### Required theme-engine integration (not implemented)

For offline inspection, `python3 prototype/quiet-orbit/render-selected-palette.py`
reads `${XDG_CONFIG_HOME:-$HOME/.config}/current/theme/hyprland-palette.conf`,
the actual selection layout used by the managed engine. It requires the existing
user-owned `current/.theme-bootstrap.lock` and acquires a nonblocking shared
lock; it never creates one. It opens the selected directory and a regular,
non-symlink palette leaf, checks for selection/input changes while reading and
rendering, stages bytes in a private temporary directory, and invokes the
checkout's canonical renderer. Output goes only to stdout after those checks;
input or renderer errors produce no palette. A busy or missing managed lock, invalid selection or
invalid palette fails closed. It does not guess a default or support an
unlocked legacy-only selection. The managed lock does not coordinate legacy or
external writers: checks narrow, but cannot eliminate, races such as a change
after the final check or an ABA change. Output is a snapshot, not an atomic
selection/publication transaction. Do not redirect it over a live import.

The actual managed-output fixture and seven-patch parser boundary are recorded
in `/mnt/common/orbit-selected.56yPsSPP/result.md`. This bridge is uninstalled;
it requires the checkout renderer and does not make bootstrap depend on it.

The existing `theme-bootstrap` resolves and validates selection, stages one
theme, hashes renderer inputs, and publishes outputs with its own lock and
ordinary-error rollback. A production bridge must be admitted into that same
engine and installed renderer allowlist, rather than run separately. In the
selected staging tree, render the selected validated palette into a required
regular, nonempty `palette.plm`; include renderer bytes in generation identity,
remove inherited output before rendering, and map the output to a runtime-owned
regular `palette.plm` next to the installed `orbit.plm` with an explicit
chezmoi exclusion. Prepare it before publication and preserve the previous
output on failure. For undo or unchanged older snapshots missing the file,
render only from that retained generation's palette, not the current source.
This requires changes outside this prototype and is not present here. Do not
overwrite this checkout's illustrative file or use it as a runtime fallback.

[Pleamar's reader](https://github.com/k4ditano/pleamar/blob/v0.4.31/src/language/mod.rs) resolves imports relative to the scene and [its watcher](https://github.com/k4ditano/pleamar/blob/v0.4.31/src/scenes/from_file.rs) checks modification times and reloads the last good scene; the watcher tracks the canonical import path. Atomic replacement, timestamps, selection/undo, startup ordering, and live retint still require real acceptance, as does source and destination ownership. No live refresh is claimed.

The canonical renderer assumes the caller keeps its staged input stable for the
whole invocation; it does not lock or snapshot it. Capture its stdout in a
private staging file, never redirect it over the installed import: a failed
renderer must not truncate the last good palette. Production admission must
install it with the shared utility and incorporate it in the existing engine.

### Parser boundary

No installed `pleamar` was found. The [v0.4.31 tag](https://github.com/k4ditano/pleamar/tree/f2689bb76906ba3e0b8f279fd196640a0cf9b600) resolves to commit `f2689bb76906ba3e0b8f279fd196640a0cf9b600`. A private locked offline default-feature build uses all seven patches. The source's [`--check` branch](https://github.com/k4ditano/pleamar/blob/v0.4.31/src/lib.rs) exits before runtime setup. The build accepted the current scene with both the illustrative and canonical-renderer Tokyo Night libraries. An instrumented CLI fixture checks numbered copies after `--screen all`, and the exact binary rejects named overrides; prior headless probes evaluated scene zones and ran the actual logic against a minimal private scene with injected monitor events. They did not run the desktop renderer or prove delayed-name placement, actual output allocation, service availability, live behavior, input handling or visual output. Original source provenance is in `/tmp/opencode/orbit-compiler.KnOXYw5X/result.md`.

After restoring selector-based clicks, a private fixture ran the actual Luau
handler and patched Pleamar command against a controlled Unix-socket peer. It
checked the unavailable-service guard and the legacy dispatch sequence, not
actual Hyprland workspace changes. The final scene and compact date/audio hit
guards were also compiled and checked without a renderer; details are in
`/mnt/common/quiet-orbit-build.smAv26Rk/restore-result.md`.

Narrow-monitor layout, readability, accessibility and the animation remain
unverified; the illustrative labels can overlap at small widths.

Next: establish native popup focus/outside-dismiss and keyboard semantics,
qualify focused-peek and the hotplug owner, then separately authorize a
disposable native session for visual, input and multi-monitor qualification.
The proposed isolation boundary, known executable provenance and unresolved
prerequisites are in [`HEADLESS-BOUNDARY.md`](HEADLESS-BOUNDARY.md).
No live host/session, service, display, package, cutover or destructive operation
is authorized by this prototype.
