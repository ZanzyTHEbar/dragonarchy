# Read-only legacy → managed capability audit

> Dated source catalogue, not current deployment certification. [Reading guide and snapshot](README.md) · [all 308 capabilities joined to Ubuntu evidence](matrix.md) · [full host report](ubuntu-mobile-dev.md).
>
> This document preserves the completed producer's full final-text report, with the pacman reporting correction below. No audit was rerun. Later Bootvine work is excluded from this baseline.
> The owner's 2026-11-24 NetBird retirement supersedes all NetBird retention and owner claims in this historical report.

**Result: source parity is incomplete. Do not infer installation or cutover readiness from the recently closed desktop package-provider gap.** The dirty primary tree contains substantial launcher/theme improvements, but retained desktop actions, application dependencies, hardware helpers, development bootstrap, authentication, Stow adoption/recovery and legacy-independent acceptance remain incomplete.

## 1. Audit identity and evidence boundary

| Item | Recorded value |
|---|---|
| Audit session | **`ses_e3dce6f50ffe4xmjeMrd0Td2O0`** |
| Source inspection interval | **2026-11-09 21:23:20–21:26:57 UTC** |
| Authoritative product tree | `/home/ubuntu/projects/dragonarchy` |
| Primary branch | `chore/reconcile-dotfiles` |
| Primary HEAD | `502c642ad0e99989a888d05bbaef1db9206c6366` |
| Worker tree | `/home/ubuntu/projects/dragonarchy__worktrees/parity-source-matrix` |
| Worker branch / HEAD | `parity-source-matrix` / same HEAD |
| Primary dirty scope at final observation | **84 modified tracked files, 7 deleted tracked files, 54 untracked files**, using `status --porcelain=v1 -uall` |
| Tracked diff summary | 91 files; 3,344 insertions / 3,036 deletions at initial observation |
| Operations performed | Source reads, directory/symlink inventory, Git metadata/diff inspection, HEAD source reads |
| Operations not performed | No writes, installation, rendering, tests, helpers, apps, services, network, SSH, GUI, input, apply or cutover |
| Native/deployed evidence | **Not established by this audit.** Host-state audit is separate. |

Dirty changes include:

- Managed lifecycle/theme contracts; inventory shell declarations.
- Package provider tasks, launcher binaries’ entry-point source, checksums/configuration.
- ChezMoi selection, manifests, reconciliation, preview and remote transport code.
- Account policy, canonical `install`, Git pager and shell configuration.
- Walker/Elephant/Clipse configuration and launcher units.
- Installed theme/live/wallpaper commands and icon-cache helper.
- Hyprland, Waybar, keyboard and thermal changes.
- Pleamar/Hokum prototypes.
- Existing test changes and generated Python cache files.

**These implementations are not represented by HEAD alone.** Conversely, the dirty working tree was not frozen: references below describe inspected source during the stated interval, not a cryptographically captured release.

### Status semantics

- **IMPLEMENTED** — bounded source implementation and owner are present; **not deployed/native proof**.
- **PARTIAL** — some implementation exists, but installation, dependencies, ownership or retained actions remain incomplete.
- **MISSING** — retained outcome has no identified managed implementation/installation owner.
- **INTENTIONALLY RETIRED** — explicit retirement, not inferred omission.
- **LEGACY BROKEN** — a concrete missing target, unsupported declaration or source defect; never counted as working legacy parity.
- **NA** — outside the active host/platform’s scope.
- **UNKNOWN** — evidence insufficient for a supported conclusion.

Ubuntu column: **Y** relevant to `ubuntu-mobile-dev`; **C** conditional/optional hardware or role; **N** Arch-specific or another host; **H** also relevant to headless Debian/container use.

**All rows share this validation limit:** source inspection only. No row certifies a previously working live legacy system or a deployed managed replacement.

### Evidence notation

Paths are relative to the authoritative primary tree. The following aliases identify **exact files**; `K:8` means `packages/hyprland/.config/hypr/config/keybinds.conf:8`.

| Alias | Exact file |
|---|---|
| `D` | `scripts/install/deps.manifest.toml` |
| `DI` | `scripts/install/install-deps.sh` |
| `CLI` | `scripts/dragon-cli` |
| `SC` | `infra/chezmoi/manifests/session-core.manifest` |
| `SS` | `infra/chezmoi/manifests/session-shell.manifest` |
| `DC` | `infra/chezmoi/manifests/devtools-core.manifest` |
| `GS` | `infra/chezmoi/manifests/git-ssh.manifest` |
| `ZS` | `infra/chezmoi/manifests/session-zsh.manifest` |
| `K` | `packages/hyprland/.config/hypr/config/keybinds.conf` |
| `KC` | `packages/hyprland/.config/hypr/config/keybinds-clipboard.conf` |
| `DEF` | `packages/hyprland/.config/hypr/config/defaults.conf` |
| `AUTO` | `packages/hyprland/.config/hypr/config/autostart.conf` |
| `BAR` | `packages/hyprland/.config/waybar/config.jsonc` |
| `W` | `packages/hyprland/.config/walker/config.toml` |
| `TB` | `packages/theme-runtime/.local/bin/theme-bootstrap` |
| `LIVE` | `scripts/theme-manager/lib/live.py` |
| `PE` | `infra/ansible/roles/packages/tasks/providers-preflight.yml` |
| `PI` | `infra/ansible/roles/packages/tasks/install.yml` |
| `PR` | `infra/ansible/roles/packages/README.md` |
| `SYNC` | `infra/chezmoi/lib/sync_engine.py` |
| `RS` | `scripts/lib/remote-sync.py` |
| `LC` | `docs/architecture/managed-lifecycle.md` |

`HEAD:path:line` explicitly refers to the committed original rather than its dirty replacement.

---

## 2. Lifecycle, ownership, adoption and independent operation

| Stable ID | Legacy feature / action and evidence | Current actual owner / evidence | Status | Ubuntu | Outstanding exact work / limit |
|---|---|---|---|---|---|
| <a id="lifecycle-install-select"></a> lifecycle-install-select | Installer host/options orchestration: `install.sh:1093–1256` | Ansible + chezmoi entry point: `install:56–76,240,394,434` | IMPLEMENTED | Y/H | Qualify complete install on each active host; comments claiming universal idempotence are not evidence. |
| <a id="lifecycle-target-bind"></a> lifecycle-target-bind | Legacy local `$HOME`/host dispatch: `install.sh:785–903` | Explicit inventory user/home/source/profile/connection: `install:191–327`; `RS:139` | IMPLEMENTED | Y/H | Verify real account and destination authority before target writes. |
| <a id="lifecycle-active-fleet"></a> lifecycle-active-fleet | Host setup scripts plus traits; `hosts/firedragon/setup.sh:950`; `hosts/microdragon/setup.sh:45` | `infra/ansible/inventory/hosts.yml:4–69` | IMPLEMENTED | Y/H | Four targets remain binding: firedragon, microdragon, opencode-runtime, ubuntu-mobile-dev. |
| <a id="lifecycle-host-manifests"></a> lifecycle-host-manifests | Broad Stow packages/host overlays: `install.sh:530–903` | `infra/chezmoi/lib/host_selection.py:18–46` | IMPLEMENTED | Y/H | Desktop selects five manifests; headless selects three. This is selection, not complete capability parity. |
| <a id="lifecycle-headless-scope"></a> lifecycle-headless-scope | Headless switches and bundle: `README.md:154–162`; `D:787–789` | `DC:7,10,13,16`; selection still includes GUI preferences | PARTIAL | H | Reconcile Kitty/Zed/Alacritty/fcitx on servers rather than equating “no session manifest” with GUI-free scope. |
| <a id="lifecycle-system-owner"></a> lifecycle-system-owner | System Stow/adoption: `scripts/install/stow-system.sh:19–73` | Ansible role chain: `infra/ansible/playbooks/hot-path-tranche-1.yml:9–12` | PARTIAL | Y/H | System capabilities not all migrated; legacy writer remains present. |
| <a id="lifecycle-static-owner"></a> lifecycle-static-owner | User Stow/conflict handling: `install.sh:530–714` | Curated chezmoi manifests: `SC:1–103`, `DC:1–20` | PARTIAL | Y/H | Numerous live package roots/helpers omitted; see catalogue below. |
| <a id="lifecycle-runtime-exclusions"></a> lifecycle-runtime-exclusions | `.stowrc` and mutable generated files; `LC:114` | Explicit exclusions: `SC:23–41,58–65,89–90`; `SS:7–14` | IMPLEMENTED | Y | Carry boundary through remaining retained payloads; do not import runtime trees wholesale. |
| <a id="lifecycle-source-integrity"></a> lifecycle-source-integrity | Stow conflict backup/removal: `install.sh:675–707` | Evidence-bearing v2 source journal: `SYNC:77–154,256–335` | IMPLEMENTED | Y/H | Source integrity only; same-UID trust, races and target ownership remain separate. |
| <a id="lifecycle-source-v1"></a> lifecycle-source-v1 | Legacy ownership history ambiguous: `LC:146–150` | v1 entries remain unverified; stale/changed/new-under-unverified refusals: `SYNC:259–300` | PARTIAL | Y/H | Design an inspected transition; refusals are not adoption. |
| <a id="lifecycle-source-hardlinks"></a> lifecycle-source-hardlinks | Legacy copying/adoption lacked this managed boundary: `LC:148–150` | Whole-source hardlink refusal: `SYNC:28–44,256,409` | IMPLEMENTED | Y/H | Does not preserve arbitrary unsupported metadata or defeat concurrent writers. |
| <a id="lifecycle-source-aliases"></a> lifecycle-source-aliases | Existing alternate chezmoi encodings can collide: `LC:126` | Specific `private_dot_config` guard: `SYNC:235–245`; exact-path checks | PARTIAL | Y/H | Complete decoded-alias/authority reconciliation; one alias guard is not a general decoder. |
| <a id="lifecycle-source-transitions"></a> lifecycle-source-transitions | Stow backup/adopt paths: `install.sh:675–707` | Directory-to-file refusal: `LC:144`; source engine | PARTIAL | Y/H | No general safe type-transition mechanism; preserve legitimate blocked updates for review. |
| <a id="lifecycle-source-preview"></a> lifecycle-source-preview | Legacy dry-run/conflict paths: `install.sh:530–714` | `infra/chezmoi/lib/preview_snapshot.py:16–63`; `preview_cleanup.py:10–38` | IMPLEMENTED | Y/H | Scratch-source preview is not target dry-run safety or interruption qualification. |
| <a id="lifecycle-remote-bundle"></a> lifecycle-remote-bundle | Legacy assumed repository-local helpers: `install.sh:478–903` | Selected archive + target-bound selection: `RS:49–139`; selector snapshot | IMPLEMENTED | Y/H | Verify transport/account authority and extracted runtime operation independently of checkout. |
| <a id="lifecycle-remote-validate"></a> lifecycle-remote-validate | Historical remote override bypass described at `LC:142` | Bundled validator required: `RS:49–122`; `LC:142` | IMPLEMENTED | Y/H | Prior isolated evidence is documented, not rerun here. |
| <a id="lifecycle-source-recover"></a> lifecycle-source-recover | Migration rollback framework: `scripts/install/run-migrations.sh:298–344` | Remote source-only recovery: `install:74–75`; `RS:150–240` | PARTIAL | Y/H | Does not restore/adopt the user’s existing Stow-managed target home. |
| <a id="lifecycle-stow-cutover"></a> lifecycle-stow-cutover | Fresh-mode/conflict backups and Stow adoption: `install.sh:535–707`; `stow-system.sh:64–66` | No admitted complete target adoption procedure: `LC:126` | MISSING | Y/H | Define quiescence, trusted ownership, aliases, backups, rollback and repeat convergence. Private research is not product. |
| <a id="lifecycle-public-update"></a> lifecycle-public-update | Legacy update route remains public: `CLI:435–437` | Safe repository refresh wrapper: `scripts/install/update.sh:22–84` | IMPLEMENTED | Y/H | Refuses dirty/detached/ahead/diverged checkout; current dirty tree cannot use that public refresh as-is. |
| <a id="lifecycle-package-upgrade"></a> lifecycle-package-upgrade | Legacy manager adapters: `DI:584,646,741` | `infra/ansible/roles/packages/tasks/upgrade.yml:22–100` | PARTIAL | Y/H | Apt upgrade / nonroot paru-or-gated-pacman exists; does not run full install provider admission or qualify pinned-provider upgrades. |
| <a id="lifecycle-user-only"></a> lifecycle-user-only | Legacy `--dotfiles-only`: `README.md:174` | Scoped user path: `install:72–75,434–517` | IMPLEMENTED | Y/H | Must not advertise full-system/package completion. |
| <a id="lifecycle-migrations"></a> lifecycle-migrations | Ordered migration/history/rollback dispatch: `scripts/install/run-migrations.sh:87,298,398` | Canonical route skips migrations: `LC:126`; `update.sh:30` | PARTIAL | Y/H | Migrations still exist; removal requires independent cutover/recovery, not just skipping them. |
| <a id="lifecycle-migration-kitty-walker"></a> lifecycle-migration-kitty-walker | Backup/remove regular Kitty/Walker configs: `migrations/20260111_0002_fix-stow-conflicts-kitty-walker.sh:50–108` | No target-home equivalent; source engine is a different boundary | PARTIAL | Y | Do not execute migration as a managed adoption shortcut. |
| <a id="lifecycle-ci-clean-install"></a> lifecycle-ci-clean-install | Legacy Docker installs twice: `tests/docker/debian-headless/Dockerfile:39–65` | Managed static/isolated checks: `.github/workflows/validate.yml:96–122` | PARTIAL | Y/H | Replace acceptance with managed clean-home, Stow-seeded and recovery flows without weakening meaningful assertions. |
| <a id="lifecycle-ci-native"></a> lifecycle-ci-native | Legacy VM install twice: `scripts/ci/debian-vm-e2e.sh:574–594` | Native qualification deferred: `LC:55,106,127` | MISSING | Y/H | Qualify final active-four revision, not headless/desktop fixtures or a predecessor revision. |
| <a id="lifecycle-retirement-delete"></a> lifecycle-retirement-delete | Legacy installer/setup/first-run/Stow/guards still retained: `LC:127–128` | No completed deletion | MISSING | Y/H | Remove obsolete dispatch, fallbacks, Stow, migrations and CI/docs only after outcome/recovery closure. |

