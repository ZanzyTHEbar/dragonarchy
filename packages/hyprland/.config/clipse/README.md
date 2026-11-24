# Clipse 1.2.1 Wayland inputs

The retained fast clipboard path is Super+V → Kitty `clipse-enhanced` →
`clipse-wrapper` → `clipse -enable-real-time`. After graphical environment
import, `dragon-desktop-session` requests `dragon-clipboard-session`.
The same owner handles wrapper startup, compatibility `launch-clipse.sh` and
explicit restart. Clipse 1.2.1 `-listen` detaches text and image `wl-paste --watch`
processes; instead, `clipse-text.service` and `clipse-image.service` own those
exact foreground watchers (`--type text` / `--type image/png`, `--watch clipse
--wl-store`). `wl-clip-persist.service` separately owns 0.5.0 regular-clipboard
persistence and retains the password-manager MIME exclusion. No service has
independent enablement or automatic restart. `-listen-shell` is not a Wayland
listener; `-p` prints clipboard content, and `-pause` stops monitoring. Neither
is a readiness/search API. Search mode opens the native TUI and explains `/`;
there is no invented positional query or automatic input injection.
Walker/Elephant remains the separate advanced path;
this change neither changes its release nor claims its integration is qualified.

The cooperative helper refuses unexpected unit fragments/drop-ins, legacy unit
names and unmanaged Clipse listeners/watchers or persistence processes. It never
kills/adopts them or touches unrelated wl-paste watchers. Existing owners require
separately approved quiescent cutover before startup/restart; no automatic cleanup
or history/config migration is performed. Runtime `config.json` must already be
a readable nonempty JSON object (fresh homes use the existing bootstrap below).
The helper only validates preferences, never creates/rewrites them or reads
history. Upstream alone owns history/image/log runtime writes when actually run.
Active/Type=exec is not clipboard readiness; native acceptance remains deferred.
The existing providers install Clipse under `/usr/local/bin`; persistence uses
Debian's `/usr/local/bin/wl-clip-persist` or Arch's `/usr/bin/wl-clip-persist`.
Missing or simultaneous persistence installs fail rather than selecting a fallback.

## Configuration and ownership

`config.json` is the **fresh-home default**, installed statically as
`~/.config/dragon/clipse.defaults.json`. Managed `theme-bootstrap` initializes
`~/.config/clipse/config.json` only if absent, using its existing preferences
transaction. Existing regular/symlink personal configuration is preserved, not
migrated or rewritten. Clipse may create its own config when run outside managed
bootstrap; that is not a second provisioning owner.

The default retains disk-backed `clipboard_history.json`, `maxHistory: 100`,
no duplicate entries and no timed deletion (`deleteAfter: 0`). Image rendering
uses upstream `imageDisplay.type: kitty`, matching the selected terminal; preview,
pinning, fuzzy filtering, mouse and multi-selection use Clipse's real APIs.
Enter chooses; Space previews; `/` filters; p pins; Tab filters pinned entries;
arrows/j/k navigate; s selects; Shift+arrows extends selection; d/Backspace removes;
q/Esc quits. Upstream's `S` clears selected entries, not all history.
Auto-paste remains disabled; no uinput permissions are granted.

The selected managed clear action uses the guarded Clipse provider's
`-dragon-clear` flow and requires confirmation. It does not clear Elephant's
independent history. Native behavior remains unqualified.

`custom_theme.json` is **generated runtime state**, excluded from static
reconciliation along with `config.json`, history, log and temporary image data.
The canonical `generate-clipse-themes` renders real 1.2.1 JSON fields from only
the selected Hyprland palette, with `useCustom: true`. Managed bootstrap/set/undo
publishes it through the existing snapshot/recovery engine. Old generations
without a Clipse output derive only that output from their retained palette;
their other assets are not rewritten. Live checkout `theme-set` uses the same
renderer. No listener/TUI is restarted by the renderer or provider. A fresh TUI
reads the theme; live recoloring of an already-open TUI is not claimed.

## Removed unsupported inputs

The old `clipse.toml` and generated `theme.toml` were never Clipse 1.2.1 APIs.
They are no longer supplied as supported configuration. Their fictional
`maxImageHeight`, `enablePersistence`, `fuzzySearch`, `lineWrap`, `lineNumbers`,
`highlightSelected`, `[features]`/syntax highlighting/icons/edit-before-paste,
filter-images/text shortcuts and TOML `[colors]/[ui]/[statusbar]` are not silently
translated into invented behavior. Persistence/filtering/previews/pinning and
selection are real upstream behavior configured above; arbitrary image-height,
syntax-editor and those extra bindings have no equivalent exposed by this release.
No existing home, old TOML, history or personal preferences are automatically
deleted or converted. The legacy setup helper is not a managed migration path.

Provider provenance, checksums, architecture gates and remaining desktop blockers
are documented in `infra/ansible/roles/packages/README.md`. Package/config presence
does not establish native clipboard, daemon activation or session qualification.
