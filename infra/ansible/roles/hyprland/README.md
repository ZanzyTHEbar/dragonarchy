# Current Hyprland, native Lua only

Dragonarchy's managed desktop requires **Hyprland >= 0.57.2**. On 2026-11-10,
the official [latest release](https://api.github.com/repos/hyprwm/Hyprland/releases/latest)
was [v0.57.2](https://github.com/hyprwm/Hyprland/releases/tag/v0.57.2), published
2026-11-09. The inspected API is that tag, not an assumed future interface.
Newer releases are admitted by the floor; incompatible API changes remain real
errors to fix. There is no Hyprlang loader, old-release fallback or translation
layer in the managed payload.

## Owners and package gate

- `deps.manifest.toml` and `roles/packages` remain the only package owner. The
  former optional package override in this role is removed.
- `tasks/preflight.yml` reads `pacman -Si hyprland` or `apt-cache policy hyprland`
  in the target's existing repositories, rejects absent/ambiguous/old candidates,
  and never enrolls a repository or chooses an invented provider. Cached
  metadata is not a package-availability or successful-installation guarantee.
- `tasks/version.yml` checks the installed `Hyprland --version`, which the
  inspected upstream `src/main.cpp` handles before compositor initialization.
  It does not contact a running compositor. Neither check is a compositor test.
- **Serial integration hook for the packages owner:** use
  `ansible.builtin.import_role: {name: hyprland, tasks_from: preflight}` in
  `roles/packages/tasks/install.yml`, conditioned on
  `host_desktop_stack | default('none') == 'hyprland'`, before
  the first package mutation. The role also runs the check, but its later place
  in the playbook alone cannot prevent earlier package mutations. A distro
  candidate below the floor is blocked, not magically supplied by this role.

## Static inputs and mutable state

`session-core.manifest` selects only `hypr/hyprland.lua`, `hypr/lua/`,
`hypr/defaults/`, and the retained Hypridle/Hyprlock files. The Lua entrypoint
uses native `hl.config`, `hl.bind`/`hl.dsp`, `hl.monitor`, `hl.gesture`,
`hl.window_rule`, `hl.layer_rule`, `hl.curve`, `hl.animation`, `hl.env` and
`hl.on("hyprland.start", ...)`. Absolute native `require` paths use Hyprland's
config watcher rather than untracked `dofile` imports. They are resolved from
`XDG_CONFIG_HOME`/`HOME`, never another host's checkout.

The existing `theme-bootstrap` transaction now publishes **only
`hypr/colors-theme.lua` for the compositor**, a native table of validated hex
color strings consumed by settings and rules. The old palette asset remains
non-executable theme data for the existing Kitty/GTK/etc. renderers; it is not
sourced by Hyprland. The same lock, provenance, publication, ordinary-exception
rollback and recovery owner applies; there is no second theme writer or static
generated-color payload. Yellow is now explicitly required because the retained
pinned-clipboard rule consumes it.

That transaction initializes absent `hypr/local/{monitor,keyboard,user,host}.lua`
from the four managed commented defaults, without overwriting existing personal
files or valid preference symlinks. These destinations and colors are excluded
from continuous chezmoi ownership. Overrides run after shared defaults.

Hypridle and Hyprlock keep their own configuration grammars. Hypridle's DPMS
commands now use the native Lua dispatcher expression accepted by current
`hyprctl dispatch`; this is not a conversion of Hypridle to Lua.

## Retained outcomes and cutover boundary

The native modules retain declared application, media, brightness, clipboard,
workspace/scratchpad, resize/submap, focus/group, gaps, rendering, input, monitor
fallback, animation, window and layer rules. Super-left drag uses the approved
native mouse-drag approximation, without the broken duplicate directional mouse
binding. The F1 move/toggle pair now explicitly addresses the same named special
workspace. `render.direct_scanout = 1`, color management stays enabled, and
`render.cm_auto_hdr = 0`. The native launcher action uses installed Walker, not
its obsolete netcat socket protocol. Three existing binding overlaps are
deliberately preserved: Super-C close/copy, Super-Tab group/monitor, and
Super-Shift-M exit/minimized. No new product disposition was inferred for them.

Autostart uses installed wallpaper, clipboard/audio/idle/launcher owners plus
Waybar, SwayNC, fcitx5, SwayOSD, keyring, NetworkManager tray, WOB and udiskie.
The existing named polkit unit/helper are now explicitly shipped; the session
environment owner requests the unit after import. Its incumbent-process policy
and native authentication still require qualification. Keybindings-menu uses
live native binding metadata and Kitty mappings; it no longer parses old
Hyprlang files as a fallback.

**Still unmigrated, not retired:** automatic connector-specific dynamic-monitor
layout/persistence, `thermal-profile-init`, `waybar-hoverd.service`, and optional
workspace-indicator/plugin glue have no selected installed managed owner here.
Their old checkout paths are deliberately not imported. Native monitor defaults
and personal native output overrides are implemented; they do not prove parity
with the legacy automatic dock/layout policy. Reconcile these retained outcomes
and providers separately, rather than claiming full desktop parity.

An incumbent `hyprland.conf`, `colors-theme.conf` or old personal/host
Hyprlang override makes theme preparation refuse **before publication**. It
names the file and requires an approved quiescent cutover: preserve/archive
incumbent inputs and express retained preferences in native `hypr/local/*.lua`.
There is no automatic deletion, execution, import or translation of those files.
Old source files remain outside the managed manifest to preserve existing dirty
work and unresolved legacy consumers; they are not a supported managed config.
The existing Stow/unknown-owner reconciliation refusal still applies. Don't
apply this revision into a running legacy session as an implicit migration.

## Evidence and remaining qualification

Source references inspected at `v0.57.2`: `example/hyprland.lua`,
`src/config/lua/{ConfigManager.cpp,bindings/LuaBindingsToplevel.cpp,
bindings/LuaBindingsDispatchers.cpp,bindings/LuaBindingsConfigRules.cpp,
bindings/LuaBindingsInternal.hpp,types/LuaConfigColor.cpp}`,
`src/config/values/ConfigValues.cpp`, `src/config/shared/parserUtils/ParserUtils.cpp`,
`src/config/shared/actions/ConfigActions.cpp`, `src/main.cpp`,
`src/helpers/SystemInfo.cpp`, and `src/ipc/s1/Commands.cpp`.

Parser-only checks and inventory-selected plans do not qualify a session.
Native configuration evaluation, required package availability, startup/input,
clipboard/audio/idle/authentication, rendering/HDR/scanout, hotplug, approved
cutover/recovery, repeat convergence and final four-host qualification remain
open. No live session or host operation is authorized by this document.
