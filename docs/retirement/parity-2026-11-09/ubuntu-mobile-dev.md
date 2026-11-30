# ubuntu-mobile-dev: read-only host parity audit

> Dated observations, not deployment or functional acceptance. [Reading guide](README.md) · [source catalogue](legacy-to-managed.md) · [joined matrix](matrix.md).
>
> This edited copy retains the producer's observations, except for a removed
> retired-integration reference. The UFW classification was normalized to its
> own clarification: disabled matches the new default but differs from legacy
> first-run intent. Bootvine work after the audit is separate and excluded.

**Cutover is not qualified.** The host has an active legacy-seeded desktop, but it does **not** have the current managed product deployed independently.

The largest observed differences are:

1. **Launcher release/ownership mismatch:** live Walker **2.17.0** and Elephant **2.22.0**, versus selected **2.17.2 / 2.22.1**. Only **five** incumbent Elephant plugins are installed and mapped, versus **15** selected artifacts.
2. **Existing management collisions:** chezmoi has a **v1, `complete`, 289-path journal**. Sample journal-owned source files differ from current desired files. Live helpers still link into `/opt/dragonarchy`; this is not a clean-home or safe-adoption result.
3. **Managed runtime missing:** `theme-bootstrap`, installed live-theme libraries/renderers, `dragon-launcher-session`, `walker.service`, and `dragon-wallpaper.service` are absent.
4. **Compositor migration boundary:** live Hyprland is **0.57.1**; a local Lua configuration exists, while current product manifests ship Hyprlang configuration and no `hyprland.lua`. Current-session config errors are empty, but product compatibility was **not** tested.
5. **Required package/font gaps:** selected `fcitx5-frontend-gtk2`, `imv`, and `qalc` are absent. CaskaydiaMono Nerd Font is missing and resolves to Liberation Sans.
6. **Clipboard/session gaps:** Clipse 1.2.1 is installed, but no Clipse process was observed. Clipboard persistence runs, without functional qualification.
7. **Replacement desktop is undeployed:** SwayNC owns notifications; Waybar runs. Selected replacement direction—Hokum/Pleamar/Quiet Orbit—remains source-only and uninstalled.
8. **Suspend is already failed:** `systemd-suspend.service` reports exit status 1; bounded journal inspection includes a “not supported” category.

No installer, renderer, application, clipboard operation, service mutation, cutover, or functional acceptance test was executed.

## Evidence basis

All times below are **2026-11-09 UTC**.

| Evidence | Time | Read-only observation |
|---|---|---|
| A | 21:23:59 | Identity, OS, NSS account, glibc, authoritative dirty Git state |
| B | 21:24:50 | Selected packages, binary paths, process identities/cgroups, management paths |
| C | 21:25:13 | System/user units, failed units, sessions, time policy, hardware/boot metadata |
| D | 21:26:01 | Uniquely identified compositor IPC; curated installed/source hashes |
| E | 21:26:50 | Artifact/build metadata, mapped plugins, unit directives, runtime-state types |
| F | 21:27:48 | Journal header, installed engine identity, development metadata, fonts, MIME, policy |
| G | 21:29:00 | Direct manifest destinations, plugins, schemas, notification owner, suspend, icons |
| H | 21:29:32–33 | Journal-owned source comparisons, compositor config metadata, dpkg ownership |

**Authoritative source:** `/home/ubuntu/projects/dragonarchy`, branch `chore/reconcile-dotfiles`, dirty, HEAD `502c642ad0e99989a888d05bbaef1db9206c6366`.

The audit worktree has the same HEAD but **does not represent the dirty product implementation**.

### Classification

- **OBSERVED ACTIVE:** process, service, session, or current read-only state observed—not functional acceptance.
- **INSTALLED NOT QUALIFIED:** artifact/configuration exists; behavior unexercised.
- **MISSING:** required artifact absent at inspected destinations.
- **DIFFERS FROM NEW:** incumbent exists but differs in bytes, version, schema, or ownership.
- **NOT APPLICABLE:** not selected for this host or no corresponding hardware exposed.
- **UNKNOWN:** insufficient evidence; deliberately unexercised or unread.

In the matrix, “managed source” means implementation present in the dirty repository, **not installed or qualified**.

## 1. Identity, platform and lifecycle

| Capability/action | New product implementation | Host evidence | Classification |
|---|---|---|---|
| <a id="h052"></a> Local host identity | Inventory `ubuntu-mobile-dev` | `hostname=ubuntu-mobile-dev`; no connection change [A] | OBSERVED ACTIVE |
| <a id="h053"></a> Login account/home | `ubuntu`, `/home/ubuntu` | NSS UID/GID 1000; home matches [A] | OBSERVED ACTIVE |
| <a id="h054"></a> Declared login shell | Users role selects `/usr/bin/zsh` | NSS shell matches [A] | OBSERVED ACTIVE |
| <a id="h055"></a> OS admission | Debian-family providers admit Ubuntu 26.04 | Ubuntu 26.04 LTS [A] | OBSERVED ACTIVE |
| <a id="h056"></a> Architecture admission | Launcher bundle requires x86_64 | `uname`: x86_64 [A] | OBSERVED ACTIVE |
| <a id="h057"></a> libc admission | Launcher requires glibc ≥2.39 | glibc 2.43 [A] | OBSERVED ACTIVE |
| <a id="h058"></a> Running kernel | Native qualification required | Linux 7.0.0-38-generic [A] | OBSERVED ACTIVE |
| <a id="h059"></a> Selected package groups | `core_cli`, `dev`, `hyprland_session`, SDDM | Inventory inspected; not applied [A, source] | INSTALLED NOT QUALIFIED |
| <a id="h060"></a> Timezone | Inventory Europe/Lisbon | Matches [C] | OBSERVED ACTIVE |
| <a id="h061"></a> Time synchronization | Base role manages NTP | NTP enabled/synchronized; chrony active/enabled [C] | OBSERVED ACTIVE |
| <a id="h062"></a> Canonical install | Inventory-bound Ansible/chezmoi path | No managed install exercised | UNKNOWN |
| <a id="h063"></a> Canonical update | Clean-checkout-gated `install --update` | Authoritative checkout dirty; update not exercised [A] | UNKNOWN |
| <a id="h064"></a> Independent clean-home installation | Required lifecycle gate | Existing populated home and legacy links [B–H] | UNKNOWN |
| <a id="h065"></a> Repeat convergence | Required lifecycle gate | No apply/repeat performed | UNKNOWN |
| <a id="h066"></a> Cutover/adoption | Closure ledger row 13 remains open | Existing v1 source plus differing desired files [H] | DIFFERS FROM NEW |
| <a id="h067"></a> Recovery | Managed source/theme recovery implemented in bounded scopes | No installed runtime/recovery exercise [E–H] | UNKNOWN |
| <a id="h068"></a> Final post-retirement qualification | Required across the incumbent fleet | Not performed | UNKNOWN |

