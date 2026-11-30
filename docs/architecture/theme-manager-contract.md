# Managed desktop theme ownership

This contract describes the current source wiring, not native acceptance or a
promise of atomic desktop-wide rollback. The remaining parity and recovery
gaps are tracked in [managed-lifecycle.md](managed-lifecycle.md), especially
rows 6, 7, 8 and 12.

## Inputs and owners

For selected Hyprland hosts, `infra/chezmoi/lib/host_selection.py` selects
`session-core`, `session-shell` and `session-notifications-hokum`. The manifests
deliver static inputs, defaults and helpers; they do not continually apply
mutable runtime state. In particular `session-core.manifest` delivers
`packages/themes/.config/themes` as `~/.config/dragon/theme-inputs`, the theme
engine and its explicitly listed renderers. Personal themes under
`~/.config/themes` remain separate inputs. Plain names prefer personal themes;
qualified `shipped:` and `personal:` names identify their source.

`packages/theme-runtime/.local/bin/theme-bootstrap` is the publication owner.
It prepares a snapshot from a validated palette and selected assets, invokes
the installed Kitty, GTK, btop, Clipse, Walker and Pleamar renderers, and
publishes runtime outputs. The Walker renderer also requires the selected
release's structural CSS (`WALKER_BASE`, normally
`/usr/local/share/dragon-launcher/walker-2.17.2.css`).
`scripts/theme-manager/lib/live.py` implements live selection, preview, undo,
background and catalog actions through that engine; it is not a second theme
publisher.

| Concern | Runtime path under `${XDG_CONFIG_HOME:-~/.config}` | Owner and scope |
| --- | --- | --- |
| Selection and recovery | `current/theme`, `current/.theme-snapshots/`, `current/.published-palette` | Theme engine; retains generations and recovery records |
| Native Hyprland palette | `hypr/colors-theme.lua` | Theme engine; old Hyprlang inputs block publication and are preserved |
| Applications | `kitty/colors.conf`, `gtk-3.0/gtk.css`, `gtk-4.0/gtk.css`, `btop/themes/current.theme`, `clipse/custom_theme.json`, `walker/themes/current/style.css` | Theme engine; Clipse's `theme.toml` is not the published JSON theme |
| Quiet Orbit | `quiet-orbit/palette.plm` | Theme engine generates Pleamar palette; the static Orbit scene imports it |
| Hokum | `current/.dragon-hokum-theme.kdl` and `.dragon-hokum-theme.owner` | Theme engine generates a palette and cooperative ownership receipt; `hokum-prepare` seeds an absent native config only after checking them |
| Optional live settings | GTK `settings.ini`, `zsh/autosuggest-theme.zsh`, `wlogout/wlogout.css` | Explicit live selection derives settings; absent wlogout asset preserves the existing file |
| Preferences and background | `theme-manager/wallpaper.conf`, `current/background`, GTK `settings.base.ini`, `kitty/font.conf` and other preferences | The engine seeds designated defaults only when absent; `font-menu` changes the personal Kitty family, and live commands manage background selection and state |
| SDDM | System theme payload and selection | Ansible `roles/sddm`; not a desktop theme-runtime writer |

Interactive history and background records are under
`${XDG_STATE_HOME:-~/.local/state}/dragon/theme-manager`. The manifests exclude
the generated and personal paths identified in `session-core.manifest`,
`session-shell.manifest` and `session-notifications-hokum.manifest`; consult
those files for the exact current exclusions. Exclusion protects incumbent
state from static reconciliation; it does not prove that a live runtime writer
will preserve every existing output.

Kitty is the only managed desktop terminal. Neither theme bootstrap nor
`font-menu` writes Alacritty preferences. Existing Alacritty configurations
can still import `current/theme/alacritty.toml`; the shipped palette files
remain available for that compatibility, not as managed terminal settings.
The separate Omalauncher phone profile also consumes the Gruvbox palette in
that format; see [mobile ownership](../mobile/architecture.md).

Hokum is the selected notification server and Quiet Orbit is the selected
desktop surface. There is no SwayNC or Waybar fallback. Their excluded
incumbent configuration and retained repository assets are preserved, not
managed as current theme outputs or automatically deleted. In particular the
retired SwayNC stylesheet renderer is not an installed renderer. The existing
Hokum `config.kdl`, personal tokens, and personal theme choice are not
rewritten; an existing configuration does not necessarily select Dragon's
generated palette.

## Publication and recovery limits

Theme operations use a cooperative operation lock, and publication uses a
separate cooperative lock. The engine stages destination-local files and
records prior state for rollback; ordinary errors attempt to restore prior
outputs, while conflicts or incomplete cleanup retain recovery records and
block later publication for inspection. Those locks do not coordinate
arbitrary external writers. Individual replacements and the whole collection
of outputs are **not a crash-atomic transaction**. Wallpaper selection and
external session effects are not a whole-session rollback.

Live effects run after the publication lock is released, while the operation
lock remains held. Failure is reported after publication; it does not undo an
already visible session effect. `--no-gui` skips those effects. Reloading
Hokum, Hyprland, Kitty, btop, Walker or Orbit does not prove that a session is
ready.

There is an unresolved Hokum recovery gap: an existing personal configuration
can reference the generated theme through paths, aliases or inheritance that
the preparation helper does not parse, and Hokum's watcher can observe an
intermediate publication or rollback. The shared lock and recovery gate apply
to initial config seeding, not all daemon reads. A cold start after interrupted
publication has no established safe prior in-memory theme. See the desktop
checkpoint in the lifecycle ledger before changing activation or claiming
recovery. No fallback, automatic recovery, or native qualification is implied.
