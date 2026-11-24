# Firedragon laptop power persistence

**Repository implementation aligned to the applied laptop handoff, 2026-11-11.
No remote deployment or native qualification.**

- Remote session: `ses_e351b8629ffexmIWgsxtMcNQVE`.
- Branch: `chore/reconcile-dotfiles`; HEAD:
  `502c642ad0e99989a888d05bbaef1db9206c6366`. Unstaged, uncommitted changes;
  unrelated dirty work preserved. No commit/push or additional agent.
- Authoritative laptop session: `ses_e351c90c1ffemu5MrfUVB8pN6L`.
  Read `MANIFEST.md`, `REPORT.md`, `01-firedragon.conf` and
  `dynamic-monitors.local.patch` under
  `/home/ubuntu/.local/state/dragonarchy/power-20261111-laptop-handoff/`.
  Those artifacts report local implementation and authenticated privileged apply;
  this worker did not execute or independently inspect the live laptop.

## Final policy and parity

This final declaration supersedes this worker's uncommitted initial draft of
TLP CPU ownership, a separate monitor helper, 35% brightness and 300/600 idle.
The draft helper/unit/JSON were removed; no second display daemon remains.

| Concern | AC | Battery | Managed owner |
| --- | --- | --- | --- |
| ASUS platform | Performance | Quiet | asusd |
| EPP | Performance | BalancePower | asusd, linked EPP=true |
| Charge ceiling | 80%, base threshold **0** | same | asusd alone |
| Boost | allowed | allowed | TLP; SAV also allowed |
| TLP EPP/platform/charge | explicit empty values | explicit empty values | disable TLP writers, including SAV |
| Wi-Fi powersave | off | on | TLP |
| GPU DPM performance level | auto | auto | TLP/driver, SAV also auto |
| USB/PCI runtime PM | existing auto/exclusions | same | TLP and retained AX210 compatibility |
| Panel mode | highest advertised native refresh (120) | native60 if available, otherwise highest native | existing dynamic-monitors owner |
| Refresh override | explicit available native rate wins | same | mutable `dynamic-monitors/internal-refresh-rate` |
| Panel brightness | conditional prior-value restoration | cap40%, never raise | dynamic-monitors, transitions only |
| Keyboard light | conditional prior-value restoration | off | same owner |
| Idle | lock300, DPMS330, **no idle suspend** | lock300, DPMS330, suspend1800 | existing hypridle owner, host config |
| Poll | 5 seconds | 5 seconds | existing monitor service, not another polling daemon |

The managed TLP host payload is **byte-identical to the supplied applied
`01-firedragon.conf`**, including all eight empty EPP/platform/charge settings.
Removing settings alone would reactivate TLP defaults. Deprecated Radeon
state/profile entries and ineffective Intel percentage limits are absent.
The handoff's retained ATA/SATA lines remain for exact parity; this is not a
claim that they affect the NVMe drive. No governor/frequency/CPU-idle restriction,
process-priority or scheduler adjustment is added.

## Actual managed owners and convergence

### System: Ansible

- Package selection remains `roles/packages` / `deps.manifest.toml`: existing
  native TLP/tlp-rdw, asusctl, brightnessctl and hypridle. Only firedragon's
  Intel thermald request is removed; no package is uninstalled. Hostvars declare
  PPD/tuned/thermald as conflicting system writers for future authorized apply.
- `roles/tlp` backs up/copies the exact host policy, reloads changed policy and
  enables **tlp.service only**. Its upstream 1.10.2 unit is active-exited,
  not a long-running daemon. Resume uses the vendor executable
  `/usr/lib/systemd/system-sleep/tlp`, not nonexistent tlp-sleep.service.
  Vendor `85-tlp.rules` handles source transitions. Role verification requires
  both hooks and checks effective `tlp-stat -c`, including empty writer fields,
  boost and Wi-Fi; later overrides cannot silently satisfy a different policy.
- Firedragon's `asus_laptop_managed_power_policy` and exact RON value map own
  linked EPP, both source profile switches, Quiet/Performance, their EPP
  mappings, cap80 and base0. The existing forced-Balanced task/check is bypassed
  for this declaration. Unknown scalar schemas or custom AC/battery commands
  refuse rather than being discarded. On drift only, the role quiesces asusd,
  backs up bounded field edits, restores its service and reapplies peripheral
  TLP settings. Other hardware/tuning fields survive. Repeat configuration
  does not restart a converged asusd; final role checks verify persisted values.
