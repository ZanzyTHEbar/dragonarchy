# Historical pre-merge reference — not an active contract

This is the destination branch record at 3ad2bad before reconciliation. Later decisions and the current lifecycle ledger supersede its status, providers, examples and capability claims. NetBird was explicitly retired; this historical text does not authorize its operation. OpenFortiVPN was not retired by that decision. No native qualification is implied.

---

# Theme Manager Integration Contract

## Purpose

The theme manager is a legacy subsystem under `scripts/theme-manager/` that generates runtime color themes for multiple UI targets from static palettes.

This document defines the explicit ownership boundary between the theme-manager subsystem and the new Ansible + chezmoi control plane. Without this contract, the same paths could be modified by both the theme manager at runtime and chezmoi during apply, leading to non-deterministic user state and silent overwrites.

The contract establishes:

- which paths the theme manager may write to
- which paths are owned by chezmoi and must be treated as read-only
- how the theme manager gates its behavior against the active control-plane mode

## Ownership matrix

| Concern | Legacy Path | Canonical Owner | Notes |
|---------|-------------|-----------------|-------|
| Theme palettes and shipped application assets | `packages/themes/` → `~/.config/dragon/theme-inputs/` | chezmoi | Read-only inputs for runtime preparation, never generator output destinations |
| Wallpaper defaults | `packages/hyprland/.config/theme-manager/wallpaper.conf` → `~/.config/dragon/wallpaper.defaults.conf` | chezmoi | Bootstrap initializes mutable `theme-manager/wallpaper.conf` only when absent |
| btop defaults | `packages/hyprland/.config/btop/btop.conf` → `~/.config/dragon/btop.defaults.conf` | chezmoi | Engine initializes mutable `btop/btop.conf` only when absent; never continuously applies user preferences |
| GTK3/4 base defaults | `packages/gtk-{3,4}.0/.config/gtk-{3,4}.0/settings.base.ini` → `~/.config/dragon/gtk-{3,4}.0.defaults.ini` | chezmoi | Engine initializes mutable `gtk-{3,4}.0/settings.base.ini` only when absent; dark-mode preferences remain runtime-owned |
| GTK3/4 CSS | `scripts/theme-manager/generate-gtk-themes` → `~/.config/gtk-3.0/gtk.css` | **Runtime** (theme-manager) | Generated from palette |
| Kitty colors | `scripts/theme-manager/generate-kitty-themes` → `~/.config/kitty/colors.conf` | **Runtime** (theme-manager) | Generated from palette |
| SwayNC structural base | `packages/hyprland/.config/swaync/style-base.css` → `~/.config/swaync/style-base.css` | chezmoi (`session-shell`) | Immutable renderer input, retained with new generations |
| SwayNC CSS | `scripts/theme-manager/generate-swaync-themes` / installed shared engine → `~/.config/swaync/style.css` | **Runtime** (theme-manager) | Complete regular stylesheet; excluded from chezmoi |
| Waybar colors | installed shared engine / checkout `theme-set` → `~/.config/waybar/colors-theme.css` | **Runtime** (theme-manager) | Regular watched import; static `waybar/style.css` remains chezmoi-owned |
| Clipse theme | `scripts/theme-manager/generate-clipse-themes` → `~/.config/clipse/theme.toml` | **Runtime** (theme-manager) | Already excluded from chezmoi |
| Walker current theme | checkout `theme-set` / `user-services.sh` → `~/.config/walker/themes/current/` | **Runtime** (theme-manager) | Legacy selected style and optional layout; entire current directory excluded from chezmoi manifests; managed preparation deferred |
| btop theme | `generate-btop-themes` / installed shared engine → `~/.config/btop/themes/current.theme` | **Runtime** (theme-manager) | Prepared regular file; explicitly excluded from chezmoi manifests |
| wlogout CSS | `scripts/theme-manager/wlogout-setup` → `~/.config/wlogout/wlogout.css` | **Runtime** (theme-manager) | Excluded from chezmoi manifests |
| Plymouth theme | `/usr/share/plymouth/themes/` | **Ansible** | System policy/activation; legacy refresh helpers are not managed bootstrap owners |
| SDDM theme | `/usr/share/sddm/themes/` | **Ansible** | System policy/activation; no user bootstrap writes |
| Wallpaper | `scripts/theme-manager/theme-bg-*` → `~/.config/hypr/config/wallpaper.conf` | **Runtime** (theme-manager) | User-selected |
| Hyprland colors | `scripts/theme-manager/theme-set` → `~/.config/hypr/colors-theme.conf` | **Runtime** (theme-manager) | Excluded from chezmoi manifests |
| Keyboard local | `scripts/install/setup/keyboard.sh` → `~/.config/hypr/config/keyboard.local.conf` | **Runtime** (theme-manager or user) | Excluded from chezmoi manifests |
| GTK settings | `scripts/theme-manager/generate-gtk-themes` → `~/.config/gtk-3.0/settings.ini` | **Runtime** (theme-manager) | Generated from palette |
| GTK4 settings | `scripts/theme-manager/generate-gtk-themes` → `~/.config/gtk-4.0/settings.ini` | **Runtime** (theme-manager) | Generated from palette |

