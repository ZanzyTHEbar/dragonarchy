# FireDragon - Limine Reference

## Bootloader: Limine

FireDragon uses **Limine**. The managed Ansible `asus_laptop` role declares the ASUS ACPI kernel parameters.

## First Time Setup

Follow the [managed FireDragon installation instructions](../README.md#installation). The legacy paths and fallback examples below are reference material, not a managed boot repair procedure.

## Post-Setup Steps

### 1. Reboot
```bash
sudo reboot
```

### 2. Verify ACPI Parameters Applied

After reboot, check if Asus ACPI fixes are active:
```bash
cat /proc/cmdline | grep acpi_osi
```

You should see:
```
acpi_osi=! acpi_osi="Windows 2020" acpi_backlight=native
```

### 3. Verify Limine Configuration (Optional)

Check that the parameters were added to Limine:
```bash
# Check main Limine config
cat /boot/limine.conf | grep CMDLINE

# OR if Limine is in subdirectory
cat /boot/limine/limine.conf | grep CMDLINE
```

### 4. Test Keyboard Backlight

```bash
kbd-backlight toggle    # Turn on/off
kbd-backlight up        # Increase brightness
kbd-backlight down      # Decrease brightness
```

### 5. Check WiFi Status

```bash
# List network interfaces
ip link show

# If WiFi (wlan0 or wlpXsX) is present - you're good!
# If not:
rfkill list
lspci -nn | grep -i network
journalctl -b | grep -iE "iwlwifi|ath|mt76|wifi" | tail -50
```

### 6. Test Touchpad Gestures

Try these multi-touch gestures:
- **3-finger swipe left/right**: Switch workspace
- **3-finger swipe up**: Toggle fullscreen
- **3-finger swipe down**: Minimize window
- **4-finger swipe left/right**: Move window to workspace

## Limine Configuration Location

Legacy Limine configuration could be found at either:
- `/boot/limine.conf` (most common)
- `/boot/limine/limine.conf` (alternative location)

Check the running kernel command line after a managed change and reboot; do not infer that a file edit reached the running kernel.

### What the shared append helper can edit

The managed hardware roles use `scripts/lib/bootloader.sh`. Its Limine append
path uses Python 3 and requires exactly one local `limine.conf` or `limine.cfg`
under `/boot` or `/boot/limine`. It does not select an EFI partition, identify
which file the firmware actually uses, or detect a checksum enrolled in the
bootloader. This boundary does not cover the old dedupe path.

- [Modern `.conf` syntax](https://github.com/limine-bootloader/limine/blob/v10.x/CONFIG.md):
  `/Entry` and `//Child` with `protocol: linux` and one `cmdline:` (or
  `kernel_cmdline:`) in each Linux entry. Option names are case-insensitive.
- [Legacy `.cfg` syntax](https://github.com/limine-bootloader/limine/blob/v5.x-branch/CONFIG.md):
  `:Entry` and `::Child` with `PROTOCOL=linux` and one unwrapped `CMDLINE=`
  (or `KERNEL_CMDLINE=`) in each Linux entry.

The helper preserves existing command-line bytes and appends only missing
parameters. It accepts flags and `key=value` tokens, with double quotes around
individual values containing spaces. The inventory's ASUS input uses single
quotes; only newly added values are rendered with Linux double quotes. The
ordered `acpi_osi=!` then `acpi_osi="Windows 2020"` pair must already be a
matching prefix or be absent. Conflicting selected values, duplicate command
lines in an entry, macros, inline comments on a Linux command line,
backslashes in its tokens, whole-command quotes and `--` require review rather
than an automatic edit. Known non-Linux entries are not edited.

A fresh no-op creates no backup or staging file. Before replacing a config,
the helper flushes a unique adjacent backup and records the selected path,
file identities and before/after content hashes in
`/boot/.dragonarchy-limine-rebuild-pending`. Do not run it alongside a config
generator or another writer.

A failed or unavailable initramfs rebuild leaves the receipt and config in
place and fails the managed step. Rerunning the append and rebuild steps
retries the rebuild only if the same local config still matches the recorded
published file exactly and the request does not need another edit. A verified
unchanged original means publication did not occur and the append can proceed
normally. A successful rebuild clears the receipt; the same request then
does nothing. A missing or different config, changed file identity, or invalid
receipt requires review. Preserve the config, backups and receipt; the helper
will not restore or adopt a file. Do not treat an unresolved rebuild as ready
to reboot. File identity may not survive a remount or reboot on some
filesystems; automatic retry is not promised across either.

This helper does not qualify native boot, generated or checksum-enrolled
configurations, or Plymouth activation.

## Difference from GRUB

Limine reads its configuration directly at boot; editing this file does not
require regenerating bootloader configuration as GRUB does. That is separate
from rebuilding the initramfs when the managed role requires it.

## Troubleshooting

### ACPI Errors Still Appearing

If you still see ACPI errors in `dmesg`:

1. **Verify parameters are in cmdline**:
   ```bash
   cat /proc/cmdline
   ```

2. **Check Limine config**:
   ```bash
   cat /boot/limine.conf | grep CMDLINE
   ```

3. **Manual edit if needed**:
   ```bash
   sudo vim /boot/limine.conf
   # Find the CMDLINE line for your kernel
   # Add: acpi_osi=! acpi_osi="Windows 2020" acpi_backlight=native
   # Save and reboot
   ```

### Keyboard Backlight Not Working

```bash
# Check if driver loaded
lsmod | grep asus

# Check device exists
ls /sys/class/leds/asus::kbd_backlight/

# Reload udev rules
sudo udevadm control --reload-rules
sudo udevadm trigger
```

### WiFi Not Working

FireDragon is configured for Intel AX210-class devices (in-kernel `iwlwifi` + `btusb`).
If WiFi is missing, check `rfkill`, confirm `linux-firmware` is installed, and inspect the logs shown above.

## Quick Commands

```bash
# System Info
battery          # Battery status
temp             # Temperatures
gpuinfo          # GPU info

# Power Management
powersave        # Battery mode
powerperf        # Performance mode

# Asus Specific
kbd-backlight up|down|toggle    # Keyboard backlight

# Gestures
libinput list-devices           # List input devices
libinput debug-events          # Watch gestures live

# WiFi
nmcli device wifi list         # List networks
ip link show                   # Check interfaces
```

## File Locations

### Limine Configuration
- `/boot/limine.conf` or `/boot/limine/limine.conf`
- Append backup created next to the edited file, for example `/boot/limine.conf.backup.<unique-suffix>`

### Asus Configuration
- `/etc/modprobe.d/asus-vivobook.conf`
- `/etc/modules-load.d/asus.conf`
- `/etc/udev/rules.d/90-asus-kbd-backlight.rules`
- `~/.local/bin/kbd-backlight`

### Hyprland Configuration
- `~/.config/hypr/config/host-config.conf` (laptop-specific)
- `~/.config/hypr/config/gestures.conf` (touchpad gestures)

## For Other Bootloaders

Historical bootloader paths from the legacy setup:

### systemd-boot
- Config: `/boot/loader/entries/*.conf`
- Parameters added to `options` line
- No rebuild needed

### GRUB (if detected)
- Config: `/etc/default/grub.d/asus-vivobook.cfg`
- **Requires**: `sudo grub-mkconfig -o /boot/grub/grub.cfg` after setup
- Then reboot

## Additional Documentation

- [Full Setup Guide](../README.md)
- [Asus VivoBook Features](./ASUS_VIVOBOOK_FEATURES.md)
- [Gesture Guide](./GESTURES_QUICKSTART.md)
- [Suspend/Resume Fix](./SUSPEND_RESUME_COMPLETE_FIX.md)
