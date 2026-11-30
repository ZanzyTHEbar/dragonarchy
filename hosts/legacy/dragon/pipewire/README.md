# Dragon Host - Audio Configuration

This directory contains **host-specific** audio configurations for the dragon workstation.

## Hardware

- **Audio Interface**: Audient iD22 (14-channel professional interface)
- **Connection**: USB
- **Purpose**: Desktop audio + professional audio work

## Configuration Files

### `20-stereo-audient.conf`
Creates a stereo proxy sink for simplified desktop audio routing:
- **Virtual Sink**: `audient-stereo-proxy`
- **Target**: Audient iD22 Front-Left/Front-Right channels
- **Purpose**: Simplifies audio routing for games, browsers, desktop apps

### `90-audient-defaults.conf`
Sets default audio devices:
- **Default Sink**: `audient-stereo-proxy`
- **Default Source**: Audient iD22 microphone input

## Installation

These payloads are archived. Neither installer deploys them. For a different
host, review the device names before adapting the files.

## Why Host-Specific?

The Audient iD22 is:
- ✅ Permanently installed on dragon workstation
- ❌ NOT available on other hosts (firedragon laptop, etc.)

Making this host-specific ensures:
- Other hosts don't try to route to non-existent hardware
- Laptop can use built-in audio or different interfaces
- Each host has appropriate audio configuration

## Usage on Other Hosts

If you want to use the Audient iD22 on another host (e.g., firedragon laptop when docked):

### Manual Temporary Setup
```bash
# Copy configs when iD22 is connected
cp ~/dotfiles/hosts/legacy/dragon/pipewire/*.conf ~/.config/pipewire/pipewire.conf.d/
systemctl --user restart pipewire
```

## Adapting for Different Interfaces

To use a different audio interface on this host:

1. **Find device name**:
   ```bash
   pactl list sinks short
   ```

2. **Edit `20-stereo-audient.conf`**:
   - Update `node.target` to your device
   - Rename file to match (e.g., `20-stereo-focusrite.conf`)

3. **Edit `90-audient-defaults.conf`**:
   - Update sink/source names

4. Apply the reviewed files through that host's user configuration owner.

## Technical Details

### Stereo Proxy Architecture
```
Applications → audient-stereo-proxy → Loopback Module → iD22 FL/FR → Speakers
```

### Benefits
- Desktop apps see simple stereo output
- Prevents 14-channel confusion
- Gaming "just works" without per-game audio config
- Professional tools can still access all 14 channels directly

## Related Documentation

- **Main Audio Guide**: [Audio Configuration Guide](../../../../docs/AUDIO_CONFIGURATION.md)