## Runtime-owned path contract

1. Theme-manager may write to any path marked **Runtime** in the ownership matrix.
2. Theme-manager **MUST NOT** write to chezmoi-owned paths.
3. Theme-manager scripts **MUST** source `scripts/lib/control-plane-mode.sh` before writing to any path that might overlap with chezmoi-owned trees.
4. Runtime-owned paths **MUST** be explicitly excluded from chezmoi manifests and apply operations.
5. Validate prepared inputs before publication and preserve the previous usable selection on ordinary preparation errors. Do not claim that independently written paths or all application outputs are crash-atomic.

## Current installed live boundary (2026-11-09)

This section supersedes the historical offline-only/public-command and
checkout-menu descriptions below. Public `theme-set`/`theme-undo` and retained
Elephant actions now invoke explicit `theme-bootstrap live` commands. Offline
preparation remains `theme-bootstrap set`/`undo`; automatic bootstrap never
refreshes a session. Curated commands/libraries/defaults are installed through
`session-core.manifest` and the shared script allowlist, without checkout links.

One engine lock and publication/recovery transaction own selection, generated
consumer files and preview/history metadata. Live wallpaper/session effects
follow the commit: errors report committed state, not an atomic session rollback.
Personal GTK bases remain unchanged; live derived settings merge those bases
with generated overlays. Shipped/personal qualified IDs preserve collisions;
plain slugs prefer personal sources. Git metadata is excluded from generations.
Preview retains the original generation and absolute wallpaper path; legacy
preview markers require explicit resolution and are never deleted/migrated.

The installed wallpaper service owns one configured backend and refuses unknown
pre-existing processes at startup. Git install never replaces existing personal
directories; update only fast-forwards clean installer-marked sources; remove
refuses active/wallpaper references and retains files under `themes/.retired`.
Theme update is not control-plane `install --update`. See the package provider
README and lifecycle rows 6/7/12 for scope and qualification limits. No live
operation or native acceptance has run for this replacement.

## Historical managed offline preparation (Saga 1414 / 1415 / 1417 / 1418)

`session-core.manifest` installs curated themes (including shipped app assets/backgrounds), wallpaper defaults and the real executable `~/.local/bin/theme-bootstrap`. Only inventory `host_desktop_stack: hyprland` selects these inputs. Static inputs are read-only **to runtime consumers**, not writable renderer scratch space; no extra filesystem permission/security boundary is implied.

After successful user `chezmoi apply`, `install` (local) and `scripts/lib/remote-sync.py` (remote target) invoke the installed helper with the selected user's home/config destination. A bootstrap failure fails the apply command before its user-completion message. Dry-run/preview, system-only, headless and mobile paths do not execute it. The existing five-field target tuple and frozen inventory selection remain unchanged. The engine uses Python's standard library; installed canonical renderers use Bash and ordinary awk/sed/core utilities. No checkout, controller path, D-Bus or service commands are needed.

The guarantee is **after successful apply, before the next managed login/config read**: both compositor includes, Kitty colors, GTK3/4 CSS, btop's current theme, SwayNC's complete stylesheet and Waybar's colors import exist. There is no new session launcher, per-login hook, concurrent-login protection or deleted-state self-healing guarantee. No actual native home apply or compositor login has yet been qualified.

With no selection, bootstrap uses the legacy declared default `tokyo-night` only when its compositor, Kitty, GTK3/4, btop, SwayNC and Waybar output paths and publication-identity files are absent. An existing file, directory or symlink at one of those paths blocks automatic initial preparation; it is not adopted or overwritten. The selection's initial classification remains fixed throughout preparation; initial selection and output publication use exclusive links, so a competing creator cannot be overwritten at those publication operations. A destination-local symlink hard link and regular-file hard links must be supported. Existing symlink selections use their actual source palette, including external/custom themes with familiar basenames. Runtime snapshots end in the selected slug for existing basename consumers and record the source for repeat/update preparation. Invalid/dangling selections, unsupported assets/palettes and conflicting palette state fail rather than silently resetting a theme. Existing wallpaper/background selection, GTK settings and GUI preferences are not rewritten; only absent wallpaper, btop and GTK base preferences are initialized from static defaults. Unsupported selection directories must be explicitly reconciled, not removed automatically. Rollback checks the published inode, uid/gid, mode, mtime and regular-file bytes and reports paths changed by another writer rather than intentionally replacing them; it does not verify ACLs or extended attributes. These checks and later unlink/replace are not atomic: external writers are not coordinated, and ownership of outputs with an existing selection remains unproved. Chezmoi apply precedes bootstrap; a bootstrap failure does not roll back target files already applied.