### Important lifecycle qualification

The desktop provider preflight is **not a whole-install no-mutation preflight**. The site chain runs `base` before `packages` (`hot-path-tranche-1.yml:9–12`), so base policy/time/boot work may precede a later provider refusal.

---

## 3. Package composition and application outcomes

The central distinction is **“a required selected group has a provider” versus “all retained legacy groups were selected.”** Current desktops select `core_cli`, `dev`, `hyprland_session`, SDDM and firedragon-specific groups. They do **not** thereby inherit the complete legacy `desktop_base` composition at `D:758–775`.

| Stable ID | Legacy feature / action and evidence | Current actual owner / evidence | Status | Ubuntu | Outstanding exact work / limit |
|---|---|---|---|---|---|
| <a id="packages-required-failclosed"></a> packages-required-failclosed | Best-effort manager dispatch: `DI:380–438,1194–1207` | Required AUR/script rejection: `PI:2–22` | IMPLEMENTED | Y/H | Unknown selected requirements remain fatal; no silent report-only success. |
| <a id="packages-launcher-platform"></a> packages-launcher-platform | Broad family detection: `DI:1442,1598` | Pair gate: `PE:2–33` | IMPLEMENTED | Y | Actual **Linux x86_64**, Arch family or Debian 13 / Ubuntu 26.04, **glibc ≥2.39** required. |
| <a id="packages-unsupported-architecture"></a> packages-unsupported-architecture | Some individual artifacts support ARM: `PR:128–136` | Launcher gate still x86_64: `PE:9` | NA | C | **Do not count aarch64 desktop support** from Clipse/wl-clip-persist recipes. Whole selected plan is blocked there. |
| <a id="packages-native-core"></a> packages-native-core | Core CLI tools: `D:19–67,515–547` | Ansible resolved native list: `PI:24–39` | IMPLEMENTED | Y/H | Verify names/versions on actual releases; inclusion of `stow` remains a legacy dependency. |
| <a id="packages-walker-provider"></a> packages-walker-provider | Legacy AUR Walker: `D:474` | Official pinned Walker 2.17.2: `PI:51–53`; `PR:165–210` | IMPLEMENTED | Y | Native GTK/layer-shell/ABI and UI acceptance outstanding. |
| <a id="packages-elephant-provider"></a> packages-elephant-provider | Legacy `elephant-all`: `D:492–494` | Official pinned Elephant 2.22.1 + finite plugins: `PR:191–207` | IMPLEMENTED | Y | Native Go plugin loading and provider availability unproved. |
| <a id="packages-clipse-provider"></a> packages-clipse-provider | Legacy AUR / unsupported configuration: `D:482`; old setup | Official Clipse 1.2.1 Wayland artifacts: `PI:47–49`; `PR:122–163` | IMPLEMENTED | Y | Actual daemon/TUI/clipboard operation unproved. |
| <a id="packages-hyprshot-provider"></a> packages-hyprshot-provider | Legacy Arch/native or external dependency: `D:453` | Debian pinned 1.3.0 script; Arch native: `PI:41–45`; `PR:46–65` | IMPLEMENTED | Y | Qualify selected Hyprshot/Swappy pipeline on compositor. |
| <a id="packages-clipboard-persist"></a> packages-clipboard-persist | Legacy desktop package: `D:430` | Debian pinned-source build; Arch native: `PI:55–59`; `PR:67–103` | IMPLEMENTED | Y | No build or native data-control protocol qualification in this audit. |
| <a id="packages-nerd-font"></a> packages-nerd-font | Broad legacy font groups: `D:146–167` | CaskaydiaMono pinned Debian archive / Arch native: `PR:105–120` | IMPLEMENTED | Y | Fonts narrower than entire legacy group; verify actual consumers. |
| <a id="packages-host-extras"></a> packages-host-extras | Auto-selected host extras: `D:102–104,716–722`; `DI:461–531` | Extras unselected/unprovided: `PR:302–309` | PARTIAL | Y/H | Explicit dispositions for Debian `gum`, Ubuntu `gh`, firedragon gesture package. |
| <a id="applications-browser"></a> applications-browser | Vivaldi installer/package: `DI:1029–1032`; `D:724–732` | Still selected default in `DEF:14`, shell profile `:76–78`; no selected GUI provider group | MISSING | Y | Supply retained browser or explicitly change default; launcher/menu existence is not browser installation. |
| <a id="applications-filemanager-yazi"></a> applications-filemanager-yazi | Legacy `yazi`: `D:487`; configured defaults | Static Yazi config: `DC:12`; `DEF:7` | PARTIAL | Y | Select/provide Yazi and preview collaborators; config alone cannot satisfy `Super+E`. |
| <a id="applications-filemanager-nemo"></a> applications-filemanager-nemo | Legacy Nemo/plugins: `D:435–449,644–650` | Groups remain defined, not selected by active desktop profiles | MISSING | Y | Retain/retire Nemo, preview, archive and share outcomes explicitly. |
| <a id="applications-image-video"></a> applications-image-video | imv/mpv desktop entries and legacy base: `D:380,392,588,596` | Native packages `D:226–228,298–301`; launchers `SC:5–6` | IMPLEMENTED | Y | MIME defaults are separate and missing below. |
| <a id="applications-pdf"></a> applications-pdf | Evince and MIME setup: `D:366,573`; `setup/default-apps.sh:35` | No selected Evince provider/default binding | MISSING | Y | Provide PDF viewer and declared default or explicit disposition. |
| <a id="applications-calculator"></a> applications-calculator | `K:62`; legacy gnome-calculator `D:460,664` | Binding retained; package outside selected session | MISSING | Y | Walker calculator does not silently replace direct calculator-app binding. |
| <a id="applications-activity"></a> applications-activity | btop launcher: `packages/applications/.local/share/applications/Activity.desktop:1` | Entry mapped `SC:8`; btop in core `D:519` | IMPLEMENTED | Y/H | Native launch unverified. |
| <a id="applications-about"></a> applications-about | Fastfetch About entry: `packages/applications/.local/share/applications/About.desktop:3–5` | Fastfetch config `DC:15`, but About entry not mapped; Debian core lacks fastfetch | PARTIAL | Y/H | Provide program and entry if retained. |
| <a id="applications-dragon-tui"></a> applications-dragon-tui | TUI desktop entry: `packages/applications/.local/share/applications/dragon.desktop:3–6` | Only Walker alias mapped `SC:9`; CLI payload not installed | MISSING | Y | Install cohesive TUI/helper dependencies, not checkout symlinks. |
| <a id="applications-hidden-entries"></a> applications-hidden-entries | Hidden utility launchers in `packages/applications/.local/share/applications/hidden/` | Deliberately curated entries only: `SC:2–9` | UNKNOWN | Y | Decide which suppression behaviors are retained; omission is not explicit retirement. |
| <a id="applications-zoom"></a> applications-zoom | Legacy Zoom package + XCB workaround: `D:479`; `setup/applications.sh:33–88` | Zoom/config override not admitted | MISSING | C | Retain/retire Zoom and Wayland workaround; avoid treating mutable Zoom state as static. |
| <a id="applications-joplin"></a> applications-joplin | Legacy installer: `DI:1001–1027`; `D:727` | GUI group unselected; no managed application provider | MISSING | C | Required only if retained legacy desktop scope; explicit disposition needed. |
| <a id="applications-localsend"></a> applications-localsend | Legacy installer `DI:1058`; `D:728` | Elephant detects optional installation: `PR:208–210` | PARTIAL | C | Detection does not install LocalSend. |
| <a id="applications-vscode"></a> applications-vscode | Stable/Insiders installer: `DI:1035–1055`; `D:730–731` | No selected managed provider | MISSING | C | Disposition or reproducible provider. |
| <a id="applications-cursor"></a> applications-cursor | Default on legacy Hyprland hosts: `DI:1578–1590,1633–1643`; `README.md:166` | No managed installation owner | MISSING | C | Preserve required editor outcome without copying moving third-party installer. |
| <a id="applications-flatpak"></a> applications-flatpak | Legacy desktop base: `D:372,582` | Group unselected; no app policy/activation owner | MISSING | C | Explicit retained scope; no automatic Flatpak parity. |
| <a id="applications-office-notes"></a> applications-office-notes | LibreOffice, Typora, Xournal++: `D:466,471,478,667,670` | No selected app providers; Typora/Xournal settings unmapped | MISSING | C | Decide retained apps and mutable preference ownership. |
| <a id="applications-creative-suite"></a> applications-creative-suite | GIMP/Inkscape/Blender/Kdenlive/Audacity/Ardour/OBS/Krita/Darktable/HandBrake: `D:497–514,690–703` | Optional creative groups exist but are not active selections | NA | C | Optional bundle, not mandatory fleet claim; resolve only if selected/retained. |
| <a id="applications-vendor-creative"></a> applications-vendor-creative | Resolve/Reaper opt-in: `D:512–514,744–749`; `DI:1101` | No active managed provider | NA | C | Do not silently promote optional vendor apps. |
| <a id="applications-steam-multilib"></a> applications-steam-multilib | Enable Arch multilib: `setup/steam.sh:11–19` | No equivalent managed multilib task in inspected base | MISSING | N | Retain/retire gaming repository setup; package counts cannot cover it. |

---

## 4. Compositor, concrete keybindings and autostart

`Super` below is `$mainMod`, defined by `packages/hyprland/.config/hypr/hyprland.conf:5`.

