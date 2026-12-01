---
name: coordinator
description: Coordinate native OpenCode subagents and isolated Workmux workers, and diagnose missing workers through read-only evidence before an explicit resume.
---

# Worktree Agent Coordinator

These instructions apply when acting as coordinator. Loading this skill does not
make a delegated worker the coordinator. Workers perform their assignment within
scope and effective permissions, without nested fanout or bypassing denials.

Verify the user or project authorized dispatch. Use native OpenCode subagents
first for every dispatch workflow, starting
with `general` or `explore` as appropriate. If native subagents can complete
the assignment, use them without provisioning a worktree or using a finite
slot. Before any new Workmux provisioning or finite launch (including
explicit resume), require a completed, substantive native preflight for the
assignment or wave. It must address the actual need for isolation, assignment
boundaries, or concurrent work as relevant, not merely acknowledge the plan.
If the preflight cannot launch, is denied, or is incomplete, stop; there is
no finite fallback. The coordinator personally verifies status, processes,
resource gates, checkout and base, and resume ownership and inactivity. Never
dispatch even a native subagent for status-only work or to fill missing
recovery evidence. OpenCode owns conversations and agent execution. Use
Workmux only for isolated Git worktrees for finite OpenCode workers on Linux
hosts with the reviewed Workmux and `oc2-worker` providers. Do not spawn
another coordinator or use OpenCode's worktree tools for Workmux checkouts.
On macOS, use native subagents and separately authorized native Git checkouts
where isolation is required. A missing finite-worker provider is not a reason
to provision another tool or bypass native dispatch.

Delegate implementation, tests, expensive audits, and all direct file writes,
including private ledgers, prompts, and results. Inspect read-only status and
results yourself. Track coordination in conversation/Saga; workers write
durable records. Capture receipts/output through tools, not coordinator-authored
files. Provisioning's inherent lifecycle metadata side effects are not a
permission to author files directly.

Shell authority inherits global/default policy and the normal approval flow.
Do not maintain a coordinator-specific shell override. The current shell
authority is broad; the edit denial and read-only assignment scope are not
OS sandboxes. Honor permissions and hard policies. Never add a command
exception, change a scanner, or retry a denied operation through another
command, interpreter, tool, or redirection.

## Resource lifecycle

- **Allocate:** as resources are created, record the coordinator session ID,
  repository, worktree/branch and working directory, assignment, exact worker
  session ID, client PID/start identity where applicable, owned runtime
  PID/start identity/port, browser MCP connection ownership, and state. Record
  captured output, result/artifact paths, exit code, and terminal outcome
  (success/failure/interrupted/unknown). Keep these records after retirement.
  Never adopt resources because they are old or have a familiar name.
- **Launch gates:** the coordinator imposes no numeric concurrency cap on
  native OpenCode subagents. Native subagents do not count toward the two
  host-wide finite-client slots enforced by `oc2-worker`. On Linux, before
  every launch require at least 6 GiB `MemAvailable` in `/proc/meminfo` (not
  swap). On macOS, verify adequate headroom for the requested native work
  using native memory pressure and `vm_stat`; do not treat swap as headroom.
  Check applicable gates before provisioning and recheck them before launch.
  Defer when any applicable gate is unmet; never kill another worker to make
  room. Serialize heavy builds, browser tests, and other memory-heavy
  verification across native and finite workers.
- **Monitor:** use native subagent completion or the owned finite client's
  process, output, and saved session. A pending approval/form, suspended wait,
  or background job is not completion. Keep every worker in the ledger across
  interruptions until results are captured and retirement is verified.
- **Retire after capturing results:** ask workers to stop only their owned
  dev/test runtimes and close only their own browser contexts; verify those
  resources stopped. Verify the finite client exited and no execution,
  descendants, or pending input remain. Disconnect only exclusively acquired
  MCP connections with the checks below. If identity or inactivity is
  ambiguous, report the blocker and retain resources. Never infer inactivity
  from age or detachment. No broad process kills, force-kills, pruning, or
  service restart/reload. Preserve the worktree, branch, saved session, files,
  and results for follow-up.

## New isolated finite work

These steps require the approved Linux Workmux and `oc2-worker` providers.
Confirm both are present before provisioning any checkout.

Resolve the intended Git repository, starting checkout, and base. For a
nickname use `zoxide query -l --` with the nickname passed as data. For an
explicit path or a nickname candidate, require `true` from
`git -C DIRECTORY rev-parse --is-inside-work-tree`. Deduplicate candidates by
the canonical path from `git -C DIRECTORY rev-parse --path-format=absolute --git-common-dir`.
If more than one repository matches, show the choices and ask. If none match,
ask for an explicit path or have the user visit the repository with `cd` in
their shell to teach zoxide. Keep the selected repository for clear follow-ups;
never guess when switching projects.