Bootstrap and installed `theme-set [--no-gui] SLUG` / `theme-undo` share one engine and a persistent user-owned `current/.theme-bootstrap.lock` with Linux `flock` through publication, rollback and temporary cleanup. The lock does not coordinate interactive legacy helpers, chezmoi/static-input writers or concurrent logins. Runtime directory ancestors must not be symlinks or non-directories; overlapping source/runtime trees and non-regular/non-directory assets fail closed.

Under the acquired selection lock, overlap protection derives from **every** output/default destination parent, plus current selection/palette identity/snapshots and explicit-operation history parents. Sources equal to, containing or contained by those roots fail before destination-directory creation or renderer staging. This includes btop, Kitty and GTK, not only compositor/wallpaper paths; ordinary custom sources and installed `dragon/theme-inputs` remain supported. Bootstrap still neither consults nor creates interactive history. An invalid externally selected link is left as-is on failure, not reset to a guessed prior selection.

Content identity covers actual source paths/assets/modes/bytes, installed engine and renderer bytes, not timestamps or generated GTK preferences. Unchanged selection adds no generation/history churn. Snapshots retain original `input/` assets separately from rendered output and absolute source provenance; no pruning or database is introduced. A small published-palette digest distinguishes previously prepared regular output from conflicting manual palette state when an external selection is adopted.

The manifest installs the exact canonical `generate-kitty-themes`, `generate-gtk-themes`, `generate-btop-themes`, `generate-swaync-themes` and `lib/theme-utils.sh` under `~/.local/libexec/dragon/theme-manager/`. A shared manifest admission helper allows precisely these five script sources, not all of `scripts/`; the remote builder reuses that helper. Checked renderers receive explicit `THEMES_DIR` pointing only to a temporary selected-theme tree, plus an allowlisted environment of filesystem roots, command lookup and locale; shell startup hooks and GUI/session endpoints are not inherited. No renderer writes into installed inputs or the checkout. SwayNC additionally receives explicit `SWAYNC_BASE` pointing to the captured structural base; GTK generation needs no static settings base. Only CSS is published: generated per-theme settings are not applied, so no unverified `adw-gtk3` provider or GTK family is forced; existing settings/preferences remain untouched.

Before selection/history publication, the engine validates output files and destinations and prepares destination-local regular files for compositor colors, Kitty colors and GTK3/4 CSS. Pre-publication backups and a private recovery manifest are created before any publication. Ordinary publication errors restore previous published files/links and selection while holding the lock when their published identities can still be verified. If rollback detects a conflict or cannot inspect/restore a path, the engine retains the backup directories and prints the manifest path; it refuses future operations while any `.recovery-*` record exists. The gate scans the directory explicitly and propagates permission errors rather than treating an unreadable directory as empty. Inspect every destination before deciding how to recover: never blindly overwrite a newer outside change. The manifest maps each destination to its prior kind, backup path and recorded identities; restored entries may no longer have a backup file. Recovery is manual, not automatic. If backup or initial manifest creation fails before publication, original outputs are left untouched.

The atomically replaced manifest distinguishes `prepared` (publication may be incomplete), `rollback-incomplete`, `rolled-back`, `committed`, and their `rolled-back-cleanup`/`committed-cleanup` states. A committed status means publication completed; it must not be described as rolled back. Before deleting any recovery copy the engine records the cleanup state and creates a separate linked `.recovery-*.cleanup` status record. If cleanup fails, some staging directories or backups may already be gone; inspect the surviving status record and remaining paths. The linked record is removed only after the manifest directory, so a partial final cleanup still blocks retry. If a status update or status-link creation fails, no backup cleanup starts; if the committed marker itself fails, publication completed but the older record may still say `prepared`, so preserve every backup and inspect the reported error and destinations. Recovery files/directories are private, but forced termination or power loss can leave incomplete records or unrecorded pre-publication staging; file fsync and rename do not establish directory or cross-filesystem crash durability.

The engine temporarily adjusts its process umask for its own creation: owner access is allowed, group/other write bits are masked, and caller group/other read restrictions remain in effect. This keeps generated files and the newly created lock usable under masks such as `0400`; the caller's umask is restored on exit. Backups preserve prior regular-file bytes and mode, while recovery metadata records original identity; ownership, ACLs and extended attributes are not guaranteed restored. These measures are **not cross-file crash atomicity or an all-app transaction**, and rollback checks cannot atomically exclude uncooperative writers. Distinct theme snapshots remain for recovery. History stays at `$XDG_STATE_HOME/dragon/theme-manager`: `recent-themes` retains unique newest-first slugs capped at ten, `prev-theme` retains its slug format, and `previous-generation` records precise snapshot identity for undo, including custom same-basename themes. Undo toggles exact retained generations; bootstrap subsequently follows their actual source for updates. A pre-existing external selection must first be captured with `theme-bootstrap` before set/undo, rather than silently losing recoverable identity. Legacy slug-only history is not guessed into a custom source.