| Stable ID | Legacy feature / action and evidence | Current actual owner / evidence | Status | Ubuntu | Outstanding exact work / limit |
|---|---|---|---|---|---|
| <a id="desktop-hypr-config"></a> desktop-hypr-config | Modular compositor config: `hyprland.conf:10–32` | ChezMoi copies Hypr tree: `SC:22` | IMPLEMENTED | Y | Native version/schema and host overlays unqualified. |
| <a id="desktop-window-style"></a> desktop-window-style | Animations/decorations/windowrules/theme/variables includes: `hyprland.conf:10–23` | Same static tree: `SC:22` | IMPLEMENTED | Y | Runtime palette separate; validate current compositor semantics. |
| <a id="keys-launch-terminal"></a> keys-launch-terminal | `Super+Return` Kitty: `K:8`; `DEF:15` | Static binding + selected Kitty: `SC:22`; `D:546` | IMPLEMENTED | Y | Native UWSM launch acceptance outstanding. |
| <a id="keys-launch-files"></a> keys-launch-files | `Super+E`: terminal → zsh → Yazi: `K:9`; `DEF:7` | Binding/config retained; `DC:12` | PARTIAL | Y | Yazi not supplied by selected package groups. |
| <a id="keys-launch-browser"></a> keys-launch-browser | `Super+B`: Vivaldi: `K:16`; `DEF:14` | Binding retained | PARTIAL | Y | Missing browser provider. |
| <a id="keys-launch-launcher"></a> keys-launch-launcher | `Super+Space`: Unix-socket activation: `K:12`; `DEF:11` | Walker services/config present; `SC:44–46` | PARTIAL | Y | `nc` dependency not selected from legacy netcat group; native socket/focus acceptance required. |
| <a id="keys-capture-region"></a> keys-capture-region | `Super+S`: raw region → Swappy: `K:10`; `DEF:19` | Selected Hyprshot/Swappy providers: `D:286–290,333` | IMPLEMENTED | Y | Screenshot/cancel/save/clipboard behavior unproved. |
| <a id="keys-window-mode"></a> keys-window-mode | `Super+Shift+V` floating; `Super+F` fullscreen; `Super+Y` pin; `Super+J` split: `K:11–15` | Static Hypr owner `SC:22` | IMPLEMENTED | Y | Native dispatch validation. |
| <a id="keys-window-close-kill"></a> keys-window-close-kill | `Super+Q` class-based TERM/KILL; `Super+C` killactive; `Super+W` PID KILL: `K:21–23` | Same bindings retained | PARTIAL | Y | Review Q command precedence/process scope; C also assigned copy below. No safety proof. |
| <a id="keys-window-group"></a> keys-window-group | `Super+K` group; `Super+Tab` next; `Super+Alt+Tab` previous: `K:32–34` | Same static bindings | PARTIAL | Y | `Super+Tab` also focus-monitor at `K:137`; resolve conflicting action contract. |
| <a id="keys-window-gaps"></a> keys-window-gaps | `Super+Shift+G` default gaps; `Super+G` zero gaps: `K:38–39` | Static Hypr owner | IMPLEMENTED | Y | Current dispatcher acceptance needed. |
| <a id="keys-window-focus-move"></a> keys-window-focus-move | Super arrows focus; Super+Shift arrows move; mouse drag: `K:69–79,109–110` | Static Hypr owner | IMPLEMENTED | Y | Native mouse/input and multimonitor qualification. |
| <a id="keys-window-resize"></a> keys-window-resize | `Super+R`, arrows/hjkl resize, Escape exits; Ctrl+Shift quick resize: `K:85–107` | Static Hypr owner | IMPLEMENTED | Y | Submap and key repeat acceptance. |
| <a id="keys-workspace-select"></a> keys-workspace-select | Super `1–9,0`; comma/period; wheel; slash previous: `K:146–162` | Static Hypr owner | IMPLEMENTED | Y | Full numeric/cycle/back-and-forth behavior unproved. |
| <a id="keys-workspace-move"></a> keys-workspace-move | Super+Ctrl digits/left/right move+follow; Shift digits silent: `K:113–135` | Static Hypr owner | IMPLEMENTED | Y | Descriptions’ next/previous direction versus actual `-1/+1` must be verified. |
| <a id="keys-monitor-focus"></a> keys-monitor-focus | Super+Tab forward; Super+Shift+Tab backward: `K:137–138` | Static Hypr owner | PARTIAL | Y | Duplicate Super+Tab group binding; determine actual intended operation. |
| <a id="keys-workspace-special"></a> keys-workspace-special | F1 toggle/move/restore; equals/minus scratchpad; Super+M minimized: `K:167–183` | Static Hypr owner | PARTIAL | Y | `Super+Shift+M` is both logout (`K:24`) and minimized toggle (`K:183`). |
| <a id="keys-session-exit-power"></a> keys-session-exit-power | Super+Shift+M UWSM stop; Ctrl+Alt+Delete power helper: `K:24–25` | Binding retained; power helper checkout-only | PARTIAL | Y | Resolve conflict and install coherent helper. |
| <a id="keys-session-lock"></a> keys-session-lock | Super+L `hyprlock`: `K:63` | Selected lock package + config: `D:267`; `SC:22` | PARTIAL | Y | Base PAM/real unlock acceptance still open. |
| <a id="keys-panel-toggle"></a> keys-panel-toggle | Super+O sends Waybar USR2: `K:64` | `BAR:3–4` explicitly maps USR2 to **hide** | PARTIAL | Y | Comment says reload/restart but configured action is hide; preserve intended outcome, not misleading label. |
| <a id="keys-audio-controls"></a> keys-audio-controls | XF86 volume/mute/play/next/previous → moonlight-media: `K:43–51` | Helper not admitted in `SC`; legacy bin link `scripts/tools/bin-links.manifest:25` | MISSING | Y | Install helper + audio/player dependencies; preserve remote-stream behavior separately. |
| <a id="keys-audio-mixer"></a> keys-audio-mixer | Super+A Kitty/Wiremix: `K:52` | Binding retained; Wiremix only legacy AUR group `D:475` | MISSING | Y | Provide Wiremix or explicitly replace outcome. |
| <a id="keys-brightness"></a> keys-brightness | XF86 brightness ±5%, WOB FIFO: `K:60–61` | Binding retained; Ubuntu brightnessctl/WOB not selected session | PARTIAL | Y | Dependencies, FIFO owner and native backlight permissions. |
| <a id="keys-calculator"></a> keys-calculator | Super+Shift+P gnome-calculator: `K:62` | Binding retained, provider missing | MISSING | Y | Direct app outcome distinct from launcher calc. |
| <a id="keys-keyboard-layout"></a> keys-keyboard-layout | Alt+Space US/PT switch: `K:56` | Installed keyboard-layout: `SC:94`; `scripts/utilities/keyboard-layout:1` | IMPLEMENTED | Y | Verify device enumeration and actual switching. |
| <a id="keys-webapps"></a> keys-webapps | Super+Alt Y/G/C/T → YouTube/Grok/ChatGPT/Tasks: `K:198–203` | Static bindings retained | PARTIAL | Y | Browser absent; web AI shortcuts are **not** retired with Elephant Copilot. |
| <a id="keys-clipboard-open"></a> keys-clipboard-open | Super+V Clipse; Alt+V and Super+Ctrl+V Walker; Super+Alt+V chooser: `KC:6–15` | Installed wrappers: `SC:49,92–93` | IMPLEMENTED | Y | Native independent-history and focus acceptance. |
| <a id="keys-clipboard-copycutpaste"></a> keys-clipboard-copycutpaste | Super+C copy; Super+Shift+X cut; Super+P paste: `KC:18–20` | Static clipboard include retained | PARTIAL | Y | Super+C conflicts with window-close binding; resolve intentionally. |
| <a id="keys-clipboard-clear"></a> keys-clipboard-clear | Ctrl+Alt+Super+C deletes Clipse history file: `KC:23` | Old binding remains, despite corrected chooser clear semantics | PARTIAL | Y | Reconcile actual daemon-owned history operation; file deletion is not verified clear. |
| <a id="keys-clipboard-capture"></a> keys-clipboard-capture | Super+Alt+Shift+C region → clipboard: `KC:24` | Hyprshot provider selected | IMPLEMENTED | Y | Native operation unproved. |
| <a id="keys-clipboard-restart"></a> keys-clipboard-restart | All-modifiers+C `pkill clipse && clipse -listen &`: `KC:27` | Binding retained; no new Clipse service lifecycle | PARTIAL | Y | Single owner/restart/recovery contract still needed. |
| <a id="autostart-launcher"></a> autostart-launcher | Legacy generated service/config: `HEAD:scripts/install/setup/user-services.sh:167–265` | `AUTO:10`; installed `dragon-launcher-session:6–23` | IMPLEMENTED | Y | One graphical session/user; no plugin/UI readiness claim. |
| <a id="autostart-wallpaper"></a> autostart-wallpaper | Legacy theme background command | `AUTO:13`; `SC:70–74`; dragon-wallpaper service | IMPLEMENTED | Y | Unknown existing wallpaper owners require cutover, not automatic killing. |
| <a id="autostart-monitors"></a> autostart-monitors | Dynamic monitor service/fallback: `AUTO:14` | Static config retained; helper/unit not mapped | MISSING | Y | Install runtime owner/helper and remove checkout fallback after acceptance. |
| <a id="autostart-thermal-init"></a> autostart-thermal-init | `AUTO:15`; hardware package helper/unit | Neither thermal-init helper nor unit admitted | MISSING | C | Curate host-appropriate initialization and policy. |
| <a id="autostart-panel-owner"></a> autostart-panel-owner | `AUTO:16` starts waybar-hoverd service | Waybar package/config exists; hoverd helper/unit not admitted | MISSING | Y | Clean managed home has no identified installed bar owner. |
| <a id="autostart-input-notify-idle"></a> autostart-input-notify-idle | fcitx5/SwayNC/Hypridle/SwayOSD: `AUTO:17–20` | Packages selected; configs `DC:16`, `SS:4–5`, `SC:22` | IMPLEMENTED | Y | Real session activation and competing daemon cutover unqualified. |
| <a id="autostart-polkit"></a> autostart-polkit | Service or start-polkit-agent fallback: `AUTO:21` | Agent package selected; helper/unit not admitted | PARTIAL | Y | Install/activate one GUI authentication agent. System admin rule is not the agent. |
| <a id="autostart-keyring"></a> autostart-keyring | `AUTO:22` starts keyring pkcs11/secrets/ssh | Native package selected `D:284` | PARTIAL | Y | Reconcile GCR socket, SSH_AUTH_SOCK, PAM unlock and competing SSH agents. |
| <a id="autostart-network-applet"></a> autostart-network-applet | `AUTO:25` nm-applet | Native applet package `D:294` | PARTIAL | Y | Ubuntu NetworkManager activation is not supplied by applet installation. |
| <a id="autostart-wob"></a> autostart-wob | FIFO remove/create/tail→wob: `AUTO:27–31` | Static startup retained; WOB absent selected session | PARTIAL | Y | Establish provider/process/FIFO lifecycle. |
| <a id="autostart-clipboard"></a> autostart-clipboard | Clipse listener + persistence: `AUTO:36–37` | Providers selected | IMPLEMENTED | Y | Native clipboard and duplicate-listener cutover unqualified. |
| <a id="autostart-usb"></a> autostart-usb | Conditional udiskie automount/tray: `AUTO:41` | udiskie outside selected session (`D:672`) | PARTIAL | Y | Explicitly retain/provide automount rather than conditional silent omission. |

---

## 5. Incumbent bar, notifications and selected replacement prototypes