## 2. Management ownership and installed source

| Capability/action | New product implementation | Host evidence | Classification |
|---|---|---|---|
| <a id="h074"></a> chezmoi executable | Established static-user control plane | `/usr/local/bin/chezmoi`; embedded module v2.72.2; root-owned, no dpkg owner [B,E,H] | INSTALLED NOT QUALIFIED |
| <a id="h075"></a> chezmoi source location | `/home/ubuntu/.local/share/chezmoi` | Existing directory, eight top-level entries [F] | INSTALLED NOT QUALIFIED |
| <a id="h076"></a> Source ownership journal | Current engine supports v2 integrity evidence and conservative v1 handling | v1, `complete`, 289 path records [F,H] | DIFFERS FROM NEW |
| <a id="h077"></a> Source transaction leftovers | Stage/backup inspected before recovery | No stage/backup observed; lock exists [F] | INSTALLED NOT QUALIFIED |
| <a id="h078"></a> Shell source reconciliation | Current selected zsh files | Journal-owned `dot_zshrc` and `dot_zshenv` differ from desired [H] | DIFFERS FROM NEW |
| <a id="h079"></a> Hyprland source reconciliation | Current session manifest | Journal-owned main/keybind source files differ [H] | DIFFERS FROM NEW |
| <a id="h080"></a> Walker source reconciliation | Release-specific configuration | Journal-owned source configuration differs [H] | DIFFERS FROM NEW |
| <a id="h081"></a> Elephant source reconciliation | Release-specific configuration | Journal-owned source configuration differs [H] | DIFFERS FROM NEW |
| <a id="h082"></a> Waybar source reconciliation | Curated session payload | Journal-owned source configuration differs [H] | DIFFERS FROM NEW |
| <a id="h083"></a> Installed source engine | Current `infra/chezmoi/lib/{sync_engine,sync_manifest,host_selection}.py` | All three absent under `/opt/dragonarchy` [F] | MISSING |
| <a id="h084"></a> Installed checkout alias | Managed runtime should not depend on checkout links | `/home/ubuntu/dotfiles -> /opt/dragonarchy` [B] | DIFFERS FROM NEW |
| <a id="h085"></a> Helper independence | Curated installed commands/libexec | Many `~/.local/bin` commands link into `/opt/dragonarchy` [B,G] | DIFFERS FROM NEW |
| <a id="h086"></a> Stow retirement | Required eventual removal of Stow ownership | Stow 2.4.1 installed; no `~/.stowrc`; checkout links remain [B] | DIFFERS FROM NEW |
| <a id="h087"></a> Target-file adoption authority | Source journal is not target ownership | Existing regular configs and legacy links; adoption unproven [D,H] | UNKNOWN |
| <a id="h088"></a> Secret-bearing user state | Preserve; do not inspect casually | Credentials, SSH configuration contents and history not read | UNKNOWN |

**Important:** the observed v1 source differences require preservation/reconciliation review. I did **not** execute the new engine to demonstrate its refusal or attempt adoption.

## 3. Launcher release, plugins and menus

| Capability/action | New product implementation | Host evidence | Classification |
|---|---|---|---|
| <a id="h096"></a> Walker executable | Pinned 2.17.2, root-owned managed executable | `/usr/local/bin/walker -> /opt/walker-2.17.0/walker`; target UID 1001; live PID 3586140 [B,E] | DIFFERS FROM NEW |
| <a id="h097"></a> Elephant executable | Pinned 2.22.1 with isolating entry point | `/usr/local/bin/elephant -> /opt/elephant-2.22.0/elephant-linux-amd64`; target UID 1001 [B,E] | DIFFERS FROM NEW |
| <a id="h098"></a> Selected release directory | `/usr/local/lib/dragon-launcher/2.17.2-2.22.1` | Absent [E] | MISSING |
| <a id="h099"></a> Selected Walker structural CSS | `/usr/local/share/dragon-launcher/walker-2.17.2.css` | Parent directory absent [E] | MISSING |
| <a id="h100"></a> Launcher session entry | Installed `dragon-launcher-session` | Absent [B,G] | MISSING |
| <a id="h101"></a> Elephant service owner | Curated `Type=exec` owner | Active local `Type=simple` unit; different hash; has removal/bash pre-start directives [C,E] | DIFFERS FROM NEW |
| <a id="h102"></a> Walker service owner | Curated `walker.service`, ordered after Elephant | Unit absent; live Walker is compositor application scope [B,C] | DIFFERS FROM NEW |
| <a id="h103"></a> Restart launcher | Installed unit-based restart helpers | Legacy checkout links; bytes differ [G] | DIFFERS FROM NEW |
| <a id="h104"></a> Walker schema | Selected release’s real keybind/provider APIs | Installed includes legacy `builtins`, `keys`, `search`, `events`, `activation_mode` [G] | DIFFERS FROM NEW |
| <a id="h105"></a> Elephant schema | `launch_prefix`, `terminal_cmd`, explicit provider boundary | Installed global TOML has only `runprefix` [G] | DIFFERS FROM NEW |
| <a id="h106"></a> Application provider | Selected same-release plugin | Incumbent plugin installed and mapped [E,G] | DIFFERS FROM NEW |
| <a id="h107"></a> Files provider | Selected same-release plugin | Absent from inspected private plugin directory and maps [E,G] | MISSING |
| <a id="h108"></a> Clipboard provider | Selected same-release plugin | Absent from inspected private plugin directory and maps [E,G] | MISSING |
| <a id="h109"></a> Calculator provider | Selected same-release plugin plus qalc | Incumbent plugin mapped; qalc absent [B,E,G] | DIFFERS FROM NEW |
| <a id="h110"></a> Runner provider | Selected same-release plugin | Incumbent plugin installed and mapped [E,G] | DIFFERS FROM NEW |
| <a id="h111"></a> Web search provider | Selected same-release plugin | Incumbent plugin installed and mapped [E,G] | DIFFERS FROM NEW |
| <a id="h112"></a> Provider-list plugin | Selected artifact | Absent [G] | MISSING |
| <a id="h113"></a> Todo plugin | Selected artifact | Absent [G] | MISSING |
| <a id="h114"></a> Personal-bookmarks plugin | Selected artifact; preserve personal data | Absent [G] | MISSING |
| <a id="h115"></a> Arch-package plugin artifact | Selected finite bundle includes artifact | Absent [G] | MISSING |
| <a id="h116"></a> Arch-package functionality | Naturally unavailable on Debian | Ubuntu host; no Arch package-management qualification | NOT APPLICABLE |
| <a id="h117"></a> Symbols plugin | Selected artifact | Absent [G] | MISSING |
| <a id="h118"></a> Unicode plugin | Selected artifact | Absent [G] | MISSING |
| <a id="h119"></a> Bluetooth plugin | Selected artifact; BlueZ/session prerequisites | Absent [G] | MISSING |
| <a id="h120"></a> Menus plugin | Selected same-release plugin | Incumbent plugin installed and mapped [E,G] | DIFFERS FROM NEW |
| <a id="h121"></a> Windows plugin | Selected artifact; compositor support required | Absent [G] | MISSING |
| <a id="h122"></a> Provider `fd` shim | Private `fd -> /usr/bin/fdfind` | Managed private directory absent; system `fdfind` exists, scoped `fd` absent [B,E] | MISSING |
| <a id="h123"></a> Dragon control menu | Installed-command routing | Incumbent `dragon.toml` present; related helpers remain legacy links [G] | DIFFERS FROM NEW |
| <a id="h124"></a> Theme/gallery/background submenus | Curated Lua/helper integration | Incumbent menu files present; actions not invoked [G] | DIFFERS FROM NEW |
| <a id="h125"></a> Shipped bookmarks submenu | `dragon_bookmarks.toml` | Not among installed menu filenames [G] | MISSING |
| <a id="h126"></a> Web-search preferences | Initialize-if-absent managed defaults | Desired defaults and runtime `websearch.toml` absent [E,G] | MISSING |
| <a id="h127"></a> Clipboard-provider preferences | Initialize-if-absent managed defaults | Desired defaults and runtime `clipboard.toml` absent [E,G] | MISSING |
| <a id="h128"></a> Application/file/search/menu interaction | Native acceptance required | No launcher UI, query, action or plugin load probe executed | UNKNOWN |
| <a id="h129"></a> Legacy AI/SSH/translation/Tab behavior | Explicit unresolved disposition; not claimed ported | Not exercised or established working | UNKNOWN |
| <a id="h130"></a> Elephant Copilot | Explicitly retired | No selected provider; none in inspected installed directory [G] | NOT APPLICABLE |