Automatic bootstrap never reads, validates, creates or rewrites interactive history paths, including on first preparation or changed source/renderer generations. Only explicit set/undo operations publish history alongside a meaningful selection change. A same-source set that refreshes changed inputs/renderers preserves the previous user selection/history; generation refresh is not a new user choice.

Palette validation intentionally supports only the reused canonical parser's subset: LF-separated declarations with ASCII variable names and **separate** `$name`, `=` and `rgba(HEX)` fields, separated by one or more ASCII spaces/tabs. Optional leading/trailing spaces/tabs, blank lines and `#` comments are supported; HEX is six or eight hexadecimal digits. Duplicate declarations and missing required compositor colors fail. Compact assignments such as `$background=rgba(...)` or `$background =rgba(...)`, Unicode field/leading whitespace and Unicode-only line separators are not normalized into accepted input. Original valid source bytes are retained. Unsupported declarations fail before staging/publication so pre-existing app assets cannot mask a renderer silently skipping an unreadable palette.

These installed commands perform **offline file preparation only**, including with `--no-gui`. They invoke no GSettings, signals, services, Walker, wallpaper or system-theme commands. No menu/live-refresh alias is installed. Existing checkout helpers remain until their remaining consumers are replaced: Walker's stylesheet preparation is deferred, Clipse's actual JSON consumer does not establish consumption of the TOML generator, and wlogout/wallpaper/menu/live retint are outside this bounded renderer closure. Running-application refresh and native effects remain unqualified.

### Walker selected-style preparation deferred (2026-10-29)

The attempted managed Walker publication was removed after independent review identified a legacy-seeded regression. The live checkout setter selects a checkout theme and links `walker/themes/current/style.css` to a named Walker style; that named style can legitimately differ from the checkout theme's `walker.css`. Treating the checkout theme as external while deriving its `walker.css` caused bootstrap to reject the existing style as a conflict. An isolated actual bundle/installed-engine fixture reproduced this failure. A matching basename or symlink alone does not prove exclusive ownership, and imports/URL assets still need a complete ownership plan. Guessing an adoption rule would risk user styles or break the live writer.

The installed engine therefore **does not read, validate, publish or remove** the Walker current style, layout, named styles or any previously created `current/.published-walker` digest. Runtime directory exclusion remains. Snapshot input assets may still include a theme's `walker.css`, but they do not establish Walker output ownership. The earlier `/tmp/opencode/theme-walker.1WRG9wlk/result.md` and `/tmp/opencode/walker-custom.HJEd36LM/result.md` are historical evidence for the withdrawn implementation, not current guarantees. The new fixture and exact checks are recorded in `/tmp/opencode/walker-legacy.OpsQ8Y86/result.md`.

Next, establish an explicit transition contract that distinguishes actual legacy-selected named assets from personal external themes without relying only on a basename, handles referenced assets, preserves changed styles and digest, and coordinates both writers. Prove clean-home, legacy-seeded, repeated convergence, recovery and native session behavior before enabling managed Walker output. No live helper or host was run by this follow-up.

### Quiet Orbit renderer prerequisite (unselected)

`scripts/theme-manager/render-quiet-orbit-palette` renders a validated regular staged palette to stdout using the adjacent shared `lib/theme-utils.sh`; the caller owns the stable input and all output publication. It emits the prototype's Pleamar library roles, using RGB and dropping palette alpha. It is not in a manifest or bootstrap transaction and creates no runtime import. A private fixture of the actual managed bootstrap output passed through this renderer and a source-built Pleamar parser, but this establishes only a parser boundary. Receipt `/tmp/opencode/theme-pleamar-1452.4lnLpfxF/result.md` records the scene snapshot, binary hash, isolation and checks.

Before admission, declare the actual selected host/runtime capability and scene/import owner. The existing engine must then conditionally install/hash the renderer, stage and validate its output, publish it with the same lock and rollback, exclude the runtime import from static ownership, and derive missing old-generation output only from retained palette bytes. Do not use the illustrative prototype palette as fallback. Confirm the peer-owned scene's final library interface and native reload/cutover behavior first; no current host is selected by this prerequisite.

### btop preparation and retained-generation compatibility (Saga 1417)

Parent actual-source review and independent read-only confirmation (`ses_e902b0e9effeEdf0IFIhX80yFq`, reviewer executed nothing) accepted this bounded repository/offline scope after resolving the source-overlap blocker; no remaining blocker within that confirmation. Parent posted acceptance and externally marked Saga 1417 **DONE**. Worker `ses_e9032867fffee1JtMbiTLIaK2U`, result receipt `/tmp/opencode/theme-1417-result.lQM6Yr/result.md`; all owned jobs finished. This is not native btop consumption proof: Saga 1405 remains **BLOCKED**, fleet rows remain open, and the historical unknown controller-history state/user leave-as-is disposition is not called recovered.

