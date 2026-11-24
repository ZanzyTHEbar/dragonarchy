# Launcher session ownership: blocked design

This is a source-level design for the unselected Walker 2.17.2 and Elephant
2.22.1 candidates, not an executable unit, provider, rollout, or readiness
claim. Do not install it or change a live session based on this document.
The two desktop hosts still need qualified providers, state-preserving cutover,
and separately authorized real-session acceptance.

## Existing lifecycle and failure

`packages/hardware/.config/systemd/user/elephant.service` and the unit generated
by `scripts/install/setup/user-services.sh:164-200` both specify a user service,
`PartOf=graphical-session.target`, `Type=simple`, `Restart=on-failure`, and
`/usr/bin/elephant`. The installer writes and enables/starts its unit; Hyprland
`autostart.conf:9-14` separately imports the environment and requests a restart
with failures suppressed. Its Walker `--gapplication-service` start at line 37
is a separate asynchronous command, not ordered behind successful Elephant
initialization. `ExecStartPre` imports variables from its own inherited service
environment, not directly from Hyprland; its call cannot supply missing session
values by itself. The manager must receive the actual session environment before
the start transaction. The unit's removal of
`/tmp/elephant.sock` is neither ownership proof nor cleanup of the candidate
release's `$XDG_RUNTIME_DIR/elephant/elephant.sock`.

Retained restart paths also matter. `scripts/walker/restart-walker.sh` and
`scripts/theme-manager/restart-walker-elephant` find Walker by command-line
pattern, signal it, and launch a new instance; the latter restarts Elephant
after Walker and suppresses Elephant errors. `scripts/theme-manager/theme-set`
has its own Walker restart fallback; `restart-autostart` restarts both; the
uninstalled `clipboard-menu` restarts Elephant after deleting a Clipse path.
These are not a qualified recovery contract, and must not be silently discarded
or used to clear personal data. The managed `session-core.manifest` selects the
legacy configs and clipboard helpers, not these prototype files. A future owner
must reconcile actual deployed helpers and unit precedence, not just add a unit.