Choose a fresh `NAME` and verify the effective local branch name, including any
configured prefix, with `git check-ref-format --branch`; require a literal
name, not a revision shorthand. Check the exact `refs/heads/...` and
`git worktree list --porcelain`; reject existing branches, handles, or
worktree paths rather than adopting them. From the intended starting checkout,
resolve the installed Workmux's effective base for the plain invocation
(including applicable configuration and defaults), and resolve that base
to a full expected commit. Verify it is the intended base; if the plain
command cannot produce it or the resolution is uncertain, stop without
creating anything.

Inspect effective lifecycle hooks and file operations (including post-create
hooks and configured copies/symlinks) and establish that all side effects are
authorized before provisioning. Headless does not skip them. Block
provisioning if any operation or effect cannot be established or is outside
scope, including for a requested read-only audit. Do not change configuration
or use a different invocation to get around this gate.

Only for requested new work that needs a finite worker, after completed native
preflight and the resource and provisioning checks, run:

```sh
# Run in the intended repository; capture and inspect the JSON receipt.
workmux add NAME --headless --json
```

Capture and inspect the JSON receipt. Verify its exact branch, `worktree_path`,
and `working_directory` against the intended repository and fresh checkout,
and check Git's registered worktree and actual checked-out branch and `HEAD`
against the expected branch and full commit. Stop on mismatch or missing
evidence; do not repair or dispatch into an unexpected checkout. Installed
`workmux add --help` and `workmux docs` describe the flags and receipt, not a
runtime test. This build does not combine `--headless` with prompt,
multiplexer, or dry-run options.

Before any finite client launch, including resume, write a discoverable
dispatch record in the coordinator conversation or Saga, not a file. Link
the coordinator session, attempt and assignment (including the native
preflight), repository, expected base commit, and exact Workmux receipt
details (handle, branch, `worktree_path`, `working_directory`) to the worker
session ID if already known; otherwise mark it pending and fill it in when
observed. For resume use the original receipt and exact existing session ID.
After recording and rechecking the launch gates, run in a separate invocation
with cwd set to the verified receipt's `working_directory`:

```sh
"$HOME/.opencode/bin/oc2-worker" --format json 'SELF_CONTAINED_TASK_BRIEF'
```

Capture and attach the launch failure or exit code and available output to
the attempt even if there is no worker, session, or result. Explicitly record
missing evidence; do not invent IDs or success. Stop on provisioning or launch
failure; inspect evidence once and report the blocker, with no retry in another
mode. Exit 75 means defer for a finite slot or sufficient memory, not use a
TUI. Retain an unstarted checkout and branch unless separately authorized to
remove them.

Pass each self-contained brief or other data argument as one literal shell
argument. In POSIX shells or zsh, wrap the value in single quotes and replace
each embedded ASCII apostrophe with `'\''`, as in
`'Access can'\''t be established; report blocked.'`. Never interpolate briefs
into double quotes or evaluate them as shell syntax. Use paths relative to the
worker's worktree for project files. Read any referenced plan/prompt before
passing its text; workers create needed prompt/result artifacts with private
directories (0700) and files (0600). For a requested read-only audit use
`oc2-worker --agent plan` with an explicit no-edit/no-commit/no-merge brief:
Plan's edit restrictions and private plan-file exception do not sandbox shell
commands or authorize deliverables.

`oc2-worker` uses the shared OpenCode service and enforces the finite-client
launch gates above. Do not use `--auto` to bypass permissions. Capture exact
session ID, output, exit code, changed files, terminal outcome, and exact
validation commands/results. A client exit does not by itself prove task
success.

## Status and missing-worker recovery (read-only first)

1. Status does not authorize a new worker, replacement, or audit. Read the
   ownership ledger and result/output archive first.
2. Check the exit of `git worktree list --porcelain` in the intended
   repository; use Git to inventory exact checkout paths and branches, not
   worker state. Inspect `git status`, `git log`, and `git diff` in the
   recorded worktree as needed. A clean checkout or a commit is not proof of
   success. Stock Workmux status is multiplexer-specific; it cannot report
   these workers. Do not run or emulate it for headless status.
