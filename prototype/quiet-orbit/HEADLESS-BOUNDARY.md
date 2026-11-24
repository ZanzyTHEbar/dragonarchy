# Proposed disposable headless qualification boundary

This is a **plan, not authorization or evidence that a compositor runs**. No
compositor, Wayland session, D-Bus daemon, display, service or host socket was
started or contacted in preparing it. The scope owner has deferred native
qualification; the first actual compositor launch needs separate scoped approval.
The existing native, non-polling interaction design remains the target.

## Read-only inventory, 2026-10-29

- `/usr/bin/Hyprland`: Debian package `hyprland 0.53.3+ds-4`, isolated
  `--version` reports 0.53.3, commit
  `dd220efe7b1e292415bd0ea7161f63df9c95bfd3`, SHA-256
  `1a8149b42a80537b0e2d678b9dfe164cce411ce03adb2f1f5c5a2e3637ea3781`.
  `/usr/bin/hyprctl` is from the same package; SHA-256
  `74d7356618a68347ca0c1e7cad84f6677637466af3deaf7dd023b622ae385224`.
  Its isolated `output --help` documents `output create headless` and
  `output remove <name>`; this is capability documentation, not a successful
  headless launch. Hyprland `--help` offers `--config` but no headless flag.
- `/usr/lib/x86_64-linux-gnu/libaquamarine.so.9`: `libaquamarine9
  0.10.0-2build1`, SHA-256
  `a64437006d460f08ed00c946e43aed1639697d06748feab3f76d02b63d48624c`.
  Its binary contains headless backend strings. The exact no-device bootstrap
  and EGL/GBM requirements are **not established** by those strings.
- `/usr/bin/bwrap`: `bubblewrap 0.11.1-1ubuntu0.3`, SHA-256
  `523da3e7399044be5163aee6f57a77a6bef7454376e28f0a0627920bae1b76b6`.
  `/usr/bin/dbus-daemon`: `1.16.2-2ubuntu4`, SHA-256
  `bd0a019f1c4ed911eeb974f6e396d1eae9777ebac19a773361c1291a90addc5c`.
  `/usr/bin/grim`: `1.4.0+ds-2build3`, SHA-256
  `405f50c562ec2dc4329cf633f5a45190d3c49b0ec473df1a8e9f3618a596bf23`.
- The exact seven-patch Pleamar v0.4.31 binary is privately retained at
  `/mnt/common/quiet-orbit-build.smAv26Rk/popup-order.FSRd24Lu/pleamar`, SHA-256
  `e59150438febf1f00df03c31df93ffb1f18850b02c9c1d79e2c66bdb0237191d`.
  Its source and locked offline build provenance are in `popup-order.FSRd24Lu/result.md`
  in that private directory. Its Linux dependencies include Wayland client,
  wgpu/Vulkan, fontconfig, D-Bus and audio integrations; declared services can
  attempt connections and must never see host sockets.
- `/usr/share/vulkan/icd.d/lvp_icd.json` points to `libvulkan_lvp.so`. An
  isolated `vulkaninfo --summary` with only this ICD, a private `/dev` without
  DRM, network unshared and two llvmpipe threads reported a CPU llvmpipe device
  (Mesa `26.0.8-1ubuntu0.3`). This verifies software Vulkan enumeration only;
  it proves neither Hyprland/wgpu presentation nor compositor startup.
- `wtype`, `ydotool` and `dotool` are absent from PATH. `wayland-scanner` and
  Wayland client headers exist, but the checked system paths for virtual-pointer
  and virtual-keyboard protocol XML are absent. A source-verified private input
  client or another already-available injector remains a prerequisite for
  button/keyboard tests; `hyprctl`'s documented output commands alone are not
  proof of native pointer delivery.

## Follow-up preflight, 2026-10-29

- An isolated `eglinfo -B -p surfaceless` using `LIBGL_ALWAYS_SOFTWARE=1`,
  `GALLIUM_DRIVER=llvmpipe` and `LP_NUM_THREADS=2` reported Mesa EGL 1.5 and
  llvmpipe OpenGL 4.5 / GLES 3.2. The `bwrap --unshare-all` environment had a
  private `/dev` without `/dev/dri`, no `/run/user`, no display or session bus
  variables, and no host socket binds. This is a surfaceless software context
  enumeration, **not** GBM allocation, a compositor, a Wayland surface or
  presentation. The exact command, binary provenance and output are in the
  private receipt `/mnt/common/orbit-egl-preflight.BRa89FR9/result.md`.
