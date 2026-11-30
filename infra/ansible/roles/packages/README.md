# Managed desktop package providers

## Default and opt-in package selection

`firedragon` and `ubuntu-mobile-dev` select `core_cli` and `hyprland_session`,
plus groups derived from their declared capabilities, graphics and display
manager. The desktop and laptop inventory defaults select only `core_cli`; a
declared desktop profile selects its session explicitly. The session still owns
Kitty, Vivaldi, Yazi, Wlogout and the native build/runtime dependencies of its
pinned providers, including capture's distro Rust/Cargo and C/FFmpeg inputs.

- Add `dev` to a host's `host_profile_packages` list to provision the native and
  pinned developer tools. No desktop selects it by default. `dev-vm` still
  explicitly selects `core_cli`, `dev` and its host-scoped `dev_vm_toolchain`;
  `microdragon` still selects only `core_cli`.
  The `dev-vm` account [installs and updates OpenCode, Workmux, Git Twig and
  Cargo-GC](../../../../docs/runbooks/dev-vm.md#install-and-update-user-tools)
  independently of system package convergence.
- Add `docker` to `host_capabilities` on a supported Hyprland desktop/laptop
  or headless Ubuntu 26.04 SSH server. Only `dev-vm` is currently opted in.
  The role derives `native_docker`; do not put that group in
  `host_profile_packages`. It selects the engine, Compose and buildx together
  from the native repositories and enables the native service on managed site
  apply. See [system services](../system_services/README.md#docker-approved-native-defaults)
  for runtime policy and opt-out behavior. `dev` does not imply Docker, and
  Docker does not imply `dev`.
- Optional GUI, creative and font groups remain in the catalog, not selected by
  default. A group without a complete supported provider fails closed when
  selected; catalog presence is not a promise of installability.

These are inventory selections, not installer flags. A full `./install` or
`./install --system-only` runs managed system convergence. `--update` validates
the selected package plan and upgrades installed packages; it does not
converge newly selected desktop package groups or activate their services.
`--user-only` does not run the system package or service roles.

## Retained Satty and recording commands (2026-11-09)

`hyprland_session` now requires native Arch `satty` and the source provider
`wl-screenrec`; Debian requires source providers for both. This does not replace
the distinct Hyprshot → Swappy action. `session-core` installs the canonical
`scripts/theme-manager/{screenshot,screenrecord}` as checkout-independent commands.

`tasks/capture{,-source}.yml` downloads checksum-pinned official archives, extracts
root-owned source and builds with `/usr/bin/cargo build --locked --release` under
the private non-login `dragonarchy-capture-build` account. Only the executable and
license are installed in `/usr/local/{bin,share/doc}`. Native distro Rust/C/GTK and
FFmpeg build inputs remain native packages; no rustup, root Cargo, AUR or invented
binary release. Cargo still needs registry access (and the locked FFmpeg sys Git
dependency on Debian); this pins source/dependencies, not the native toolchain.

| Selected source | Official commit | Archive SHA256 |
| --- | --- | --- |
| Debian Satty 0.18.1 | `Satty-org/Satty` `d7719e5b5202352614d740f4c3e50b576e06f05a` | `e21a83e97cc043b340ba946587e8bcf5589119ded44383acdd1235a6c4a86d02` |
| Debian wl-screenrec 0.2.0 | `rosalyntg/wl-screenrec` `719619426e1f5a5680ed1d05565366a1c28223f5` | `81e737afcecf249787c8112cab7637fc556fd3231227acb515f894f7a0fa9705` |
| Arch wl-screenrec 0.3.2 | `rosalyntg/wl-screenrec` `73b589070f03b47d144ad16de5b65c611d037cea` | `268abd0ac689a76b49e33c03de45267f756cd17f8da52c7fe269fb285a6f1ea9` |

URLs are `https://codeload.github.com/<repository>/tar.gz/<commit>`; archive bytes
were read and hashed without building/executing them. Debian 13 metadata supplies
Rust 1.85.1/FFmpeg 7.1; Ubuntu 26.04 supplies Rust 1.93.1/FFmpeg 8.0. The older
recorder uses ffmpeg-next 8 and locked sys patch commit
`ff4b564de3c3cca2c5e3dac955482ae81c9e12f5`; Arch's current FFmpeg 9 requires the
newer recorder (Rust let-chains). Older Satty avoids a newer toolchain/ABI floor;
the official 0.22.0 x86_64 binary was inspected read-only and needs GLIBC_2.43,
so it is **not** an admitted Debian 13 artifact. Arch Extra's native Satty 0.22.0
still supports the old `--action-on-enter` spelling. Both source versions support
`--save-after-copy`, `--copy-command` and `--early-exit`.

The pre-mutation capture gate admits only selected Linux x86_64 Arch, Debian 13
and Ubuntu 26.04; unknown identifiers/architectures/releases fail before packages.
No headless group changed. These are source-compatible recipes, not native build
or capture acceptance. Official native metadata: [Arch package API](https://archlinux.org/packages/extra/x86_64/satty/json/),
[Debian 13 Packages](https://deb.debian.org/debian/dists/trixie/main/binary-amd64/Packages.xz),
[Ubuntu 26.04 main](https://archive.ubuntu.com/ubuntu/dists/resolute/main/binary-amd64/Packages.xz)
and [universe](https://archive.ubuntu.com/ubuntu/dists/resolute/universe/binary-amd64/Packages.xz).

`screenshot [region|output]` uses grim plus its own slurp selection and captures
successfully before starting Satty; Enter
copies the annotation and saves it. Cancellation never kills another selector.
Direct grim is necessary here: the pinned Hyprshot 1.3.0 source starts a watchdog
that globally kills hyprpicker even for raw captures. The distinct retained
Hyprshot/Swappy action is unchanged, not silently replaced by Satty.
Unique private media staging and exclusive publication avoid replacing personal
files. `screenrecord [region|output]` selects a region/output explicitly and toggles
only its own foreground wrapper through a private runtime socket and lock. It
signals only its unreaped direct child, never a stored/recycled/unknown PID.
Graceful stop awaits muxer finalization; failures retain nonempty incomplete media
with an explicit path, never delete old recordings. A second invocation can also
cancel this command's selector. The caller must keep the first invocation alive;
SIGKILL/machine failure is not graceful finalization or a crash-recovery guarantee.

`DRAGON_SCREENRECORD_ENCODER=vaapi` (default) lets upstream choose a supported
encoder; explicit `cpu` adds the actual upstream `--no-hw`. There are no fabricated
FFmpeg CLI options or codec assumptions. **Both modes still need DRM/VAAPI capture**;
the command checks device access, then upstream performs actual capability
negotiation and reports failures. No CPU-only/no-GPU promise, automatic fallback,
unselected hardware driver, or audio recording is implied. Unknown backend values
fail explicitly. Hardware driver selection (notably the undeclared Ubuntu GPU),
codec availability, clean installed GUI/clipboard capture and repeat/cutover/recovery
remain separately approved native gates; no such operation ran here.

The canonical input is `scripts/install/deps.manifest.toml`. Every selected group
is required. `install.yml` rejects all unprovided AUR/script requirements before
native packages **or** the vendor executable are installed. A partially provided
desktop still cannot be installed. The plan exporter's `pending.script` means
non-repo requirements, not necessarily unimplemented providers.

## Desktop keyring and SSH agent

The selected `hyprland_session` requires `gnome-keyring` and the native GCR SSH
agent package: `gcr-4` under `platforms.arch.pacman` (`firedragon`), and the
existing `gcr4` under `platforms.debian.apt` (`ubuntu-mobile-dev`). The
[package resolver](tasks/resolve.yml) passes the exporter’s native lists to
[the pacman task](tasks/arch-native.yml) or [the apt path](tasks/install.yml)
(the guarded apt transaction when `git-credential-libsecret` is selected).
Neither package is added to the `core_cli` plan for `microdragon`.

Arch Extra's x86_64 file lists checked 2026-11-28 show that
[`gcr-4`](https://archlinux.org/packages/extra/x86_64/gcr-4/files/) ships
`/usr/lib/gcr-ssh-agent` and `gcr-ssh-agent.{socket,service}` in
`/usr/lib/systemd/user/`. The separate
[`gnome-keyring`](https://archlinux.org/packages/extra/x86_64/gnome-keyring/files/)
package ships `gnome-keyring-daemon.{socket,service}` in that same unit directory,
the Secrets and PKCS#11 XDG autostart entries, and the
`org.freedesktop.secrets.service` D-Bus activation file.

The managed Hyprland Lua config defaults an unset `SSH_AUTH_SOCK` to
`$XDG_RUNTIME_DIR/gcr/ssh`, matching `ListenStream=%t/gcr/ssh` in the
[upstream GCR 4.4.1 socket](https://github.com/GNOME/gcr/blob/4.4.1/gcr/gcr-ssh-agent.socket.in).
`dragon-desktop-session` requests that socket only when the session selects that
endpoint and excludes `SSH_AUTH_SOCK` from its own systemd and D-Bus environment
imports. The upstream socket can itself set the systemd user-manager variable
on startup; the managed importer’s behavior does not override that vendor behavior.
This is package and caller source evidence, not native qualification of agent
activation, PAM unlock, Secret Service, or Git credential routing.

## Desktop audio and local media ownership

Only the selected `hyprland_session` plans admit the retained PipeWire server,
ALSA routing/utilities, Pulse compatibility, WirePlumber, `pamixer`, `playerctl`,
`pactl`, `rtkit` and optional WOB display. Arch explicitly selects `pipewire-audio`
(including Bluetooth SPA) and `libpulse` (`pactl`); Debian/Ubuntu explicitly selects
`libspa-0.2-bluetooth` and `pulseaudio-utils` (clients, **not** the old server).
Headless plans are unchanged. This supplies Bluetooth audio support, not pairing,
radio enablement, or the separately retained Bluetooth system-service policy.

Provenance checked 2026-11-09: official Arch package JSON/file lists for
[`pipewire-audio`](https://archlinux.org/packages/extra/x86_64/pipewire-audio/json/),
[`pipewire-pulse`](https://archlinux.org/packages/extra/x86_64/pipewire-pulse/json/),
[`pipewire-alsa`](https://archlinux.org/packages/extra/x86_64/pipewire-alsa/json/),
[`wireplumber`](https://archlinux.org/packages/extra/x86_64/wireplumber/json/) and
[`libpulse`](https://archlinux.org/packages/extra/x86_64/libpulse/files/json/), and
the controller's existing Ubuntu 26.04 apt metadata/native unit files. Debian
13/Ubuntu 26.04 remain the selected desktop provider boundary described below;
no arbitrary older-release compatibility or target hardware readiness is claimed.

`audio-preflight.yml` inspects installed packages **before native mutation** and
refuses known incumbent PulseAudio/alternative PipeWire policy/system owners.
No package is removed automatically and there is no bypass flag. Preserve old
configuration/state, obtain scoped approval, and perform the cutover separately.
It does not identify arbitrary locally installed or racing unknown daemons.

The managed graphical entry point calls `dragon-audio-session` after environment
import and manager reload. The legacy graphical launcher and autostart rerun
also use this gate; Ansible/chezmoi and shell profiles do not. The gate requires
a non-root user with a private runtime directory and an owned Wayland socket.
It serializes its own requests with a lock on the private directory inode; it
does not open old lock files or write an ownership receipt.

Before requesting starts, the gate inspects the loaded distributor units and
their effective activation and conflict dependencies, including the service
behind the Pulse socket. It refuses queued jobs, active or independently
activated legacy unit/process owners, local unit overrides, and unknown
dependencies or stop propagation. It requests only inactive/failed members of
`pipewire.socket`, `pipewire-pulse.socket`, and `wireplumber.service`, without
replacing conflicting pending jobs. WirePlumber pulls in PipeWire; Pulse
compatibility remains socket-activated. Successful requests do not certify
audio readiness. The checks and start requests are not atomic with respect to
independent user-manager clients or same-user processes; approved cutover still
requires quiescence.

Distributor user-manager lifetimes remain intact. The helper never sends a stop,
adopts a running process, forks a fallback daemon, enables/presets a unit, sets
linger, writes audio configuration, or resets device choices or volume.

`dragon-media-local {volume-up|volume-down|mute|play-pause|next|previous}` is an
installed **local-only** API, retaining the 5% volume step/100% cap, mute toggle,
MPRIS actions, and bounded optional writes to the existing owned session WOB FIFO.
It neither creates an OSD daemon nor changes the existing Moonlight routing helper.
The Moonlight-focused remote branch and binding cutover remain separately owned
and unresolved; no host endpoint, SSH identity or key is shipped by this API.

## Wlogout provider boundary

Debian/Ubuntu uses native `wlogout` (Ubuntu 26.04 metadata: 1.2.2-1build1).
The official Arch package API has no Wlogout package; its AUR record is not a
repo-native provider. `script.hyprland_session: wlogout` instead selects
`tasks/wlogout.yml`: upstream **1.2.2**, tag commit
`2db390f3bb1f57e73b3172a7c24f4c1fe35c0c96`, verified from the
[official tag](https://api.github.com/repos/ArtsyMacaw/wlogout/git/ref/tags/1.2.2).
The downloaded official codeload archive's measured SHA-256 is
`eb9c4d4b33e186b4c014b5ddb67027be6228d9a622947d56da7788240402dc5b`.
Native Arch `gtk3`, `gtk-layer-shell`, `meson`, `ninja`, `gcc`, and `pkgconf`
were checked against official package metadata and the pinned upstream Meson
dependencies/options. A dedicated non-login build account builds root-owned
source in its private cache (`--wrap-mode=nodownload`); only the native executable
and license are published root-owned under `/usr/local`. Warnings are not errors
on newer native toolchains; no build, GUI or target acceptance has run here.
The separately curated user layout/icons/CSS own all selected UI inputs; this
provider does not publish upstream `/etc/wlogout` defaults or power policy.

## Other Debian-family native mappings

`apt.hyprland_session` now supplies these retained commands:

| Command | Package |
| --- | --- |
| `swappy` | `swappy` |
| `nm-applet` | `network-manager-applet` |
| `swaync`, `swaync-client` | `sway-notification-center` |
| `swayosd-server`, `swayosd-client` | `swayosd` |

Provenance checked 2026-11-09: the official Debian archive pools for
[Swappy](https://deb.debian.org/debian/pool/main/s/swappy/),
[NetworkManager applet](https://deb.debian.org/debian/pool/main/n/network-manager-applet/),
[SwayNC](https://deb.debian.org/debian/pool/main/s/sway-notification-center/), and
[SwayOSD](https://deb.debian.org/debian/pool/main/s/swayosd/), plus the controller's
existing Ubuntu 26.04 (resolute) apt metadata and installed-file lists. Ubuntu
metadata identifies versions `1.5.1-2build1`, `1.36.0-4ubuntu1`, `0.12.4-1`, and
`0.3.0-2`, respectively. These are observed versions, **not pins**. The applet is
the direct binary package; `network-manager-gnome` is transitional on these newer
distributions and is not needed. This does not enable NetworkManager services or
establish availability/compatibility on unknown target releases. Older releases
may lack these packages (or other existing Hyprland packages); no external apt
repository or distro upgrade is implicitly configured.

Both desktop plans also select native `imv`, `mpv`, and `fontconfig` for the
retained user launchers/font configuration. Debian `fonts-liberation` and Arch
`ttf-liberation` supply Liberation Sans/Serif; Arch `ttf-cascadia-mono-nerd`
supplies CaskaydiaMono Nerd Font. The Arch package names were checked against
the [official package search API](https://archlinux.org/packages/search/json/?q=cascadia)
and individual `extra` package metadata; the Debian names against existing
Ubuntu resolute apt metadata (`fonts-liberation2` there is transitional).
Debian `fonts-cascadia-code` is **not** a substitute for the configured Nerd Font
family. `script.hyprland_session: caskaydiamono-nerd-font` selects the concrete
official archive provider below, not fontconfig fallback. No unrelated font
bundle or launcher package group is selected.

## Debian Hyprshot

`tasks/hyprshot.yml` installs the official upstream **1.3.0** single-file Bash
executable into `/usr/local/bin/hyprshot`, root-owned mode 0755. The
[release](https://github.com/Gustash/Hyprshot/releases/tag/1.3.0)'s annotated tag
`438899423850c45cb15122da2d33f7c68575f441` resolves to commit
`054b8967c4adcb56f0f71e3e3f54ba5febdbcca2`. The download uses that commit and the
SHA-256 of the reviewed upstream script, not `latest` or a moving tag. Ansible's
`get_url` verifies the checksum and skips unchanged content; no downloaded code
is executed during provisioning. GitHub HTTPS is required at installation time.

The upstream [dependency list and manual installation instructions](https://github.com/Gustash/Hyprshot/blob/054b8967c4adcb56f0f71e3e3f54ba5febdbcca2/README.md)
describe this installation method. `apt.hyprland_session` owns `grim`, `slurp`,
`jq`, `wl-clipboard`, `libnotify-bin`, `hyprland`/`hyprctl`, and optional
`hyprpicker`; `procps` and `util-linux` supply the script's process tools and
`getopt`. Bash/coreutils come from the supported base system. The selected
`hyprshot -m region --raw | swappy -f -` binding uses options present in 1.3.0.
This is a provider, not proof of native screenshot behavior or of compatibility
with an as-yet-unknown target compositor version. Arch keeps its native Hyprshot
package and never invokes this vendor provider.

## Debian clipboard persistence

`tasks/wl-clip-persist.yml` builds official upstream **0.5.0**, tag commit
`e26fde01c13922e3a65049dafb7d5adfbc52626e`, from a SHA-256-pinned
[source archive](https://codeload.github.com/Linus789/wl-clip-persist/tar.gz/e26fde01c13922e3a65049dafb7d5adfbc52626e).
The [official release](https://github.com/Linus789/wl-clip-persist/releases/tag/v0.5.0)
has **no binary assets**. No third-party executable or Arch binary is repackaged
for Debian. Native `cargo`, `rustc`, `gcc`, and `libc6-dev` are therefore required;
`libgcc-s1` is a runtime dependency, and `ca-certificates` supports HTTPS source
and Cargo registry downloads. No rustup/downloaded compiler is used.

Before **any** native/vendor action, `providers-preflight.yml` requires gathered
Linux/Debian-family facts, `ansible_architecture` of `x86_64` or `aarch64`, and
Debian **13** or Ubuntu **26.04**. Other/missing facts fail closed. This deliberately
narrow boundary comes from the upstream [Rust 1.85 minimum](https://github.com/Linus789/wl-clip-persist/blob/e26fde01c13922e3a65049dafb7d5adfbc52626e/Cargo.toml),
Debian trixie's official package index (`rustc`/`cargo` 1.85.1), and existing
Ubuntu resolute metadata (1.93.1). It does not claim older releases are supported.

The recipe creates a dedicated locked, non-login `dragonarchy-wlclip-build`
system account/group; it does not use the target login account or its credentials.
Source stays root-owned; Cargo home/output live in that account's private cache.
`/usr/bin/cargo build --locked --release --target <architecture>-unknown-linux-gnu`
uses the gathered architecture, committed `Cargo.lock` and registry checksums,
with `/usr/bin/rustc` and the distro linker. It needs HTTPS
access to crates.io and its index. A source change or missing output triggers a
build; repeat convergence reuses the output and repairs the installed copy when
needed. Only the compiled executable is copied root-owned mode 0755 into
`/usr/local/bin/wl-clip-persist`. This pins source/dependencies, not the native
compiler version or byte-identical builds. No build was run to qualify this recipe.
The upstream license is installed under `/usr/local/share/doc/wl-clip-persist/`.

The pinned [README](https://github.com/Linus789/wl-clip-persist/blob/e26fde01c13922e3a65049dafb7d5adfbc52626e/README.md)
and CLI source explicitly support the retained arguments
`--clipboard regular --all-mime-type-regex '^(?!x-kde-passwordManagerHint).+'`.
Compositor data-control protocol support is still a target/session prerequisite;
the provider does not start the daemon or change session ownership. Arch keeps
its native `wl-clip-persist` package.

## Debian CaskaydiaMono Nerd Font

`tasks/caskaydiamono.yml` downloads the official Nerd Fonts **3.5.1**
[CascadiaMono archive](https://github.com/ryanoasis/nerd-fonts/releases/download/v3.5.1/CascadiaMono.tar.xz),
verified against both GitHub release metadata and the downloaded bytes:
SHA-256 `e4fe0248bbe2558e907d26b55ed287403972f946239a4ea3f7a8afd3365ad6ba`.
It extracts only `CaskaydiaMonoNerdFont-{Regular,Bold,Italic,BoldItalic}.ttf` and
`LICENSE` into `/usr/local/share/fonts/dragonarchy-caskaydiamono`, root-owned
mode 0644. These are architecture-independent TrueType fonts. Read-only `fc-scan`
of the upstream Regular face reports **CaskaydiaMono Nerd Font,CaskaydiaMono NF**,
not plain Cascadia and not the separate `Nerd Font Mono` family.

The manifest selects `fontconfig` and `xz-utils`; the extraction notifies a
directory-scoped `fc-cache --force` handler **only when changed**. No user font
directory/preferences are written. No cache refresh was executed during this
repository implementation. Arch continues using its native font package.

## Clipse on both desktop families

`tasks/clipse.yml` installs the official
[1.2.1 Wayland release](https://github.com/savedra1/clipse/releases/tag/v1.2.1)
to `/usr/local/bin/clipse`, root-owned 0755. Both desktop manifests select its
concrete `script` requirement; Arch no longer mislabels this binary provider as
an AUR install. The preflight requires actual gathered Linux, matching OS family,
and `ansible_architecture` of `x86_64` or `aarch64` **before any native/provider
action**. Other/missing facts fail closed. The official Wayland artifacts were
downloaded read-only; computed archive hashes match GitHub release digests:

| Architecture | Official release asset | SHA-256 |
| --- | --- | --- |
| `x86_64` | `clipse_v1.2.1_linux_wayland_amd64.tar.gz` | `0853240cbfa8efc1a73baebf4e202f70dc14c832bb5a8b74c650ab410e294003` |
| `aarch64` | `clipse_v1.2.1_linux_wayland_arm64.tar.gz` | `976b4d255c92a8e9ba4e2e4448069e128a74e98a3cd89a6814cdc9e2381991cc` |

Archive members are `clipse-linux-wayland-{amd64,arm64}`. Their ELF headers report
machines 62/183 and no `PT_INTERP`: no compiler or foreign distro libc is supplied.
The provider also installs the upstream license pinned to release commit
`95d666b6cd8cbaec22732d605bc838365f144617`. Wayland runtime `wl-clipboard`, terminal
`kitty`, and wrapper process tools (`procps`/`procps-ng`) are selected native
requirements. No daemon/TUI/clipboard operation is performed by provisioning.

The pinned [config loader](https://github.com/savedra1/clipse/blob/95d666b6cd8cbaec22732d605bc838365f144617/config/config.go)
and [theme loader](https://github.com/savedra1/clipse/blob/95d666b6cd8cbaec22732d605bc838365f144617/config/theme.go)
read **JSON**, not TOML. The unsupported shipped TOML and disabled static theme
are removed. The real `config.json` is now only a static fresh-home default at
`dragon/clipse.defaults.json`; managed bootstrap initializes absent runtime
`clipse/config.json` and preserves existing preferences/history. Defaults retain
history 100, disk persistence, no duplicates/no timed deletion, Kitty image
previews, selection, pinning and keyboard filtering/navigation. The configured
`-listen`, `-p`, `-enable-real-time` flags are supported by 1.2.1. No uinput or
auto-paste policy is added.

The canonical `generate-clipse-themes` renders enabled native JSON theme fields
from a selected palette. Managed bootstrap includes that renderer in identity,
snapshot publication/recovery, and retained-palette-only compatibility for older
generations; live `theme-set` uses exactly the same renderer. Runtime
`custom_theme.json`, config/preferences, history and image data stay out of static
ownership. This is not an old-home migration or proof of live TUI recoloring.
Unsupported fabricated TOML features and exact keyboard behavior are documented
in `packages/hyprland/.config/clipse/README.md`, not reimplemented speculatively.

## Coherent Walker / Elephant release

The selected product pair is now **Walker 2.17.2 + Elephant 2.22.1**, not a claim
that these were the existing fleet versions. `tasks/launcher.yml` installs the
official checksum-pinned x86_64 Linux artifacts and the finite plugin composition
in `vars/launcher.yml`. No compiler, AUR framework or moving release is used.
The backend and all 15 selected plugin archives were downloaded read-only and
their computed SHA-256 values match the official GitHub release digests. Backend
archive SHA-256 is `53098cd67fbd0eb256d02594b06ef6817031ed93e93911126bea9904b33ad775`;
Walker is `57e68d1f9f14782f1ae0f1c704509749a545a92531b8788b76b16bc29fcc5c19`.
Exact plugin hashes are product data in that vars file, not dynamically fetched
metadata. Sources/releases:

- [Walker 2.17.2](https://github.com/abenz1267/walker/releases/tag/v2.17.2), commit
  `a515085fd39fae80acc086c8fbfd9b7771a9a11d`.
- [Elephant 2.22.1](https://github.com/abenz1267/elephant/releases/tag/v2.22.1), commit
  `8f1e21d6efe40b8b3953f95b9574f99f717caf91`.

The pair's `activate`, `providerstate`, `query`, `subscribe` wire schemas match
after excluding language package/options. Read-only Go build metadata reports
Go **1.27.1**, CGO enabled, GOAMD64=v1 for the backend and every plugin, with no
shared dependency version conflicts. Published plugin module metadata reports
`v2.22.1+dirty`: pinning verified published bytes is intentional, not a claim of
byte-identical builds from the clean source commit. Actual Go plugin loading is
still a native qualification requirement; no plugin was loaded for these checks.

The retained composition is desktopapplications, files, clipboard, calc, runner,
websearch, providerlist, todo, bookmarks, archlinuxpkgs, symbols, unicode,
bluetooth, menus, windows. Copilot is absent. A root-owned release-specific
directory contains only canonical `.so` names; the `/usr/local/bin/elephant`
entry point rejects unexpected files, forces that provider directory and disables
development discovery. No old system/config plugin directory is searched by the
managed entry point. The Arch package provider is naturally unavailable on
Debian; it does not imply an AUR/package installer on Debian.

Before **any** package/provider mutation, gathered facts must admit the pair
together through `hyprland_session`: Linux **x86_64**, matching Arch family or
Debian **13** / Ubuntu **26.04**, and read-only `getconf GNU_LIBC_VERSION` must
report **glibc >= 2.39** (the actual Walker ELF requirement). Other facts fail
closed. Walker's GTK4/layer-shell/Poppler libraries and Elephant's ImageMagick,
wl-clipboard, qalc, fd and BlueZ requirements are selected natively, not guessed
vendor packages. Debian uses a private `fd -> /usr/bin/fdfind` shim because this
Elephant release checks for fdfind but its indexer actually invokes `fd`.
Optional LocalSend is still detected only if installed; no unrelated GUI/host
extra group is silently selected. Bluetooth activation and compositor window
protocol support remain host/session requirements, not package presence claims.

### Real configuration and retained menus

Installed Dragon desktop controls (`session-core.manifest`) use these same
Walker `-m menus:<name>` / Elephant `menus:default` APIs. The fixed Utilities
actions call installed `dragon-cli` argv, never the mixed checkout provisioner.
The terminal menu uses Python and a TTY, not a new mandatory gum dependency.
About uses `fastfetch --config <XDG_CONFIG_HOME>/dragon/about.json`; the explicit
local module list contains no command/network/title/serial modules and does not
replace the user's normal Fastfetch config. Arch core already selects fastfetch;
Debian desktop now selects its native package: official Debian13 main metadata
lists **2.40.4+dfsg-1**, and Ubuntu26.04 universe lists
**2.57.1+dfsg-1ubuntu1**. These are verified availability examples, not pins or
authorization to install. Source evidence:
`https://deb.debian.org/debian/dists/trixie/main/binary-amd64/Packages.xz`,
`https://packages.ubuntu.com/resolute/fastfetch`, and upstream
`https://raw.githubusercontent.com/fastfetch-cli/fastfetch/2.57.1/src/data/help.json`
(`--config`) / `doc/json_schema.json` (the selected modules and null logo).
Headless package groups and payload selection are unchanged. Native/About/TTY
execution and complete legacy administrative CLI parity remain unqualified.

The active Walker TOML now uses the selected release's `keybinds`, placeholders,
provider prefixes/delimiters and real actions instead of mixing obsolete builtin
schemas. It retains applications/files/clipboard/symbols/unicode, calculator,
runner, personal bookmarks, web search, windows and every existing Dragon menu.
Return executes ordinary menu actions and opens submenus; gallery/background
apply/preview/revert/favorite/remove/undo and keybindings actions retain their
dirty Lua/helper implementations and quoting. Those Lua `GetEntries`, `Actions`,
`SubMenu`, `PreviewType=file` and `lua:InstallTheme` APIs exist in the selected
Elephant source; they are not rewritten to a fictional protocol.

Global Elephant `launch_prefix = "uwsm app -- "` and `terminal_cmd = "kitty -e"`
replace obsolete duplicate `runprefix` provider files. No duplicate provider
configs are generated by the legacy setup helper. Shipped link bookmarks live
in `menus:dragon_bookmarks` (`b:`); `%` continues to use personal bookmarks.
The four shipped search engines and explicit clipboard edit/history settings are
fresh-home defaults initialized through the existing bootstrap preferences
transaction. Existing user engine order, custom config, bookmarks/CSV, clipboard
history/images and preferences are never merged, deleted or rewritten here.
Clipse and Elephant retain independent histories. The clipboard chooser no
longer deletes guessed paths/restarts Elephant while falsely claiming history
was cleared; each UI exposes its own actual clear operation.

Legacy `[builtins.*]`, `[keys]`, `[search]`, `[events]`, and `[activation_mode]`
are not supported schemas in this Walker release. Native actions, result limit,
prefixes, launch intent, resume/exact search, direct Alt result shortcuts and
Emacs next/previous intent are expressed through real fields. Legacy Tab
typeahead/Alt-only label visibility and builtin AI/SSH/translation were not
established working capabilities by the old mixed config and are **not claimed
as ported**. Nothing enables the retired Elephant Copilot plugin or changes
unrelated Copilot integrations. Any requirement to retain those additional
unestablished interactions needs explicit disposition, not invented keys.

Walker uses the release's built-in XML layout, not legacy `layout.toml`.
The provider pins the release's structural CSS in
`/usr/local/share/dragon-launcher/walker-2.17.2.css`. The canonical Walker renderer
combines that with only the selected palette. Managed theme-bootstrap includes
it in identity/snapshots/publication and retains the base for exact new-generation
undo; old generations adapt only Walker from their retained palette. Live
theme-set uses the same selected renderer. `walker/themes/current/` remains
runtime-excluded. Other GTK/btop/SwayNC/Waybar/Clipse publication/recovery paths
remain in place; this source integration is not a native apply/undo qualification.

Retained Elephant theme/gallery/background menus now use curated installed
commands and the existing `theme-bootstrap` lock/publication/recovery owner.
`theme-set`/`theme-undo` are explicitly live; offline preparation remains
`theme-bootstrap set`/`undo`. Live refresh follows publication, is not atomic
with it, and reports failures without claiming a rollback of session effects.
Shipped `dragon/theme-inputs` and personal `themes` are enumerated with qualified
`shipped:SLUG`/`personal:SLUG` IDs; plain slugs prefer personal themes. Git internals
are never generation assets. Preview retains the original generation/wallpaper
and refuses legacy preview markers rather than migrating personal history.

Theme install requires a real HTTPS/SSH Git URL and never replaces an existing
directory. Update fast-forwards only clean, installer-marked personal repositories;
unmanaged personal themes remain untouched. Removal refuses current/preview and
wallpaper references and moves owned sources to `themes/.retired` for recovery.
Theme updating is distinct from control-plane `install --update`.

The managed Hyprland output controller owns swaybg, a required native backend
in both `hyprland_session` plans. The only swww package mapping is in Arch's
explicit `hyprland_base` bundle, which neither desktop selects. Package presence
does not select a wallpaper renderer: `auto` uses owned swaybg, and explicit
swww refuses because its IPC endpoint is unqualified. Managed payloads no
longer deliver the fixed wallpaper unit or its launcher. Unknown existing
wallpaper processes require an explicit cutover, not a broad kill or fallback.
GTK derived settings use personal base preferences; Plymouth/SDDM stay
Ansible-owned. No native clean-home menu, service, update or cutover acceptance
has run; those checks remain required before parity closure.

### Single normal session owner, not a hostile-process or readiness claim

Curated `elephant.service` and `walker.service` are the only managed server/UI
owners. The compositor calls installed `dragon-desktop-session start`, which
imports its environment, reloads units and requests Elephant then Walker.
The scoped `restart` command only restarts monitor/workspace helpers;
it does not recover or replace the launcher pair. Provisioning itself starts
neither service.

The Elephant entry point's normal invocation delegates to systemd; only the
managed server invocation holds a cooperative flock across exec. It refuses any
pre-existing socket/path **before upstream can unlink it or start provider
workers**. It never deletes unknown/stale paths or kills unknown processes.
Crash leftovers therefore require explicit owner inspection/recovery, not blind
restart cleanup. This protects cooperating managed entry points, not independent
unmodified old binaries or malicious same-UID processes. Existing legacy servers
must be quiesced in a separately approved cutover. One graphical session per user
is the declared current scope; simultaneous sessions are not coordinated here.
`Type=exec`, dependency ordering or a socket are **not plugin/UI readiness**.
Normal Walker discovery executes trusted installed plugins/menu Lua as upstream
does; it is not used as an external side-effect-free acceptance probe.

## Required package gate status

### Selected development defaults (row 5, 2026-11-09)

Only inventory-selected `dev` owns these defaults. The canonical `packages` role installs them before
`users`; all inputs are system-owned, so no account/home bootstrap role is needed.
**Owner disposition, 2026-11-09:** `microdragon` retains only `core_cli`,
without `dev`. The
unconditional legacy Go/Node/fnm/Python-tool/Ruby/Rust bootstrap outcome is
explicitly retired there. Existing installed runtimes, personal
managers, files and history remain untouched; this disposition grants no uninstall
or cleanup authority. Once explicitly selected on a host, these development
providers remain required.

- Go: native `go` / `golang-go`, including `go` and `gofmt`. Never remove a distro
  package, `/usr/local/go`, a personal GOPATH or a user-managed toolchain. Native
  versions track configured distro repositories (`state: present`, targeted
  managed updates), not upstream latest; project Go directives may require a
  separate user-selected toolchain. Existing `/usr/local/go` or local Go command
  owners block the plan before package mutation pending approved cutover.
- Ruby: native `ruby`, Arch `ruby-bundler` / Debian-family `bundler` provide
  `ruby`, `gem`, `bundle` and `bundler`. Selected native compiler/make/pkg-config,
  Ruby headers (included in Arch ruby; Debian `ruby-dev`), OpenSSL, zlib, libffi
  and libyaml development inputs support retained gem builds. Versions follow
  distro policy; project Bundler locks/user rbenv remain personal. No root or
  user `gem install`, `bundle install` or project dependency installation occurs.
- Python CLIs: actual distro packages provide `poetry`, `black`, `flake8`, `mypy`
  (`python-poetry`, `python-black`, `python-flake8`, `mypy` on Arch;
  `python3-poetry`, `black`, `flake8`, `mypy` on Debian/Ubuntu). `pipx` remains
  available for personal isolated tools but is **not** their managed provider.
  Versions follow distro repositories, not PyPI latest. Existing pipx/pyenv/tool
  venvs and user-local commands remain untouched; no global pip or force install.
- Node: official **26.13.0 LTS**, explicitly pinned rather than resolving
  `--lts` at apply time. Official `nodejs.org/dist/index.json` and
  `nodejs/Release/main/schedule.json`, read 2026-11-09, identify 26 (Lithium) as
  the current LTS line since 2026-10-28, supported through 2029-04-30. This
  replaces the legacy latest-LTS intent with a reviewable fixed default, not
  project version enforcement. SHA256s come from that exact release's
  `SHASUMS256.txt`; x64/arm64 GNU Linux only, kernel >=4.18/glibc >=2.28.
- fnm: official **1.39.0** executable zip, x64/arm64 SHA256 digests from
  `Schniz/fnm` release asset metadata (x64 bytes also independently hashed).
  No installer pipeline, rustup/user Cargo build or fnm toolchain invocation.
  Pins, exact official URLs/architecture maps/checksums live in `vars/dev.yml`
  and `tasks/dev.yml`; supported native package facts are Arch, Debian 13 and
  Ubuntu 26.04. Unknown releases fail closed, not a claim of package availability.

Node (including npm/npx and upstream bundled licenses) and fnm are root-owned
versioned artifacts under `/opt/dragonarchy`, published by inspected root-owned
`/usr/local/bin/{node,npm,npx,fnm}` links. They provide commands on a clean home
without editing project versions, fnm aliases, a user's default version, global
npm packages or shell files. Unrelated existing command links/files, system Node
or fnm, and legacy local Go owners fail before package mutation; preserve them
and obtain explicit owner cutover. The role never removes them. A future pin
change must also explicitly admit migration of the old managed links; it cannot
force-overwrite an arbitrary owner. Native package upgrades are separate from
reviewed artifact pin changes (`update.yml` updates native packages only).

The existing managed Zsh profile exposes `/usr/local/bin`, initializes fnm once
when available (even with no pre-existing fnm home), and respects an existing nvm
instead of initializing two managers. User fnm executables/defaults and project
selection stay mutable; no chezmoi-managed `.node-version`, `.nvmrc`, fnm alias,
pyenv/rbenv selection, pipx venv or toolchain state is added. Existing manager
choices can override these *defaults*: they are not competing managed owners.
Non-Zsh consumers must retain the normal `/usr/local/bin:/usr/bin` PATH; services
with a restricted PATH must use absolute commands or explicitly declare it.

Official Arch package metadata and Debian 13/Ubuntu 26.04 package pages were
read, not installed. No clean-home runtime, gem compilation, native availability,
repeat convergence or cutover has been qualified. The Rust/CLI follow-up below
closes replacement inputs, not live user-manager migration or native acceptance.
Cursor/additional binary tools remain row-5 gaps; host extras and authentication
remain separate rows 3–4 gaps. Native qualification and approved incumbent
cutover/recovery remain open; the headless disposition does not close them.

#### Rust development and retained CLI follow-up (2026-11-09)

Inventory-selected `dev` explicitly requires Arch `rust` (including Cargo) or
Debian-family `rustc`, `cargo`: clean homes get real `/usr/bin/rustc` and
`/usr/bin/cargo`, independently of capture's build dependencies. This minimal
default tracks distro releases, **not upstream stable/latest**. No new rustup
manager, installer, `rustup default`, Cargo invocation or home state is installed.
Existing user rustup defaults/project overrides, `CARGO_HOME`, `RUSTUP_HOME`,
registries, installed tools and history stay personal. Zsh prepends existing
`${CARGO_HOME:-$HOME/.cargo}/bin` even without `cargo/env`; personal managers win,
and missing/broken selected toolchains are not silently reset or bypassed.
Project `rust-toolchain.toml` selection still requires a personal rustup manager;
distro Cargo does not act as a rustup proxy.

`tasks/rust-preflight.yml` refuses `/usr/bin/rustup` and
`/usr/local/bin/{rustup,rustc,cargo}` (including dangling links) before native
package mutation, with no uninstall/adoption. Arch `rustup` conflicts with `rust`
and `cargo`; the contradictory legacy `hyprland_base` rustup request is removed,
retaining its concrete distro rust owner. Capture still invokes absolute
`/usr/bin/{cargo,rustc}` under its separate non-login identity/private Cargo home
and restricted PATH; login-user defaults cannot redirect it. No root Cargo home.

Arch `core_cli` keeps its declared `lsd`, `bat`, `ripgrep` (`rg`), `zoxide`,
`eza`, `lazygit`, `dua-cli` (`dua`) and `git-delta` (`delta`). Debian core
keeps `lsd`, `bat` (the `batcat` command), `ripgrep` and `zoxide`. Debian `dev`
still supplies native `eza`, `lazygit` and `git-delta` and the pinned `dua-cli`
provider below. The managed Zsh `lg` alias is conditional on LazyGit; its
configuration file does not require the binary. The shell uses lsd rather
than eza, and managed Git does not select `delta` as a pager. Those commands
remain available through `dev` without implicitly selecting the whole toolchain
for the session. Zsh selects `batcat` for the pager and fzf previews without
the optional `dev`-owned `/usr/local/bin/bat` link. Unknown incumbents block
before publishing that link.
No personal Cargo-installed tool is removed/reinstalled or continuously owned.

Official Arch Extra `/json/` and `/files/json/` metadata, Debian trixie main and
Ubuntu resolute main/universe `Packages.xz` were read 2026-11-09. Observed native
versions (not pins or target-release discovery):

| Package | Arch | Debian 13 | Ubuntu 26.04 |
| --- | --- | --- | --- |
| Rust/Cargo | rust 1.99.1-1 | 1.85.1+dfsg1-1+deb13u1 | 1.93.1ubuntu1 |
| lsd | 1.2.0-2 | 1.1.5-5+b1 | 1.2.0-1 |
| bat | 0.26.1-3 | 0.25.0-2+b2 | 0.25.0-5ubuntu1 |
| ripgrep | 15.2.0-1 | 14.1.1-1+b4 | 15.1.0-1ubuntu1 |
| zoxide | 0.10.0-1 | 0.9.7-1+b1 | 0.9.8-1+b1 |
| eza | 0.23.5-2 | 0.21.0-1+b1 | 0.23.4-1ubuntu1 |
| git-delta | 0.20.1-1 | 0.18.2-4+b1 | 0.18.2-8 |
| dua-cli | 3.0.0-1 | absent | absent |

Metadata routes: `https://archlinux.org/packages/extra/x86_64/<package>/{json/,files/json/}`,
`https://deb.debian.org/debian/dists/trixie/main/binary-amd64/Packages.xz`,
`https://archive.ubuntu.com/ubuntu/dists/resolute/{main,universe}/binary-amd64/Packages.xz`,
and `https://packages.{debian.org/trixie,ubuntu.com/resolute}/amd64/bat/filelist`.
Debian-family non-amd64 native package availability remains unqualified.

Only Debian dev selects official **dua 3.0.1** Linux musl artifacts from
`https://github.com/Byron/dua-cli/releases/download/v3.0.1/`:

| Archive | SHA256 |
| --- | --- |
| `dua-v3.0.1-x86_64-unknown-linux-musl.tar.gz` | `a0834d1247c39a0048fa3e7f520a2afa23538c06c5945ca992e49813290319e0` |
| `dua-v3.0.1-aarch64-unknown-linux-musl.tar.gz` | `30b6e9f14c9ac6cf1daaf0f54f3e54bde6dd0e88daf4d3d95c0c8dd9c00b526b` |

Both archive hashes match official tag-release API digests; read-only ELF headers
confirm matching machines and no program interpreter (no glibc ABI dependency).
No binary was executed. Only dua/LICENSE are extracted root-owned into versioned
`/opt/dragonarchy/dua-v3.0.1-<target>` with an inspected `/usr/local/bin/dua` link.
An existing `/usr/bin/dua` or unrelated local link/file blocks before mutation;
no silent distro/vendor conflict. This reuses selected-dev facts and artifact
lifecycle, not a Cargo/bootstrap framework. Future pins need explicit old-link
migration. Clean-home commands, approved incumbent cutover/recovery, repeat
convergence and native fleet qualification remain OPEN; legacy installers stay
until independent acceptance permits removal.

Both selected desktop plans now have **zero unprovided requirements** on admitted
platforms. Exported `pending.script` still lists concrete non-repo providers:
Arch `clipse, elephant, walker`; Debian additionally `hyprshot, wl-clip-persist,
caskaydiamono-nerd-font`. Required AUR is empty, not silently ignored. Unknown
script/AUR identifiers and unsupported platform facts still fail before any
package mutation. Host extras remain unselected and do not gain providers here.

This closes the bounded package-provider/configuration admission gap, **not fleet
parity**. Native plugin loading/availability, session activation, keyboard/mouse,
theme/menu behavior, multiple-writer cutover/recovery, clean-home retained live
helpers and final incumbent fleet qualification remain unproven/deferred.

## Owner-selected Vivaldi standard packages (2026-11-09)

The owner selected **Vivaldi** for clean desktops, then explicitly selected
**Standard packages**: accept documented vendor codec/repository behavior and use
normal package ownership and updates. This supersedes the earlier no-background-
updater constraint for Vivaldi package/launch behavior only. It authorizes source
implementation, **not installation, browser launch or any live change**.

`deps.manifest.toml` selects official Arch extra/x86_64 `vivaldi` and the concrete
Debian script-tier provider `vivaldi-stable` only through `hyprland_session`.
Headless `microdragon` remains core-only. The package role's
`tasks/vivaldi-preflight.yml` gates Linux x86_64, declared Arch family, Debian13
or Ubuntu26.04 before any package mutation. The Debian bootstrap checksum is also
verified before native package actions. Unknown facts, alternative Vivaldi
packages, local command/launcher shadows, unpackaged system payloads and
unenrolled Debian installations refuse without uninstall/adoption/overwrite.
Other browsers may coexist; their personal defaults remain untouched.

### Bootstrap trust and normal update owner

Arch uses the normal official package manager/keyring, not a vendor download or
AUR substitute. Official metadata inspected at
https://archlinux.org/packages/extra/x86_64/vivaldi/json/ reports
`vivaldi 8.3.4191.30-1`; this is evidence, **not an Arch version pin**.
The official `/files/` list confirms `vivaldi-stable.desktop`.

Debian installs the **unmodified** official amd64 deb through Ansible apt/dpkg:

- URL: https://repo.vivaldi.com/archive/deb/pool/main/vivaldi-stable_8.3.4191.30-1_amd64.deb
- Bootstrap version: **8.3.4191.30-1**; SHA256
  `f657f0838447d115784ff4065f9151f010f082d624c1e2e126c4853559657f8b`.
- Read-only verification chain: vendor HTTPS
  https://repo.vivaldi.com/archive/linux_signing_key.pub, fingerprint
  **8D1FA52AEF58A09D889DD4221256C34716BD9233** (KEY11), verifies detached
  `archive/deb/dists/stable/Release.gpg` over `Release`; its SHA256 authenticates
  `main/binary-amd64/Packages`, which authenticates the deb above.
  Key-file SHA256 `5c67d85c0aca9c0d166edb5bc5e6ebc21d67bce4e67c645e7bd76d299fd337ef`;
  Packages SHA256 `ef2d8284776b384362b15758c25d5f8c972cb02ec054a107baa30a06f3e4f0b1`.
  The package hash is the runtime trust gate; no online unsigned metadata parsing,
  unchecked curl pipeline, apt-key, trusted=yes or global trust import is used.
  HTTPS bootstrap is vendor-origin trust, not independent identity certification.
- Package CONTROL and payload were inspected offline, never executed. Its
  postinst installs scoped `/usr/share/keyrings/vivaldi-16BD9233.gpg` and future
  `vivaldi-5220E3E9.gpg`. Their embedded fingerprints are respectively KEY11
  above and **7C7CB2D56F7D2A950BCCAB4EBCE0DE545220E3E9** (KEY12).
  It generates `/etc/apt/sources.list.d/vivaldi.sources` pointing to
  `https://repo.vivaldi.com/stable/deb/`, suite stable/component main/amd64,
  **Signed-By: /usr/share/keyrings/vivaldi-16BD9233.gpg**. That stable Release
  signature was independently checked with KEY11 as well.

Dragonarchy writes **no repository stanza, keyring or /etc/default/vivaldi**.
The vendor owns those files and its updates/cron repair, avoiding duplicate
stanzas or competing constant writers. First enrollment refuses vendor files,
other Vivaldi apt stanzas or legacy global vendor-key files (and redirected apt
source files or unreadable scan paths) rather than let postinst migrate/remove incumbent configuration.
This is not a general scanner for arbitrary browser installs in personal paths.
Existing unknown homes/profiles are never inspected or adopted.

After successful dpkg enrollment, a root-owned
`/var/lib/dragonarchy/vivaldi-package-owner` receipt permits repeat convergence.
The old deb is **not replayed over an installed browser**; apt holds package
ownership and `tasks/upgrade.yml`'s existing apt-get update/upgrade handles future
releases. No hold, custom extraction/diversion/repackaging or codec disable is
added. The pinned bootstrap remains the reproducible initial trust input, not a
freeze on security updates. Review refreshed signed metadata/package scripts and
advance this bootstrap pin when maintaining it. KEY11 expires2027-02-07; the
inspected package embeds KEY12 for vendor-managed rotation. A future signature,
key or release compatibility failure must stop for maintenance, never disable
signature checking or silently broaden trust.

### Explicitly accepted future installation/launch effects and recovery

Normal Debian postinst installs icons and refreshes system desktop MIME caches;
appends Vivaldi associations to existing system `/usr/share/applications/defaults.list`;
registers x-www-browser/gnome-www-browser/vivaldi alternatives at priority200
(**automatic system browser alternatives may change**); installs/reloads its
AppArmor profile where supported; installs vendor keys/sources; and starts
`nohup /opt/vivaldi/update-ffmpeg ... &`. The codec script may download verified
codec payloads from GitHub/Electron or Snapcraft and write `/var/opt/vivaldi`.
Vendor `/etc/cron.daily/vivaldi` repairs keys/repository configuration and may
re-enable it after distro upgrades. Both platform launchers may automatically
fetch codecs, including in the background, and write user codec/cache state when
the user later launches the browser. These are **accepted standard-package
behaviors**, not a Dragonarchy daemon/service or authorization to execute them now.
Vendor uninstall/purge scripts also change alternatives/icons/AppArmor, undo
codecs and remove vendor configuration; this role never invokes them for cutover.

The existing missing-only MIME owner uses **vivaldi-stable.desktop on both
platforms**, with the retained installed Firefox/Chromium fallback order. Explicit
user defaults/removals or `BROWSER` protect the whole browser category. It does
not change profiles, extensions, bookmarks, history or existing preferences;
system-alternatives preservation is a different boundary and is not promised.
No static policy/helper change is necessary: its existing exact ID already
integrates the selected provider.

An installed Debian browser without the receipt (including interruption after
dpkg success but before receipt publication) fails for inspection/recovery, not
automatic adoption. Inspect package status, vendor configuration/trust,
alternatives and desired personal defaults under separately approved cutover;
do not delete data or fabricate the receipt to bypass that gate. Recovery from
an actual interrupted installation and native clean-home/repeat/default-preservation
acceptance remain unqualified. This closes **provider declaration in source only**,
not row9/native fleet readiness. No installer, provider, package script, codec,
browser, helper, service or home operation was run to produce this implementation.