btop is already required by `core_cli` on apt/pacman; preparation is not gated on binary presence. The renderer requires explicit `THEMES_DIR`, validates the same strict palette grammar/required background, foreground, accent, comment and green colors, and writes only each staged `btop.theme`. Optional semantic colors fall back deterministically to accent. Roles/format follow shipped btop themes and installed share examples; no native parser/runtime consumption is claimed. Inherited staging `btop.theme` is removed before rendering, so a stale shipped asset cannot mask failure. Renderer bytes participate in content identity and the required regular/nonempty output participates in the existing publication/rollback.

Only static `dragon/btop.defaults.conf` is managed. The engine initializes absent `btop/btop.conf` from those bytes (`color_theme = "current"`) without serializing settings or overwriting an existing file; an existing preference selecting another theme remains the user's choice, not a retint claim. Both wallpaper and btop defaults are validated/prepared with outputs before publication and installed by exclusive links before changing selection. Initialization/publication failure rolls back defaults created by this invocation on ordinary exceptions; directories and an already retained unselected snapshot may remain. Existing preferences are never rewritten. This adjacent wallpaper-default ordering correction avoids initializing one consumer before other outputs are prepared. External preference writers and crash atomicity remain outside the lock/rollback guarantee.

GTK bases use that same defaults transaction: only the two curated `dragon/gtk-{3,4}.0.defaults.ini` inputs are continuously managed. Their current illustrative commented settings initialize absent `gtk-{3,4}.0/settings.base.ini` byte-for-byte; no GTK provider, theme family or active setting is selected. Existing regular bases and symlinks to regular files remain unchanged, including their dark-mode preference; dangling links, non-file leaves and redirected parents fail rather than being adopted. Exclusive creation cannot replace a competing leaf; ordinary publication failure uses the existing identity/bytes-checked rollback for newly initialized defaults. External writers and crash atomicity remain unqualified. `settings.ini` is neither initialized nor published by this engine, and CSS remains generated runtime output. Legacy `toggle-dark-mode` may edit the mutable bases and `theme-set` may read them; neither may write the static defaults. No old snapshot/input/history rewrite or new recovery mechanism is introduced.

Undo to a pre-extension retained generation missing btop renders **only** that output from its retained palette in temporary runtime staging, never today's source palette. Retained compositor/Kitty/GTK bytes, selection identity, provenance and historical snapshots/input remain untouched. The same fallback handles an otherwise unchanged generation missing btop without creating a new snapshot; repeated preparation does not churn generations/history. A real source/engine/renderer identity change still causes normal bootstrap refresh once, not a blanket regeneration during undo. No migration registry, snapshot mutation or GC is introduced. History/bootstrap exclusion and the prior leave-unchanged controller-history disposition remain unchanged.

Saga 1415 validation previously wrote controller history through inherited `XDG_STATE_HOME`; original contents remain unknown. The user's **leave unchanged** disposition preserves those files as-is, with no restoration/deletion or live recovery authorized. The corrected single acceptance flow uses a minimal allowlisted environment for every child (including inventory, tar and source sync), fixture-contained HOME/XDG config/state/cache/data/runtime/TMPDIR, trusted system PATH and UTF-8 locale, with containment checks before execution. This is environment/path isolation, **not OS sandboxing**. Correction checks found no further protected-history changes at their before/after boundaries; the original incident is not called recovered. Parent final-source review and independent read-only confirmation resolved the parser finding and accepted the bounded repository/offline Kitty/GTK selection+undo scope; parent marked Saga 1415 **DONE**. The independent reviewer performed no execution. Saga 1414 is **DONE**, native qualification 1405 remains **BLOCKED**, and broader desktop/fleet closure is not established.

### Complete SwayNC preparation (Saga 1418, accepted)

Parent production/scenario/result review and independent final-source confirmation (`ses_e8c67ad6bffeJz7tcPKbNr9dj5`, reviewer executed nothing) resolved the configured-base regression below with no other blocker within reviewed scope. Parent posted bounded repository/GTK4-parser acceptance and externally marked Saga 1418 **DONE**. Worker `ses_e8c76b3bcffeTcor5PSzKYh11M`, receipt `/tmp/opencode/theme-1418-result.LgTFDxzu/result.md`; all owned jobs finished. Finalization changes documentation/private receipt only, with no full-suite rerun. Native Saga 1405 remains blocked, fleet rows remain open, no live-effects proof is claimed, and historical unknown controller history/leave-as-is disposition is not recovered.

