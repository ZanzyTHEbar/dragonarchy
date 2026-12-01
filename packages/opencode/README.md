# Dragonarchy OpenCode package

Commit OpenCode configuration here, then deploy that exact Dragonarchy revision
to `babygirl`. This package supplies the managed OpenCode files. Its baseline
is the portable part of the workstation's native V2 configuration and definitions.

## What goes where

| Source under `packages/opencode/` | Darwin destination |
|---|---|
| `.config/opencode/opencode.json` + `dragon-integration/darwin/profile.json` | `~/.config/opencode/opencode.json` |
| `.config/opencode/AGENTS.md` | `~/.config/opencode/AGENTS.md` |
| `.config/opencode/{agents,commands,skills}/` | Same plural paths under `~/.config/opencode/`, subject to the app manifest and `omit_skills` in the Darwin profile |
| `.config/opencode/cli.json` | `~/.config/dragon/opencode/defaults/cli.json`, the packaged CLI defaults |
| Existing `opencode-enabled` manifest record | `~/.config/dragon/activation/opencode`, published after the home payload |
| `dragon-integration/nvim/{codecompanion,opencode}.lua` | `~/.config/dragon/opencode/nvim/` when the Darwin profile also selects Neovim |
| Installed OpenCode V2.4.3 `--completions zsh` | `~/.config/zsh/completions/_opencode`, used by `opencode` and the existing `opencode2` shim |

The renderer replaces only the top-level `shell` and `update` values: Darwin
uses `/bin/zsh` and disables runtime updates to preserve the V2.4.3 pin. It writes
one `opencode.json`. The overlay is source data; OpenCode never loads it as a
second config. `AGENTS.md` is discovered by V2 without an `instructions` entry.
The portable base uses the OpenAI `gpt-6.2-sol` model and the `coordinator`
primary agent. The coordinator's model reference specifies `#medium` because
V2's global `model` field does not retain a variant. Existing sessions keep
their selections.

On a fresh managed home, OpenCode's live `~/.config/opencode/cli.json` and themes
remain personal. The V2 defaults record the workstation's theme, keybinds, and
display preferences with permission prompts enabled. During an authorized
upgrade, these defaults can refresh verified Dragonarchy-owned CLI settings
while preserving genuine local choices. The old `tui.json` is no longer a
package input.

### Fresh home and occupied-host cutover

For a fresh managed home, use Dragonarchy's local `./install`. The Darwin
profile uses the same package renderer and generates completion from the
installed pinned binary.

The already manually installed `babygirl` requires an explicitly authorized
per-host cutover. It may consume the render of the exact reviewed commit after
verifying previously package-owned leaves against the earlier package and its
receipt, and verifying a private backup of those leaves and the receipt.
Preserve on-device Playwright definitions and other personal overlays, including
any such entries in the old global config, along with `tui.json`, `service.json`,
auth, sessions, databases, and plugin state. The package has no `playwright`
entry to override a personal project connection.

A changed payload is not an exact repeat. Leave unverified ownership for
review; do not adopt files based on matching bytes, edit a receipt to force
convergence, or use raw `chezmoi apply` to bypass the guards. The per-host
cutover does not introduce another durable installer.

### Render a pinned revision for review

The source renderer also works without the host profile or an OpenCode binary.
In an approved private workspace, with `REV` set to the reviewed full commit
ID and `WORK` to a new private job directory, run from a Dragonarchy checkout:

```sh
set -euo pipefail
mkdir -m 700 "$WORK/source"
git archive "$REV" \
  packages/opencode \
  infra/chezmoi/app-state/opencode-enabled \
  infra/chezmoi/manifests/app-opencode.manifest \
  infra/chezmoi/lib/sync_manifest.py |
  tar -xf - -C "$WORK/source"
python3 -IB "$WORK/source/packages/opencode/dragon-integration/darwin/opencode_payload.py" \
  "$WORK/opencode-payload"
```

This stages the static OpenCode file map in a new directory for review or the
authorized per-host cutover above.

## Optional connections and integrations

The package records the current MCP catalog without starting any of the
workstation's connections. Each server is explicitly disabled, including on an
opted-in Linux host.

| Name | Workstation setting | Requirements to use it on the Mac |
|---|---|---|
| `allpepper-memory-bank`, `saga` | Enabled, pooled remote servers | Local authorization for the existing HTTPS endpoints and credentials supplied to the Mac's OpenCode service. |
| `penpot` | Disabled, pooled remote server | An approved HTTPS route and credentials if enabling it is requested. |
| `codebase-memory` | Enabled local server | A reviewed native `codebase-memory-mcp` launcher and an approved scope to index. |
| `browse` | Enabled, pooled local relay | A reviewed native `browse` launcher and paired browser extension. The package does not request runtime auto-updates. Prefer an existing, approved Mac browser surface when available. |

The three remote entries retain the checked-in credential-free HTTPS URLs and
refer to credentials only through environment variables. Configure an approved
server in the relevant project using its complete native `mcp.servers.<name>`
object. Use native login on the Mac (`/connect` for OpenAI; `/mcps` for a
server that supports OAuth). Package rendering and checks require no test
connections.
The older provider proxy, `browser-use`, and Dreamwork launchers are not active
in the workstation baseline. Where still needed, configure their reviewed
endpoints or preinstalled launchers in the owning project. Personal Playwright
is provisioned independently.

`opencode-idle-compaction@0.1.0` is recorded as dormant; the base uses native
compaction. The old Ponytail plugin, external Ponytail skill path, and the
workstation's OCQ terminal plugin require separate local providers and are not
loaded. The Ponytail commands and review skill remain available; use the
native session list and status views in place of OCQ unless a compatible
Mac-local plugin is separately provisioned. The Darwin overlay omits skills
whose harness or provider is not selected (`control-cli`, `control-ui`,
`dreamwork-qc`, `grok-build-delegate`, `tldraw-offline`, `workmux`). Native
coordinator dispatch and the local Git workflow do not depend on Workmux.

Linux opt-in, remote bundles, and the existing Zsh/Neovim integration paths
still use `app-opencode.manifest`. The manifest excludes the Darwin renderer
and overlay. Linux Zsh uses the native V2 completion when available and
retains the V1 completion for a V1 binary. The existing `oca` HTTP attach
helper is selected only on Linux opt-in. The Darwin host installer selects the
two Neovim specs alongside the editor, gated at runtime by the same marker.
The old V1 `lsp` flag had no V2 runtime equivalent; use the project's own checks
for diagnostics.

## Payload exclusions

Personal admin, infrastructure, finance, training, and tax agent profiles and
credential files remain local. The package retains applicable skill references
and scripts, as well as the existing package-only `dreamwork-qc` and `unlazy`
skills. It excludes the Impeccable Linux engine binary, generated font indexes
and minified browser bundles. Impeccable uses an approved installed native
engine via `IMPECCABLE_BIN` or its verified local installation. Full live
browser and font-index support require the reviewed upstream skill distribution;
the launcher will not fetch an engine during ordinary use. The package has no
installed dependencies, plugin state, logs, caches, sessions, or service files.
