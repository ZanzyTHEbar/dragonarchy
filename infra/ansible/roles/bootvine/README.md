# Bootvine system owner — NEW product addition

This is new product work authorized separately from the parity audit baseline
(2026-11-09, host snapshots 21:23–21:29 UTC). It does not change the lifecycle
closure ledger or certify any existing host. Ansible alone owns the executable,
configuration and system units; neither chezmoi nor the theme runtime owns them.
Bootvine replaces a **boot/shutdown display**, not SDDM, getty or journald.

## Delivered boundary and the remaining product decision

The role builds and stages a real pinned provider, config and upstream units on
explicitly selected native Arch/CachyOS/Debian/Ubuntu hosts. **Only
`bootvine_activation: staged` is accepted.** Units are installed but never
enabled, started or reloaded. Initrd hooks are inert payloads outside generator
search paths. No current fleet host is selected. `opencode-runtime`, declared or
detected containers, non-systemd PID 1 and missing real tty12 fail closed before
mutation. No Nix/NixOS dependency is introduced.

**Activation blocker:** v0.1.3's `console_takeover.rs::QuietKernelConsole` writes
`1` to `/proc/sys/kernel/printk`, repeatedly, while drawing; `live_desk.rs` also
uses systemd `SetShowStatus`. Kernel errors other than emergency messages are
therefore hidden from the console while it runs, though journal collection is
not disabled. There is no upstream configuration switch to preserve the kernel
error console. It also forcibly foregrounds tty12. This conflicts with the
requested no-error-suppression/no-console-override policy. Merely omitting
`quiet` or preserving journald does **not** solve that conflict. The role refuses
activation rather than selecting that policy implicitly. Resolve this with an
upstream-supported preservation mode (preferred), or an explicit owner decision
to accept upstream behavior; the latter requires a reviewed role change, not an
inventory bypass. No downstream Rust fork or unverified sandbox workaround is
claimed.

## Provenance and reproducibility

- Source: <https://codeberg.org/wvhulle/bootvine>, annotated tag `v0.1.3` peeled
  to **`f43ece2f72625efb8ebfe9adede76abc2b0f146f`**. The tag object is
  `937c539101a65f11a7f0f1e895b8ba4453f5303d`.
- Main at inspection: `a7e33b453a82ecfe9e98d060008b3b20b6924f62`, **not** the
  release pin. Integration inputs were read from the release checkout.
- Exact upstream toolchain: `nightly-2026-07-19`; package MSRV 1.91, edition
  2024. Build uses that toolchain, upstream `Cargo.lock`, `--locked --release
  --package bootvine --jobs 2`. Registry sources retain lockfile checksums.
- Source builds because upstream documents this installation provider; no
  guessed binary assets, distro package, rustup bootstrap URL or moving branch.
  Full commit pinning is not an upstream signature/authentication claim.
- Native build dependencies come from the selected distro's configured package
  repositories. Their versions and linker/libc are not pinned here: this is a
  pinned source/dependency/toolchain recipe, **not byte-identical builds**.
- Build is unprivileged as `dragon-bootvine-build`, outside `/tmp`, with no
  Bootvine execution. Root copies only the compiled binary and upstream files;
  it never invokes `bootvine install`, `cargo install`, or an installer script.

