# OpenCode V2 on the dev VM

This opt-in gives the guest account the Coordinator workflow, portable agents,
commands and skills, and two local CLI helpers. OpenCode and the optional
[companion tools](companions.md) are installed and updated by the guest owner.
The package provides static files; the guest owner controls credentials, model
selection, service configuration, and persistent state.

## Set up the guest

1. Use the dev-vm inventory's `host_config_opt_ins: [opencode-v2]` and
   [managed configuration handoff](../../docs/runbooks/dev-vm.md#opencode-v2-configuration-handoff).
2. Obtain the [official Linux OpenCode V2 CLI](https://opencode.ai/docs/#cli)
   for the guest's CPU and libc. The two helpers must share a directory with
   the real `opencode` executable, normally `$HOME/.opencode/bin`. Managed
   user convergence supplies the two regular helper files there. `oc2` in
   this workflow means OpenCode V2; its CLI command is `opencode`.
3. Ensure the login environment and the OpenCode service can find the chosen
   executables. The usual user directories are:
   ```sh
   export PATH="$HOME/.opencode/bin:$HOME/.local/bin:$PATH"
   ```
   Check for conflicting executables with `command -v opencode oc2-worker oc2-mcp`;
   check `"$HOME/.opencode/bin/opencode" --version` for V2 and
   `"$HOME/.opencode/bin/opencode" run --help` for the worker flags. The helpers
   resolve their own path and call the adjacent `opencode`, including when the
   helper itself is invoked through a symlink.
4. On an authorized start, open `opencode` from the intended project with the
   shared local service enabled. Use OpenCode's `/connect` and model selection
   for your own provider. Use the guest's chosen private, persistent data,
   config, and state. No service environment or credentials are provisioned
   by this package.

The config uses native V2 fields: the `coordinator` default for new sessions,
notify-only updates, automatic compaction with an 8,000-token recent tail and
a 15% reserve, generated-directory watch exclusions, and a 15-minute idle
location timeout. Active sessions and background jobs keep locations loaded.
`external_directory` requests normal approval. The Coordinator denies the edit
tool; shell commands still run with the account's normal permissions. Neither
the role nor this config is an OS sandbox.

### Existing V1 or personal setup

V2 still discovers V1 singular `agent/` and `command/` definitions and the
shared `skills/` directory. Before a live upgrade, inventory which of the
legacy `packages/opencode` files and personal definitions are present. Resolve
ownership and any conflicts with `opencode.json`, `opencode.jsonc`, agent,
command, or skill IDs, global `AGENTS.md`, or legacy plugins under a separately
authorized handoff. The curated
V2 IDs avoid collisions with the committed V1 catalog, but older definitions
can still appear, or conflict with personal or project definitions. Switching
the opt-in does not remove previously installed files. Do not select both
payloads for the same home.

Leave personal `cli.json` and terminal state to the owner. If `cli.json` does
not exist, the V2 terminal client can migrate supported preferences from the
global V1 `tui.json` and saved state, without deleting them. Review migrated
preferences and keep permission prompting enabled. For reference, these are
optional [V2 CLI settings](https://opencode.ai/docs/cli/config) you can merge
into your own file:

```json
{
  "$schema": "https://opencode.ai/v2/cli.json",
  "theme": { "name": "gruvbox", "mode": "system" },
  "prompt": { "paste": "compact" },
  "session": { "permissions": "prompt" }
}
```

## Use Coordinator

Choose `build` for direct implementation. The Coordinator personally reads
status and delegates authorized changes, with native OpenCode subagents first.
The installed `coordinator` skill governs dispatch, exact status/recovery, and
retirement. Load `@workmux` for the headless checkout contract. Install a
compatible [Workmux](https://github.com/raine/workmux/releases) only if you need
finite checkout isolation. Check `workmux --version` and `workmux add --help`
for `--headless --json`; `0.1.276` has those flags. The normal case needs no
multiplexer. Install `zoxide` only if you want repository nickname lookup.

`oc2-worker` is the Linux finite client for this workflow. It requires Git,
coreutils, util-linux `flock`, and Python 3 with Linux pidfd support. It
checks for a linked Git worktree; the Coordinator verifies it against the Workmux
receipt and performs all native, resource, and ownership checks. The helper
uses `build` by default (or `plan` for an audit), produces JSON by default and
takes one literal brief without reading stdin. It does not accept automatic
approval, private or remote servers, last-session selection, or implicit
worktree creation.
`oc2-worker --help` describes the accepted flags without running OpenCode.
For launch, the shared service must be enabled and already ready. The helper
uses the owner-private, regular `service.json` registration under the local
OpenCode XDG state directory. It accepts a numeric loopback binding only,
checks the account, PID and version using read-only `/api/info`, and rechecks
the registration before launching `opencode --server URL run`. The
registration password is passed only in that client's environment. A
missing or unsupported service refuses launch; the explicit-server client
does not fall back or start one. Keep the service available and verify the
observed session on the intended service; a restart around launch or a
mismatched identity makes the outcome uncertain.

Keep all cooperating `oc2-worker` clients on this guest under the same V2
account and local state root. Two shared `flock` slots live under
`${XDG_STATE_HOME:-$HOME/.local/state}/opencode/worker-slots` (owner-only
directory, mode `0700`). They span checkouts and coordinating sessions that
use that root, not native subagents, unrelated commands, other accounts, or
OCQ queues. Keep the lock files in place. The helper exits `75` if both
slots are held or it cannot verify at least 6 GiB `MemAvailable`. The lock
covers the foreground launch; loss of that client or supervisor does not
prove that server-side work stopped. Check exact execution and ownership
before resuming or retiring a worker. OpenCode's noninteractive CLI rejects
approval prompts it cannot present; that is a blocker to report, not a reason
to broaden permissions.

Also included:

| Kind | Entries |
| --- | --- |
| Agents | `worktree-reviewer`, `clarify-requirements` |
| Commands | `/review-changes` (switches to `worktree-reviewer`), `/condense-text`, `/reason-through` |
| Skills | `verify-behavior`, `compiler-diagnostics`, `pr-feedback` |

## Connect an MCP only when needed

`browse` and `codebase-memory` are disabled by default. Local commands use
argv on the service's `PATH`. Install and prepare the companion first. From
the intended OpenCode location, use the V2 `/mcps` picker, or use:

```sh
oc2-mcp status --directory "$PWD"
oc2-mcp connect browse --directory "$PWD"
oc2-mcp status --directory "$PWD"
# After closing your own tabs, and only if nobody else needs the connection:
oc2-mcp disconnect browse --directory "$PWD"
```

The same commands accept `codebase-memory`. `oc2-mcp` requires Python 3 and
uses the location-specific V2 [MCP routes](https://opencode.ai/docs/api)
through `opencode api`. The CLI can discover or start the local shared
service and load the location, even for this helper's `status`. If the owner
disabled the shared service, this CLI can start a private one instead. Use
an already-connected, read-only transport for status-only worker recovery.
Connections are location-shared; confirm ownership before disconnecting.
A disconnect does not edit configuration or necessarily stop a companion's
own relay or coordination process. A higher-precedence project config may
replace a disabled MCP definition and cause startup on load; inspect it
before opening a new location.

See the official [V2 migration guide](https://opencode.ai/docs/migrate-v1)
for the details of config precedence and the V1-to-V2 change.