The five mapped incumbent plugins establish **mapping only**, not successful provider results or menu actions.

## 4. Compositor, input, window actions and capture

| Capability/action | New product implementation | Host evidence | Classification |
|---|---|---|---|
| <a id="h138"></a> Graphical session | Hyprland/UWSM/SDDM path | Active local Wayland session, desktop Hyprland [C] | OBSERVED ACTIVE |
| <a id="h139"></a> Compositor runtime | Native version compatibility required | Verified `/usr/bin/Hyprland`, UID 1000, PID 3585764; IPC version 0.57.1 [B,D] | OBSERVED ACTIVE |
| <a id="h140"></a> Product configuration compatibility | Manifest ships Hyprlang configuration | Local Lua file exists; product Lua file absent; installed main/config fragments differ [D,H] | DIFFERS FROM NEW |
| <a id="h141"></a> Current-session config errors | Observe without reload | Verified socket returned zero nonempty config-error lines [D] | OBSERVED ACTIVE |
| <a id="h142"></a> Display output | Retained output handling | DP-3, 1920×1080, 60 Hz, scale 1, DPMS on [D] | OBSERVED ACTIVE |
| <a id="h143"></a> HDR | Output/hardware compatibility required | Current format XRGB8888, preset sRGB; no HDR activation evidence [D] | UNKNOWN |
| <a id="h144"></a> Variable refresh | Retained compositor policy | `misc:vrr=2`, current output `vrr=false` [D] | INSTALLED NOT QUALIFIED |
| <a id="h145"></a> Dynamic monitor owner | Existing helper/unit gap remains | `dynamic-monitors.service` masked [C,E] | DIFFERS FROM NEW |
| <a id="h146"></a> Keyboard layouts | US/PT retained | Live option `us,pt`; variant `altgr-intl,`; current English keymap [D] | OBSERVED ACTIVE |
| <a id="h147"></a> Keyboard switching command | New installed `keyboard-layout` mapping | `~/.local/bin/keyboard-layout` absent [B,G] | MISSING |
| <a id="h148"></a> Pointing devices | Adaptive desktop input | Six mice reported; three keyboards; no tablets/touch/switches [D] | OBSERVED ACTIVE |
| <a id="h149"></a> Terminal shortcut | Config selects Kitty/UWSM | Kitty installed; installed defaults differ; shortcut not exercised [B,D] | INSTALLED NOT QUALIFIED |
| <a id="h150"></a> File-manager shortcut | Config selects terminal → zsh → Yazi | Yazi installed; invocation not exercised [B] | INSTALLED NOT QUALIFIED |
| <a id="h151"></a> Browser shortcut | Config selects Vivaldi | Vivaldi 8.3.4191.30 installed; invocation not exercised [B] | INSTALLED NOT QUALIFIED |
| <a id="h152"></a> Launcher shortcut | Config still uses Unix-socket client | Walker active, but installed/product schemas differ; shortcut untested [B,G] | UNKNOWN |
| <a id="h153"></a> Floating/fullscreen/pinning | Product keybindings retain actions | No dispatch or input injection performed | UNKNOWN |
| <a id="h154"></a> Focus/move/resize/group actions | Product keybindings retain actions | No functional exercise | UNKNOWN |
| <a id="h155"></a> Workspaces, scratchpads, minimized workspace | Product keybindings retain actions | No workspace/window enumeration or action performed | UNKNOWN |
| <a id="h156"></a> Window close/force-kill/session exit | Product keybindings retain actions | Deliberately not invoked | UNKNOWN |
| <a id="h157"></a> Gap switching | Product keybindings use compositor keywords | No keyword writes performed | UNKNOWN |
| <a id="h158"></a> Hyprshot | Managed pinned 1.3.0 script | Installed SHA-256 exactly matches provider checksum [E, source] | INSTALLED NOT QUALIFIED |
| <a id="h159"></a> Region screenshot dependencies | grim/slurp/jq/wl-clipboard/libnotify/hyprpicker/Swappy | Present; Swappy 1.5.1, grim 1.4.0, slurp 1.6.0 [B] | INSTALLED NOT QUALIFIED |
| <a id="h160"></a> Screenshot → annotation → clipboard | Retained Hyprshot/Swappy binding | No screenshot, GUI or clipboard action performed | UNKNOWN |
| <a id="h161"></a> Screen recording | Legacy broader desktop capability; not selected provider here | Scoped `wf-recorder`/`wl-screenrec` absent [B] | MISSING |
| <a id="h162"></a> Portal services | Selected GTK/Hyprland portal packages | All three portal services active [C] | OBSERVED ACTIVE |
| <a id="h163"></a> Portal screen sharing/file picker | Native session boundary | No application request performed | UNKNOWN |

The live compositor’s default configuration resolution was **not independently proved**: its command line has no explicit `--config`. Lua presence and syntax markers were observed without printing configuration contents.

## 5. Clipboard