Pinned upstream references: [install](https://codeberg.org/wvhulle/bootvine/src/commit/f43ece2f72625efb8ebfe9adede76abc2b0f146f/docs/install.md),
[configuration](https://codeberg.org/wvhulle/bootvine/src/commit/f43ece2f72625efb8ebfe9adede76abc2b0f146f/docs/configuration.md),
[architecture](https://codeberg.org/wvhulle/bootvine/src/commit/f43ece2f72625efb8ebfe9adede76abc2b0f146f/docs/architecture.md),
[source](https://codeberg.org/wvhulle/bootvine/src/commit/f43ece2f72625efb8ebfe9adede76abc2b0f146f/bootvine/src/console_session/console_takeover.rs).

## Selection and ownership

After separate **native staging** approval, add the intended inventory host to
the `bootvine` group and `bootvine` to its `host_capabilities`. Keep
`bootvine_activation: staged`. `site.yml` imports the dedicated `bootvine.yml`
playbook; the empty group currently means no fleet change. This dedicated role
owns its provider and dependency installation, not the generic package plan;
there is no AUR/pending-tier bypass or duplicate package provider.

Before applying, provision the pinned toolchain for the native target in a
root-owned shared rustup home, readable/executable by the build account. Defaults
are `bootvine_rustup: /usr/local/bin/rustup` and
`bootvine_rustup_home: /opt/dragonarchy/rustup`; override those paths to existing
trusted installations if necessary. `rustup run` (without `--install`) checks
that exact toolchain before package installation; automatic installation is
disabled. This role deliberately does not invent another Rust bootstrap owner.
Ensure Ansible's supported unprivileged `become_user` transport prerequisites
are available. Native package availability/toolchain/linking remain unqualified.

Owned output paths:

| Path | State |
| --- | --- |
| `/usr/bin/bootvine` | built executable, never run by role |
| `/usr/lib/systemd/system/bootvine{,-shutdown}.service` | exact upstream units; tty12, stderr to journal; disabled |
| `/etc/bootvine.toml` | timing only: final frame 1s, DM handoff wait 10s |
| `/usr/share/dragonarchy/bootvine/` | license, provenance, inert selected initrd/resume payload |
| `/etc/dragonarchy-bootvine-owner` | file-ownership receipt, not completion/qualification proof |
| `/usr/local/src/dragonarchy/bootvine-<commit>` | root-owned pinned source |
| `/var/lib/dragonarchy/bootvine-build/` | dedicated build user's Cargo cache/target |

First staging refuses pre-existing owned outputs. Repeat staging accepts its
ownership receipt, but still refuses activation symlinks, overrides, alternate
executable, live initrd hooks or resume drop-in. It does not adopt another
installation. This trusted-root receipt is not tamper authentication. Unknown
custom unit names, other enablement targets, or previously embedded initrd
copies require operator inspection; this is not universal boot-state detection.

## Initrd and recovery contract

`bootvine_initrd` selects **payload staging**, never enrollment or rebuilding:

| Value | Supported boundary |
| --- | --- |
| `none` (default) | stage 2 and shutdown only, once future activation is approved; correct for Ubuntu/Debian initramfs-tools |
| `dracut` | stage upstream `90bootvine/module-setup.sh` and resume drop-in; requires an already-systemd dracut image for future enrollment |
| `mkinitcpio` | Arch only; stage upstream `sd-bootvine` and resume drop-in; requires an existing systemd hook/image |

No conversion from initramfs-tools or busybox mkinitcpio, no implicit choice of
generator, no replacing `HOOKS`, no `rd.systemd`/GRUB/kernel parameters, no
crypttab, Secure Boot signing, unlock, resume-device or bootloader changes. No
dracut config is installed. Changing the selection can leave an older **inert**
payload in the share directory; it cannot enroll itself. Live initrd support is
blocked, not certified by those staged files.

### Operator cutover — deferred, not executable by this role

All target inspection, package/build/apply, service/VT/display, initramfs and
boot operations need separate scoped approval. Once console policy is resolved:

1. Record target distro/release/architecture, systemd >=246 PID 1, real free
   tty12, current console/getty, display manager, Plymouth ownership, generator,
   bootloader, encryption/resume and Secure Boot requirements. Preserve a known
   good boot entry/image and out-of-band or physical recovery access. Do not
   probe credentials or alter full-disk-unlock inputs.
2. Confirm existing Plymouth has an explicit owner/disposition. Do not run
   simultaneous boot-display owners and do not silently remove or disable it.
   Preserve normal console password agents and fallback gettys. Stage using the
   role; separately validate config with `bootvine check /etc/bootvine.toml`.
3. Review a separately implemented activation change before enabling the two
   system units. Do **not** manually start Bootvine in a live graphical session.
   Upstream orders boot before, and shutdown after, `display-manager.service`;
   SDDM remains the login owner with its own VT. No SDDM restart is needed for
   file staging. Native handoff has not been tested.
4. If early boot is required, verify the existing image is systemd-based before
   enrollment. Upstream's paths are
   `/usr/lib/dracut/modules.d/90bootvine/module-setup.sh` plus
   `/etc/dracut.conf.d/bootvine.conf` containing
   `add_dracutmodules+=" bootvine "`, **or**
   `/usr/lib/initcpio/install/sd-bootvine` selected after `systemd` in the existing
   `HOOKS`. Both expect `/usr/bin/bootvine`, the boot unit, optional config and
   `/usr/lib/systemd/system/systemd-hibernate-resume.service.d/bootvine.conf`.
   Installing that resume drop-in changes resume behavior: it is intentionally
   inert here. Preserve encryption hooks/order and inspect the generated image.
   Approved rebuild commands are distro-specific (`dracut --force` or
   `mkinitcpio -P`); none has been run. Do not switch Ubuntu to dracut implicitly.
5. Under explicit boot approval, qualify boot, failed jobs/journal visibility,
   SDDM handoff, normal console/password-agent fallback, shutdown, recovery and
   repeat convergence, with hardware-specific unlock/resume only if authorized.

### Recovery / removal — requires separately approved target operations

- Upstream `q`, `Ctrl-C`, or `Esc` returns the console/status output when no
  passphrase prompt is active; during a prompt those keys go to the agent.
  These keys cannot recover a hung event loop. Another getty must remain usable.
- For an approved future cutover, a one-boot recovery entry can mask
  `bootvine.service` and `bootvine-shutdown.service` using systemd's
  `systemd.mask=` parameters, plus `rd.systemd.mask=bootvine.service` for a
  systemd initrd. A known-good image without Bootvine is the stronger fallback;
  test recovery before relying on it. The role never edits these parameters.
- From a recovered system, disable the two units (do not delete SDDM/gettys or
  password agents). Remove only this owner's initrd hook/config/resume drop-in,
  remove `sd-bootvine` alone from `HOOKS` if used, and rebuild with the verified
  original generator before deleting the executable/unit/config. Otherwise an
  old image still contains Bootvine. Restore previous boot-display ownership
  only from recorded cutover state, never from a guessed Plymouth policy.
- For **staging-only** removal, no initrd files were enrolled or units enabled.
  Verify they are still inactive/unselected, remove group/capability selection,
  and remove only the outputs listed above after preserving local changes.
  Source/cache/build account cleanup is optional and must not remove a shared
  toolchain. The role deliberately does not offer an automatic destructive
  uninstall or call upstream uninstall against potentially foreign files.

## Repository-only checks

From `infra/ansible`: `ansible-playbook --syntax-check playbooks/bootvine.yml`
and `ansible-playbook --syntax-check playbooks/site.yml`. `--list-hosts` should
show no Bootvine targets in the shipped inventory. These commands do not build,
execute Bootvine, open a VT, contact a target, or prove native readiness.
