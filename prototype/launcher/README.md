# Walker / Elephant release-specific source candidate

**Unselected and incomplete. Do not install or use as a cutover profile.** These
files are configuration inputs for investigating Walker 2.17.2 and Elephant
2.22.1, not a version pin, package provider, service, activation plan, or
readiness claim. Nothing in this directory is included in the managed manifests.
The current launcher config, selected theme, history, and live session are not
changed. The candidate ignores a retired Copilot plugin named `copilot.so`;
other filenames need explicit handling at the provider boundary below.

## Release contracts

- Walker [v2.17.2 config and merge implementation](https://github.com/abenz1267/walker/blob/a515085fd39fae80acc086c8fbfd9b7771a9a11d/src/config.rs),
  [defaults](https://github.com/abenz1267/walker/blob/a515085fd39fae80acc086c8fbfd9b7771a9a11d/resources/config.toml),
  [provider setup](https://github.com/abenz1267/walker/blob/a515085fd39fae80acc086c8fbfd9b7771a9a11d/src/providers/mod.rs),
  [key handling](https://github.com/abenz1267/walker/blob/a515085fd39fae80acc086c8fbfd9b7771a9a11d/src/ui/window.rs), and
  [theme loading](https://github.com/abenz1267/walker/blob/a515085fd39fae80acc086c8fbfd9b7771a9a11d/src/theme/mod.rs).
- Elephant [v2.22.1 configuration](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/pkg/common/config.go),
  [launch prefix](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/pkg/common/runprefix.go),
  [menu dispatch](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/internal/providers/menus/setup.go), and
  [windows provider](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/internal/providers/windows/setup.go).

These sources establish configuration shapes and intended code paths, not a
proven compatible distribution of the two binaries and their Go plugins.

## Candidate behavior

- `walker/config.toml` maps the retained default/empty providers, 12 existing
  prefixes, 74 action declarations, result limit, delimiter, click/focus, theme,
  resume, and recognized keybind intent to the release's supported keys. It
  does not specify `installed_providers`: Walker therefore discovers actual
  installed providers via `elephant listproviders`. This avoids falsely
  declaring absent plugins installed, but it also means every required provider
  and menu still needs a fail-closed package/activation contract.
- The existing `$` prefix remains `windows`, matching Elephant's `Name` and
  `focus` action; discovery and the explicit focus binding do not prove that
  the required compositor protocol or window focusing works. Walker itself warns
  that `force_keyboard_focus = true` can prevent focusing a window.
- The candidate assigns `alt j`, `alt k`, `alt l`, `alt semicolon`, `alt a`,
  `alt s`, `alt d`, and `alt f` to the release's indexed quick activation, in
  the legacy `jkl;asdf` order. The release's `show_actions` default (`alt j`)
  would collide, so it moves to `ctrl shift a`. The release's default `F1`–`F4`
  quick shortcuts are replaced: this release's indexed list cannot assign a
  second key to the same index. This expresses direct result shortcuts; whether
  holding Alt reveals legacy-style labels and whether the bindings interact
  correctly with every provider still require a real session. The actual release
  config merge and GDK key-name checks are recorded in
  `/tmp/opencode/walker-quick.2isefCQl/result.md`.
- Menu entries use the existing Elephant menu files, not copies in this
  prototype. Their actions keep their existing shortcuts. `from_clipboard` is
  additionally exposed as `ctrl shift v` for the install-URL entry. This is a
  candidate shortcut; interactive behavior and clipboard availability are not
  verified. As in the existing live menu, the action installs a theme and must
  not be invoked in an offline validation fixture.
- `menus:dragon`'s ordinary actions use Return rather than Shift-Return. The
  theme, gallery and background default actions are explicitly marked default
  so Walker's mouse activation can select a default when multiple actions are
  advertised. Submenus advertise `menus:open`; regular actions advertise
  `menus:default`. Provider actions are handled before global keybinds by this
  Walker release, so collisions such as gallery revert / resume (`ctrl r`) are
  contextual and need real keyboard validation.
- `elephant/elephant.toml` uses the release's global `launch_prefix` to express
  the existing `uwsm app --` intent and ignores the retired `copilot.so` plugin.
  The existing obsolete `runprefix` provider files are not part of this
  candidate. Actual launch behavior, terminal commands, and provider ABI remain
  unverified.
- The three shipped Walker bookmarks are represented separately in
  `elephant/menus/dragon_bookmarks.toml`, searchable with the candidate `b:`
  prefix or the provider list. The existing `%` prefix still uses Elephant's
  personal `bookmarks` provider. No bookmark CSV is initialized, read, merged,
  or overwritten by this candidate. This is a separate list, not a merged `%`
  view; its behavior and provider discovery require interactive qualification.
- `elephant/websearch.toml` carries the four legacy search engines and exact
  URL templates. In the researched release, `engines_as_actions = false`
  lists engines when querying that provider; only the marked default is used
  in mixed-provider searches. This is a candidate **defaults file**, not a safe
  replacement for existing user configuration. Preserve additional user engines,
  preferences and order through a reviewed migration before any deployment.

## Explicit gaps before admission

### Activation socket boundary

In the official [Walker v2.17.2 `src/main.rs`](https://github.com/abenz1267/walker/blob/a515085fd39fae80acc086c8fbfd9b7771a9a11d/src/main.rs#L872-L920),
the listener appends `walker/walker.sock` to `XDG_RUNTIME_DIR` when that
environment variable is valid Unicode, or to `std::env::temp_dir()` otherwise.
An empty variable is still accepted and yields a relative path. Startup creates
the `walker` directory if missing, removes the socket path without checking the
result, binds a nonblocking listener and panics on create/bind failure. This is
release source evidence, not a guarantee about installed binaries or ownership.

On each accepted connection, Walker drops the stream without reading request
bytes or sending a response, resets some state and calls `activate`. Connection
success is not an acknowledgment that the window was displayed; an error after
acceptance cannot establish that activation did not happen. `close_when_open`
can make a second activation close an already visible launcher. Do not add an
`nc ... || walker` retry. The release's ordinary CLI uses GApplication command
line activation and resets additional state; it is not proven equivalent to the
socket path or a safe fallback. The existing Super+Space binding instead uses
`/run/user/$UID/walker/walker.sock` and assumes that path agrees with the
session's runtime directory. It remains unchanged.

The official lightweight tag resolves to commit
`a515085fd39fae80acc086c8fbfd9b7771a9a11d`; fetched source bytes match the
reported Git tree blob. GitHub reports the commit signature as valid, but that
is not an independently verified signature or a selected fleet pin. Exact
source, commands and limits: `/mnt/common/walker-source.p9VsBmnk/result.md`.
Actual connection/activation, no-service behavior, session environment,
failures and visual focus still require a separately approved real private
service/session boundary. No fetched source was executed.

### Release assets, discovery and singleton boundary

On 2026-10-29 the official GitHub release metadata for
[Walker v2.17.2](https://api.github.com/repos/abenz1267/walker/releases/tags/v2.17.2)
listed one x86_64 Linux GNU archive (SHA-256 reported by GitHub:
`57e68d1f9f14782f1ae0f1c704509749a545a92531b8788b76b16bc29fcc5c19`).
[Elephant v2.22.1](https://api.github.com/repos/abenz1267/elephant/releases/tags/v2.22.1)
listed separate Linux amd64 backend and provider archives, including clipboard
and menus. Its backend, clipboard and menus archive digests reported by GitHub
are respectively `53098cd67fbd0eb256d02594b06ef6817031ed93e93911126bea9904b33ad775`,
`775a7bca91493fffce27f33f65b91c0a92b96b51a3cb3fe0e99143ff0f18e099`, and
`1c0542ca22a3bf580f5d0e39d8b964622f58b45bb4aeb8b1feb9a319490f15a6`.
These are metadata for archives, not independently verified bytes, signatures,
installed binaries or an approved provider; both GitHub release records report
`immutable: false`. The assets inspected are amd64/x86_64 only, while the
target architectures and distribution releases remain unknown.

The exact release's [build workflow](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/.github/workflows/build.yml)
builds backend and separate `.so` archives in one amd64 job. Its configured Go
version is 1.24.8 while `go.mod` says 1.27.1; the effective release toolchain
and Go plugin ABI are not established from that configuration. The published
workflow packages members named with `-linux-amd64`; archive contents have not
been inspected. Source `makefile`s install the backend and plugins separately.
[Elephant's loader](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/internal/providers/load.go)
walks system library and config directories recursively, or only
`ELEPHANT_PROVIDER_DIR` when set (unless `ELEPHANT_DEV=true` overrides it),
follows symlinks, loads `.so` files and calls their `Available`. It checks
`ignored_providers` against the file basename without `.so`, not the plugin's
declared name: `copilot.so` is ignored, but a differently named Copilot plugin
is not guaranteed to be ignored. The release workflow's architecture-suffixed
names make basename handling material to any eventual installation plan. A
successful archive download or a matching version string
is not proof that required plugins load, have compatible shared dependencies,
or are available. Deduplication is by file basename, not a guarantee of one
unique provider name across differently named artifacts.

Walker runs `elephant listproviders` at startup when `installed_providers` is
omitted, and reads stdout without requiring a successful process exit
([Walker provider setup](https://github.com/abenz1267/walker/blob/a515085fd39fae80acc086c8fbfd9b7771a9a11d/src/providers/mod.rs)).
This is **not a side-effect-free readiness probe**: Elephant's
[`listproviders`](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/cmd/elephant/elephant.go)
loads plugins, and its loader calls `LoadMenus` even when provider setup is
disabled. [Menu loading](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/pkg/common/menucfg.go)
executes discovered Lua during loading; cached menus may also enumerate entries.
It can read config and personal state, and must not be run against the user's
session as an offline check.

The release's [server startup](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/cmd/elephant/elephant.go)
starts available provider setup before [its listener](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/internal/comm/comm.go)
unconditionally removes and binds `$XDG_RUNTIME_DIR/elephant/elephant.sock`
(or a temp-directory fallback). Its signal handler also removes that path.
There is no demonstrated singleton or ownership check: a second process can
start provider work and replace a live server's socket name, and an old process
can later remove the replacement's path. The repository's generated unit and
autostart restart remain competing lifecycle inputs, not a qualified managed
owner. Do not start a second server, delete a socket, or add a restart fallback
as a readiness check.

Clipboard is not just a provider name: [availability](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/internal/providers/clipboard/setup.go)
requires `wl-paste` and ImageMagick's `identify`; setup loads history and starts
watch/save workers, and the [watcher](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/internal/providers/clipboard/clipboard.go)
starts `wl-paste --watch`. This is separate from the retained Clipse listener;
their histories and privacy/retention must not be silently merged or discarded.
The next provider boundary is a single session owner that validates the exact
backend/plugin bundle, dependencies, menu trust, clipboard state policy and
environment **before** activation, with an ownership-safe duplicate/recovery
contract; then qualify real plugin loading and user-session behavior only under
separate approval. Release metadata, loader source and static config are not
proof of ABI, activation, clipboard privacy or fleet readiness. Exact evidence:
`/mnt/common/launcher-provider.45i68ZOC/result.md`.

The source-level session-owner design and the reason no executable wrapper can
meet the duplicate-instance requirement are in [session-lifecycle.md](session-lifecycle.md).
It is a blocked design, not an activation plan approved for deployment.

1. The legacy `[keys]`, `[list]`, `[search]`, `[activation_mode]`, `[events]`
   and `[builtins.*]` are not blindly copied: many are not fields in this
   Walker release. In particular Tab typeahead, Alt-only quick-label visibility,
   Shift-Backspace history removal, Emacs scrolling,
   and builtin AI/SSH/translation/custom commands are **not established** by
   this candidate. Retain or explicitly dispose of each outcome; do not infer
   retirement from a missing key. Bundled bookmark links are separate from
   personal bookmarks; the search-engine defaults still need a data-preserving
   merge with existing user settings before admission. The fallback
   `erase_history` action remains bound to `ctrl h` but is not proof of the old
   Shift-Backspace behavior.
2. `theme = "current"` expresses the existing selection, not a new owner.
   Walker v2.17.2 uses XML layout files and its built-in default layout when an
   override is absent; the legacy writers' `layout.toml` is not an XML layout.
   Shipped Walker styles parse as GTK4 CSS in a headless parser check, but their
   appearance and selectors against this release's XML remain unqualified.
   Managed offline Walker style preparation is deferred: its attempted writer
   blocked legacy-seeded selections and was removed. The engine does not own
   the current style or layout, nor create or convert an XML layout. Establish
   safe ownership and handling of referenced assets before retiring the legacy
   writers. Never make the static manifest own runtime `walker/themes/current/`.
3. Menus for theme selection, installation, preview and backgrounds still call
   the live checkout helper family; installed `theme-set`/`theme-undo` are
   offline-only and are not substitutes. The main menu's next-background and
   Walker-restart actions are PATH-dependent. Resolve helper and live-refresh
   ownership, service lifecycle, config reads and cutover/recovery together.
4. Validate actual releases, package and Go-plugin compatibility, all required
   providers and action semantics, `elephant listproviders`, clipboard and
   Windows on both desktop distributions. Validate keyboard, mouse, menu
   navigation, preview, selection and refresh in an authorized user session.
   No native package, host, desktop or Stow-seeded qualification has occurred.

## Source-level evidence

A private network-unshared probe compiled the **actual** Walker `src/config.rs`
and release default TOML with the exact upstream `Action`/`AfterAction` type
fragment and locked upstream dependency versions. It loaded this candidate and
checked the merged provider, action and keybind values. The probe stubs only
the UI error sink and omits GTK application code; it is not a Walker binary or
an interactive test. All 74 prior action declarations and 12 prefixes were
accounted for, with the intentional default-action changes above. A headless
GTK4 CSS provider parsed 18 shipped Walker styles without diagnostics; no
display or rendering was used. Exact commands, provenance, and an initial
linker-path correction are in `/tmp/opencode/walker-profile.qNuUbn37/result.md`.

The link/search candidates were additionally checked using the researched
Elephant release's Go TOML types and its koanf default/user merge with locked
dependency versions. A private network-unshared fixture checked the three link
commands against a fake opener and left separate personal bookmark/config files
unchanged. This did not run Elephant, import personal data, open a browser or
exercise web-search activation. See `/tmp/opencode/launcher-search.ID3BGoQq/result.md`.