| Capability/action | New product implementation | Host evidence | Classification |
|---|---|---|---|
| <a id="h171"></a> Clipse executable | Pinned official 1.2.1 | Embedded module v1.2.1, expected upstream revision; root-owned [E] | INSTALLED NOT QUALIFIED |
| <a id="h172"></a> Clipse listener | Autostart `clipse -listen` | No matching process/executable observed across UID 1000 processes [B,F] | MISSING |
| <a id="h173"></a> Clipse JSON configuration | Runtime-owned, initialized from managed defaults | Valid JSON; history limit 100, duplicates false, deletion interval 0 [E] | INSTALLED NOT QUALIFIED |
| <a id="h174"></a> Managed Clipse defaults | `dragon/clipse.defaults.json` | Absent [G] | MISSING |
| <a id="h175"></a> Obsolete Clipse TOML | Removed from desired source | Installed `clipse.toml` remains [E] | DIFFERS FROM NEW |
| <a id="h176"></a> Clipse generated theme | Canonical JSON renderer/runtime ownership | Existing JSON theme; new installed renderer absent [E,G] | DIFFERS FROM NEW |
| <a id="h177"></a> Clipse history/image storage | Preserve runtime data | History file and temporary directory exist; contents not read [E] | INSTALLED NOT QUALIFIED |
| <a id="h178"></a> Clipse chooser wrapper | Curated installed wrapper | Legacy link, different bytes [G] | DIFFERS FROM NEW |
| <a id="h179"></a> Walker clipboard chooser | Curated helper/provider | Helper bytes match but checkout-linked; provider plugin missing [G] | DIFFERS FROM NEW |
| <a id="h180"></a> Clipboard manager selection menu | New preserved-history behavior | Legacy linked helper differs [G] | DIFFERS FROM NEW |
| <a id="h181"></a> Clipboard persistence daemon | Managed source-built 0.5.0 provider | `/usr/local/bin/wl-clip-persist` running; version/provenance not established [B,E] | INSTALLED NOT QUALIFIED |
| <a id="h182"></a> Copy/paste, persistence, images, pinning, clear | Native user-flow qualification | No clipboard/history reads or operations | UNKNOWN |

## 6. Themes, wallpaper and generated state

| Capability/action | New product implementation | Host evidence | Classification |
|---|---|---|---|
| <a id="h188"></a> Managed theme bootstrap | Installed transaction/recovery engine | `theme-bootstrap` absent [B,G] | MISSING |
| <a id="h189"></a> Shipped theme inputs | `~/.config/dragon/theme-inputs` | `~/.config/dragon` absent [E,G] | MISSING |
| <a id="h190"></a> Installed live-theme library | Curated `lib/live.py` | Absent [G] | MISSING |
| <a id="h191"></a> Theme selection | Installed live `theme-set` | Legacy checkout link; bytes differ [D,G] | DIFFERS FROM NEW |
| <a id="h192"></a> Theme undo | Installed live `theme-undo` | Legacy checkout link; bytes differ [G] | DIFFERS FROM NEW |
| <a id="h193"></a> Theme apply | Curated installed action | Legacy checkout link; bytes differ [G] | DIFFERS FROM NEW |
| <a id="h194"></a> Theme preview | Managed generation/wallpaper boundary | Legacy checkout link; bytes differ [G] | DIFFERS FROM NEW |
| <a id="h195"></a> Preview revert/clear | Curated installed actions | Both legacy checkout links; bytes differ [G] | DIFFERS FROM NEW |
| <a id="h196"></a> Theme catalog/list | Installed qualified-ID catalog | `theme-list` absent [G] | MISSING |
| <a id="h197"></a> Composite gallery preview | Curated installed helper | `theme-gallery-preview` absent [G] | MISSING |
| <a id="h198"></a> Theme favorites | Curated installed action | Legacy checkout link; bytes differ [G] | DIFFERS FROM NEW |
| <a id="h199"></a> Theme install | Explicit URL, preserved personal directories | Legacy checkout link; bytes differ; no network operation [G] | DIFFERS FROM NEW |
| <a id="h200"></a> Theme update | Clean installer-owned repository policy | Legacy checkout link; bytes differ; not invoked [G] | DIFFERS FROM NEW |
| <a id="h201"></a> Theme removal/recovery | Refusal/reference checks and `.retired` recovery | Legacy checkout link; bytes differ; not invoked [G] | DIFFERS FROM NEW |
| <a id="h202"></a> Wallpaper process | New `dragon-wallpaper.service` owner | Swaybg active in compositor application scope [B,C] | DIFFERS FROM NEW |
| <a id="h203"></a> Wallpaper service | Curated managed owner | Unit absent [C,G] | MISSING |
| <a id="h204"></a> Wallpaper next/apply/undo/set | Installed common setter family | All legacy checkout links; bytes differ [G] | DIFFERS FROM NEW |
| <a id="h205"></a> Wallpaper installed libraries | Curated libexec helpers | `wallpaper-run`, `wallpaper-apply`, library absent [G] | MISSING |
| <a id="h206"></a> Wallpaper default input | Static Dragon defaults | Absent [G] | MISSING |
| <a id="h207"></a> Kitty generated colors | Runtime-owned output | Existing symlink; no color contents printed [E] | INSTALLED NOT QUALIFIED |
| <a id="h208"></a> Hyprland generated colors | Runtime exclusion | Existing regular file [E] | INSTALLED NOT QUALIFIED |
| <a id="h209"></a> GTK3/GTK4 mutable preferences | Initialize absent bases; preserve existing settings/CSS | Both settings/CSS pairs exist; both base files absent [E] | DIFFERS FROM NEW |
| <a id="h210"></a> GTK static default inputs | Curated Dragon defaults | Both absent [G] | MISSING |
| <a id="h211"></a> btop theme/preferences | Runtime-owned theme; static initialization defaults | Existing config/theme symlink; managed default absent [E,G] | DIFFERS FROM NEW |
| <a id="h212"></a> Walker generated theme | Selected-release structural CSS plus palette | Existing current directory/CSS symlink; new renderer/base absent [E,G] | DIFFERS FROM NEW |
| <a id="h213"></a> SwayNC generated CSS | Canonical renderer, runtime output | Existing CSS; installed managed renderer absent [E,G] | DIFFERS FROM NEW |
| <a id="h214"></a> Waybar generated palette | Runtime output excluded from static ownership | `colors-theme.css` absent; installed main/style differ [D,E] | DIFFERS FROM NEW |
| <a id="h215"></a> Installed renderers | Kitty/GTK/btop/SwayNC/Clipse/Walker libexec mappings | All six absent at managed destinations [G] | MISSING |
| <a id="h216"></a> Theme lock, publication, rollback, retained-generation undo | Managed engine contract | Engine absent; no theme operation executed | UNKNOWN |
| <a id="h217"></a> SDDM/Plymouth theme mutation | System owner, outside live user-theme family | No system theme action performed | UNKNOWN |

