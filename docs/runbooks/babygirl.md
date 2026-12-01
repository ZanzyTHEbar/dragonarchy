# `babygirl`: local Apple Silicon profile

This profile selects Zsh, OpenCode V2, Neovim, cargo-gc and git-twig, with no
services. It uses its own [inventory](../../infra/ansible/darwin/inventory.json)
and [package play](../../infra/ansible/darwin/packages.yml). Run it in a native
terminal in `babygirl`'s local graphical login as the intended nonroot account.
The Mac's `LocalHostName`, UID, explicit user and account-database home must agree.

```bash
./install --host babygirl --user "$(id -un)" --dry-run
# Only after reviewing the plan and obtaining local apply authorization:
./install --host babygirl --user "$(id -un)"
```

`--system-only` publishes the two developer tools and their package receipts;
it does not configure the home. `--user-only` requires the package receipts
already to verify and applies only static user files. Both accept `--dry-run`.
Preview resolves local providers and checks the selected scope without a
download, staging directory or Ansible run. It cannot establish future
availability of release assets or native runtime behavior. The profile only
accepts local targeting, the standard account paths, and its own inventory.

## Providers

| Provider | Why this profile uses it |
|---|---|
| Apple Command Line Tools, native Python ≥3.9, `/bin/zsh` ≥5.9 | Installed native interpreter and login shell. Zsh uses the built-in prompt, vi keys, history search and completion; it does not fetch plugins at login. |
| Apple Git ≥2.40; existing Homebrew Git may stay | Twig needs modern Git. The guarded CoW workflow uses Apple Git; other shells can still use their installed Brew Git. |
| Homebrew `fzf`, `fd`, `zoxide`, `direnv`, `ripgrep` (`rg`), `lsd` | Native fuzzy completion and file discovery, jumping to directories, approved `.envrc` hooks, search, and enhanced listing. BSD `sed` provides preview without `bat`; macOS provides `open` and `pbcopy`. |
| Homebrew `ansible` ≥9 and `chezmoi` | Existing native executors for the local package play and static user state. Ansible is needed when package publication is pending; chezmoi is needed for user convergence. |
| Native OpenCode V2.4.3 at `~/.opencode/bin/opencode` | Reuse the installed runtime and its `--completions zsh` output. The existing `opencode2` shim stays in place. |
| Native Homebrew `neovim` (`nvim`) at `/opt/homebrew/bin/nvim` | Reuse the installed arm64 editor. Kickstart uses the existing Git, ripgrep and Command Line Tools; system clipboard registers use macOS `pbcopy` and `pbpaste`. |
| Homebrew `tree-sitter-cli` (`tree-sitter`) ≥0.26.1 | Builds the additional parsers requested by Kickstart. |
| Existing native Rust ≥1.89 | Cargo and rustc are prerequisites for `cargo gc`. The installer recognizes standard native Rustup, user-local native Cargo/rustc, or Homebrew `rust`. |
| Upstream [cargo-gc v0.1](https://github.com/leostera/cargo-gc/releases/tag/v0.1) and [git-twig v0.6.0](https://github.com/leostera/git-twig/releases/tag/v0.6.0) | Selected prebuilt arm64 releases with pinned archive SHA-256 and exact regular members. Publish to `~/.cargo/bin/cargo-gc` and `~/.local/bin/git-twig`. |

The Mac's known footprint already has Apple Zsh, Git, Command Line Tools,
the native Brew prefix, the six shell tools and OpenCode. Confirm the
executors and Rust separately. The installer refuses a missing or foreign
prerequisite. It does not run Brew, replace an installed runtime, build from
source, or require Node/npm for the profile.

If Cargo is absent and review confirms there is no other Rust manager, the
manual prerequisite is official [Rustup 1.28.2 for Apple Silicon][rustup]
with Rust `1.96.0`, profile `minimal`. Review and verify `rustup-init` against
[upstream SHA-256][rustup-sha] (`20ef5516c31b1ac2290084199ba77dbbcaa1406c45c1d978ca68558ef5964ef5`)
before running the downloaded executable as the authorized account:

```bash
./rustup-init --no-modify-path --default-toolchain 1.96.0 --profile minimal
```

This is a separate prerequisite action. Reuse an existing supported Rust
installation. `cargo-gc` prunes Cargo output; it does not clone files.
The profile sets `gc.keep = 4` and `gc.max-size = "8G"`, a per-profile
pruning threshold that still retains the newest generation. Leave Cargo's
target directory worktree-local and writable. Check the project's and
ancestor directories' Cargo config for target/build-dir overrides, including
symlinks. `cargo metadata --offline --no-deps --format-version 1` reports the
effective `target_directory`. Never aim multiple worktrees at one mutable
target or run `--unused` as part of routine startup.

[rustup]: https://static.rust-lang.org/rustup/archive/1.28.2/aarch64-apple-darwin/rustup-init
[rustup-sha]: https://static.rust-lang.org/rustup/archive/1.28.2/aarch64-apple-darwin/rustup-init.sha256

## Static user state and occupied-home cutover

Chezmoi renders the selected static files privately. Dragonarchy admits only
absent leaves or exact, inode-bound receipts for an earlier publication.
An interrupted publication can finish from its verified pending files on the
same revision. A different file, contents, mode, source selection or release
pin stops the installer for review. Keep the receipt and pending files intact;
do not use a raw `chezmoi apply` against the real home.

The active OpenCode config is `~/.config/opencode/opencode.json`, with native
agents, commands, applicable skills, and updates disabled. A compatible
existing `cli.json` and local JSON themes stay in place. The activation marker
is published last. The
[Darwin OpenCode package](../../packages/opencode-v2/darwin/README.md) documents
the overlay, pinned render, and occupied-host cutover. The package's MCP
connections remain disabled, and the Linux-only `oca` helper is not selected.

The actual Mac is occupied; the full profile has source-only validation. For a
separately approved cutover, first make a verified private backup and close
processes that could rewrite the affected files. Inspect the dry-run
conflicts as the target user. Account for startup files and compiled `.zwc`
files, the chezmoi source and config, OpenCode configuration and alternate
global inputs, and Cargo config. Manually retire only the reviewed conflicting
static paths to the backup and keep any compatible `cli.json`. If an old
`tui.json` is the only theme record, save it and reselect that theme from the
V2 settings after enrollment. Keep the original OpenCode binary, auth,
sessions, database, and package state in their own locations. Review unknown
paths and competing command providers separately. Rerun the dry-run before
apply; an occupied path is never adopted based on matching bytes.

### Neovim

The [Darwin manifest](../../infra/chezmoi/manifests/darwin-neovim.manifest)
selects Kickstart's `init.lua`, `lua/` and `doc/kickstart.txt` for `~/.config/nvim`.
When OpenCode and Neovim are selected together, the profile also publishes the
two editor specs under `~/.config/dragon/opencode/nvim/`. Neovim loads them only
when the OpenCode activation marker is enabled and `opencode` is on `PATH`.

The first normal `nvim` launch bootstraps the configured Lazy plugins and Lua
tools. Building the additional Tree-sitter parsers also needs the `tree-sitter`
CLI on `PATH`. Lazy's lockfile and Neovim's data, cache and state directories
are runtime-owned.

The occupied Mac received the editor-only payload from `389a98ce677c` with
receipt `~/.local/state/dragonarchy/babygirl-neovim-389a98ce677c74bc.json`.
Neovim 0.12.6 loaded `~/.config/nvim/init.lua`; Lazy and both Lua tools
bootstrapped. After the arm64 Homebrew `tree-sitter-cli` 0.27.2 bottle was
installed, one synchronous repair installed and loaded all 11 selected
parsers from `~/.local/share/nvim/site/parser/`. The repair receipt is
`~/.local/state/dragonarchy/babygirl-neovim-389a98ce677c74bc.parsers.json`.

## Verify the native Twig backend

Use an ordinary clean clone in `~/Developer/<project>/main`, with its
real `.git` directory inside `main`. Put each new worktree in a fresh sibling,
for example `~/Developer/<project>/feature-x`. The main checkout, Git common
directory, and destination parent must have the same device ID on the local
APFS Data volume. For routine explicitly requested worktree creation, `twignew
feat/x feature-x` checks that layout and fails visibly if Twig falls back.
Twig can leave a worktree on fallback; inspect it before retrying.

After separate authorization, on a small clean native test repository with
tracked files, verify the upstream invocation from `main`:

```zsh
/usr/bin/git rev-parse --path-format=absolute --git-common-dir
/usr/bin/stat -f '%d %N' "$PWD" "$PWD/.git" "${PWD:h}" /System/Volumes/Data
TWIG_TRACE=1 git twig new -b feat/cow-check ../cow-check HEAD
```

Require success, `git-twig: APFS CoW: verified tracked files`, and no
`git-twig: stock Git:` in the trace. For a clean fixture with a tracked
subdirectory also check `git-twig: APFS directory clones:` reports a positive
count. Native checkout can still rewrite individual files that do not match
the target commit; the trace is not a claim about all bytes or disk savings.
External filters, sparse checkouts, unsupported arguments and incompatible
filesystems can delegate to ordinary Git. The profile does not adopt, move,
or compact existing worktrees; OpenCode coordinator workers use native Git.
