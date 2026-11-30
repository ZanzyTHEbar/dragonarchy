# Hyprland Package

This package contains Hyprland configuration payloads.

## Structure

### Managed User Configurations
- `.config/hypr/` - Main Hyprland configuration directory
  - `hyprland.lua` - Native Hyprland entry (requires Hyprland >= 0.57.2)
  - `lua/` - Shared settings, bindings, rules, environment and lifecycle
  - `defaults/` - Initial personal inputs; theme-bootstrap initializes `local/*.lua` once
  - `hypridle.conf` - Native idle-daemon grammar, separate from compositor Lua
  - `hyprlock.conf` - Native lock-screen grammar, separate from compositor Lua

## Managed setup

Declare `host_desktop_stack: hyprland` in inventory and use `./install --host
HOST --user USER` from the repository root. Ansible owns system policy, and
chezmoi installs the selected static configuration. Put personal compositor
overrides in `~/.config/hypr/local/*.lua`.

Do not copy the retained `hyprlock.pam` payload into `/etc/pam.d/`. Existing
package and host PAM policy is not replaced by this package; the
[closure ledger](../../docs/architecture/managed-lifecycle.md#numbered-closure-rows)
tracks authentication qualification.

## Features

### Hypridle (Idle Management)
- **Display power off** after 5 minutes of inactivity
- **Screen locking** after 10 minutes of inactivity
- **System suspend** after 30 minutes of inactivity
- Configuration: `~/.config/hypr/hypridle.conf`

### Hyprlock (Screen Locker)
- **PAM authentication** for secure unlocking
- **Theme integration** with current Hyprland theme
- Configuration: `~/.config/hypr/hyprlock.conf`

### Wallpaper ownership

Managed Hyprland starts and refreshes `swaybg` through its compositor-bound
output controller. `theme-bg-apply` requires a committed managed theme
generation and the running controller; it does not fall back to the fixed
`dragon-wallpaper.service`.

Chezmoi installs `theme-bg-apply` for the managed desktop. The Lua
`hyprland.start` event calls the installed `dragon-desktop-session start`;
there is no managed Hyprlang autostart or checkout restart hook.

The fixed unit and launcher are no longer shipped. An active or ambiguous
incumbent unit or renderer blocks managed wallpaper rather than being adopted
or stopped. `auto` uses owned `swaybg` even if swww is installed. Explicit
`swww` refuses without daemon IPC or fallback until an invocation-owned
endpoint is qualified.

### Polkit authentication agent

Ansible owns the native MATE package and system Polkit policy. The Arch and
Debian desktop manifests install one exact executable declaration at
`~/.config/dragon/polkit-agent`; headless hosts do not select it. On Hyprland
startup the managed controller requests one transient agent tied to the verified
compositor, with no retry or fallback. This does not certify registration or
authentication. A fixed legacy unit, an agent already running, or a visible
competing autostart is a cutover blocker; the controller does not deactivate it
or change autostart, system policy, or PAM.

Managed sync neither delivers the fixed unit and drop-in nor removes existing
copies.

## Troubleshooting

### Common Issues

1. **Hyprlock password rejection**:
   - Ensure PAM configuration is installed: `ls /etc/pam.d/hyprlock`
   - Check PAM configuration: `cat /etc/pam.d/hyprlock`
   - Inspect the recorded compositor-owned idle worker.

2. **Hypridle not starting**:
   - Check configuration: `cat ~/.config/hypr/hypridle.conf`
   - Verify hypridle is installed: `which hypridle`
   - Check logs: `journalctl --user -u UNIT` for the recorded transient idle unit.

3. **Sleep/suspend not working**:
   - Check systemd services: `systemctl status sleep.target suspend.target`
   - Verify logind configuration: `cat /etc/systemd/logind.conf`

4. **Notifications (Hokum) not working after reboot/update**:
   - Inspect the selected owner: `systemctl --user status dragon-hokum.service` and `journalctl --user -u dragon-hokum.service`.
   - Inspect aggregate state with `dragon-notifications status`. Request a configuration refresh with `dragon-notifications reload`; do not start a competing notification daemon.
   - From the current Hyprland session, request a restart of its monitor watcher and workspace indicator with `~/.local/bin/dragon-desktop-session restart` (Quiet Orbit: **Restart display helpers**). This leaves other owners alone. The display helpers follow the compositor's process lifetime; this does not establish full desktop teardown. Older installed owners require separately authorized manual handling.
   - To see what claims the name: `busctl --user list | grep -i notif`. An incumbent owner is a cutover blocker, not permission to kill or replace it.

5. **Quiet Orbit not appearing**:
   - In the active Hyprland session, `dragon-orbit status` reports the exact transient unit recorded by the compositor controller. Inspect that unit's journal with `journalctl --user -u UNIT`. Unit state does not certify display or input readiness.
   - Super+O targets the recorded scene. `dragon-orbit reload` (also used after a live theme commit) only restarts that running scene and does not start an inactive or unrecorded one. Startup and reload require a committed managed palette and the selected scene inputs; they do not replace personal files or start a fallback.
   - The scene follows the compositor's lifetime. A remaining `dragon-quiet-orbit.service`, a conflicting unit, or a live incumbent command socket is a cutover blocker, not permission to stop or adopt it. Source removal does not clean the unit from an existing home.

### Debug Tools

Run the debug script to diagnose issues:

```bash
./scripts/theme-manager/debug-hypridle
```

### Manual Testing

Test individual components:

```bash
hyprlock
```

## Customization

### Modifying Idle Behavior
The shared configuration is `~/.config/hypr/hypridle.conf`. Host-specific
idle policy is declared in the host's managed `hypridle.conf` input:

```bash
# Change timeout values (in seconds)
timeout = 300    # 5 minutes for display power off
timeout = 600    # 10 minutes for screen lock
timeout = 1800   # 30 minutes for suspend
```

### Modifying Lock Screen
The managed lock-screen payload is `~/.config/hypr/hyprlock.conf`:

```bash
# Customize appearance
background {
    color = rgba(0, 0, 0, 0.8)
}

input-field {
    size = 400, 50
    # ... other options
}
```

## Integration

This package integrates with:
- **Theme system** - Colors and themes are applied automatically
- **Hardware detection** - Different configurations for different hardware
- **System services** - Automatic service management
- **User permissions** - Proper group memberships for hardware access

## Dependencies

- `hyprland` - Window manager
- `hypridle` - Idle management daemon
- `hyprlock` - Screen locker
- `pam` - Pluggable Authentication Modules
- `systemd` - Service management