## 7. Panel, notifications and desktop controls

| Capability/action | New product implementation | Host evidence | Classification |
|---|---|---|---|
| <a id="h223"></a> Current panel process | Selected package baseline still includes Waybar | Waybar 0.15.0 running under `waybar-hoverd.service` [B,C] | OBSERVED ACTIVE |
| <a id="h224"></a> Waybar direct service | Incumbent ownership needs reconciliation | `waybar.service` masked; hover owner active [C] | DIFFERS FROM NEW |
| <a id="h225"></a> Waybar configuration/style | Curated source payload | Both installed hashes differ [D] | DIFFERS FROM NEW |
| <a id="h226"></a> Quiet Orbit/Pleamar replacement | Owner-selected direction, source-only prototype | No scoped runtime binary/unit/process observed [B,C] | MISSING |
| <a id="h227"></a> Wayle payload/runtime | Manifest includes static configuration; not selected replacement certification | Config/runtime absent [B,G] | MISSING |
| <a id="h228"></a> Notification bus owner | Current managed package baseline supplies SwayNC | D-Bus owner PID 3586630 matches SwayNC [B,G] | OBSERVED ACTIVE |
| <a id="h229"></a> SwayNC lifecycle | Existing service/configuration | Active/enabled vendor unit with local renderer drop-in [C,E] | OBSERVED ACTIVE |
| <a id="h230"></a> Hokum replacement | Source-only uninstalled prototype | No binary/unit/process observed [B,C,F] | MISSING |
| <a id="h231"></a> Notification center toggle | SwayNC callers require verified replacement | Not invoked | UNKNOWN |
| <a id="h232"></a> DND, unread/status stream, dismiss/action/history | Retained notification outcomes | No notification text/history read or operation executed | UNKNOWN |
| <a id="h233"></a> Keyboard-layout indicator/control | Current helpers plus replacement ownership work | Live US/PT options; new installed helper absent [D,G] | DIFFERS FROM NEW |
| <a id="h234"></a> Volume/media key helper | Product keybindings call `moonlight-media` | Legacy checkout link; bytes match current script [D] | INSTALLED NOT QUALIFIED |
| <a id="h235"></a> Audio services | Required retained desktop boundary; broader activation gap | PipeWire, Pulse compatibility and WirePlumber active/enabled [C] | OBSERVED ACTIVE |
| <a id="h236"></a> Audio mixer | Keybinding invokes Wiremix | `/usr/local/bin/wiremix` links into user wiremix-0.11.0 tree [B] | INSTALLED NOT QUALIFIED |
| <a id="h237"></a> OSD | Selected SwayOSD package/autostart | Server running; 0.3.0 installed [B] | OBSERVED ACTIVE |
| <a id="h238"></a> Brightness OSD | Retained WOB path | WOB process/package present; no backlight exposed [B,G] | INSTALLED NOT QUALIFIED |
| <a id="h239"></a> Network tray | Selected nm-applet | Process running; applet 1.36.0 installed [B] | OBSERVED ACTIVE |
| <a id="h240"></a> Bluetooth tray | Broader retained desktop behavior | Blueman applet running; no Bluetooth adapter exposed [B,G] | OBSERVED ACTIVE |
| <a id="h241"></a> Power/logout menu | Source still has legacy checkout-based invocation | Scoped `power-menu` command absent; Wlogout installed, config absent [B,E] | DIFFERS FROM NEW |
| <a id="h242"></a> Autostart tray entries | Curated autostart payload; arch-update provider disposition open | `arch-update-tray.desktop` and `blueberry-tray.desktop` remain [G] | INSTALLED NOT QUALIFIED |
| <a id="h243"></a> IME process | Selected fcitx5 family | Fcitx5 running [B] | OBSERVED ACTIVE |
| <a id="h244"></a> GTK2 IME frontend | Selected native requirement | Absent; cached candidate 5.1.6-1 [B,F] | MISSING |
| <a id="h245"></a> GTK3/GTK4/Qt5/Qt6 IME frontends | Selected native requirements | Installed [B] | INSTALLED NOT QUALIFIED |

## 8. Fonts, icons, applications and defaults

| Capability/action | New product implementation | Host evidence | Classification |
|---|---|---|---|
| <a id="h251"></a> CaskaydiaMono Nerd Font | Pinned 3.5.1 managed font archive | Managed directory absent; font match falls back to Liberation Sans [E,F] | MISSING |
| <a id="h252"></a> Liberation Sans/Serif | Selected native fonts | Exact families resolve to installed Liberation files [F] | INSTALLED NOT QUALIFIED |
| <a id="h253"></a> JetBrains Mono legacy font outcome | Broader legacy font group, not selected here | Package absent; family falls back [F] | MISSING |
| <a id="h254"></a> Font Awesome 6 family | Requested family compatibility requires reconciliation | Installed package is FA4 lineage; FA6 query falls back [B,F] | DIFFERS FROM NEW |
| <a id="h255"></a> Emoji font | Broader existing font outcome | Noto Color Emoji installed and resolves [F] | INSTALLED NOT QUALIFIED |
| <a id="h256"></a> Fontconfig preferences | Curated static file | Installed hash differs [D] | DIFFERS FROM NEW |
| <a id="h257"></a> Dragon user icons | Ten individually mapped sizes | All ten absent in user and system hicolor checks [G] | MISSING |
| <a id="h258"></a> User icon-cache helper | Changed-only managed helper | Absent [G] | MISSING |
| <a id="h259"></a> Icon-cache native tool | Selected package | Installed; no refresh invoked [B] | INSTALLED NOT QUALIFIED |
| <a id="h260"></a> imv application/launcher | Selected package plus user desktop entry | Both absent; cached imv candidate exists [B,F,G] | MISSING |
| <a id="h261"></a> mpv application/launcher | Selected package plus user desktop entry | mpv 0.41.0 installed; managed user entry absent [B,G] | DIFFERS FROM NEW |
| <a id="h262"></a> Neovim desktop entry | Curated terminal invocation | User entry absent [G] | MISSING |
| <a id="h263"></a> Activity desktop entry | Curated launcher | User entry absent [G] | MISSING |
| <a id="h264"></a> Dragon Control desktop entry | Curated launcher/icon alias | User entry absent [G] | MISSING |
| <a id="h265"></a> Dragon CLI/About integration | Ledger still records provider/CLI gaps | Scoped `dragon`/fastfetch commands absent; CLI data link remains [B,F] | DIFFERS FROM NEW |
| <a id="h266"></a> Browser defaults | Legacy/system defaults require explicit ownership | HTML/HTTP/HTTPS select Vivaldi desktop ID [F] | INSTALLED NOT QUALIFIED |
| <a id="h267"></a> Text/directory/image/PDF/media defaults | Ledger identifies managed default-app gap | No selected entries observed in inspected user MIME file; fallback resolution untested [F] | UNKNOWN |
| <a id="h268"></a> System icon themes | Existing native desktop baseline | Adwaita/hicolor installed; system cache exists [F,G] | INSTALLED NOT QUALIFIED |
| <a id="h269"></a> LocalSend | Broader legacy GUI capability; unselected managed GUI group | 1.18.2+64 installed [B] | INSTALLED NOT QUALIFIED |
| <a id="h270"></a> Nemo/Samba sharing | Legacy broader desktop capability, not selected managed groups | Nemo, Nemo-share and Samba packages absent [B] | MISSING |
| <a id="h271"></a> Zoom/Wayland application setup | Ledger identifies unresolved managed setup | dpkg Zoom absent; other installation channels not exhaustively audited [B] | UNKNOWN |

