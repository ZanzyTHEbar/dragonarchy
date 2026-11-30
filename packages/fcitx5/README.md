# fcitx5 Configuration

This package contains the configuration for fcitx5, a flexible input method framework.

## Features

- **US-International (AltGr) Layout**: Configured for QWERTY with AltGr support for European characters
- **Tray Integration**: Supports a keyboard indicator in a desktop tray
- **Minimal Setup**: Simple configuration without unnecessary input methods

## Keyboard Layout

The configuration uses `us-altgr-intl` which provides:

- Standard US QWERTY layout
- AltGr (Right Alt) + key combinations for special characters:
  - AltGr + e = é
  - AltGr + u = ú
  - AltGr + a = á
  - AltGr + c = ç
  - AltGr + 5 = €
  - And many more European characters

## Configuration Files

- **profile**: Defines the input method groups and default layout
- **config**: Main fcitx5 behavior settings
- **conf/classicui.conf**: UI appearance settings (tray icon, fonts, theme)

## Environment Variables

Managed Hyprland sets these input-method variables in `lua/environment.lua`:

```bash
QT_IM_MODULE=fcitx
XMODIFIERS=@im=fcitx
SDL_IM_MODULE=fcitx
GLFW_IM_MODULE=ibus
```

## Usage

### Tray Icon

When available, the keyboard icon in the Quiet Orbit tray can show:

- Current input method/layout
- Click to access fcitx5 menu
- Right-click for configuration options

### Adding More Input Methods

To add additional input methods (e.g., for CJK languages):

1. Install the required fcitx5 input method packages:

   ```bash
   # For Chinese (Simplified)
   paru -S fcitx5-chinese-addons
   
   # For Japanese
   paru -S fcitx5-mozc
   
   # For Korean
   paru -S fcitx5-hangul
   ```

2. Open fcitx5 configuration:

   ```bash
   fcitx5-configtool
   ```

3. Add your desired input methods in the GUI

### Switching Input Methods

By default, fcitx5 uses:

- No trigger key (always active for AltGr support)
- Add trigger keys in `config` if needed:

  ```bash
  TriggerKeys=Control+Space
  ```

## Customization

### Change Tray Icon Appearance

Edit `conf/classicui.conf`:

- `ShowLayoutNameInIcon`: Show layout code in tray (e.g., "us")
- `PreferTextIcon`: Use text instead of icon
- `TrayLabel`: Custom label for tray icon

### Change Font

Edit the `Font` entries in `conf/classicui.conf` to use your preferred font.

## Troubleshooting

### Input method not working in some apps

Make sure the environment variables are set. Restart Hyprland after changes.

### Can't type special characters

Verify that:

1. The profile is set to `us-altgr-intl`
2. fcitx5 is running: `ps aux | grep fcitx5`
3. If the worker is missing or stopped, inspect the managed session rather
   than launching a second Fcitx5 process.

### Tray icon not showing

Check:

1. `EnableTray=True` in `config`
2. The selected Quiet Orbit tray and fcitx5 service are available
3. Check whether the compositor-owned worker is running.

## Integration with Hyprland

Managed Hyprland starts Fcitx5 through `dragon-desktop-session` and its
compositor-bound applet worker. The old `autostart.conf` and fixed
`dragon-fcitx5.service` were removed from source; don't recreate them.
