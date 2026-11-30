# Project Rust on `dev-vm`

Ubuntu’s apt `rustc` and `cargo` remain Dragonarchy’s system defaults. This
role is for the headless `dev-vm` profile on Ubuntu 26.04 x86_64. Once the role
is selected and applied to the guest with system privileges, it publishes
`/usr/local/lib/dragonarchy-dev-vm-rust/dragonarchy-rust`. It installs no
compiler during provisioning and adds no `PATH` entries, shell startup code,
system Rust commands, or services.

As the non-root developer on the provisioned guest, use an exact Rust release
and targets selected by your trusted project. For example:

```sh
rust_vm=/usr/local/lib/dragonarchy-dev-vm-rust/dragonarchy-rust
"$rust_vm" install 1.85.0 aarch64-linux-android
"$rust_vm" run 1.85.0 rustc --version
"$rust_vm" run 1.85.0 cargo build --target aarch64-linux-android
```

Use the version and targets your project actually needs; the example does not
declare a project default. Omit the target for a host-only install. `install`
fetches the requested release if missing and adds only the extra targets named
on that invocation. A Rust target supplies the Rust standard library, not a
cross linker or SDK such as the Android NDK. `run` requires an installed exact
release and does not install a missing toolchain. It selects that release only
for the child process; it does not interpret project toolchain files or edit
them. Cargo builds in trusted checkouts can still fetch dependencies and honor
project configuration (including compiler overrides).

The driver uses `~/.dragonarchy-dev-vm-rust/rustup` for `RUSTUP_HOME` and
`~/.dragonarchy-dev-vm-rust/cargo` for `CARGO_HOME`. It neither adopts nor
migrates `~/.rustup` or `~/.cargo`, and it does not set a Rustup default
toolchain. Use the explicit driver instead of sourcing shell code or adding
the isolated toolchain to your login `PATH`. Keep the isolated state private,
do not redirect its contents into other homes, and serialize installs. If
ownership checks fail or initial state creation is interrupted, inspect and
preserve the incumbent before retrying; the driver does not take it over.

## Pinned provider

The `rustup-init` binary from the official
[Rustup 1.29.3 archive][archive] matched the [published SHA-256][checksum].
Rustup 1.29.3 [dispatches that binary in CLI mode][dispatch] under the name
`rustup`; the role never runs it in installer mode. The driver neither self-updates
Rustup nor tracks Rust release channels. A different Rustup pin or installed
driver requires a separately reviewed cutover: repeat provisioning verifies the
existing owner marker and bytes and refuses to replace a changed payload.

[archive]: https://static.rust-lang.org/rustup/archive/1.29.3/x86_64-unknown-linux-gnu/rustup-init
[checksum]: https://static.rust-lang.org/rustup/archive/1.29.3/x86_64-unknown-linux-gnu/rustup-init.sha256
[dispatch]: https://github.com/rust-lang/rustup/blob/1.29.3/src/bin/rustup-init.rs#L95-L102