## 9. Shell, editors and development tools

| Capability/action | New product implementation | Host evidence | Classification |
|---|---|---|---|
| <a id="h277"></a> zsh runtime | Selected native package/account shell | 5.9 installed; NSS shell matches [A,B] | INSTALLED NOT QUALIFIED |
| <a id="h278"></a> zsh startup/profile | Selected static payload | `.zshrc`, `.zshenv`, profile hashes differ [D] | DIFFERS FROM NEW |
| <a id="h279"></a> zsh autosuggestions/highlighting | Selected native packages | Installed 0.7.1 / 0.8.0 [B] | INSTALLED NOT QUALIFIED |
| <a id="h280"></a> Shell startup behavior | Retained interactive workflow | No interactive shell initialization test | UNKNOWN |
| <a id="h281"></a> Neovim | Selected package/configuration | 0.11.6 installed; config directory exists [B,G] | INSTALLED NOT QUALIFIED |
| <a id="h282"></a> Kitty | Selected package/configuration | 0.45.0 installed; config exists [B,G] | INSTALLED NOT QUALIFIED |
| <a id="h283"></a> tmux | Selected package/configuration | 3.6a installed; `.tmux.conf` differs [B,G] | DIFFERS FROM NEW |
| <a id="h284"></a> Yazi | Static configuration selected; runtime provider gap remains in narrow Debian groups | 26.9.1 installed; config exists [B,G] | INSTALLED NOT QUALIFIED |
| <a id="h285"></a> Lazygit | Static payload selected; no selected Debian runtime provider | Binary/package and required config destination absent [B,G] | MISSING |
| <a id="h286"></a> Fastfetch | Static payload selected; no selected Debian runtime provider | Config exists; runtime absent [B,G] | DIFFERS FROM NEW |
| <a id="h287"></a> Alacritty | Static payload selected; runtime not selected | Config exists; scoped binary/package absent [B,G] | DIFFERS FROM NEW |
| <a id="h288"></a> Zed | Static payload selected; runtime not selected | Config exists; scoped binary/package absent [B,G] | DIFFERS FROM NEW |
| <a id="h289"></a> OpenCode | Static payload selected; runtime ownership separate | Config exists; binaries present in `~/.opencode/bin`, outside initial scoped roots [F,G] | INSTALLED NOT QUALIFIED |
| <a id="h290"></a> Git | Selected package/configuration | 2.53.0 installed; `.gitconfig` matches, included config differs [B,D] | DIFFERS FROM NEW |
| <a id="h291"></a> Git pager | New installed `dragon-git-pager` | Absent [G] | MISSING |
| <a id="h292"></a> GitHub CLI | Host-extra disposition remains open/unselected | gh 2.102.0 installed; cached candidate 2.103.3 [B,F] | INSTALLED NOT QUALIFIED |
| <a id="h293"></a> Git authentication | Required credential-helper precedence reconciliation | No credential/helper invocation; authentication untested | UNKNOWN |
| <a id="h294"></a> Gum runtime menus | Unselected host-extra/provider disposition open | Absent; cached apt candidate 0.17.0-1 [B,F] | MISSING |
| <a id="h295"></a> Ansible controller | Established control plane | Ansible 13.1.0, ansible-core 2.20.1 installed [B] | INSTALLED NOT QUALIFIED |
| <a id="h296"></a> Controller yq | Contract requires mikefarah yq v4 | dpkg `/usr/bin/yq` is 3.4.3-2, not required v4 [B] | DIFFERS FROM NEW |
| <a id="h297"></a> jq | Selected native package | 1.8.1 installed [B] | INSTALLED NOT QUALIFIED |
| <a id="h298"></a> Go | Managed retained bootstrap ownership remains open | `/usr/bin/go`, metadata go1.26.8 [B,F] | INSTALLED NOT QUALIFIED |
| <a id="h299"></a> Distro Rust/Cargo | Selected for clipboard-persistence build | Both 1.93.1 installed [B] | INSTALLED NOT QUALIFIED |
| <a id="h300"></a> User Rust/rustup | Legacy bootstrap replacement remains open | User rustup shims; 1.85.0, 1.98.1, 1.99.1, stable toolchain directories [B,F] | DIFFERS FROM NEW |
| <a id="h301"></a> Node | Managed bootstrap replacement remains open | Private `/opt/node/node-v22.23.2-linux-x64`; UID 1001 target [B,F] | INSTALLED NOT QUALIFIED |
| <a id="h302"></a> npm | Managed bootstrap replacement remains open | Metadata version 10.9.8 [F] | INSTALLED NOT QUALIFIED |
| <a id="h303"></a> fnm | Legacy runtime-management outcome, no managed replacement | Not observed at inspected conventional locations [B,F] | MISSING |
| <a id="h304"></a> Python | Native runtime present | Python package 3.14.3; venv installed [B] | INSTALLED NOT QUALIFIED |
| <a id="h305"></a> pipx applications | Legacy poetry/black/flake8/mypy bootstrap not replaced | pipx 1.8.0 installed; applications not established [B,F] | UNKNOWN |
| <a id="h306"></a> Ruby/Bundler | Legacy bootstrap replacement remains open | Packages and scoped executables absent [B] | MISSING |
| <a id="h307"></a> Terraform/mise/Cursor/VS Code | Broader legacy tool ownership unresolved | Scoped binaries/packages absent; other channels not exhaustively searched [B] | UNKNOWN |
| <a id="h308"></a> CLI baseline | Selected core group | Listed apt core packages installed, including ripgrep/fzf/bat/zoxide/direnv/rsync/sqlite [B] | INSTALLED NOT QUALIFIED |
| <a id="h309"></a> eza/delta/difftastic extras | Legacy tool parity/disposition remains open | Corresponding packages absent [B] | MISSING |

## 10. System, security, power, networking and host-specific scope

