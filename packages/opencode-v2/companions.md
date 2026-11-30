# Optional companion tools

Install only what you will use, as the guest account. Select the supported
Linux build for `uname -m` and the guest's libc. Keep downloads and source
builds separate from existing tool installs and state. Verify release
integrity before running an artifact, and check its version and help after
installation. Dragonarchy does not update or start any of these tools.

## OCQ: an independent local queue

Use the [official OCQ repository](https://github.com/ZanzyTHEbar/ocq) (MIT).
The known source baseline is commit
`abba45d3c80bc9f238f901a1f725686e974e1215`, tree
`c44ea913de0f4cea1ce6e5ac8c734105e9bb1756`. It needs Linux and Go 1.26.5 or
newer. This is a known source identity, not a requirement to stay on this
revision. For another version, check the exact source and its state/upgrade
contract before opening an existing queue.

To build that baseline in a fresh private build directory:

```sh
set -eu
commit=abba45d3c80bc9f238f901a1f725686e974e1215
tree=c44ea913de0f4cea1ce6e5ac8c734105e9bb1756
go version
git clone --no-checkout https://github.com/ZanzyTHEbar/ocq.git ocq-source
test "$(git -C ocq-source rev-parse --verify "$commit^{tree}")" = "$tree"
git -C ocq-source checkout --detach "$commit"
changes=$(git -C ocq-source status --porcelain --untracked-files=all)
test -z "$changes"
(cd ocq-source && GOTOOLCHAIN=local go build -mod=readonly -trimpath -buildvcs=true -o ../ocq .)
go version -m ./ocq
sha256sum ./ocq
```

Check `vcs.revision` against the selected commit and `vcs.modified=false`
before installing the result as `ocq` in the user's chosen `PATH` directory.
For a prebuilt delivery, verify the binary against its trusted SHA-256
receipt and check the same source identity. Never build or install from
another user's working tree. `ocq --help` and `ocq dispatch --help` let you
check command availability without opening a store.

For an explicitly started smoke check, select a **new owner-private** queue
outside any repository. Use durable storage with SQLite locking, WAL and sync
support, and keep every client in the same host/kernel coherence domain
([storage contract](https://github.com/ZanzyTHEbar/ocq/blob/abba45d3c80bc9f238f901a1f725686e974e1215/docs/storage.md)).

```sh
(
  set -eu
  umask 077
  state_root="${XDG_STATE_HOME:-$HOME/.local/state}"
  mkdir -p -- "$state_root"
  state="$state_root/ocq-dev-vm-smoke"
  mkdir -- "$state"  # An existing path stops the smoke check.
  ocq --state-dir "$state" submit --key hello-v1 --cwd "$HOME" -- /usr/bin/printf '%s\n' hello
  ocq --state-dir "$state" dispatch --commands-only
)
```

From another shell, set `state` to the same absolute path. Use
`ocq --state-dir "$state" status JOB_ID` and `ocq --state-dir "$state" logs JOB_ID`
with the submitted job ID. Use Ctrl-C on the owned foreground dispatcher
after completion. This exercises
command dispatch only. The dispatcher has its own admission policy and does
not share `oc2-worker` slots. Do not use it as an alternate Coordinator
dispatch path. For a live store, even `list` can open writable state; review
the exact build's [state and upgrade procedure](https://github.com/ZanzyTHEbar/ocq/blob/abba45d3c80bc9f238f901a1f725686e974e1215/docs/command-core.md#state-and-upgrades)
before running a different binary against it.

The optional upstream `share/opencode/ocq-open/` in the same Git object is
for explicitly navigating to exact sessions in compatible OpenCode V2
terminal clients with a matched Herdr app and OCQ setup. See the upstream
[opt-in](https://github.com/ZanzyTHEbar/ocq/blob/abba45d3c80bc9f238f901a1f725686e974e1215/docs/herdr.md#opt-in-to-exact-navigation-in-your-normal-opencode-tui).
If needed, take the complete plugin directory from the verified Git object,
review its code and compatibility requirements, and enable it in your own
`cli.json` only for that setup. It is not a generic TUI command and
`herdr-core` alone does not provide the app or its mods.

## `herdr-core` / `hc`: headless terminals

Use the official [herdrdev/herdr-core source and instructions](https://github.com/herdrdev/herdr-core)
(Apache-2.0) and [release manifest](https://releases.herdr.dev/core/latest.json).
On Linux it publishes `linux-x86_64` and `linux-aarch64`; use the manifest's
asset and SHA-256 for the matching target. The upstream installer can be
downloaded and reviewed before running it:

```sh
curl -fsSLo herdr-core-install.sh https://releases.herdr.dev/core/install.sh
# Review the installer in a private download directory before running:
HC_INSTALL_DIR="$HOME/.local/bin" sh ./herdr-core-install.sh
```

The installer verifies the release archive and installs `herdr-core`, with
an `hc` link if the name is free. On an existing installation, it may perform
an update of the running core; plan that separately. Check `command -v hc`,
`hc --version`, and `hc --help` (`0.1.21` was inspected). Resolve any existing
unrelated `hc` first. Use `hc run` only when you intend to start a terminal
workload; core starts on demand and a program may outlive its viewer.
The Herdr app, TUI plugins, OCQ bridge, remote peer bindings, and terminal
state are separate from this headless capability.

## Anomaly `browse`: a real browser you pair yourself

Use [Anomaly's official release](https://github.com/anomalyco/browse#install)
or the `@opencode/browse` npm package (MIT; Node 22+ for the npm launcher):

```sh
npm install --global --prefix "$HOME/.local" @opencode/browse
browse --version
```

Check that `browse` resolves to the intended installation on the service's
`PATH`. Version `0.1.5` was inspected. The npm step installs the CLI; the
payload already provides the disabled `browse mcp` entry. Avoid `browse
install` on the managed config, since that command can edit agent settings
and trigger browser setup. The upstream relay can auto-update by default.
The deployed MCP entry requests notify-only updates for a relay it starts;
use the upstream notification update setting for a relay started outside
OpenCode as well (see `browse update --mode notify` in the upstream docs).

Install the official browse extension in the Chromium-family browser you
intend to lend. Run `browse pair` only when ready: it can start a relay and
prints a short-lived code for the extension's options. A remote browser
requires a separate owner-approved private network path; follow
[the upstream remote pairing guidance](https://github.com/anomalyco/browse#browser-on-another-computer)
for that case. No browser, extension, pairing data, or network binding is
provisioned here.

After connecting `browse` for an explicit OpenCode location, check the MCP's
`status` tool for the expected browser before acting. Use only agent-created
or explicitly lent tabs. Let the user handle logins, challenges and approvals
through handoff, and close only the tabs you created.

## DeusData `codebase-memory-mcp`: index a named project on demand

Use the [official DeusData release](https://github.com/DeusData/codebase-memory-mcp/releases)
(MIT). Choose the Linux archive for your architecture; `-portable` builds
avoid a host libc requirement. Verify the archive using the official
[checksums and attestation instructions](https://github.com/DeusData/codebase-memory-mcp#security).
Extract and put only `codebase-memory-mcp` on the service's `PATH`.
Do not run the upstream agent-config installer, hooks, or UI setup; the
OpenCode entry is already declared. Verify `codebase-memory-mcp --version`
(`0.11.0` was inspected).

Before the first MCP connection, verify the guest owner's runtime settings
using commands supported by your installed release:

```sh
codebase-memory-mcp config get auto_index
codebase-memory-mcp config get watcher_enabled
```

Keep `auto_index` off. For on-demand-only use, on a fresh instance or after
coordinating with other users of that account's daemon, use `config set
auto_index false` and `config set watcher_enabled false`. The watcher setting
is read at daemon start. Set these deliberately in the account's private
state; this package never edits it. See [runtime settings](https://github.com/DeusData/codebase-memory-mcp/blob/main/docs/CONFIGURATION.md)
for version-specific watcher and cache behavior. A connection or direct CLI
query can start the companion's local coordination process.

For a named repository you are authorized to index, connect only
`codebase-memory` for the intended location. Ask the agent to call
`index_repository` with `{"repo_path":"/absolute/path/to/repo","name":"my-project"}`,
replacing both values, and confirm `index_status` for `my-project`. Query its
symbols or architecture by name, and verify important edges in source. Never
index the whole home, unrelated checkouts, generated trees, or sensitive
files. Review the project's ignore rules and keep graph and runtime state
private on the guest. Connection alone should not index anything on this
setup.