| Stable ID | Legacy feature / action and evidence | Current actual owner / evidence | Status | Ubuntu | Outstanding exact work / limit |
|---|---|---|---|---|---|
| <a id="panel-waybar-incumbent"></a> panel-waybar-incumbent | Top bar, workspaces/clock/right modules: `BAR:1–28` | Native Waybar + static config `D:281`; `SC:29` | PARTIAL | Y | Owner/helper missing; do not call incumbent functional from config presence. |
| <a id="panel-waybar-autohide"></a> panel-waybar-autohide | Edge polling/show/hide/start/stop: `scripts/theme-manager/waybar-hoverd:164–245,355–412` | Helper/unit remain legacy-only; unit `packages/hardware/.config/systemd/user/waybar-hoverd.service:13` | MISSING | Y | Preserve outcome or complete selected replacement; no blind permanent port required. |
| <a id="panel-workspaces"></a> panel-workspaces | Persistent 1–5, activate selector: `BAR:29–51` | Same static config | PARTIAL | Y | Bar startup plus native selector behavior. |
| <a id="panel-taskbar-tray"></a> panel-taskbar-tray | Drawer, tray icons, taskbar activate/middle-close: `BAR:53–60,209–229` | Same static config | PARTIAL | Y | Native tray/taskbar protocols and replacement parity missing. |
| <a id="panel-clock-date"></a> panel-clock-date | Time/date alternate format: `BAR:139–143` | Static clock retained | PARTIAL | Y | Right-click timezone command points to unprovided Dragon path; core display separate from broken action. |
| <a id="panel-keyboard"></a> panel-keyboard | Status polling/click switch: `BAR:94–101` | Installed helper `SC:94` | IMPLEMENTED | Y | Bar owner and native input verification remain. |
| <a id="panel-notifications"></a> panel-notifications | Unread/status stream, center toggle, right-click DND: `BAR:103–117` | SwayNC selected/configured `SS:4` | IMPLEMENTED | Y | Native bus ownership and complete UI behavior not proven. |
| <a id="panel-audio"></a> panel-audio | Volume display/scroll, left Wiremix, right pamixer mute: `BAR:187–200` | Static module only; mixer/pamixer/audio stack not fully selected | PARTIAL | Y | Supply collaborators and native audio session policy. |
| <a id="panel-thermals"></a> panel-thermals | JSON temperature/status; click profile cycle: `BAR:61–68` | `thermals` installed `SC:96`; cycle helper absent | PARTIAL | C | Retain profile action/provider; readout alone is not parity. |
| <a id="panel-cpu-monitor"></a> panel-cpu-monitor | CPU indicator → btop: `BAR:134–137` | btop selected/core | PARTIAL | Y | Functional bar owner missing. |
| <a id="panel-disk"></a> panel-disk | JSON disk usage: `BAR:70–75` | Installed disk-usage `SC:95` | IMPLEMENTED | Y | Native filesystem/output verification outstanding. |
| <a id="panel-idle"></a> panel-idle | Idle status and click toggle: `BAR:77–84` | Checkout-only idle-status/toggle-idle | MISSING | Y | Install cohesive idle controller/status owner. |
| <a id="panel-session-actions"></a> panel-session-actions | Left power; middle rerun autostart; right Dragon settings: `BAR:86–92` | All retain checkout paths; no installed CLI/power family | MISSING | Y | Preserve all three actions, not just a power icon. |
| <a id="panel-bluetooth"></a> panel-bluetooth | Connected count and manager action: `BAR:202–207` | BlueZ dependency selected; blueman outside selected session | PARTIAL | Y | Service + manager provider; replacement indicator is not equivalent. |
| <a id="panel-battery"></a> panel-battery | Charge/discharge/power tooltips/warning states: `BAR:145–185` | Static module retained | PARTIAL | C | Native battery and panel owner; actions missing below. |
| <a id="panel-battery-actions"></a> panel-battery-actions | Right disable powersave; middle report status: `BAR:150–151` | power-saving-mode helper not installed | MISSING | C | Install retained reversible profile controller and collaborators. |
| <a id="panel-vpn-actions"></a> panel-vpn-actions | Status/toggle/connect/disconnect in drawer: `BAR:118–132,219` | OpenFortiVPN optional role; active group empty | PARTIAL | C | Explicit per-host disposition; no Ubuntu VPN support implied. |
| <a id="panel-update-tray"></a> panel-update-tray | `arch-update --tray`: `packages/hyprland/.config/autostart/arch-update-tray.desktop:5–7` | Entire autostart copied `SS:2`, but no selected arch-update provider/icon alias | PARTIAL | N | Arch disposition/provider; avoid stale Arch autostart on Ubuntu. |
| <a id="notifications-style-refresh"></a> notifications-style-refresh | CSS/config reload: `HEAD:scripts/theme-manager/theme-set:82–92` | `LIVE:176`; runtime CSS publication `TB:164` | IMPLEMENTED | Y | Native refresh without lost state still unqualified. |
| <a id="notifications-action-battery"></a> notifications-action-battery | Critical warning with powersave/dismiss action and wait: `scripts/hardware/battery-monitor:100–141` | Monitor/timer/action helpers not admitted | MISSING | C | Preserve notification action behavior when selecting Hokum replacement. |
| <a id="prototype-orbit-scene"></a> prototype-orbit-scene | Selected replacement direction, not legacy feature | `prototype/quiet-orbit/README.md:3–18,47–67` | PARTIAL | Y | **Pleamar/Hokum selected prototype is uninstalled, unselected in package/session ownership and not rendered natively.** |
| <a id="prototype-orbit-workspaces"></a> prototype-orbit-workspaces | Incumbent selector activation `BAR:29–51` | Prototype per-output reports, 1–5 and width-dependent 6–10 selectors: prototype README `:6–14,261–288` | PARTIAL | Y | Native focus/hotplug/stale-watcher acceptance; not clicked-monitor atomic targeting. |
| <a id="prototype-orbit-audio"></a> prototype-orbit-audio | Incumbent mute/volume/mixer `BAR:187–200` | Prototype right mute/scroll 5%: prototype README `:15–18` | PARTIAL | Y | Mixer action and full audio outcome absent; source requests unqualified. |
| <a id="prototype-orbit-hover-date"></a> prototype-orbit-hover-date | Legacy hoverd and clock | Native per-copy hover/date-card hold sketch: prototype README `:47–67,145–169` | PARTIAL | Y | Outside-dismiss/Escape/focus/parent-loss lifecycle incomplete; no actual visual/input proof. |
| <a id="prototype-orbit-status"></a> prototype-orbit-status | Battery/network/Bluetooth indications | Read-only bounded indicators: prototype README `:17–40` | PARTIAL | Y | Bluetooth manager/count, VPN, media, updates, tray, notifications remain absent. |
| <a id="prototype-orbit-keyboard"></a> prototype-orbit-keyboard | Existing session/idle/input/launcher actions | Explicitly not implemented: prototype README `:120–133` | MISSING | Y | Cross-layer focused-surface identity/generation, command permissions and native focus semantics. |
| <a id="prototype-orbit-theme"></a> prototype-orbit-theme | Managed theme retint outcome | Uninstalled bridge only: prototype README `:315–345` | PARTIAL | Y | Admit renderer into existing theme transaction/identity/publication/undo; illustrative palette is not runtime support. |
| <a id="prototype-orbit-outputs"></a> prototype-orbit-outputs | Existing multimonitor desktop | Seven uninstalled Pleamar patches; eight-copy limit: prototype README `:102–107,173–212` | PARTIAL | Y | Native output lifecycle/readiness gate; >8 outputs unsupported. |
| <a id="prototype-hokum-history"></a> prototype-hokum-history | SwayNC center/history outcome | Optional in-memory opt-in history candidate: `prototype/hokum/README.md:25–81` | PARTIAL | Y | Bounded history is not SwayNC parity; native privacy/input and identity semantics unresolved. |
| <a id="prototype-hokum-status"></a> prototype-hokum-status | SwayNC `-swb` status stream | Aggregate polling candidate: Hokum README `:222–259` | PARTIAL | Y | Polling, unread definition, disabled-history state, inhibitors and recovery differ; cannot substitute unchanged. |
| <a id="prototype-hokum-center"></a> prototype-hokum-center | SwayNC `-t` toggle | Explicitly blocked: Hokum README `:261–267` | MISSING | Y | Proven redaction/lock/focus/reopen boundary before public center toggle. |
| <a id="prototype-hokum-actions"></a> prototype-hokum-actions | Notification live action correctness | Remaining identity/press-origin/geometry issues: Hokum README `:142–218` | PARTIAL | Y | Complete lifecycle/input contract; no historical action fabrication. |
| <a id="prototype-hokum-migration"></a> prototype-hokum-migration | DND/style/config/submit callers | Explicitly absent migrations: Hokum README `:287–292` | MISSING | Y | Verified replacements for `-d`, `-rs`, `-R`, `theme-next -n`; one notification server only. |
| <a id="desktop-wayle-interim"></a> desktop-wayle-interim | Alternative Wayle bar preferences | `SC:31–33`; `packages/wayle/.config/wayle/config.toml:29–33,98–105` | PARTIAL | Y | No selected provider/activation; checkout actions remain. Not a third permanent orchestration platform. |

---

## 6. Launcher, provider catalogue and menu dispatch

### Concrete retained provider/action set

The managed Elephant entry point selects these **15 plugins**, not Copilot:

`desktopapplications`, `files`, `clipboard`, `calc`, `runner`, `websearch`, `providerlist`, `todo`, `bookmarks`, `archlinuxpkgs`, `symbols`, `unicode`, `bluetooth`, `menus`, `windows`.

Evidence: `infra/ansible/roles/packages/files/elephant:9–25`; `PR:191–198`.

| Stable ID | Legacy feature / action and evidence | Current actual owner / evidence | Status | Ubuntu | Outstanding exact work / limit |
|---|---|---|---|---|---|
| <a id="launcher-session-owner"></a> launcher-session-owner | Generated Elephant unit and process restarts: `HEAD:scripts/install/setup/user-services.sh:167–265` | Installed Elephant/Walker units: `SC:44–46`; session helper `:18–23` | IMPLEMENTED | Y | Ordered service execution ≠ plugin readiness; one graphical session/user. |
| <a id="launcher-plugin-isolation"></a> launcher-plugin-isolation | Broad legacy plugin/config discovery | Root-owned exact plugin directory and byte composition: `packages/...` entry point at `infra/ansible/roles/packages/files/elephant:14–35` | IMPLEMENTED | Y | Trusted installed plugin execution still real; not a side-effect-free probe. |
| <a id="launcher-socket-recovery"></a> launcher-socket-recovery | Old process-name cleanup/restarts | Lock held over exec; refuses existing socket/path: same entry point `:38–63` | PARTIAL | Y | Old/uncooperative servers and crash sockets require approved inspection/quiescence; no auto-unlink recovery. |
| <a id="launcher-query-navigation"></a> launcher-query-navigation | Mixed obsolete keys/builtins: `HEAD:packages/hyprland/.config/walker/config.toml:37–79` | Escape, arrows/Ctrl-N/P, exact Ctrl-M, resume Ctrl-R, eight Alt quick activations: `W:12–19` | IMPLEMENTED | Y | Actual key precedence/provider conflicts and focus unqualified. |
| <a id="launcher-tab-label-behavior"></a> launcher-tab-label-behavior | Legacy Tab typeahead / Alt label settings | Unsupported in selected release: `PR:236–244` | UNKNOWN | Y | Not established working legacy behavior and not ported; explicit disposition if required. |
| <a id="launcher-applications"></a> launcher-applications | Launch/history/actions legacy builtins `HEAD:...walker/config.toml:314–332` | Start, keep-open, new-instance, pin/unpin/order: `W:135–144` | IMPLEMENTED | Y | Native desktop enumeration, UWSM and launch outcomes. |
| <a id="launcher-files"></a> launcher-files | Legacy finder `HEAD:...walker/config.toml:453–468` | `/`: open/dir/copy path/copy file: `W:40–41,145–150`; Debian fd shim `PR:206–207` | IMPLEMENTED | Y | Actual indexing and privacy scope unqualified. |
| <a id="launcher-runner"></a> launcher-runner | Legacy runner/runprefix files | `>` run/terminal; space argument delimiter: `W:30–38,163–166`; `PR:224–226` | IMPLEMENTED | Y | Real execution/env and history acceptance. |
| <a id="launcher-calc"></a> launcher-calc | Legacy calculator builtin `HEAD:...walker/config.toml:380` | `=` copy/delete/save: `W:52–53,129–133` | IMPLEMENTED | Y | qalc native dependency selected; real result behavior unproved. |
| <a id="launcher-websearch"></a> launcher-websearch | Four legacy engines: `HEAD:...walker/config.toml:510–528` | `@`; Google/DDG/Ecosia/Yandex fresh defaults: `SC:42`; `packages/hyprland/.config/elephant/websearch.toml:4–19` | IMPLEMENTED | Y | Preserve existing user engine order/config; browser provider still missing. |
| <a id="launcher-personal-bookmarks"></a> launcher-personal-bookmarks | Legacy bookmark declarations: `HEAD:...walker/config.toml:334–356` | `%` personal provider: `W:49–50`; `PR:227–231` | IMPLEMENTED | Y | Existing CSV/bookmark data not migrated or overwritten; native acceptance needed. |
| <a id="launcher-shipped-bookmarks"></a> launcher-shipped-bookmarks | Walker/Dragon/GitHub/manual links | `b:` menu: `W:70–71`; `packages/hyprland/.config/elephant/menus/dragon_bookmarks.toml:7–26` | IMPLEMENTED | Y | Browser/default opener still required. |
| <a id="launcher-clipboard-actions"></a> launcher-clipboard-actions | Clipboard builtin `HEAD:...walker/config.toml:398–408` | `:` copy/remove/all/filter/pause/edit: `W:58–59,169–179` | IMPLEMENTED | Y | Native image/text edit and independent history acceptance. |
| <a id="launcher-symbol-unicode"></a> launcher-symbol-unicode | Emoji/symbol builtins `HEAD:...walker/config.toml:432–451` | Symbols `.` and Unicode plugin; select commands `W:43–44,167–168` | IMPLEMENTED | Y | Actual glyph/copy behavior and discoverability unqualified. |
| <a id="launcher-windows"></a> launcher-windows | Legacy window builtin `HEAD:...walker/config.toml:389` | `$` windows focus: `W:61–62,111` | IMPLEMENTED | Y | Compositor window protocol support is required. |
| <a id="launcher-todo"></a> launcher-todo | Legacy provider declarations | `!` create/save/delete/active/done/category/clear: `W:46–47,151–162` | IMPLEMENTED | Y | Persisted user data and native interaction unqualified. |
| <a id="launcher-bluetooth"></a> launcher-bluetooth | Existing plugin composition | Find/pair/trust/connect/disconnect/remove: `W:112–120` | PARTIAL | Y | BlueZ service/adapter and native operations; not fulfilled by plugin archive. |
| <a id="launcher-archpackages"></a> launcher-archpackages | Existing Arch provider | Install/remove/list/refresh/URL: `W:121–128` | NA | N | Naturally unavailable on Debian; no apt/AUR installer equivalence claimed. |
| <a id="launcher-providerlist"></a> launcher-providerlist | Provider discovery | `;`, activation/reload: `W:34–35,110` | IMPLEMENTED | Y | Actual loaded-provider discovery remains native acceptance. |
| <a id="launcher-dragon-menu"></a> launcher-dragon-menu | Dragon theme/background/restart/utilities root | `^` menu: `W:64–65`; `elephant/menus/dragon.toml:7–36` | IMPLEMENTED | Y | Utilities submenu explicitly placeholder, not CLI utility parity. |
| <a id="launcher-keybindings-menu"></a> launcher-keybindings-menu | Legacy keybind viewer | `k` provider and installed command: `W:67–68`; `SC:91` | IMPLEMENTED | Y | Viewer does not resolve duplicate/conflicting compositor bindings. |
| <a id="launcher-theme-gallery"></a> launcher-theme-gallery | Visual gallery, preview/revert/favorite/undo/remove | `W:94–103`; `elephant/menus/dragon_theme_gallery.lua:186–285`; `LIVE:283` | IMPLEMENTED | Y | Composite previews/menu focus/actual operations unqualified. |
| <a id="launcher-theme-controls"></a> launcher-theme-controls | Apply/install clipboard URL/remove/background/update | `W:87–108`; `elephant/menus/dragon_theme.lua:88–140` | IMPLEMENTED | Y | End-to-end menu/Git/network behavior not exercised. |
| <a id="launcher-copilot-plugin"></a> launcher-copilot-plugin | Old Copilot prefix/actions/installers: `HEAD:...walker/config.toml:16,135–137,260` | Explicitly absent from finite plugin set; `LC:110`; `PR:242–244` | INTENTIONALLY RETIRED | Y | Retirement is **only Elephant Copilot plugin/integration**. |
| <a id="launcher-ai-ssh-translate"></a> launcher-ai-ssh-translate | Old builtins AI, SSH, translation: `HEAD:...walker/config.toml:365–378,485–493,537` | Selected release does not support those legacy schemas: `PR:236–244` | LEGACY BROKEN | Y | No established native working evidence; do not count fabricated schema as lost proven functionality. |
| <a id="menu-cli-root"></a> menu-cli-root | Theme/Cursors/Utilities/Update/Setup/Power/Keys/Fonts: `CLI:397–429` | CLI not admitted; several targets checkout-only | MISSING | Y/H | Installed operational command/menu catalogue still needed. |
| <a id="menu-cli-theme-update"></a> menu-cli-theme-update | Theme TUI Update asks host/user: `CLI:365–366`; prompt `:231–238` | `scripts/theme-manager/theme-update:1–3` now takes theme-repository update args | PARTIAL | Y | Reconcile legacy host/user prompt with new live theme updater; distinct from control-plane update. |
| <a id="menu-cli-setup"></a> menu-cli-setup | Setup executes root setup.sh: `CLI:412–414` | Root `setup.sh` absent in inspected tree | LEGACY BROKEN | Y/H | Do not claim this menu ever supplies current managed setup. |
| <a id="menu-cli-utilities-placeholder"></a> menu-cli-utilities-placeholder | Launcher utilities submenu promises future actions | `elephant/menus/dragon_utilities.toml:5–12` contains only “Coming soon” | LEGACY BROKEN | Y | Not NFS/secrets/container/web-app functionality. |