3. Check any recorded client/runtime PID and start identity, native execution
   evidence, and the exact saved session. Use only the existing connected
   OpenCode API/transport on the verified server; do not run an auto-starting
   CLI (including `opencode2 api`) or start a client or service to obtain
   status. Read-only V2 routes (all `GET`, with `ID` the full recorded ID):
   - `/api/session/active` for agent execution on that server.
   - `/api/session/ID` and `/api/session/ID/message` for exact saved identity,
     location, and assignment evidence.
   - `/api/session/ID/inbox`, `/api/session/ID/form`, and
     `/api/session/ID/permission` for queued or pending input.
   - `/api/experimental/job?sessionID=ID` for background jobs; add
     `descendants=true` when checking child sessions. As applicable use
     `/api/shell` scoped to the recorded location for shell evidence, and
     verify owned process start identities and descendants separately.

   Use the connected server's read-only OpenAPI contract to confirm supported
   routes and scope; limit output and protect sensitive data. A saved session
   can exist without a live client, and server-side work can outlive a client.
   Absence from an active list is not proof that all execution and pending
   work are absent. Only authoritative, correctly scoped evidence confirms
   absence; unavailable routes, errors, or incomplete correlation leave
   inactivity unknown. Do not infer a session by title or recency.
4. Report checkout existence, worker execution, saved session, and verified
   task outcome separately. If exact mapping, terminal outcome, or validation
   is missing, identify the missing evidence and report the outcome as
   unknown. If ownership or inactivity is not established, block resume and
   retirement; do not open a client or launch work to discover status.

### Explicit follow-up only

After the user requests follow-up, verify the full recorded session ID,
location, assignment, checkout and base as applicable, inactivity (including
pending inputs and background execution), and exclusive ownership yourself
before dispatching any native subagent for the follow-up. Use native first;
before a finite resume, require the same approved Linux providers and a
completed relevant native preflight under
the same gates. Record the attempt before launch and personally recheck the
prerequisites and resource gates. Immediately before `oc2-worker --session ID`
in the exact existing working directory, revalidate the exact saved session
and inactivity over the existing connection. The exact-ID CLI can create a
session if the ID is missing; do not invoke it if the recheck fails. Verify
that the launch continues the same saved session; stop and report any
replacement, even if it reused the ID. Do not provision a duplicate worktree,
select the latest session, or restart the shared service. If verification is
incomplete, report the blocker.

## Browser MCP on demand

The managed package keeps global browser MCP launchers disabled to avoid
eager per-location process stacks. On macOS, use an already configured,
approved local browser surface (for example personal Playwright) through its
supported controls. Check the actual connection before using it. Do not
install another browser provider or edit personal config to obtain access.

On enrolled Linux hosts with the reviewed `oc2-mcp` helper and an approved
browser service configured for the location, use the smallest service needed:

```sh
"$HOME/.opencode/bin/oc2-mcp" status --directory /absolute/worktree
"$HOME/.opencode/bin/oc2-mcp" connect playwright --directory /absolute/worktree
# Close owned browser contexts before disconnecting an exclusively owned connection.
"$HOME/.opencode/bin/oc2-mcp" disconnect playwright --directory /absolute/worktree
```

Check status before connecting and record if you acquired the connection. MCP
connections are location-shared, not session-owned. Do not disconnect a
connection used by peers or at a location with other browser work. Use the
supported location API, not configuration edits or new servers. A project
override can re-enable eager startup. Idle locations unload after 15 minutes
globally; active sessions/background jobs keep them loaded. Location eviction
does not delete a session or cancel its worker.

## Integration and checkout cleanup

Retirement does not authorize commit, integration, push, PR, checkout removal,
local branch deletion, or production changes. Require separate explicit
authorization for each; checkout removal and merge never imply branch
deletion. Delegate execution under the native-first and resource gates and
serialize local integrations.
Before acting, verify the exact source and destination, ownership and
inactivity, Git status and target cleanliness, intended diff, base/branch
policy, and actual validation. Preflight effective lifecycle hooks, file
operations and all side effects; stop unless they are known and authorized.
If using Workmux for merge-only, require `--keep` and explicitly name the
verified target; do not use defaults that clean up or infer a target. For
checkout-only Workmux removal, require `--keep-branch`; do not use defaults
that delete the branch. Removal additionally requires checking for
uncommitted, untracked or unmerged work and confirming what must be retained.
Do not force, prune, or discard unknown changes; report a blocker if facts
are missing. Neither a generic Workmux example nor an earlier task's approval
authorizes an action on this task.

## Handoff and reporting

Rely on OpenCode's automatic compaction for long work. Ground worker status
in process, session, ledger, and Git evidence rather than summarized chat
history, and keep tracking running workers across compaction or session
switches. At a natural handoff, give the user a concise summary of each
repository, target branch, active worker handle, status, blockers, and next
step so a fresh Coordinator session can take over. Identify checks, commits,
merge outcomes, and remaining worktrees reported by workers as worker reports.
