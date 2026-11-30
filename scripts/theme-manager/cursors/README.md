# Cursor controls

The managed `hyprland_session` package group declares the official Bibata
2.0.7 Xcursor archive on Arch and Debian-family desktops. Ansible owns its
system assets; the desktop picker never installs packages or AUR helpers.
An existing different system owner requires explicit reconciliation before
installation. Personal icons and user symlinks are not adopted or replaced.

Bibata provides Modern (rounded) and Original (sharp) styles, each in
Classic (black), Ice (white) and Amber (yellow-orange), plus the official
`-Right` variants. The session default is `Bibata-Modern-Ice`, size 22.

After managed desktop initialization, use the installed controls:

```sh
dragon-cli cursors
dragon-cli cursors list
dragon-cli cursors set Bibata-Modern-Ice 22
dragon-cli cursors import /absolute/path/to/My-Cursors
dragon-cli cursors remove My-Cursors
```

Selection requires an `index.theme` and a `left_ptr` asset that the native
Xcursor parser can load. It saves personal native Lua and GTK cursor
preferences and requests `hyprctl setcursor` when a Hyprland session is
present. Theme changes preserve the cursor preference. Publication is atomic
per file, not a whole-session transaction; failures report partial completion.

The picker writes only its exact declared `hypr/local/cursor.lua` format or
the known empty initialization template. Custom Lua and redirected personal
files are refused, not overwritten. To opt in, first preserve custom code
in the appropriate personal input, then explicitly replace `local/cursor.lua`
with `defaults/cursor.lua`. Managed initialization preserves existing inputs.

Import creates a recorded link to an existing local cursor directory in the
personal icons directory; it doesn't copy or download assets. Keep the source
directory available. Remove unlinks only an unchanged recorded import after
another cursor has been selected. It never deletes source assets, existing
personal themes, unknown symlinks, or Ansible-owned system themes.