---

## 7. Themes, refresh, wallpaper, typography and application preferences

| Stable ID | Legacy feature / action and evidence | Current actual owner / evidence | Status | Ubuntu | Outstanding exact work / limit |
|---|---|---|---|---|---|
| <a id="theme-catalog-selection"></a> theme-catalog-selection | Legacy direct theme symlink and generated files: `HEAD:scripts/theme-manager/theme-set:154–194` | Qualified shipped/personal catalogue: `TB:61–75`; `LIVE:272` | IMPLEMENTED | Y | Plain slugs prefer personal; clean-home menu selection unqualified. |
| <a id="theme-static-inputs"></a> theme-static-inputs | Stow theme assets | Curated `dragon/theme-inputs`: `SC:52` | IMPLEMENTED | Y | Palette assets grouped as inputs, not individual “features.” |
| <a id="theme-generation-transaction"></a> theme-generation-transaction | Direct legacy per-file writes/symlinks: `HEAD:...theme-set:154–339` | Render identity, generation staging/publication/rollback: `TB:95–114,152–704` | IMPLEMENTED | Y | Ordinary-error recovery is not universal crash atomicity or hostile-writer safety. |
| <a id="theme-shared-lock"></a> theme-shared-lock | Legacy independent theme writers | One persistent lock and installed live API: `TB:727–742` | IMPLEMENTED | Y | Does not coordinate every legacy/external writer automatically. |
| <a id="theme-auto-bootstrap"></a> theme-auto-bootstrap | Legacy post-install forces Tokyo Night: `setup/post-install.sh:66–78` | Managed bootstrap preserves/initializes selection: `TB:196–254`; invoked `install:517`, `RS:289` | IMPLEMENTED | Y | Actual adopted home/legacy selection compatibility requires cutover evidence. |
| <a id="theme-set-live"></a> theme-set-live | Legacy theme-set refresh chain | Installed set wrapper + `LIVE:205–269`; `SC:67,69` | IMPLEMENTED | Y | Publication success and session-refresh success are distinct. |
| <a id="theme-undo"></a> theme-undo | Legacy previous-theme selection | Generation undo/preview-aware history: `LIVE:220–269`; `SC:68` | IMPLEMENTED | Y | Existing legacy history not migrated; fresh native undo acceptance outstanding. |
| <a id="theme-preview-revert"></a> theme-preview-revert | Original preview scripts | Retains original generation/background: `LIVE:214–252`; `SC:76–78` | IMPLEMENTED | Y | Rejects legacy preview markers; no automatic old-history adoption. |
| <a id="theme-favorites-gallery"></a> theme-favorites-gallery | Gallery favorite/composite-preview actions | Installed commands `SC:84–85`; `LIVE:283,434` | IMPLEMENTED | Y | Native preview rendering/menu behavior not run. |
| <a id="theme-install"></a> theme-install | Legacy arbitrary theme Git install script | Explicit Git URL, no existing-dir replacement: `LIVE:321–378`; `SC:86` | IMPLEMENTED | Y | Network/authentication/submodule/content trust not qualified by this audit. |
| <a id="theme-update-owned"></a> theme-update-owned | Legacy theme-update behavior | Clean installer-owned fast-forward only: `LIVE:380–409`; `SC:87` | IMPLEMENTED | Y | Personal unmanaged repositories preserved; no native update run. |
| <a id="theme-remove-recover"></a> theme-remove-recover | Legacy theme removal | Reference checks + move into `.retired`: `LIVE:410–433`; `SC:88` | IMPLEMENTED | Y | Confirm real recovery and previews/wallpaper references before cutover. |
| <a id="theme-next-cycle"></a> theme-next-cycle | Cycle personal theme dirs, call theme-set: `scripts/theme-manager/theme-next:7–43` | Command not admitted; old path assumptions remain | MISSING | Y | Reconcile shipped/personal catalogue and notification caller. |
| <a id="theme-background-select"></a> theme-background-select | Legacy background link change: `HEAD:scripts/theme-manager/theme-bg-next:97–99` | Installed setter and recorded background state: `LIVE:139–164`; `SC:79–83` | IMPLEMENTED | Y | Actual image transition/session behavior unqualified. |
| <a id="theme-background-next-undo"></a> theme-background-next-undo | Next/undo/menu flows | Installed family `SC:79–82`; `LIVE:434` | IMPLEMENTED | Y | Verify retained per-generation backgrounds and external-image references. |
| <a id="theme-wallpaper-owner"></a> theme-wallpaper-owner | Legacy relaunch/kill background process | Owned service/helper: `SC:70–74`; `wallpaper-run:5–15` | IMPLEMENTED | Y | swww optional, swaybg required; unknown previous owner blocks clean cutover. |
| <a id="theme-kitty-refresh"></a> theme-kitty-refresh | Color link + USR1: `HEAD:...theme-set:69,320` | Runtime colors `TB:160`; installed renderer `SC:97`; `LIVE:177` | IMPLEMENTED | Y | Actual Kitty live recoloring unproved. |
| <a id="theme-gtk-css-settings"></a> theme-gtk-css-settings | Legacy GTK base+overlay compose: `HEAD:...theme-set:240–249` | Runtime CSS/settings publication `TB:161–175,477–495` | IMPLEMENTED | Y | Native GTK3/4 consumption and existing personal conflict handling unqualified. |
| <a id="theme-gtk-initialize"></a> theme-gtk-initialize | Mutable base files previously at risk of static ownership | Static defaults + exclusions `SC:55–63`; initialize-if-absent `TB:173–176,293` | IMPLEMENTED | Y | Documented isolated acceptance is not rerun; preserve valid regular/symlink user bases. |
| <a id="theme-darkmode-toggle"></a> theme-darkmode-toggle | Toggle light/dark and edit GTK bases: `scripts/theme-manager/toggle-dark-mode:56–85` | Command not installed; runtime bases now correctly excluded | PARTIAL | Y | Install/reconcile explicit preference action; preserving bases alone does not preserve toggle capability. |
| <a id="theme-gtk-live-refresh"></a> theme-gtk-live-refresh | Legacy app/session refresh | gsettings color-scheme/theme reread: `LIVE:187–202` | IMPLEMENTED | Y | No Nemo restart; failures after generation commit are reported, not whole-session rollback. |
| <a id="theme-btop"></a> theme-btop | Legacy theme link: `HEAD:...theme-set:170` | Initialized preferences/runtime theme `SC:54,64–65,99`; `LIVE:178` | IMPLEMENTED | Y/H | Desktop bootstrap owns generation; headless theme outcome requires separate scope decision. |
| <a id="theme-swaync"></a> theme-swaync | Legacy generated merged CSS and reload | `TB:164,415–436`; `SC:100`; `LIVE:176` | IMPLEMENTED | Y | Native CSS/config reload/state preservation outstanding. |
| <a id="theme-walker"></a> theme-walker | Old layout.toml/CSS links: `HEAD:...theme-set:187–194` | Selected-release structural CSS + runtime current theme: `PR:246–254`; `SC:35–36,102` | IMPLEMENTED | Y | Built-in XML replaces old layout schema; GTK4/native rendering unqualified. |
| <a id="theme-clipse-json"></a> theme-clipse-json | Unsupported legacy TOML/custom theme declarations | Real JSON defaults/theme renderer: `SS:3,7–10`; `SC:101`; `PR:145–163` | IMPLEMENTED | Y | Unsupported fabricated TOML features not copied; real keyboard/TUI behavior unqualified. |
| <a id="theme-waybar-refresh"></a> theme-waybar-refresh | Legacy SIGUSR2 refresh at `HEAD:...theme-set:71` | Runtime CSS publication `TB:167`; static style reload `BAR:2` | PARTIAL | Y | Owner/autohide implementation missing; explicit session refresh chain no longer sends Waybar signal. |
| <a id="theme-zsh-derived"></a> theme-zsh-derived | Autosuggest highlighting | Runtime publication/exclusion: `TB:171,487`; `SC:89`; `ZS:5` | IMPLEMENTED | Y | Verify shell consumer on real interactive session. |
| <a id="theme-wlogout-derived"></a> theme-wlogout-derived | Legacy theme wlogout CSS link: `HEAD:...theme-set:339` | Runtime CSS publication `TB:172,489–495`; exclusion `SC:90` | PARTIAL | Y | Wlogout package/layout not admitted as complete selected runtime. |
| <a id="theme-wayle-retint"></a> theme-wayle-retint | Wayle palette refresh | Installed collaborator `SC:73`; conditional `LIVE:172–173` | PARTIAL | Y | No selected Wayle executable/session owner; not selected replacement completion. |
| <a id="theme-pleamar-retint"></a> theme-pleamar-retint | New selected prototype palette intent | Uninstalled bridge only; prototype README `:334–345` | MISSING | Y | Engine identity/publication/undo integration absent. |
| <a id="theme-sddm-admin"></a> theme-sddm-admin | List/select/install/update SDDM themes: `CLI:291–338` | System Ansible copy/selection: `roles/sddm/tasks/configure.yml:23–57` | PARTIAL | Y | Explicit legacy administrative setters remain separate writers; not retired by removing listing side effects. |
| <a id="theme-plymouth-refresh"></a> theme-plymouth-refresh | Legacy refresh/setup: `install.sh:1125`; `setup/plymouth.sh:24–70` | Base Arch Plymouth task: `roles/base/tasks/plymouth.yml:7–57` | PARTIAL | N | Required package/theme payload and bootloader/initramfs native qualification; not user-theme live owner. |
| <a id="typography-fontconfig"></a> typography-fontconfig | User family/font preferences | `packages/fonts/.config/fontconfig/fonts.conf:1`; mapped `SC:4` | IMPLEMENTED | Y | Real font resolution/fallback proof required. |
| <a id="typography-font-menu"></a> typography-font-menu | Monospace chooser edits Kitty/Alacritty config: `scripts/theme-manager/font-menu:24–50` | Helper omitted; those configs continuously managed (`DC:7,13`) | MISSING | Y | Establish mutable preference boundary before installing old editor-in-place helper. |
| <a id="typography-cursor-menu"></a> typography-cursor-menu | Pick/install/remove cursor themes: `cursors/cursor-menu:7–75` | Helper omitted; Bibata default remains `environment.conf:9–10` | MISSING | Y | Provider + preferences/refresh owner; no implicit retirement. |
| <a id="typography-cursor-mutation"></a> typography-cursor-mutation | Edits environment.conf; gsettings/setcursor: `cursors/set-cursor.sh:16–43` | Same environment file copied by `SC:22` | PARTIAL | Y | Avoid runtime menu competing with static Hyprland ownership. |
| <a id="icons-dragon-user"></a> icons-dragon-user | Legacy icon deployment through installer utility: `install.sh:914` | Ten named PNGs + cache helper: `SC:9–21`; `install:515`; `RS:284` | IMPLEMENTED | Y | Native changed-only cache/application discovery not run here. |
| <a id="icons-terminal-glyphs"></a> icons-terminal-glyphs | Optional icons-in-terminal source: `.zshrc:103`; package declarations | Root not mapped; no additional consumer established | UNKNOWN | Y/H | Decide retained declarations/font need; do not invent missing consumers. |
| <a id="preferences-qt-kvantum"></a> preferences-qt-kvantum | Qt5ct style/font preferences: `packages/qt5ct/.config/qt5ct/qt5ct.conf:1–21` | Root not mapped; Hypr env still selects Kvantum/qt5ct (`environment.conf:16,29–30`) | MISSING | Y | Reconcile Qt5/6 preference owner and selected packages. |
| <a id="preferences-typora"></a> preferences-typora | iA Writer light/dark CSS: `packages/typora/.config/themes/ia_typora.css:1–21` | Root not mapped | MISSING | C | App/font/theme-path relevance needs disposition, not blind path copying. |
| <a id="preferences-xournal"></a> preferences-xournal | Pressure, gestures and toolbar preferences: `packages/xournalpp/.config/settings.xml:4–21` | Root not mapped | MISSING | C | Mutable app preference adoption rather than continuous whole-file overwrite. |