- Cached protocol source exists despite the absent system XML: `wayland-protocols-wlr-0.3.12/wlr-protocols/unstable/wlr-virtual-pointer-unstable-v1.xml`
  specifies relative/absolute motion, button and frame requests, plus a v2
  optional output hint; `wayland-protocols-misc-0.3.12/protocols/virtual-keyboard-unstable-v1.xml`
  requires a seat and keymap before key events. Both are in the private cargo
  registry named in the receipt. Installed Hyprland binary strings include both
  manager names, but neither those strings nor client protocol definitions prove
  registry exposure, authorization, event delivery, or that the exact installed
  compositor implements the expected version. No audited private injector or
  matching installed compositor source was found in the inspected inventories.
  Do not inject into a host session; private registry discovery and observed
  input remain later tests, after a source-reviewed client exists.
- The current process is in root-owned `session-2017.scope`, with no writable
  cgroup controls. Separately, the existing user-owned `user@1000.service`
  subtree exposes `cpu memory pids` and has writable delegation interface
  files; its `app.slice` and `session.slice` already enable `memory pids` for
  children, not `cpu`. These slices are populated/shared: never set limits on
  them, enable controllers there, move unrelated processes, or assume moving
  this session is permitted. The `user-1000.slice` ancestor currently has
  `pids.max=77206`; other inspected ancestor limits are `max`.
  Ownership/readability is inventory only: creation, writable **new child**
  control files, migration permissions, controller propagation and teardown
  have not been exercised. No cgroup was created or modified.

## Virtual-input source boundary, 2026-10-29