Read-only controller metadata identifies selected Arch `swaync` **0.12.6-1.1** (`pacman -Qi`) and ELF linkage to `libgtk-4.so.1` (`readelf -d`), not GTK3. Installed GTK4 is **4.24.1** and python-gobject **3.58.1-1**. A headless `Gtk.CssProvider` parsed a complete actual installed-engine stylesheet from a newly supplied palette with **zero parsing errors**, without initializing GTK or opening a display/session. This establishes that parser boundary only, not daemon consumption, other distribution versions, visual rendering, live reload or fleet qualification. No dependency/provider/version pin was added; GI is used only by private local acceptance, not required by the repository suite.

The existing structural base uses GTK named colors, preserving layout/opacity. Previously undefined borders now explicitly use `1px solid @noti-border-color`, the existing foreground-at-15%-opacity palette role. The canonical renderer validates palettes with the shared strict validator (also reused by btop), emits named colors and appends the explicit base. Its optional checkout default remains for direct checkout callers; installed and legacy selection callers pass their owned input explicitly. Missing/nonregular/empty base, invalid palette and failed output writes fail; inherited staging `swaync.css` is removed before checked generation. Legacy `theme-set` resolves its existing `$HOME/.config/swaync/style-base.css` (including legitimate Stow symlinks) and passes the resolved regular input as `SWAYNC_BASE`, then copies successful complete output instead of composing it again. Missing configured input reports failure and preserves prior SwayNC output, without checkout fallback; legacy HOME binding and later refresh behavior remain unchanged. Only its extracted SwayNC block was executed in private acceptance, never the whole live helper.

Base name, mode and bytes join source/engine/renderer content identity. New snapshots retain the exact regular `style-base.css` beside `input/`, provenance and rendered theme; this outside-input record distinguishes owned complete output from inherited shipped colors-only assets. Exact undo publishes retained output with its retained base, even after today's static base changes. For a missing output with a retained base, only SwayNC is re-rendered using that base. Older snapshots with no such record always receive a temporary SwayNC-only render from their retained palette and today's declared base, even if they contain an inherited `swaync.css`. No nonexistent historical structure is claimed recovered. Runtime `current/.swaync-base-source` records the base path and SHA-256 used; old snapshots, other rendered outputs, original identity and undo/history are unchanged. Normal bootstrap identity refresh still occurs on genuine current-input changes. No migration registry or snapshot mutation is introduced.

The same installed/archive acceptance flow covers complete publication, palette/structure, base-only identity changes, immutable inputs/preferences, no-op/history, actual renderer/base failure and retained undo including old colors-only assets. Private headless GTK acceptance additionally parses complete published output and checks standalone invalid-palette failure. Result/commands: `/tmp/opencode/theme-1418-result.LgTFDxzu/result.md`. Rows 6/7/12 remain partial; Saga 1405/native apply and next-login/live consumption remain blocked/deferred. Next: establish remaining selected-runtime live-refresh ownership before replacing checkout-bound consumers.

### Waybar stable color import (Saga 1433, repository scope accepted)

Parent accepted this bounded repository boundary and externally marked Saga 1433 **DONE** after actual-source/diff/receipt review and independent final read-only confirmation (`ses_e862251ddffed4KULof70mGz9X`, no reviewer execution). The Wayle ordering blocker below is resolved; no other blocker remained within reviewed scope. Worker `ses_e862c877dffeHGfCMppTZF5zk4`, accepted receipt `/tmp/opencode/theme-1433-result.rsbgQhRr/result.md`; all owned resources finished. Finalization changes documentation/private receipt only, not product/tests or a full-suite rerun. Focused Bats **12/12** passed; full **125** remains unrun for missing mikefarah yq v4. This acceptance does not qualify all live refresh, native apply/watcher/recolor or fleet parity; Saga 1405 remains blocked pending approval.

The shared engine publishes `waybar/colors-theme.css` through its existing output map, overlap guard, lock, destination-local regular-file preparation, ordinary rollback and exact-generation undo. Static `waybar/style.css` imports that stable name; neither selection path touches the static stylesheet. `session-core.manifest` excludes precisely the generated import. Source assets and engine bytes already participate in identity; no renderer, provider, refresh CLI or hook is added.

Present `waybar.css` assets retain exact bytes, including per-app colors and extra aliases (Tokyo Night foreground intentionally differs from its canonical palette). Supported assets are semicolon-terminated `@define-color NAME #RRGGBB` declarations with optional C comments, unique names and required `background`/`foreground`. Present nonregular, empty or unsupported assets fail before publication. Only absent assets receive the two named RGB colors from the validated canonical palette; stylesheet opacity remains structural policy. New palette-only snapshots retain the generated output separately from unchanged `input/`. Undo/unchanged old generations missing the asset derive only this publication from their retained palette, never today's external source; historical snapshots, identity, other outputs and bootstrap/history exclusion remain unchanged.