---

## 8. Media, input, session, hardware, network and security

| Stable ID | Legacy feature / action and evidence | Current actual owner / evidence | Status | Ubuntu | Outstanding exact work / limit |
|---|---|---|---|---|---|
| <a id="capture-satty-save"></a> capture-satty-save | Region/output screenshot, Satty annotation, file+clipboard save: `scripts/theme-manager/screenshot:5–27` | Helper omitted; selected flow covers Swappy only | MISSING | Y | Preserve this distinct command if retained; Satty provider not selected. |
| <a id="capture-record-region-output"></a> capture-record-region-output | Toggle recording; region/output MP4: `scripts/theme-manager/screenrecord:5–32` | Helper and wl-screenrec provider not selected | MISSING | Y | Recording is not covered by screenshot provider closure. |
| <a id="media-local-controls"></a> media-local-controls | Volume cap/mute/play/next/previous/WOB: `scripts/utilities/moonlight-media:25–43` | Helper omitted; full PipeWire/playerctl/pamixer stack outside selected session | MISSING | Y | Declare/install audio session stack and helper. |
| <a id="media-moonlight-forward"></a> media-moonlight-forward | Active Moonlight window → remote media command: same helper `:14–15` | No managed helper/key provisioning | MISSING | C | Preserve required remote capability with explicit endpoint/key ownership; no SSH performed. |
| <a id="audio-pipewire-session"></a> audio-pipewire-session | Legacy PipeWire/ALSA/Pulse/WirePlumber: `D:393–399,597–602,612` | Legacy base groups not selected | MISSING | Y | Installed host audio may conceal this gap; provide service/session ownership. |
| <a id="input-fcitx-config"></a> input-fcitx-config | Input method config/frontends/autostart | `DC:16`; `D:274–280`; `AUTO:17` | IMPLEMENTED | Y | Real Wayland/Qt/GTK input and font support unqualified. |
| <a id="input-layout-touchpad"></a> input-layout-touchpad | US/PT, compose/menu, repeat, flat acceleration, touchpad gestures: `input.conf:6–59` | Static Hypr tree `SC:22` | IMPLEMENTED | Y | Device-native qualification required. |
| <a id="input-console-detect"></a> input-console-detect | vconsole → keyboard.local.conf generation: `setup/keyboard.sh:11–42` | Runtime file excluded `SC:25`; generator not installed/owned | MISSING | Y | Choose explicit system/static/runtime owner; exclusion is correct but does not generate keyboard policy. |
| <a id="input-apple-fn"></a> input-apple-fn | Detect Apple keyboard and hid_apple fnmode=2: `setup/keyboard.sh:46–58` | No managed owner | MISSING | C | Hardware-specific disposition/provider and initramfs implications. |
| <a id="input-apple-display"></a> input-apple-display | Apple-display brightness helper: `scripts/tools/bin-links.manifest:30` | Helper not admitted | MISSING | C | Hardware qualification and installed command boundary. |
| <a id="display-default-layout"></a> display-default-layout | Preferred auto scale + local monitor overlay: `monitor.conf:12–29` | Static default; mutable overlay excluded `SC:26` | IMPLEMENTED | Y | Default fallback not dynamic monitor parity. |
| <a id="display-dynamic-layout"></a> display-dynamic-layout | Detect/mode/scale/topology/watch: `scripts/theme-manager/dynamic-monitors:150–344` | Unit/helper missing; autostart checkout fallback remains `AUTO:14` | MISSING | Y | Curated installed owner, hotplug/reload/recovery qualification. |
| <a id="display-workspace-indicator"></a> display-workspace-indicator | Legacy setup enablement: `setup/user-services.sh:72–80` | Runtime output excluded `SC:27`; no admitted indicator unit/helper | UNKNOWN | Y | Establish retained behavior and real implementation/provider; do not count dead setup reference as proven feature. |
| <a id="idle-timeout-policy"></a> idle-timeout-policy | DPMS 300s, lock 600s, suspend 1800s; lock-before-sleep: `hypridle.conf:4–28` | Static config + selected daemon | IMPLEMENTED | Y | Inhibitors, resume, real authentication and suspend qualification. |
| <a id="idle-toggle-status"></a> idle-toggle-status | Toggle daemon / status: `scripts/theme-manager/toggle-idle:15`; `BAR:77–84` | Helpers omitted | MISSING | Y | Cohesive runtime toggle/status/owner. |
| <a id="session-power-menu"></a> session-power-menu | Wleave→Wlogout→gum fallback: `scripts/theme-manager/power-menu:14–39` | Wleave config mapped `SS:6`; executables/helper not selected | PARTIAL | Y | Select one supported UI/CLI owner; avoid accidental fallback dependency. |
| <a id="session-power-actions"></a> session-power-actions | Lock/hibernate/logout/shutdown/suspend/reboot with l/h/e/s/u/r: `packages/wleave/.config/wleave/layout.json:5–44` | Static layout only | PARTIAL | Y | Program/provider and native actions; TUI fallback lacks Hibernate. |
| <a id="session-lock-pam"></a> session-lock-pam | Manual legacy PAM install: `setup/install-pam-hyprlock.sh:15–46` | No base non-fingerprint managed PAM: `LC:124` | PARTIAL | Y | Inspect package-supplied PAM on admitted distro; do not overwrite blindly. |
| <a id="security-polkit-admin"></a> security-polkit-admin | System Stow wheel rule | Ansible admin identities: `roles/base/tasks/configure.yml:88–107`; Ubuntu host vars `:11–12` | IMPLEMENTED | Y | Correct sudo identity does not provide graphical agent or native auth proof. |
| <a id="security-firewall-defaults"></a> security-firewall-defaults | First-run deny-in/allow-out/SSH/enable: `first-run.sh:40–70` | UFW tasks exist but default **false**: `roles/base/defaults/main.yml:4`; configure `:109–133` | PARTIAL | Y/H | Explicit policy disposition: current managed defaults silently differ from legacy first-run intent. |
| <a id="security-secrets-menu"></a> security-secrets-menu | Setup/create/install/SSH/API/edit/decrypt/verify/keygen/backup: `CLI:122–177` | `scripts/utilities/secrets.sh` absent; README age/sops claims `:8,45` | LEGACY BROKEN | Y/H | Define actual secret provisioning/authentication owner; README is not implementation. |
| <a id="security-private-ssh"></a> security-private-ssh | Legacy secret installation references | Private keys excluded: `GS:11–15` | PARTIAL | Y/H | Exclusion prevents accidental distribution but supplies no encrypted private-key installation. |
| <a id="security-ssh-public-config"></a> security-ssh-public-config | Public keys/config/known-host payload | `GS:6–10` | IMPLEMENTED | Y/H | User-specific trust/auth data and target applicability require review; no SSH test. |
| <a id="security-gcr-agent"></a> security-gcr-agent | Legacy enabled GCR socket symlink | Hypr env `environment.conf:55`; shell conditional `profile.zsh:181–190`; no curated socket activation | PARTIAL | Y/H | Actual agent/unit/unlock and socket environment contract. |
| <a id="security-fido2-sudo"></a> security-fido2-sudo | Enroll/remove U2F sudo/PAM: `scripts/hardware/fido2:27–50` | Helper/managed role absent | MISSING | C | Hardware enrollment and privileged policy need explicit retained scope and safe recovery. |
| <a id="security-fingerprint"></a> security-fingerprint | Install/enroll/verify/sudo/polkit: `scripts/hardware/fingerprint:25–56` | Optional fingerprint role; active group empty `inventory/hosts.yml:43–44` | NA | C | No active-four fingerprint claim; archived capability remains separate. |
| <a id="system-timezone-ntp"></a> system-timezone-ntp | Legacy geo-detect/first-run time: `first-run.sh:80–127` | Declared timezone + drift-only NTP: `roles/base/tasks/configure.yml:2–54` | IMPLEMENTED | Y/H | Intentional declared policy differs from auto-geolocation; container disables time management. |
| <a id="system-clock-menu-update"></a> system-clock-menu-update | Waybar right-click timezone helper: `BAR:143` | Referenced `~/.local/share/dragon/bin/dragon-cmd-tzupdate` not supplied by curated family | LEGACY BROKEN | Y | Do not count as implemented manual timezone action. |
| <a id="system-pacman-ui"></a> system-pacman-ui | Legacy enables literal `ILoveCandy`: `scripts/install/setup/pacman-tweaks.sh:11–14` | Same declarative literal `ILoveCandy`: `infra/ansible/roles/base/tasks/configure.yml:70–74` | IMPLEMENTED | N | Same option; no confirmed spelling/case mismatch. Native pacman behavior unqualified; Arch-only, not applicable to Ubuntu. |
| <a id="system-pacman-downloads"></a> system-pacman-downloads | Legacy pacman configuration | Declarative Color, `ILoveCandy`, ParallelDownloads: `roles/base/tasks/configure.yml:56–86` | PARTIAL | N | Literal comparison does not establish native behavior; no pacman parser run. Arch-only, not applicable to Ubuntu. |
| <a id="system-multilib"></a> system-multilib | Legacy steam setup `setup/steam.sh:11–14` | No managed enabling task identified | MISSING | N | Arch-only repository policy. |
| <a id="system-printing"></a> system-printing | CUPS packages and enable service: `D:359–361,569–571`; `setup/system-services.sh:14–16` | Not selected/activated for Ubuntu | MISSING | Y | Printing outcome requires packages, service and per-user integration. |
| <a id="system-bluetooth-service"></a> system-bluetooth-service | Legacy generic activation: `setup/system-services.sh:14` | Firedragon ASUS role service list `roles/asus_laptop/defaults/main.yml:39–44`; Ubuntu lacks selected activation | PARTIAL | Y | BlueZ archive dependency ≠ enabled service on Ubuntu. |
| <a id="system-network-manager"></a> system-network-manager | Firedragon enables NM: `hosts/firedragon/setup.sh:240–244` | ASUS role activates NM; generic networkmanager group empty `inventory/hosts.yml:66–67` | PARTIAL | Y | Explicit Ubuntu network backend/activation ownership. |
| <a id="system-iwd"></a> system-iwd | Legacy generic enablement: `setup/system-services.sh:16` | Optional iwd role, active group empty `inventory/hosts.yml:64–65` | PARTIAL | C | Choose one networking policy; avoid blindly enabling both backends. |
| <a id="system-samba-usershare"></a> system-samba-usershare | Group/directory/config/user/service setup: `setup/samba-usershare.sh:24–178` | Optional package group only `D:648–650`; no active managed usershare owner | MISSING | C | Optional SMB disposition; permissions/groups/config/service are distinct outcomes. |
| <a id="system-mime-defaults"></a> system-mime-defaults | Images/PDF/browser/protocols/video defaults: `setup/default-apps.sh:27–64` | Curated `.desktop` entries only `SC:5–9` | MISSING | Y | Declare/apply MIME and default-browser bindings without taking personal mutable state accidentally. |
| <a id="hardware-amd-driver"></a> hardware-amd-driver | Host AMD packages/config/modules/services | `roles/amd_gpu/tasks/configure.yml:26–81`; host package group `D:69–97` | IMPLEMENTED | N | Firedragon native kernel/resume/graphics qualification required. |
| <a id="hardware-amd-pstate"></a> hardware-amd-pstate | Legacy `amd_pstate=active amdgpu.modeset=1`: `system-config.sh:90–105` | `roles/amd_gpu/defaults/main.yml:12–13` includes only modeset | PARTIAL | N | Explicit retain/retire AMD CPU policy; cannot silently omit. |
| <a id="hardware-amd-corectrl"></a> hardware-amd-corectrl | Legacy CoreCtrl polkit rule: `hosts/firedragon/setup.sh:530–547` | CoreCtrl package selected; managed AMD polkit list empty `defaults/main.yml:25` | PARTIAL | N | Reconcile retained privileged GPU-control outcome. |
| <a id="hardware-asus-platform"></a> hardware-asus-platform | WMI/modules/backlight/ACPI/performance: `hosts/firedragon/setup.sh:706–827` | ASUS managed files/kernel params/profile: `roles/asus_laptop/defaults/main.yml:5–44`; tasks `:34–78` | PARTIAL | N | System pieces present; user `kbd-backlight` helper not admitted. |
| <a id="hardware-asus-suspend"></a> hardware-asus-suspend | Lid/sleep/AX210/runtime-PM hooks: `hosts/firedragon/setup.sh:554–689` | ASUS file mappings `defaults/main.yml:14–28`; AMD services | IMPLEMENTED | N | Real suspend/resume/Bluetooth recovery not proven. |
| <a id="hardware-tlp-policy"></a> hardware-tlp-policy | TLP services/conflicts/config: `hosts/firedragon/setup.sh:176–219` | `roles/tlp/tasks/configure.yml:10–41` | IMPLEMENTED | N | Native policy/conflict/hibernate acceptance needed. |
| <a id="hardware-battery-monitor"></a> hardware-battery-monitor | UPower thresholds/critical action timer: `battery-monitor:58–141`; host setup `:417–458` | Monitor/timer/helper not admitted | MISSING | C | Retained warning/action and powersave behavior, not just bar percentage. |
| <a id="hardware-powersave-restore"></a> hardware-powersave-restore | Save/restore brightness/radios/TLP/ASUS/PPD: `scripts/hardware/power-saving-mode:19–239` | Helper not admitted | MISSING | C | Runtime reversible state owner and privileged permissions. |
| <a id="hardware-thermal-profile"></a> hardware-thermal-profile | Initialize/cycle power/liquidctl profiles: `scripts/hardware/thermal-profile-cycle:27–90` | Only thermal readout admitted `SC:96` | MISSING | C | Profile owner/provider differs between laptop and archived cooler host. |
| <a id="hardware-hibernation"></a> hardware-hibernation | Legacy hibernation setup invoked `hosts/firedragon/setup.sh:698` | Selected role `infra/ansible/playbooks/edge-cases.yml:13–19`; role helper | IMPLEMENTED | N | Swap/resume UUID/offset/boot/initramfs and real resume remain native gates. |
| <a id="hardware-bootloader-helper"></a> hardware-bootloader-helper | Shared GRUB/Limine/etc updates: `scripts/lib/bootloader.sh`; `system-config.sh:102` | Same helper installed by base/AMD/ASUS roles: respective configure tasks `:18–24` | PARTIAL | C | Retained shared payload, not obsolete wholesale; bootloader-specific qualification required. |
| <a id="network-netbird-install"></a> network-netbird-install | Legacy host now skips retired installer: `hosts/microdragon/setup.sh:45–47` | Ansible upstream installer owner: `roles/netbird/tasks/install.yml:2–15` | PARTIAL | N/H | Moving installer is not pinned/reproducible; native install/service qualification absent. |
| <a id="network-netbird-route-dns"></a> network-netbird-route-dns | Microdragon forwarding: `hosts/microdragon/setup.sh:54–59` | Service/stub/sysctl: `roles/netbird/tasks/configure.yml:2–61` | IMPLEMENTED | N/H | Login/enrollment/routes/actual connectivity are separate manual/native requirements. |
| <a id="network-netbird-auth"></a> network-netbird-auth | README tells user to run netbird/login: `README.md:302–304` | No automated enrolled identity established | PARTIAL | C/H | Do not equate installed daemon with joined working VPN. |
| <a id="network-resolved-home-dns"></a> network-resolved-home-dns | Firedragon dispatcher/resolved policy: `hosts/firedragon/setup.sh:231–374` | Resolved role `tasks/configure.yml:18–32`; ASUS dispatcher `defaults/main.yml:11–13` | IMPLEMENTED | N | Real resolver transitions/home network/recovery unqualified. |
| <a id="network-nfs-manage"></a> network-nfs-manage | Add/replace/update/remove fstab + automount/status/test: `scripts/utilities/nfs.sh:354–699` | No managed system/helper installation owner | MISSING | Y/H | Preserve command modes, backups/conflict handling, mount dependencies and user tooling activation. |
| <a id="network-nfs-tooling"></a> network-nfs-tooling | Mounted NFS tools/Flutter/Android PATH with precmd refresh: `packages/zsh/.config/zsh/hosts/shared/nfs-common.zsh:97–152` | Shared shell file copied by `ZS:4`; host hook applicability remains | PARTIAL | Y/H | Provision mounts/tools separately and verify selected host actually sources shared logic. |