The official Hyprland v0.53.3 tag points directly to commit
`dd220efe7b1e292415bd0ea7161f63df9c95bfd3`, the commit reported by the
previously inspected installed binary. Its GitHub-reported tree and fetched
source blob IDs agree; GitHub reports a valid commit signature, not an
independently verified tag or package build. At that commit the cached pointer
and keyboard XML files are **byte-identical** to the repository's protocol XML.
The official [protocol manager](https://github.com/hyprwm/Hyprland/blob/dd220efe7b1e292415bd0ea7161f63df9c95bfd3/src/managers/ProtocolManager.cpp#L168-L170)
registers virtual keyboard v1 and virtual pointer v2. The corresponding
[pointer](https://github.com/hyprwm/Hyprland/blob/dd220efe7b1e292415bd0ea7161f63df9c95bfd3/src/protocols/VirtualPointer.cpp)
and [keyboard](https://github.com/hyprwm/Hyprland/blob/dd220efe7b1e292415bd0ea7161f63df9c95bfd3/src/protocols/VirtualKeyboard.cpp)
handlers and input manager wire those objects to input events; the keyboard
requires a keymap before keys or modifiers. A network-unshared
`wayland-scanner` and C syntax check accepted the actual matching XML. The
Debian package's build/patch equivalence, runtime registry exposure, seat and
output routing, permission policy and delivery are **not** established.

No injector was added. A 0700 runtime directory and explicit socket pathname
alone do not prove it belongs to a disposable compositor: a normal host
runtime can have the same ownership and mode, and a pathname can be redirected.
The not-yet-built supervisor must first establish a private mount/PID boundary
with no host sockets, create and retain its own runtime, identify its own
compositor, and constrain a client's socket to that owned instance; peer
identity checks after connecting alone cannot undo an accidental host-socket
connection. A future client must accept only that explicitly supplied socket,
never discover a display, and validate the directory and peer, registry
versions, seat/output and event ordering; it needs bounded press/release and
keymap/error cleanup. Those contracts are not established by generated protocol
bindings. No compositor, socket or input client was run. Exact source hashes,
commands, limits and proposed follow-up:
`/mnt/common/orbit-input.Gwr8haVI/result.md`.

## Candidate isolation and procedure, after approval only

1. Create a new mode-0700 fixture under the owned
   `/mnt/common/quiet-orbit-build.smAv26Rk` directory. Put a minimal explicit
   Hyprland config, scene/palette copies, HOME, XDG config/cache/data/state,
   TMPDIR and mode-0700 runtime directory there. The Hyprland config must disable
   Xwayland and contain no `exec`, `exec-once`, `source`, autostart, portal or
   host configuration imports. Do not use the host config or session.
2. Run a single supervisor inside `bwrap --unshare-all --die-with-parent`, with
   `env -i`, private PID, user, network, mount and IPC namespaces, private
   `/proc` and `--dev /dev`. Bind only required `/usr` and library paths
   read-only, the fixture writable, and the private Pleamar binary read-only;
   do not bind host HOME, `/run`, `/tmp`, `/sys`, `/dev/dri`, input devices,
   compositor or audio sockets. Use only an explicit sanitized environment;
   set all XDG paths and TMPDIR to the fixture, select the verified lavapipe
   ICD and limit llvmpipe threads. Explicitly prevent system D-Bus and Pulse
   fallback from reaching host paths. A private session `dbus-daemon` must use
   an explicit private socket/config with service activation disabled; if that
   cannot be established, stop rather than using the host bus. The compositor
   and clients share only that private runtime and private Wayland socket.
3. A future invocation would use `/usr/bin/Hyprland --config <private-config>`,
   the private patched Pleamar, and `/usr/bin/hyprctl` in the same sandbox. Only
   after proving the private instance identity would `hyprctl output create
   headless` create two virtual outputs. Start with one bounded smoke attempt;
   do not fall back to a host display, DRM device, installed service, another
   session, or package installation if software startup fails. No pointer/focus
   assertions are valid until a private input path and observability are proven.
4. Once feasible, separately exercise per-output hover, persistent card/peek
   holds, focus/dismissal, connector mapping, removal/reconnect and repeat
   convergence. Log observations and failures; do not infer real hardware,
   multi-seat, hotplug or production-host parity from virtual outputs. Native
   popup outside-click and keyboard ownership are currently unresolved in the
   prototype itself.
5. The supervisor must own all children and terminate/reap them on success,
   failure, signal or deadline; `--die-with-parent` and the private PID
   namespace provide a second teardown boundary. A fixed wall-clock timeout,
   private disk/output limits, file-descriptor and per-process CPU/address-space
    limits, and low software-renderer thread count are required. Aggregate
    process-count/memory enforcement needs a separate writable delegated child
    cgroup. Parent delegation is visible but creating, configuring and moving
    the owned process into a bounded child has **not** been verified. If
    equivalent aggregate limits cannot be established without
   affecting other users, do not launch. Verify all owned processes have exited
   before removing only that specific owned disposable fixture; preserve receipts.

## Remaining unknowns and approval boundary

Hyprland's headless-first backend selection and software GBM without DRM,
private D-Bus policy, output naming, screen capture, input injection and bounded
aggregate resources need source verification and/or an approved one-shot test.
The installed binary identifies official Hyprland v0.53.3 commit
`dd220efe7b1e292415bd0ea7161f63df9c95bfd3`; that commit's IPC source rejects
Pleamar's original Lua-style dispatcher, and its `workspace` dispatcher uses
the focused monitor for a new workspace and follows the owner of an existing
one. The fifth Pleamar patch falls back only on the exact legacy rejection and
propagates other errors. The scene uses selector-based workspace activation,
matching the retained Waybar/Wayle action; it does not promise that activation
occurs on the clicked connector.
A private socket peer checked the Pleamar side, not Hyprland or user-visible
workspace changes; real focus and clicked-monitor semantics remain unqualified.
Neither the software Vulkan probe nor the headless plan proves active-host behavior.
The sixth patch handles only local popup-open failures when a sheet is present;
an isolated software-Vulkan renderer fixture checked the follow-up rule pass,
not native surface creation or compositor behavior. The patch
it does not establish parent/seat/serial ownership, asynchronous mapping,
outside-click, Escape or parent-removal cleanup.
The seventh patch qualifies Wayland dismissal by instance and orders it on the
render channel, but not queued sheets or parent ownership; the renderer fixture
substitutes the popup-open boundary and does not exercise real registration.

### Proposed owned-child cgroup preflight — not authorized

This is a concrete budget for a **harmless cgroup test only**, not a compositor
budget or permission to create a cgroup. On the inspected host the prospective
parent is `/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service` and the
exact proposed fresh child is its `quiet-orbit-preflight-4uHQfjaG` directory.
It was absent at inspection; abort rather than reuse it if it exists later.
The parent already enables `cpu memory pids` for direct children, is owned by
UID 1000, and has no directly attached processes at inspection. Thus those
controller files should appear in a new child without modifying parent
`cgroup.subtree_control`, per the local `cgroups(7)` documentation. Creating the
child and its resulting permissions have **not** been tested; the parent is
also managed by the user service manager and its ownership is not permission to
alter shared state. `app.slice` does not enable CPU for children and is not the
proposed parent.

Crucially, this session is in the separate root-owned `session-2017.scope`.
The nearest common ancestor with the proposed child is `user-1000.slice`, whose
`cgroup.procs` is not writable by this UID. Local `cgroups(7)` requires write
access there for migration; `clone(2)` says `CLONE_INTO_CGROUP` has the same
restrictions. Therefore neither moving this session's child nor cloning directly
into the proposed cgroup is established as possible unprivileged. A process
already lawfully inside the delegated subtree could be a suitable supervisor,
but none has been identified or authorized for this task. Using a user manager,
its bus, an existing service, privilege escalation or a different delegation is
not covered by this plan and needs its own explicit scope. No such action ran.

If a separately approved, owned supervisor **already inside the delegated
subtree** becomes available, recheck the parent, all ancestor limits/headroom,
permissions and absence of the exact child immediately before exclusive
creation. Configure and read back these limits on that new child only:

| Control | Proposed value | Purpose and limit |
| --- | --- | --- |
| `memory.max` | `134217728` bytes (128 MiB) | Small bound with room for two trivial Python processes; not a measured compositor budget. |
| `memory.swap.max` | `0` | No swap charged to the test child. |
| `pids.max` | `2` | One worker and one short-lived forked child; counts tasks, not just process names. |
| `cpu.max` | `50000 100000` | At most half a CPU per 100 ms period, subject to ancestor restrictions. |

Keep the watchdog/supervisor outside this child; set its inherited per-process
`RLIMIT_CPU` to 3 seconds soft / 4 hard, `RLIMIT_AS` to 256 MiB and
`RLIMIT_FSIZE` to 256 KiB per output file. Use a monotonic **15-second** overall deadline;
on expiry send TERM to the owned worker, wait at most **2 seconds**, then use
`cgroup.kill` only on the freshly created, identity-verified child. Before
starting the worker, require that control to exist and be writable. Reap the owned worker; wait for the child's
`cgroup.events` to report `populated 0`, then remove only that empty child.
If identity or cleanup cannot be verified, stop and report the exact remaining
owned path; never signal a guessed PID or remove a shared cgroup. Use a private
0700 `/mnt/common` fixture for bounded logs. The watchdog remains outside the
target limit so a saturated `pids.max` cannot prevent cleanup. A watchdog killed
by the host or a machine failure cannot guarantee cleanup; report and recover
only the identity-verified owned child, never a similarly named replacement.

The worker must not start its test until the supervisor has checked its
membership and all readbacks. First touch at most 4 MiB of anonymous memory
with at least 32 MiB of observed child headroom and check accounting; do **not**
force an OOM. While the worker holds one blocked, owned child, attempt one
additional fork: expect `EAGAIN` and an increment in the child's local pids
limit event, then release and reap the child. For CPU, run until 0.25 seconds
of worker CPU time, bounded by the overall deadline, and require an increase in
the child's throttling counter; if host
scheduling prevents that observation within the deadline, report inconclusive.
Check local memory events for no OOM and verify membership and cleanup. These
checks can prove pids rejection and observed CPU throttling; memory readback and
accounting without pressure do **not** prove hard-cap OOM enforcement.

Abort on changed ownership/controllers, unavailable `cpu.max`/event files,
insufficient ancestor headroom, failed configuration/readback/migration, any
unexpected task, timeout or cleanup error. Never adjust a parent or sibling,
and never deliberately exhaust host memory. Values are conservative proposals,
not measured service requirements; swap denial or a 128 MiB cap could still
kill the owned test if assumptions fail. Exact read-only inventory, source and
limitations are in `/mnt/common/orbit-cgroup.4uHQfjaG/result.md`. A successful
preflight would not authorize or qualify a compositor.

Smallest later requested authorization for the next step: **one disposable, bounded
private Hyprland/D-Bus/Pleamar headless smoke attempt under the isolation above,
using only already-present binaries and software rendering, with two virtual
outputs if startup permits and teardown of only its owned fixture**. No host
socket, real display, DRM/input device, package installation, service management,
SSH, VM, apply or cutover is included. A pointer/keyboard test also requires an
audited private injector; failure to establish it is a stop, not permission to
weaken the boundary.
