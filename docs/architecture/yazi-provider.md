# Desktop Yazi provider

`hyprland_session` owns the file manager used by Super+E. Arch uses its native
`yazi` and `file` packages. The Debian-family selection uses official Yazi
26.9.1 musl release archives for Linux x86_64 and aarch64, plus native `file`,
`unzip` and `binutils`. Other OS releases or architectures fail preflight. The
provider is desktop-only; it neither owns user configuration nor installs
plugins, optional preview tools or personal shell state.

The [official release API](https://api.github.com/repos/sxyazi/yazi/releases/tags/v26.9.1)
declares both ZIP digests in `roles/packages/vars/yazi.yml`. The upstream
[release workflow](https://github.com/sxyazi/yazi/blob/v26.9.1/.github/workflows/draft.yml)
builds the two musl targets and the
[distribution task](https://github.com/sxyazi/yazi/blob/v26.9.1/yazi-build/src/dest.rs)
stages `yazi`, `ya` and `LICENSE` under `yazi-<target>/` in the ZIP, from the
same build as its Debian package. The official
[amd64](https://yazi-rs.github.io/builds/dists/stable/main/binary-amd64/Packages)
and [arm64](https://yazi-rs.github.io/builds/dists/stable/main/binary-arm64/Packages)
indexes identify the release's matching musl Debian artifacts and declare
`file` as their only required package. Rust's musl target specifications
default to a static C runtime; no host glibc floor is inferred for these musl
archives. Before publication the role checks the actual extracted ELF machine,
and refuses either an interpreter or a shared-library dependency. That check
is part of future provisioning, not evidence that it has run.

Preflight refuses existing distro commands, foreign files, redirected or
writable publication directories and links other than the exact selected
root-owned ones. The checksum-pinned archive and its extracted license remain
under the dedicated version/architecture root in `/usr/local/lib/dragon-yazi`.
Extraction is staged separately from the atomically copied executables; only
`yazi` and `ya` links are published in `/usr/local/bin`. Personal PATH
entries remain personal and may intentionally precede those system defaults.

Upgrades and rollbacks require a reviewed pin and explicit reconciliation of
the two existing links: a link to any other release is refused before package
mutation, not silently replaced. The old versioned directory is not deleted.
After authorized reconciliation the chosen revision can publish its exact
links; preserve foreign and personal installations rather than adopting them.
An interrupted first install before either directory's owner marker is written
also fails closed; inspect and reconcile that directory explicitly before retry.
No native installation, execution, repeat convergence or cutover is certified
by this source declaration.