**Editorial correction to the producer's pacman rows:** the coordinator checked both files and this synthesis narrowly reread the same lines. Both literally contain `ILoveCandy`. There is no substantiated option mismatch. The source implementation exists; native pacman behavior remains unqualified. The original immutable stdout is retained unchanged. No pacman command was run.

---

## 9. Shell, editors, development, Git, containers and backup

| Stable ID | Legacy feature / action and evidence | Current actual owner / evidence | Status | Ubuntu | Outstanding exact work / limit |
|---|---|---|---|---|---|
| <a id="shell-account-zsh"></a> shell-account-zsh | Legacy shell setup/chsh flow: `install.sh:971–978` | Declared shell validated/executable/registered then account set: `roles/users/tasks/accounts.yml:15–61` | IMPLEMENTED | Y/H | Numeric account authority and native account transition remain qualification concerns. |
| <a id="shell-startup-config"></a> shell-startup-config | Zsh env/profile/init/functions: `.zshrc:19–23,73–108` | `ZS:2–8` | IMPLEMENTED | Y/H | Interactive TTY behavior and installed collaborators unqualified. |
| <a id="shell-zinit-plugins"></a> shell-zinit-plugins | First-interactive clone; p10k/highlighting/completions/autosuggest/fzf-tab/vi/history: `.zshrc:26–62` | Same copied runtime bootstrap | PARTIAL | Y/H | Network/moving plugin inputs not reproducibly managed; offline clean-home behavior unproved. |
| <a id="shell-fzf-completion"></a> shell-fzf-completion | Init/completion/FZF: `.zshrc:23`; aliases `:81–89` | Whole zsh config mapped `ZS:4`; fzf selected | IMPLEMENTED | Y/H | Native helper/preview dependencies still vary. |
| <a id="shell-cli-aliases"></a> shell-cli-aliases | lsd/bat/fdfind/lazygit/package-manager/GitHub-account aliases: `aliases.zsh:44–140` | Static Zsh owner `ZS:4` | PARTIAL | Y/H | Conditional aliases do not install eza/lazygit/gh/diff tools. |
| <a id="shell-file-utilities"></a> shell-file-utilities | smart move/copy/extract/backup/find/trash/untrash/open: `functions/file-utils.zsh:37–251` | Copied by `ZS:4` | IMPLEMENTED | Y/H | Helper dependency/native semantics not executed. |
| <a id="shell-rm-bg-canonical"></a> shell-rm-bg-canonical | Hardened background remove: `functions/rm-bg.zsh:48–142` | Same canonical file via `ZS:4` | IMPLEMENTED | Y/H | Preserved; no modification, execution or retirement implied. |
| <a id="shell-git-utilities"></a> shell-git-utilities | Push/update/quick/status/rebase/branch/log/undo/archive/sync/git-safe: `functions/git-utils.zsh:36–463` | Same mapped Zsh directory | IMPLEMENTED | Y/H | Real repository mutations not tested; preserve their separate safety contracts. |
| <a id="shell-app-launchers"></a> shell-app-launchers | fm/term/web/edit/img/video/pdf/calc/screenshot/sysmon/killapp: `functions/app-launchers.zsh:47–307` | Same mapped Zsh directory | PARTIAL | Y/H | Many underlying GUI applications not selected; copied functions are not end-to-end support. |
| <a id="shell-ssh-tint"></a> shell-ssh-tint | SSH host-fingerprint-derived Kitty tint/cache/watch: `functions/ssh-tint.zsh:19–172` | Same mapped function file | IMPLEMENTED | Y/H | Real SSH/Kitty interaction not exercised. |
| <a id="shell-host-personalization"></a> shell-host-personalization | Firedragon env/functions/NFS hooks | `ZS:6–8`; actual files under `hosts/firedragon/dotfiles/.config/zsh/` | IMPLEMENTED | N | These are curated shell overlays, not a nonexistent complete host Hypr overlay. |
| <a id="dev-go-bootstrap"></a> dev-go-bootstrap | Latest Go download/install; remove distro Go: `DI:1249–1355` | No managed Go runtime provider | MISSING | Y/H | Define required per-host version/ownership; do not preserve moving/unpinned destructive replacement. |
| <a id="dev-rust-tools"></a> dev-rust-tools | Cargo installs lsd/bat/rg/zoxide/eza/dua/delta: `DI:1428–1437` | Some native packages; no equivalent per-host runtime/tool bootstrap | PARTIAL | Y/H | Debian selected core omits several tools; desktop compiler recipe is not user Rust environment. |
| <a id="dev-node-fnm"></a> dev-node-fnm | Install fnm + latest Node LTS: `DI:1658–1674` | Shell detects existing fnm only: `profile.zsh:101–105,165–169` | MISSING | Y/H | Runtime provider, version and repeat-convergence owner. |
| <a id="dev-python-pipx"></a> dev-python-pipx | Poetry/Black/Flake8/MyPy install/upgrade: `DI:1677–1690`; `D:751–752` | pipx package only for selected `dev`; no tool convergence | PARTIAL | Y/H | Install retained tools; opencode-runtime selects core only. |
| <a id="dev-ruby-bundler"></a> dev-ruby-bundler | gem install bundler: `DI:1698` | Conditional rbenv init only `profile.zsh:119–120` | MISSING | Y/H | Ruby/runtime/Bundler requirements and ownership. |
| <a id="dev-mise"></a> dev-mise | Legacy `mise.run` installation: `DI:980–997`; `D:734–736` | Not selected/provider-managed | MISSING | Y/H | Explicit retained tool manager contract; shell detection ≠ install. |
| <a id="dev-additional-binaries"></a> dev-additional-binaries | Go lazygit/additional tools: `DI:1384–1427`; Debian binary adapters `:905–919` | Partial native coverage; Debian lazygit/difftastic not selected | PARTIAL | Y/H | Reconcile actual retained tools rather than keep @latest downloads. |
| <a id="dev-editor-neovim"></a> dev-editor-neovim | Neovim + Kickstart config | `DC:2`; native `D:518` | IMPLEMENTED | Y/H | Native Neovim API/version and clean plugin bootstrap unqualified. |
| <a id="dev-nvim-lsp-format"></a> dev-nvim-lsp-format | Mason/LSP/blink/Conform/Treesitter: `nvim/init.lua:432–445,637–696,704–745,908–928` | Config copied; runtime downloads/builds remain editor-owned | PARTIAL | Y/H | Language runtimes/compiler/network/version requirements not fully managed. |
| <a id="dev-nvim-optional-debug"></a> dev-nvim-optional-debug | DAP module file: `lua/kickstart/plugins/debug.lua:11–143` | Copied under DC root | UNKNOWN | Y/H | File presence is not proof module is enabled; separate active imports before claiming debugging support. |
| <a id="dev-nvim-ai"></a> dev-nvim-ai | CodeCompanion/OpenCode/snacks/Markview plugins: `lua/custom/plugins/codecompanion.lua:2–81`; sibling plugin files | Same config mapped `DC:2` | PARTIAL | Y/H | External executable/auth/model/network collaborators unprovided/unqualified. |
| <a id="dev-zed-ai"></a> dev-zed-ai | Copilot chat/edit predictions: `packages/zed/.config/zed/settings.json:22–40` | Static settings mapped `DC:10` | PARTIAL | Y/H | Zed executable/auth not supplied. **Copilot integrations preserved**, not retired with Elephant plugin. |
| <a id="dev-opencode-config"></a> dev-opencode-config | Provider/MCP/agent/command/skill/TUI config: `packages/opencode/.config/opencode/opencode.json:3–173` | `DC:3–6,18–20` | PARTIAL | Y/H | Executable, local proxy, MCP executables, npx/uvx/auth/model availability not provisioned by copying config. |
| <a id="dev-opencode-copilot"></a> dev-opencode-copilot | github-copilot provider/proxy configuration: same JSON `:6–12` | Preserved in mapped config | PARTIAL | Y/H | Explicitly outside Elephant Copilot retirement. |
| <a id="dev-terminals"></a> dev-terminals | Kitty/Alacritty preferences and mappings | `DC:7–8,13–14` | PARTIAL | Y/H | Kitty selected; Alacritty executable not supplied; runtime font edits conflict with static files. |
| <a id="dev-tmux"></a> dev-tmux | tmux configuration | `DC:9`; native `D:539` | IMPLEMENTED | Y/H | Actual terminal/key/session compatibility unqualified. |
| <a id="dev-lazygit"></a> dev-lazygit | Lazygit configuration | `DC:11`; Arch core `D:50` | PARTIAL | Y/H | Debian program missing from selected core; config not sufficient. |
| <a id="git-config-pager"></a> git-config-pager | Legacy diff-so-fancy/diff tools | Installed defensive pager: `GS:4`; `packages/git/.config/git/config:16` | IMPLEMENTED | Y/H | Fallbacks protect display; they do not provide all retained diff tools. |
| <a id="git-github-auth"></a> git-github-auth | GitHub/Gist helper reset + absolute gh: `packages/git/.gitconfig:6–11` | Config mapped `GS:2`; Debian gh extra unselected `D:720–722` | PARTIAL | Y/H | Supply safe authentication contract; do not simply remove reset and leak credentials to other helpers. |
| <a id="git-libsecret-auth"></a> git-libsecret-auth | Generic helper: `packages/git/.config/git/config:76–77` | Config mapped `GS:3`; libsecret dependency not selected desktop base | PARTIAL | Y/H | Validate distro helper path/provider and precedence/user include behavior. |
| <a id="git-identity-personalization"></a> git-identity-personalization | Legacy interactive username/email setup: `setup/user-config.sh:11–30` | No equivalent managed interactive identity owner identified | UNKNOWN | Y/H | Preserve personal includes; define declared versus user-owned identity, not fabricated defaults. |
| <a id="git-gh-branch-extension"></a> git-gh-branch-extension | List/create/delete/rename remote branches: `packages/gh-extensions/.../gh-branch:5–21` | Package root not mapped; gh absent Debian selection | MISSING | Y/H | Install retained extension and authenticated gh boundary. |
| <a id="containers-docker-engine"></a> containers-docker-engine | Legacy packages + enable service/socket: `D:362–364,572,617–623`; `setup/system-services.sh:44–50` | Not in active selected session; no generic Docker activation role | MISSING | Y/H | Engine/group/socket/security/Compose ownership; preinstalled host engine is not product parity. |
| <a id="containers-db-menu"></a> containers-db-menu | `CLI:197–198,491–493` executes docker-dbs.sh | Target script absent | LEGACY BROKEN | Y/H | Not an established legacy database-container implementation. |
| <a id="containers-runtime-profile"></a> containers-runtime-profile | Legacy headless/minimal container fixture | Explicit local container and no time management: `host_vars/opencode-runtime.yml:8–20`; upgrade gate `:15–20` | IMPLEMENTED | H | Clean container acceptance still required; no complete dev runtime from core-only plan. |
| <a id="backup-file-command"></a> backup-file-command | Shell file backup function: `functions/file-utils.zsh:132` | Mapped by `ZS:4` | IMPLEMENTED | Y/H | A file backup utility is not system/data disaster recovery. |
| <a id="backup-installer-conflicts"></a> backup-installer-conflicts | Fresh/conflict/host-dotfile backups: `install.sh:535–707,785–842` | Managed source rollback/recovery, not target-home backup equivalent | PARTIAL | Y/H | Explicit target cutover backup/restore and retention. |
| <a id="backup-secrets"></a> backup-secrets | Secrets backup menu: `CLI:176–177` | Missing secrets.sh | LEGACY BROKEN | Y/H | No implemented secret backup/restore proof. |
| <a id="backup-host-data"></a> backup-host-data | No comprehensive data-backup implementation established in examined roots | No managed backup owner identified | UNKNOWN | Y/H | Do not invent restic/borg/remote backup support from generic rsync availability. |
| <a id="utilities-webapps"></a> utilities-webapps | Create/remove browser desktop launchers/icons: `scripts/utilities/web-apps.sh:11–49`; `CLI:79–104` | Helper not admitted; Chromium dependency not selected | MISSING | Y | Source user-created launchers/icons separately from statically curated icons. |