- Only all-bits `ppfeaturemask` and nonexistent `gpu_reset` are removed from
  the amdgpu payload. gpu_recovery/DC/runpm/dpm/audio and all existing GPU/BT
  resume helpers remain. No module unload, kernel or boot-flag replacement.
- Zram is not disk-resume storage: firedragon's inventory no longer dispatches
  the hibernation role, and its sleep drop-in disables unsupported hibernation
  modes. No swap allocation/removal or resume boot-state edit. Working s2idle
  and firmware-default ASPM remain; never force deep sleep or unsupported ASPM.

### Static user state: chezmoi

`session-core.manifest` maps the existing dynamic-monitor script and unit by
name, plus the optional firedragon power drop-in and host idle config. The exact
script allowlist adds only `scripts/theme-manager/dynamic-monitors`. There is
no whole hardware/scripts import or checkout dependency.

The shared idle configuration is still supplied for other desktops.
`toggle-idle` uses the declared `dragon/hypridle-host.conf` when present; only
firedragon receives it. It otherwise retains the established shared config.
Firedragon's 1800 action calls installed `dynamic-monitors --suspend-if-battery`,
which discovers power supplies and refuses unknown battery-source state rather
than assuming AC0. AC never triggers that idle suspend action.

Generated `hypr/monitor-runtime.lua` and the user's explicit refresh override
are excluded from static ownership. Brightness snapshots live only in the
private `$XDG_RUNTIME_DIR/dynamic-monitors-power/` directory. No continuous
brightness preference or refresh-override file is installed.

### Runtime and startup

- `dragon-launcher-session` imports the actual graphical environment, requests
  dynamic-monitors.service and the already-curated hypridle owner, and continues
  independent startup if one owner fails. Managed Lua autostart already calls
  that importer and does **not** call thermal-profile-init or fork hypridle.
  Local enablement is represented by this established compositor-owned startup,
  not a copied checkout unit/drop-in or a second wants-based activation path.
- The existing dynamic-monitor algorithm remains the single output/layout owner:
  native modes, internal fractional scale and external displays appended right.
  It now applies **native Lua `hl.monitor` via `hyprctl eval`**, not obsolete
  keyword syntax. Its generated Lua is loaded by the current managed compositor
  entrypoint. Publication rejects symlinks/unknown runtime-file ownership and
  avoids rewriting unchanged contents. Its one runtime lock covers watch/apply;
  detected incumbent script instances refuse without adoption or termination.
- A 5-second poll handles source/override/topology and mode/layout drift after
  reload/resume. `auto` or an absent override selects source policy. An explicit
  available native Hz wins; an unavailable requested Hz falls back to native
  maximum, matching the local handoff. No lower-resolution battery fallback.
- Brightness writes occur only at startup-on-battery/source transitions. The
  sole panel backlight is discovered; ASUS keyboard light is optional. Existing
  battery snapshots survive service restart. AC restores only unchanged automatic
  values; manual changes win. Snapshots intentionally do not survive logout or
  reboot. Same-value manual writes are indistinguishable from automatic ones.
- The base idle owner retains native DPMS and gains lock-aware sleep inhibition;
  firedragon's host config implements lock300 before DPMS330 and battery-only
  suspend1800. No old host-Lua checkout path or alternate Hyprlang startup is
  imported. The obsolete quiet initializer remains unselected; its shared
  source is preserved for unrelated consumers, not activated for this laptop.

Cooperative locks are not protection against hostile same-UID code. Unknown
unit/drop-in/Stow/target ownership still requires approved quiescent cutover;
this change does not solve the repository's general target-ownership gate.

## Upstream comparison, exact revisions