| Capability/action | New product implementation | Host evidence | Classification |
|---|---|---|---|
| <a id="h315"></a> Display manager | Selected SDDM role/package | SDDM active/enabled [C] | OBSERVED ACTIVE |
| <a id="h316"></a> Login policy | System-owned configuration | Current graphical session uses `sddm-autologin`; desired policy not fully compared [C] | UNKNOWN |
| <a id="h317"></a> UWSM session owner | Selected native package | 0.25.2 installed; compositor in `wayland-wm@hyprland.desktop.service` [B,C] | OBSERVED ACTIVE |
| <a id="h318"></a> Polkit authority | System base/session policy | System polkit active [C] | OBSERVED ACTIVE |
| <a id="h319"></a> Polkit GUI agent | Session helper/activation gap remains | Mate agent running; `polkit-agent.service` absent [B,C] | DIFFERS FROM NEW |
| <a id="h320"></a> Keyring | Selected gnome-keyring | Two observed daemon processes under different owners/cgroups [B,C] | DIFFERS FROM NEW |
| <a id="h321"></a> Hypridle | Selected package/configuration | Active/enabled with local override; config differs [C,D,E] | DIFFERS FROM NEW |
| <a id="h322"></a> Screen lock executable | Selected Hyprlock | 0.9.2 installed; no lock action executed [B] | INSTALLED NOT QUALIFIED |
| <a id="h323"></a> Hyprlock PAM | Ledger requires package-supplied PAM confirmation | `/etc/pam.d/hyprlock` owned by `hyprlock`, includes `login` [F,H] | INSTALLED NOT QUALIFIED |
| <a id="h324"></a> Password unlock/authentication | Native acceptance required | Not exercised | UNKNOWN |
| <a id="h325"></a> Idle DPMS/lock/suspend sequence | Desired config retains staged actions | Daemon active; no timeout/lock/suspend exercise | UNKNOWN |
| <a id="h326"></a> Suspend | Host/system qualification boundary | Failed unit, exit status 1; journal category includes “not supported” [G] | UNKNOWN |
| <a id="h327"></a> Firmware boot mode | Gather actual facts before qualification | EFI directory present [C] | INSTALLED NOT QUALIFIED |
| <a id="h328"></a> Bootloader recovery/updates | System-owned helpers | GRUB paths exist; boot/recovery not exercised [C] | UNKNOWN |
| <a id="h329"></a> Secure Boot | Native fact/qualification required | Not inspected | UNKNOWN |
| <a id="h330"></a> Filesystem/encryption | Native fact/qualification required | Not established; crypttab metadata alone is insufficient [C] | UNKNOWN |
| <a id="h331"></a> Firewall | Base default is disabled unless selected otherwise; legacy first-run intended enablement | UFW service active-exited/enabled, config `ENABLED=no`: matches new default, differs from legacy intent [C,F] | INSTALLED NOT QUALIFIED |
| <a id="h332"></a> AppArmor | Existing system protection | Kernel enabled; service active-exited/enabled [C,F] | OBSERVED ACTIVE |
| <a id="h333"></a> SSH service | Existing system service | Running, unit disabled; no connection attempted [C] | OBSERVED ACTIVE |
| <a id="h334"></a> NetworkManager | General activation ownership remains ledger gap | Active/enabled [C] | OBSERVED ACTIVE |
| <a id="h335"></a> systemd-networkd | No duplicate-writer conclusion without interface ownership | Also active/enabled [C] | OBSERVED ACTIVE |
| <a id="h336"></a> DNS resolver | Host does not select dedicated resolved capability | systemd-resolved active/enabled [C] | OBSERVED ACTIVE |
| <a id="h337"></a> Actual network/DNS reachability | User forbids probes | No probes, addresses, connections or enrollment queried | UNKNOWN |
| <a id="h338"></a> Bluetooth service | General activation gap | Active/enabled; no exposed Bluetooth adapters [C,G] | OBSERVED ACTIVE |
| <a id="h339"></a> Bluetooth connect/pair | Hardware/session qualification | No adapter or action exercised | NOT APPLICABLE |
| <a id="h340"></a> iwd | Legacy broader desktop service | Package/unit absent; not selected managed baseline [B,C] | MISSING |
| <a id="h341"></a> Printing | Legacy broader desktop service | CUPS package/unit/socket absent [B,C] | MISSING |
| <a id="h342"></a> Docker | General managed activation/provider gap | Docker CE 29.9.0, containerd.io 2.4.1; active/enabled services [C,F] | OBSERVED ACTIVE |
| <a id="h343"></a> Docker Compose | Legacy developer/container outcome | Compose plugin 5.6.0 installed; no daemon command executed [F] | INSTALLED NOT QUALIFIED |
| <a id="h344"></a> Removable-media daemon | Existing autostart path | Udiskie process; udisks2 active/enabled [B,C] | OBSERVED ACTIVE |
| <a id="h345"></a> Removable-media mount/share | Native acceptance required | No device/mount action | UNKNOWN |
| <a id="h346"></a> Accessibility infrastructure | Not comprehensively managed/qualified | AT-SPI2 packages installed; assistive flows not exercised [F] | INSTALLED NOT QUALIFIED |
| <a id="h347"></a> Firmware updater | Not a selected dedicated capability | fwupd installed and active/static [B,C] | INSTALLED NOT QUALIFIED |
| <a id="h348"></a> Battery monitoring | Host exposes no battery | Power-supply count zero; helper legacy-linked [B,G] | NOT APPLICABLE |
| <a id="h349"></a> Physical backlight control | Host exposes no backlight | Backlight count zero [G] | NOT APPLICABLE |
| <a id="h350"></a> TLP/power profiles | Neither selected for this host | Both absent; no laptop capability selected [B,C] | NOT APPLICABLE |
| <a id="h351"></a> ASUS-specific controls | Not selected | QEMU DMI; no ASUS capability [C, source] | NOT APPLICABLE |
| <a id="h352"></a> AMD-specific managed policy | `host_gpu_stack: []` | AMD display PCI device observed, but AMD role not selected [G, source] | NOT APPLICABLE |
| <a id="h353"></a> Fingerprint/FIDO enrollment | Not selected | Relevant PAM/fprint packages absent; no enrollment attempted [B] | NOT APPLICABLE |
| <a id="h354"></a> Retired VPN integration | Not selected for this host at audit time | Scoped packages/binaries absent; no VPN probe/enrollment [B,C] | NOT APPLICABLE |
| <a id="h355"></a> Hardware thermal helper | Curated `thermals`; broader activation unowned | Legacy `thermals` link differs; thermal-init link remains [B,G] | DIFFERS FROM NEW |
| <a id="h356"></a> Failed-unit baseline | Observe without reset | One system failed unit: suspend; no failed user units [C] | OBSERVED ACTIVE |

**Firewall clarification:** UFW’s observed `ENABLED=no` agrees with the repository’s default-disabled policy. This is a legacy-to-managed security-policy disposition issue, **not a difference between the host and the new default**, and not evidence that an enabled firewall rule set is enforcing traffic. The original producer row said “DIFFERS FROM NEW”; its own clarification supports the corrected classification above. No rule set or traffic was exercised.