Checkout `theme-set` validates and privately stages the same runtime filename before the existing Wayle gate, publishing its destination-local regular replacement only after Wayle succeeds. Independent review found that earlier publication violated Wayle's fail-before-other-app-changes boundary; a real invalid-import fixture now confirms unchanged visible Waybar colors and absent selection/history, with owned staging cleaned on failure. Missing/unsupported Waybar assets still fail before Wayle effects. The exclusive stage file is mode 0600 under a unique 0700 directory; ordinary termination unwinds that staging process's context without altering caller shell traps. SIGKILL/crash cleanup is not guaranteed. A later publication error may leave Wayle already changed: no whole-legacy transaction or rollback is claimed. All destination ancestors must be real directories, not symlinks into Stow/source trees; directory symlinks are not unlinked or rewritten. Only the erroneous Waybar SIGUSR2 refresh dispatch is removed: configured SIGUSR2 still means **hide**, SIGUSR1 still means **show**, and other legacy refresh effects remain unchanged/unqualified. The two narrow CSS validators implement the same declaration contract, not one shared validator. Whole live-helper execution remains outside offline verification.

Read-only package metadata here reports Waybar `0.15.0-1`. Upstream [0.15.0 CssReloadHelper source](https://github.com/Alexays/Waybar/blob/0.15.0/src/util/css_reload_helper.cpp) recursively discovers imports, resolves symlinks when registering file monitors and invokes reload on `CHANGES_DONE_HINT`. This supports a stable regular import rather than a changing selection symlink, with the existing `reload_style_on_change: true`; it does **not** establish real daemon consumption or atomic-replacement event behavior on either fleet desktop. Private GTK **3.24.52** `CssProvider` parsed the complete static stylesheet plus actual engine-published import with zero errors, without GTK initialization/display. No GTK4 result is substituted for Waybar evidence. Native recolor/watcher qualification remains under blocked Saga 1405; installed live apply/menu independence, remaining effects and provider closure are still open.

## Existing live menu boundary (Saga 1416)

`dragon_theme.lua` and `dragon_theme_gallery.lua` remain **checkout-owned live menus**, enumerating `$DOTFILES_ROOT/packages/themes/.config/themes` (default `$HOME/dotfiles`). Their top-level and entry actions explicitly invoke shell-quoted paths under that same checkout's `scripts/theme-manager/`, including set/apply/undo/preview/revert and adjacent install/remove/update/favorite/next-background helpers. Missing helpers fail directly; there is no PATH fallback to installed offline `~/.local/bin/theme-set` or `theme-undo`. This preserves live behavior rather than silently changing menus to offline preparation. Discovery/preview paths also support spaces/apostrophes; Elephant `%VALUE%`/`%ARGS%` substitution is unchanged.

This fixes a backend collision, **not managed checkout-independent menu closure**. The installed engine owns offline compositor/Kitty/GTK CSS/btop/SwayNC preparation. Legacy helpers remain live consumers with their existing dependencies, uncoordinated locking/history and potentially GUI/system effects; binding their paths neither authorizes execution nor makes mixed offline/live use transactional. Ancillary install/remove/update semantics are unchanged (including update's required host/user arguments and existing external-theme discovery limitations). Helper-internal PATH collaborators remain outside this bounded change. No Walker stylesheet, Gum/provider or desktop-runtime adoption is supplied. Selected runtime remains Waybar/SwayNC/Walker; Wayle is a pilot, Quickshell an approved direction, not a selected implementation.

### Background submenu follow-up (2026-10-27, repository scope accepted)

Parent accepted this bounded source-only correction after actual four-path diff, receipt and source-proof review and independent read-only review `ses_e82a53e51ffepYgvRsViJZohlV` (no blocking findings within scope; reviewer executed nothing). Worker `ses_e82b3993dffeWvc4FiUTzmUucY`. Saga MCP is unavailable; no task ID/status update is invented. Finalization touches only the contracts/private receipt, with scoped formatting/permissions/preservation checks, not product/tests or a full-suite rerun. The previously recorded Bats **125/125**, remote **9/9**, package **8/8**, host **3/3**, mobile **4/4** and actual LuaJIT/external-shell boundary results remain evidence only for their stated scope. Native CachyOS/Elephant/live qualification remains unproven; Arch AUR **3** and Debian script **7** still block desktop provisioning. Next single source action is a coherent retained launcher/backend/Copilot compatibility profile before providers.

`dragon_backgrounds.lua` binds `theme-set-background` and `theme-bg-undo` to `$DOTFILES_ROOT/scripts/theme-manager/` (default `$HOME/dotfiles`), with no PATH fallback when missing. Discovery paths are shell-quoted; `readlink -e` keeps missing selections in the existing informational state. Image extensions, sorted entries, current marker and raw file Preview remain unchanged. Entry Value is a shell-quoted argument because upstream [Elephant Activate](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/internal/providers/menus/setup.go) substitutes `%VALUE%` literally before `sh -c`; percent tokens are split across shell quotes so subsequent `%ARGS%` substitution cannot reinterpret filename content. Shared top-level/per-entry default guards empty Values, including informational entries. [Lua entry decoding](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/pkg/common/menucfg.go) preserves Value and Preview separately. This does not globally repair other menus or change the public helper CLI; line-oriented discovery still does not support newline-containing filenames.

One private actual GetEntries/LuaJIT + real shell/argv-recorder scenario passes quoted config/checkout paths, special filenames, fallback/entry dispatch, undo, missing owned helpers despite conflicting PATH and empty states. No actual wallpaper helper, display, provider or frontend ran. Source compatibility is not native qualification: researched Walker v2.17.2/Elephant v2.22.1 are not fleet pins; retained custom Copilot's vendored v2.19.1 interface is incompatible with the current provider API, and launcher keys/launch-prefix policy need a coherent profile before provider rollout. See the managed-lifecycle follow-up for immutable source citations, exact checks and remaining blockers. Receipt `/tmp/opencode/parity-batch2.0BlV6fPC/result.md`; native Saga 1405 remains blocked, and checkout/helper-internal dependency closure remains open.

### Theme action safety follow-up (2026-10-29)

Both theme menus quote slug Values and split literal percent tokens in Values and helper paths before Elephant's `%VALUE%` then `%ARGS%` replacement; top-level fallback guards empty Values. Typed URL install uses `lua:InstallTheme`, whose callback receives raw arguments and quotes them as one shell argument; the clipboard action retains its existing quoted `wl-paste` substitution, whose output is not re-evaluated as shell syntax. The [v2.19.1](https://github.com/abenz1267/elephant/blob/b34dd272ab5dc60096157d7cc7ff781f359c48b1/internal/providers/menus/setup.go) and [v2.22.1](https://github.com/abenz1267/elephant/blob/8f1e21d6efe40b8b3953f95b9574f99f717caf91/internal/providers/menus/setup.go) menu sources call Lua actions with Value, args and query before substitution. The URL is one argument, not shell syntax; helper behavior and line-oriented theme discovery remain unchanged. No live helper ran. A private real-menu LuaJIT/argv-recorder scenario and existing remote-sync **9/9** passed; details and limitations are in `/tmp/opencode/theme-menus-1452.HnIsJnGr/result.md`. Native Elephant/Walker acceptance and checkout-independent helper ownership remain open. The owner's later retirement of the Elephant Copilot plugin supersedes the historical retention statement above.

## Integration with control-plane gating

Theme-manager scripts should source `scripts/lib/control-plane-mode.sh` and respect `DOTFILES_USER_OWNER=chezmoi`.

When chezmoi owns user state, the theme-manager must still fulfill its runtime contract:

- continue generating runtime files (its canonical responsibility)
- not attempt to modify static chezmoi-owned files directly
- use installed static inputs as a **read-only reference** for palette data; any future generation must target a selected-theme runtime staging tree

Managed system-level paths (Plymouth, SDDM) remain Ansible-owned. Legacy system refresh helpers are not authorization for a second managed writer.

## Runtime exclusions

The following paths are owned by the theme manager at runtime and must remain excluded from chezmoi manifests:

- `~/.config/btop/themes/current.theme`
- `~/.config/walker/themes/current/`
- `~/.config/kitty/colors.conf`
- `~/.config/gtk-3.0/gtk.css`
- `~/.config/gtk-3.0/settings.ini`
- `~/.config/gtk-3.0/settings.base.ini` (mutable preferences; only `dragon/gtk-3.0.defaults.ini` mapped)
- `~/.config/gtk-4.0/gtk.css`
- `~/.config/gtk-4.0/settings.ini`
- `~/.config/gtk-4.0/settings.base.ini` (mutable preferences; only `dragon/gtk-4.0.defaults.ini` mapped)
- `~/.config/hypr/config/keyboard.local.conf`
- `~/.config/hypr/config/monitor.local.conf`
- `~/.config/hypr/config/workspace-indicator.local.conf`
- `~/.config/hypr/config/wallpaper.conf`
- `~/.config/hypr/colors-theme.conf`
- `~/.config/zsh/autosuggest-theme.zsh`
- `~/.config/swaync/style.css`
- `~/.config/waybar/colors-theme.css`
- `~/.config/clipse/theme.toml`
- `~/.config/wlogout/wlogout.css`
- `~/.config/current/` (selection, background and snapshots; not mapped)
- `~/.config/theme-manager/wallpaper.conf` (mutable preferences; not mapped)
- `~/.config/btop/btop.conf` (mutable preferences; only `dragon/btop.defaults.conf` mapped)

## Future work

Next: reconcile Walker styles with imported or referenced assets, and remaining selected-runtime inputs/live-refresh ownership and checkout-independent menu consumption, before replacing checkout-bound consumers with the installed shared backend. Native clean-home apply/repeat/update and next-login/config-read consumption still require separate authorization. Do not move mutable GUI preferences into continuously applied static templates.

The theme-manager remains the canonical owner of runtime theme state until a future design document overrides this contract.