---

## 10. Archived hosts and optional scope — not active-four completion

| Stable ID | Source evidence / capability | Current managed relation | Status | Ubuntu | Required treatment |
|---|---|---|---|---|---|
| <a id="archived-dragon-workstation"></a> archived-dragon-workstation | `hosts/legacy/dragon/setup.sh`; workstation package group `D:170–194` | Not active inventory `inventory/hosts.yml:4–69` | NA | N | Preserve reference; no active qualification obligation inferred. |
| <a id="archived-dragon-cooler-led"></a> archived-dragon-cooler-led | `hosts/legacy/dragon/liquidctl-dragon.service`, `dynamic_led.service`, `dynamic_led.py` | Optional AIO role, empty active group `inventory/hosts.yml:48–49` | NA | N | Do not delete live shared thermal helpers merely because originated here. |
| <a id="archived-goldendragon-nvidia"></a> archived-goldendragon-nvidia | NVIDIA/laptop groups `D:112–134`; archived setup | NVIDIA group empty `inventory/hosts.yml:50–51` | NA | N | Retain reference, no claimed active GPU qualification. |
| <a id="archived-goldendragon-fingerprint"></a> archived-goldendragon-fingerprint | Archived PAM/fingerprint setup: `hosts/legacy/goldendragon/setup.sh:104–169` | Optional role, empty active fingerprint group | NA | N | Source role presence ≠ enrolled/authenticated host. |
| <a id="archived-goldendragon-vpn"></a> archived-goldendragon-vpn | Archived OpenFortiVPN/Pangolin recovery material | Optional fortinet group empty `inventory/hosts.yml:58–59` | NA | C | Separate explicit retained fleet requirement from historical setup. |
| <a id="optional-v4l2loopback"></a> optional-v4l2loopback | Legacy package `D:668`; optional role `edge-cases.yml:21–27` | Active group empty `inventory/hosts.yml:60–61` | NA | C | Required only when selected; kernel/module/native acceptance then binding. |
| <a id="optional-power-acpi"></a> optional-power-acpi | Power-sleep/iwd/NM/ACPI roles: `edge-cases.yml:29–59` | Corresponding active groups empty `inventory/hosts.yml:62–69` | NA | C | Do not count unselected roles as host outcomes. |
| <a id="optional-gestures"></a> optional-gestures | Host gesture setup function: `hosts/firedragon/setup.sh:834`; extra `D:102–104` | Unselected extra; ledger says dead setup reference `LC:117` | UNKNOWN | N | Native plugin/package behavior not established; owner disposition before retirement. |
| <a id="optional-mobile-profile"></a> optional-mobile-profile | Isolated poco-x3-pro workflow: `LC:53`; `scripts/mobile/` | Separate mobile manifests, not Ansible fleet | NA | C | Preserve unrelated mobile work; not evidence for Ubuntu desktop parity. |

---

## 11. Concrete broken/declarative legacy paths

These must **not** inflate a “working legacy features lost” count:

1. **Secrets management menu:** `scripts/utilities/secrets.sh` is absent, despite menu and README claims.
2. **Database-container menu:** `scripts/utilities/docker-dbs.sh` is absent.
3. **Dragon Setup menu:** root `setup.sh` is absent.
4. **Launcher Utilities:** explicitly “Coming soon,” with no actions.
5. **Mixed Walker builtins:** AI/SSH/translation and obsolete key schemas are not supported by the selected Walker release; prior native functionality was not established.
6. **Clipse TOML features:** unsupported by selected Clipse’s actual JSON loaders; old setup still refers to removed TOML and missing test/helper paths.
7. **Timezone clock action:** referenced Dragon command is not supplied by the curated product.
8. **Legacy absolute/system symlinks:** hardware package contains account-specific polkit and system-unit links. These are not portable payloads to copy wholesale.
9. **Documented CLI routes are not sufficient proof:** for example README’s `dragon-cli setup` does not establish a valid direct dispatch or existing target.

Other source conflicts are real but their exact live precedence remains **unqualified**, notably:

- `Super+C`: close active window **and** universal copy.
- `Super+Tab`: group-next **and** monitor-next.
- `Super+Shift+M`: logout **and** minimized-workspace toggle.
- `Super+O`: described as reload/restart, but configured Waybar USR2 action is hide.

---

## 12. Real cutover blockers

1. **Whole retained capability selection is incomplete.** Provider closure covers selected launcher/session inputs, not omitted browser, Yazi, audio stack, recording, printing, Docker, MIME or developer runtimes.
2. **Clean-home session still depends on uninstalled/checkout-only helpers.** Particularly Waybar owner, dynamic monitors, polkit agent, power/idle/thermal/battery actions and Dragon CLI.
3. **Pleamar/Hokum are not deployable replacements yet.** Providers, session ownership, theme publication, notification-center toggle/status semantics, keyboard/focus/input and native lifecycle qualification remain open.
4. **Authentication/security gaps remain.** Debian `gh` helper dependency, generic libsecret path/provider, private-key provisioning, keyring/GCR ownership, hyprlock PAM and firewall-default disposition.
5. **Target adoption/recovery is not established.** Source-journal protections and private synthetic research do not supply trusted Stow-home enrollment, rollback or coordinated-writer cutover.
6. **Native platform facts and acceptance are missing.** Supported launcher plan is Linux **x86_64/glibc ≥2.39**, Arch family or **Debian 13 / Ubuntu 26.04**; unsupported architectures/releases are not covered.
7. **Legacy acceptance and execution remain.** Docker/VM CI still installs legacy flows; deletion must follow equivalent managed acceptance, then qualification of the **final post-deletion revision across all four active hosts**.

## 13. Coverage limits and follow-up blindspots

This is a broad operational source catalogue, **not an assertion that every file or dependency has been exhaustively proven**. Remaining inspection/qualification boundaries include:

- Every editor keymap/plugin’s active-load status and external runtime/version requirements.
- Every OpenCode skill/agent/plugin’s external services, local tools and authentication.
- Complete recursive MIME associations, hidden launchers and application-specific mutable preferences.
- Bootloader/encryption/Secure Boot/filesystem/account facts on actual targets.
- Hardware model-specific power, radio, graphics, thermal, suspend and hibernation behavior.
- Complete security review of legacy installers, arbitrary theme contents and runtime scripts.
- Atomicity/durability, ACL/xattr preservation, source aliases, malicious/concurrent same-UID writers and interruption topology.
- Actual legacy deployment/version evidence: source declarations and historical documentation do not prove a feature worked on a host.
- Pacman-option source comparison is normalized above; native behavior remains unqualified, not a confirmed failure.

**No product source was changed, no nested workers were started, and no runtime or target operation ran.**

## 14. Provenance and command appendix

The full final-text report above was extracted from the last JSON event with `type=text`, using only `part.text`, from this immutable local producer stdout:

`/home/ubuntu/.local/share/opencode/shell/0192587d635eb4e937d8724a867f532aa2471073/sh_1c2318fe6001oAMeeiSPQLt5Sl.out`

Producer session: `ses_e3dce6f50ffe4xmjeMrd0Td2O0`. The source audit's commands were observational Git metadata/status/diff and HEAD reads, scoped source/file/symlink inventories, and directory/source reads. Exact invocations and outputs remain in that stdout's tool events; they are **not copied here as raw streams or represented as synthesis checks**. The final report did not give a standalone command transcript, so none is reconstructed or invented. Its line citations, dirty-tree boundaries, blindspots and worker metadata remain above.

The synthesis additionally read only the two pacman line ranges identified in the correction, the lifecycle contract, audit reports, and Git/worktree metadata. It did not execute product helpers, package resolvers, tests or host probes. See [README](README.md#synthesis-validation) for document-only validation.
