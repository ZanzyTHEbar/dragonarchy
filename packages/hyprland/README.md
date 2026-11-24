# Hyprland Package

This package contains Hyprland window manager configurations and system-level setup files.

## Structure

### Managed User Configurations
- `.config/hypr/` - Main Hyprland configuration directory
  - `hyprland.lua` - Native Hyprland entry (requires Hyprland >= 0.57.2)
  - `lua/` - Shared settings, bindings, rules, environment and lifecycle
  - `defaults/` - Initial personal inputs; theme-bootstrap initializes `local/*.lua` once
  - `hypridle.conf` - Native idle-daemon grammar, separate from compositor Lua
  - `hyprlock.conf` - Native lock-screen grammar, separate from compositor Lua

### System Configurations
- `hyprlock.pam` - PAM authentication configuration for hyprlock (installed by system-config.sh)

## Setup Process

### 1. Package Installation
The managed desktop installs curated static payloads through the
`session-core` chezmoi manifest. Personal compositor overrides belong in
`~/.config/hypr/local/*.lua`; shared payloads are not personal settings.

### 2. System Configuration
System-level configurations (PAM) are installed via the system configuration script:

```bash
# This runs automatically if you have sudo privileges
sudo ./scripts/install/system-config.sh
```

### 3. Manual Setup (if needed)
If you need to manually set up the PAM configuration:

```bash
sudo cp packages/hyprland/hyprlock.pam /etc/pam.d/hyprlock
sudo chmod 644 /etc/pam.d/hyprlock
```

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

## Troubleshooting

### Common Issues

1. **Hyprlock password rejection**:
   - Ensure PAM configuration is installed: `ls /etc/pam.d/hyprlock`
   - Check PAM configuration: `cat /etc/pam.d/hyprlock`
   - Inspect the single idle owner: `systemctl --user status hypridle.service`

2. **Hypridle not starting**:
   - Check configuration: `cat ~/.config/hypr/hypridle.conf`
   - Verify hypridle is installed: `which hypridle`
   - Check logs: `journalctl --user -u hypridle.service`

3. **Sleep/suspend not working**:
   - Check systemd services: `systemctl status sleep.target suspend.target`
   - Verify logind configuration: `cat /etc/systemd/logind.conf`
   - Test manual suspend: `systemctl suspend`

4. **Notifications (Hokum) not working after reboot/update**:
   - Inspect the selected owner: `systemctl --user status dragon-hokum.service` and `journalctl --user -u dragon-hokum.service`.
   - Inspect aggregate state with `dragon-notifications status`. Request a configuration refresh with `dragon-notifications reload`; do not start a competing notification daemon.
   - Request the selected desktop-owner restart: `systemctl --user start dragon-desktop-restart.service`. Applying this source selection and quiescing incumbent owners requires a separately approved cutover.
   - To see what claims the name: `busctl --user list | grep -i notif`. An incumbent owner is a cutover blocker, not permission to kill or replace it.

5. **Quiet Orbit not appearing**:
   - Inspect `systemctl --user status dragon-quiet-orbit.service` and `journalctl --user -u dragon-quiet-orbit.service`.
   - In the active session, Super+O requests the bar to show or hide. Service status alone does not certify display or input readiness.

### Debug Tools

Run the debug script to diagnose issues:

```bash
./scripts/theme-manager/debug-hypridle
```

### Manual Testing

Test individual components:

```bash
# Test hyprlock manually
hyprlock

# Test hypridle configuration
hypridle -c ~/.config/hypr/hypridle.conf

# Test suspend manually
systemctl suspend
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

### Modifying PAM Configuration
Edit `/etc/pam.d/hyprlock` (requires sudo):

```bash
# Add additional authentication methods
auth    sufficient pam_fprintd.so  # Fingerprint
auth    required   pam_unix.so      # Password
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