The handoff's current Omarchy HEAD is
[`5ea0c804674af19abc105c5d0c0d702f300e0e81`](https://github.com/basecamp/omarchy/tree/5ea0c804674af19abc105c5d0c0d702f300e0e81).
This worker also fetched the following official raw sources at that revision:

| Omarchy path | Decision |
| --- | --- |
| `bin/omarchy-powerprofiles-set` | PPD, source-specific remembered choices; default performance AC/balanced BAT. Retain source-aware performance, **not PPD** beside asusd/TLP. Quiet+BalancePower is the approved ASUS battery policy. |
| `shell/plugins/services/idle/Service.qml` | Current Quickshell IdleMonitor respects inhibitors, screensaver150/lock300. Repair the retained hypridle owner instead of importing another shell/screensaver. Lock300/DPMS330 and battery-only suspend are explicit host outcomes. |
| `default/hypr/monitor-settings.lua` | Native monitor rules preserve explicit preferences and avoid redundant writes. Keep one existing monitor owner and a mutable refresh override; upstream does not establish automatic battery60Hz. |
| `etc/NetworkManager/conf.d/omarchy-wifi-powersave.conf` | Upstream disables powersave for latency/firmware reliability. Approved departure: TLP BAT on/AC off; preserve a single writer and re-evaluate only on actual AX210 reliability evidence. |
| `etc/modprobe.d/omarchy-usb-autosuspend.conf` | Upstream globally disables autosuspend. Keep selective local TLP autosuspend with documented Bluetooth/audio exceptions instead. |
| `bin/omarchy-kernel` | Explicit locked boot selection/recovery, not evidence for battery savings from a kernel switch. Retain CachyOS7.3.3 and existing compatibility flags; no force-ASPM/deep/hibernate fiction. |

Earlier in this session, explicitly querying the upstream **master branch**
returned `f4378f0de5b44d331ee943746a97872b718a6c18`; that older branch is not
the final current-HEAD comparison. Its inspected
`install/config/hardware/intel/{thermald,lpmd,ptl-kernel}.sh` gates those CPU/
kernel practices to other hardware, while `install/config/plocate-ac-only.sh`
and `install/config/fast-shutdown.sh` concern different workloads/lifecycles.
None justifies adding AMD CPU daemons, scheduler/nice changes or shutdown tuning.

API evidence: TLP **1.10.2**, commit
`4c62f65f364080d812a418164656b8b22403a273`,
`{Makefile,tlp.service.in,tlp.rules.in,tlp-sleep}`; asusctl **6.5.0**,
`asusd/src/config.rs`, `rog-platform/src/platform.rs`; Hyprland **v0.57.2**,
`src/config/lua/bindings/LuaBindingsConfigRules.cpp`, `src/ipc/s1/Commands.cpp`.
Only official HTTP source was read; no distro clone, firmware/package download
or installation. The existing managed Hyprland >=0.57.2 gate still applies to
the audited local 0.57.1 session's future cutover.

## Changed paths

- `hosts/firedragon/etc/{tlp.d/01-firedragon.conf,modprobe.d/amdgpu.conf,systemd/sleep.conf.d/10-firedragon-sleep.conf}`
- `hosts/firedragon/dotfiles/.config/{hypr/hypridle.conf,systemd/user/dynamic-monitors.service.d/power.conf}` (new)
- `infra/ansible/inventory/{hosts.yml,host_vars/firedragon.yml}`
- `infra/ansible/roles/asus_laptop/{defaults/main.yml,tasks/configure.yml,tasks/verify.yml,tasks/power-owner.yml}` (last new)
- `infra/ansible/roles/tlp/{defaults/main.yml,handlers/main.yml,tasks/configure.yml,tasks/verify.yml}`
- `scripts/install/deps.manifest.toml` (only firedragon thermald removal)
- `infra/chezmoi/{lib/sync_manifest.py,manifests/session-core.manifest}`
- `packages/hardware/.config/systemd/user/dynamic-monitors.service`
- `packages/hyprland/.local/bin/dragon-launcher-session`
- `packages/hyprland/.config/hypr/{hyprland.lua,hypridle.conf}`
- `scripts/theme-manager/{dynamic-monitors,toggle-idle}`
- This report and `docs/architecture/managed-lifecycle.md`.

## Verification and remaining acceptance

Remote checks run after handoff alignment:

- Canonical `ansible-playbook -i inventory/hosts.yml playbooks/site.yml --syntax-check`
  from `infra/ansible`: **PASS**.
- `python3 -B tests/shell/package-closure-check.py`: **8/8 PASS**.
- Bash syntax for dynamic-monitors/importer; Python AST for toggle-idle;
  TOML and affected-role/inventory YAML parsing: **PASS**.
- `cmp` of the managed and handoff TLP payloads: **PASS, byte-identical**.
- Existing real four-host manifest selection and read-only planner: **PASS**,
  firedragon661, Ubuntu desktop656, headless259/259; assertions verify only
  firedragon gets host idle/power configuration, headless get no monitor owner.
- `git diff --check`: **PASS**. The `luac` command is unavailable, but the
  installed `liblua5.4.so.0` compiled the modified entrypoint using
  `luaL_loadbufferx` in text/parser-only mode: **PASS**, no Lua execution.
  Shellcheck is unavailable. No compositor, module/service/device/brightness/apply operation ran.
  No new unit suite was created. Initial draft f-string/YAML syntax errors
  were fixed; that draft Python monitor implementation was subsequently removed.

The **laptop handoff**, not this worker's remote checks, reports successful
authenticated apply, asusd/TLP active, AC Performance profile, performance EPP
on all16 CPU policies, boost1 and cap80; user idle/monitor services active,
one hypridle, clean Lua config errors and native120.002Hz/scale1.5 on AC.
Loaded GPU feature mask remains `ffffffff` despite corrected on-disk config:
normal approved initramfs refresh/reboot is still required; none was done.

Subsequent owner-supplied **real laptop battery acceptance** after unplugging:
AC0 online0, BAT Discharging79%, platform quiet, all CPU EPP balance_power,
boost1, Wi-Fi power_save on, internal2880x1620@60.001Hz scale1.5,
brightness160000/400000 (40%), keyboard0, hypridle/dynamic-monitors active and
empty compositor config errors. This establishes the actual battery transition
for those settings **on the laptop only**, not remote managed qualification.

Still unqualified: explicit refresh override on battery,
actual idle deadlines/authentication/suspend/resume and next login. Also open:
managed native package/Lua compatibility, clean-home/Stow/unknown-owner cutover,
external-display/layout integration, recovery, repeat convergence and final
four-host qualification. Do not infer measured savings from static parity.

**AC return correction:** the owner subsequently reports verified platform
performance, all EPPperformance, boost1, Wi-Fi powersaveoff, native120.002Hz,
active services and clean compositor on replug. **Brightness restoration failed**
on that local run: panel stayed40%, keyboard0. The local worker traced the
space-separated snapshot read under global newline/tab IFS. The managed helper
now explicitly uses `IFS=' ' read -r saved applied`; malformed state refuses
without deleting its record. Re-read the refreshed handoff manifest/report/patch:
the local minimal fix is complete. A focused local real-device acceptance loaded
the verbatim production transition functions and production IFS, used actual
brightnessctl/devices and isolated only runtime snapshots. BAT handling genuinely
dimmed180000→160000 and keyboard2→0; AC handling parsed those real snapshots,
restored180000/2 and consumed the private records. Final local AC brightness45%,
keyboard2 and monitor service active; private test state removed. This verifies
the corrected production transition **function** on real hardware, not a physical
source transition: hardware stayed on AC during that check. The initial failed
physical cycle is resolved by the subsequent acceptance below, not erased from
history. This worker ran no laptop/device/service action.

**Corrected full physical cycle — laptop PASS:** the user subsequently physically
unplugged/replugged, and the coordinator freshly read actual state on both legs.
On BAT: AC0online0, Discharging, platformquiet, all16 EPPbalance_power,
native60.001Hz, brightness160000/400000 (40%), keyboard0, Wi-Fi powersaveon,
hypridle/dynamic-monitors active. Actual saved runtime snapshots were keyboard
`2 0` and panel `180000 160000`. After physical replug: AC0online1,
Notcharging at cap80, platformperformance, all CPU EPPperformance, boost1,
native120.002Hz, brightness180000 (45%), keyboard2, Wi-Fi powersaveoff,
both services active, empty hyprctl config errors and an empty restoration
snapshot directory (records consumed). This verifies corrected physical
battery→AC switching **including brightness restoration on the laptop**.
Remote managed native/cutover qualification, actual idle deadlines/suspend,
measured savings and normal initramfs refresh/reboot remain unverified.

Next authorized work should qualify those exact installed flows, preserving
old source/journal/target/unit backups and later manual edits; do not rerun the
laptop's hash-guarded initial privileged apply or bypass its guards. The local
handoff documents its separate rollback and root backup directory.

### Separate firmware finding — manual only

The supplied ASUS finding reports installed BIOS303 versus official BIOS307
dated2025-12-02, including security fixes (CVE-2025-22830); BIOS306 includes
earlier AMD/LogoFAIL fixes. See the
[official M1505YA BIOS page](https://www.asus.com/laptops/for-home/vivobook/asus-vivobook-15-oled-m1505/helpdesk_bios?model2Name=M1505YA).
This worker did not independently verify that dynamic page or download firmware.
Any update requires a **separate deliberate manual workflow**, vendor model/
image verification, reliable power and recovery precautions. Never flash as
part of this policy apply; no firmware task/provider is added.

No remote deployment, SSH, native package/service/boot action, graphics-app
work, staging, commit or push. No agents, worktrees, background jobs or temporary
owned build/download resources were created; nothing requires retirement.
The session remains available for follow-up. Native parity closure stays open.
