# FireDragon Touchpad Gestures - Quick Start Guide

The selected desktop direction uses Quiet Orbit and Hokum. Native gesture and
session behavior remains unqualified.

## Managed Configuration

The managed Hyprland Lua configuration declares native gestures. It does not install optional gesture plugins or generate a plugin loader.

### Native Hyprland Gestures

- **3-finger horizontal swipe** → Switch workspaces
- **4-finger swipe up** → Toggle maximized fullscreen
- **4-finger swipe down** → Toggle floating

### Optional Plugin Gestures

Edge swipes and pinch-to-overview require separately installed, compatible plugins. The legacy FireDragon setup script refuses execution; it cannot install Hyprgrass or create `load-gesture-plugins.sh`. See the [historical advanced gesture examples](./ADVANCED_GESTURES.md) for context, not managed setup instructions.

## Troubleshooting

### Verify Plugin Status

Check if plugins are loaded:

```bash
hyprctl plugin list
```

Seeing no Hyprgrass or Hyprexpo entry is expected on a managed install without separately installed plugins.

### Test Gestures Live

Watch gesture events in real-time:

```bash
sudo libinput debug-events
```

Then perform gestures and watch for:
- `GESTURE_SWIPE_BEGIN`
- `GESTURE_SWIPE_UPDATE`
- `GESTURE_PINCH_BEGIN`

## Files

- **Managed configuration**: `~/.config/hypr/lua/settings.lua`

## Quick Commands

```bash
# Reload Hyprland
hyprctl reload

# Check loaded plugins
hyprctl plugin list

# View gesture bindings
hyprctl binds | grep gesture

# Test gestures live
sudo libinput debug-events

# Check touchpad capabilities
libinput list-devices | grep -A 20 Touchpad

# Verify multi-touch support
libinput list-devices | grep -i "Size:"
```