**Network clarification:** both NetworkManager and networkd being active does **not** prove they manage the same interfaces.

## Evidence fingerprints

These identify the dirty source inputs inspected, rather than treating HEAD as sufficient provenance:

| Source path, relative to authoritative root | SHA-256 |
|---|---|
| `infra/ansible/inventory/host_vars/ubuntu-mobile-dev.yml` | `2afca88bb56a88d1026768de09b475e207d7e76233c15fdb75d3f88f72aa6cfa` |
| `scripts/install/deps.manifest.toml` | `2e0d3aa9206ad1aa085b098cc3ba63e79212442fa75ba14cae184c516b408493` |
| `infra/chezmoi/manifests/session-core.manifest` | `14ef4bcfc6ff244e8d6e9caa394c679cad65e721c0b728109c66c7f2bb335e15` |
| `infra/chezmoi/manifests/session-shell.manifest` | `77e9555f690faf0ecc78243e7360f1ac13a35f5a90b4dd7cfdab3728a2579b3b` |
| `infra/ansible/roles/packages/tasks/launcher.yml` | `9c6a5ce84cc6f61410c9b7529d875adc59cf37740d18d99ad158566847e93297` |

Installed Hyprshot matches the managed script checksum:

`6f7c7633b6f611eee03626c17d3d5863ae0cf2ee2da581a2dc166fd23e47dd49`

That proves script identity, **not screenshot functionality**.

## Concrete cutover blockers

1. **Preserve and reconcile existing ownership first.** The v1 source journal, differing journal-owned files, regular live configs and checkout-linked helpers need a bounded adoption/recovery procedure. Do not interpret the source journal as authority to replace live personal files.
2. **Resolve the Hyprland 0.57/Lua migration with its separate owner.** Current-session success cannot certify the different product configuration.
3. **Deploy the selected launcher release coherently.** Executables, all selected plugins, private `fd` shim, CSS, configuration, helpers and units are currently not that release. Existing Elephant must be inspected/quiesced under separately approved cutover; its incumbent pre-start cleanup differs materially from the new refusal boundary.
4. **Install the independent theme runtime and preserve existing mutable state.** Current theme actions depend on `/opt/dragonarchy`; the new transaction engine, defaults and renderers are missing.
5. **Close selected package/font gaps.** GTK2 fcitx frontend, imv, qalc and the Nerd Font are concretely missing. Controller yq also differs from the documented requirement.
6. **Complete desktop replacement admission before retiring incumbents.** SwayNC currently owns notifications; Waybar currently runs. Hokum/Pleamar/Orbit have no installed owner, qualified interaction or recovery evidence here.
7. **Qualify clipboard and session actions separately.** Clipse listener is absent; persistence process presence is insufficient.
8. **Resolve power/security dispositions.** Suspend is failed; lock authentication is untested; UFW is configured disabled.
9. **Retain unresolved legacy outcomes explicitly.** Development bootstrap, runtime menu Gum, Git authentication, printing, application/default bindings, tray extras and other ledger gaps cannot be declared retired merely because the narrow selected package groups omit them.
10. **Replace legacy-dependent acceptance, then qualify the final revision.** Managed clean-home, populated-home cutover, recovery, repeat convergence and post-deletion fleet acceptance remain outstanding.

## Commands, limits and resource outcome

Eight foreground observational shell batches were used. Exact scripts and outputs are retained in the tool transcript; no report file was created.

Principal commands/interfaces:

```text
hostname
uname -srmo
getent passwd ubuntu
cat /etc/os-release
getconf GNU_LIBC_VERSION
date -u +%FT%TZ

dpkg-query -W -f='${binary:Package}\t${Version}\t${db:Status-Status}\n'
dpkg-query -S <selected installed path>
apt-cache policy <selected package>       # no refresh; output filtered

systemctl [--user] show --no-pager <selected properties and units>
systemctl [--user] list-units --failed --no-pager --no-legend --plain
loginctl show-user ubuntu <selected properties>
loginctl list-sessions --no-legend
loginctl show-session <observed ID> <selected properties>
timedatectl show <selected properties>

fc-match -f '%{family}\t%{file}\n' <selected family>
journalctl -u systemd-suspend.service -b -n 12 -o json --no-pager
busctl --user call org.freedesktop.DBus /org/freedesktop/DBus \
  org.freedesktop.DBus GetConnectionUnixProcessID \
  s org.freedesktop.Notifications

git --no-optional-locks -C <source/worktree> rev-parse --abbrev-ref HEAD
git --no-optional-locks -C <source/worktree> rev-parse HEAD
```

Inline `python3 -B` performed scoped metadata inspection, SHA-256 comparisons, TOML/JSON parsing, `/proc` identity/maps inspection and selected `/sys` reads. No repository module or helper was executed.

Compositor socket access occurred only after matching the unique live UID/PID/executable, lock PID and UID-owned Unix socket. Read-only requests were:

```text
j/version
configerrors
j/monitors
j/devices
j/getoption input:kb_layout
j/getoption input:kb_variant
j/getoption misc:vrr
j/getoption render:cm_fs_passthrough
```

The last option returned `no such option`; another inspected runtime entry lacked the expected lock and was not contacted.

**Limits:** cached package metadata only; no exhaustive alternate application-channel inventory; no functional claims from package/process presence; no secrets, clipboard/history, notification contents, window titles, addresses or user URLs printed. No escalation, SSH, background job, nested agent, build, browser, service mutation or intentional host/config write.

**Session/resource outcome:** completed one bounded local pass. No child sessions were created. The current worker session ID was not exposed by the available tool responses. Native acceptance and cutover remain unperformed.

## Producer provenance and retained resources

Coordinator-supplied producer session: `ses_e3dcdc8edffedhP7CfXCm1H6nB` (the final report itself did not expose this ID). Its immutable local stdout, containing the exact observational command scripts and outputs, is:

`/home/ubuntu/.local/share/opencode/shell/0192587d635eb4e937d8724a867f532aa2471073/sh_1c232364d001iaoYGWpQGEpcnX.out`

Only the last `type=text` event's `part.text` was extracted. Tool/reasoning streams were not published. The commands summarized above belong to the completed audit, **not a new host execution by this synthesis**.

The retained worker worktree is `/home/ubuntu/projects/dragonarchy__worktrees/parity-ubuntu-matrix`, branch `parity-ubuntu-matrix`, HEAD `502c642ad0e99989a888d05bbaef1db9206c6366`. Synthesis-time read-only Git status was empty. The analogous source worktree was also clean and is retained. Neither worktree nor producer output was modified or removed. Snapshot authority remains the dirty primary tree, not these clean worker checkouts.