In Elephant [2.22.1 server startup](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/cmd/elephant/elephant.go#L315-L356),
the signal handler is installed before the configured `before_load` commands,
asynchronous provider setup, and listener. That handler removes the shared
socket pathname even if this process never successfully bound it. The
[listener](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/internal/comm/comm.go#L37-L83)
unconditionally removes the pathname before bind; a failed bind is logged but
the code does not return before using the listener. An independent old instance
can therefore start provider side effects, unlink a live socket, bind another,
and later unlink a different instance's path. An interrupted startup can unlink
the path too. `Setup()` returns no error and runs in goroutines; plugin-open
failure is logged and skipped. Neither a successful fork nor an existing socket
proves complete provider initialization. The signal handler exits directly,
without an established provider shutdown/flush contract.

There is a second cleanup concern: the release defers `UnixListener.Close()`.
The locally inspected Go 1.26 `net` implementation unlinks the pathname by
default on closing a listener made by `ListenUnix`, not just in Elephant's
signal handler. That is additional source evidence to audit in the selected
toolchain, not proof of the published binary's effective Go version. A patch
must account for both explicit unlink and listener-close behavior.

The candidate Walker [startup and listener](https://github.com/abenz1267/walker/blob/a515085fd39fae80acc086c8fbfd9b7771a9a11d/src/main.rs#L778-L920)
also unlinks its activation pathname before binding. Its socket activation
does not acknowledge display and can toggle a visible launcher; a connection
failure is not a safe reason to repeat activation. Its
[Elephant client](https://github.com/abenz1267/walker/blob/a515085fd39fae80acc086c8fbfd9b7771a9a11d/src/data.rs#L148-L211)
waits for the socket path and retries connections, but that is not proof of a
complete provider set. Without `installed_providers`, Walker executes Elephant
`listproviders`; that command can load plugins and menu Lua and must not be used
as an external, side-effect-free readiness check.

## Why an external wrapper is insufficient

On the local Linux/systemd documentation inspected for this design, `flock(2)`
is advisory: an independent unmodified process can ignore it. A user manager
serializes actions for its own unit, not arbitrary processes launched outside
that unit. A check for an existing PID, socket, or successful connection has a
check/use race and cannot establish that a stale path is safe to remove.

Systemd's `Accept=no` socket unit passes a listening descriptor to its service;
the service must use that descriptor and must not unlink its socket. Upstream
Elephant does neither. Merely prebinding the existing pathname does not stop an
unmodified same-user process from unlinking it and binding a replacement. Nor
does socket ownership stop that process starting Clipboard or other provider
workers before binding. `RemoveOnStop=` is not a proof that a current pathname
still belongs to the stopped service, and generic `ExecStopPost=rm` is unsafe
after partial startup or replacement. `Type=simple` reports start before exec;
`Type=exec` would only establish exec success, not readiness. `Type=notify`
requires a real notification from the daemon after initialization, not a wrapper
that probes by executing plugins or Lua.

Even patching the selected server to take a cooperative lock and use an inherited
listener does **not** prevent the old unpatched binary, another installation, or
an already-running process from doing its unconditional unlink and provider
setup. To satisfy the requested protection against independent uncooperative
instances, admission needs an enforceable execution/isolation boundary for
those instances, including any already running before cutover, not a scan or
an advisory lock. Same-UID arbitrary processes normally have the authority to
manipulate same-user paths and launch another binary; systemd user units alone
do not revoke that authority. The exact boundary, its threat scope, and how
legacy binaries and existing sessions are controlled remain unproven. If such a
boundary cannot be established without unacceptable compatibility impact, stop
and resolve the requirement rather than label the wrapper safe.

## Smallest vertical slice to qualify

1. **Release and exclusion boundary.** Select and build a coherent Elephant and
   plugin release, with a complete allowlisted provider composition and a
   filename-safe Copilot exclusion; control plugin directories and `ELEPHANT_DEV`
   so discovered extra `.so` files cannot bypass it. Establish how the old
   executable, independent launchers and existing legacy servers are prevented
   from acting on the same socket **and mutable provider state**, including a
   race-free cutover and rollback. A separate protected socket directory alone
   does not prevent duplicate clipboard workers. Do not kill unknown processes,
   unlink existing nodes or overwrite user state to infer a clean slate.
2. **Backend lifecycle patch.** Make socket ownership explicit before any
   `before_load` command, plugin load or provider setup; reject conflicts before
   side effects. Either use a manager-owned inherited listener with no backend
   unlink, or define an equivalent ownership-safe transport; validate its
   permissions and behavior on both distributions. Make bind/setup failures
   return failure, and provide bounded startup plus explicit provider completion
   and shutdown contracts. The current `Setup() func()` API cannot report
   completion/errors: changing it requires rebuilding and qualifying every
   selected Go plugin and auditing asynchronous Clipboard persistence and child
   teardown. Never remove a pre-existing unknown file/socket as stale. Recovery
   must fail closed when ownership or safe cleanup cannot be established; an
   owned private runtime namespace and journaled cleanup are candidates, not
   yet a proven implementation.
3. **One session owner and truthful readiness.** After the graphical session
   manager has imported its actual Wayland/desktop environment, one user-systemd
   owner starts the patched backend, observes a backend-originated ready/failure
   notification only after required provider initialization, and ties stop to
   the actual graphical session. Normal startup may execute selected trusted
   plugins and retained menus; the readiness observation itself must not launch
   plugins, Lua, `listproviders`, or untrusted commands. Bind startup timeout,
   restart rate and error reporting; do not claim readiness on a socket, fork,
   or partial plugin list. A restart must wait for owned teardown before
   replacement and surface failures, without touching unknown paths or state.
4. **Walker and retained callers.** Give Walker one session owner and reconcile
   its own unlinking activation listener, GApplication command-line behavior,
   theme refresh, clipboard and menu invocation, and failure reporting. Replace
   duplicate autostart and helper restart paths as one cutover, preserving
   retained actions and user data; do not add an ambiguous socket-to-CLI retry.
   A manager service's active state does not by itself prove UI focus or action
   completion. Multiple simultaneous graphical sessions need an explicit
   environment and ownership disposition; a per-user target alone is not a
   per-session identity.
5. **Acceptance after separate authorization.** In a disposable real
   user-manager/session boundary, exercise concurrent independent old and new
   processes, start failures at every stage, stale/foreign regular file and
   socket preservation, old-process shutdown after replacement, crash/restart,
   bounded teardown and clipboard-state preservation. Confirm backend readiness
   and that the readiness path does not execute plugins or Lua; separately
   qualify Walker activation, menus, theme refresh and clipboard in actual
   sessions on both desktop platforms, followed by cutover/recovery and repeat
   convergence. None of these service, socket or GUI tests was run here.

Systemd references: local `systemd.socket(5)` (`Accept=`, `RemoveOnStop=`),
`systemd.service(5)` (`Type=`, `ExecStopPost=`, `Restart=`),
`systemd.special(7)` (`graphical-session.target`), and Linux `flock(2)`.
Exact commands and scope: `/mnt/common/launcher-session.3gonzar7/result.md`.
