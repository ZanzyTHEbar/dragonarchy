---
name: workmux
description: Reference for headless Workmux provisioning and Git checkout inventory on Linux hosts with a configured Workmux worker provider.
disable-model-invocation: true
---

# Workmux on enrolled Linux hosts

Use Workmux only to provision isolated Git checkouts. OpenCode owns worker
execution and conversations; prefer native subagents when isolation is not
needed. The `coordinator` skill governs dispatch, ownership, monitoring, and
recovery. These examples document syntax, not authorization. They require
both the reviewed Workmux and `oc2-worker` providers. For macOS, follow the
native Git and native agent workflow in global `AGENTS.md`.

## Provision a worktree

Run from the intended Git checkout after verifying the base and inspecting
effective file operations and post-create hooks:

```sh
workmux add NAME --headless --json
```

Use an explicit local branch name. This creates a Git worktree without a
multiplexer target or agent. The JSON receipt contains the handle, branch,
worktree path, and effective working directory. Capture it; hook output goes
to stderr. Use the receipt's `working_directory` to start
`"$HOME/.opencode/bin/oc2-worker" --format json` with an explicit task
brief after checking the coordinator's worker and memory gates.

Headless creation still runs configured file operations and post-create hooks.
See installed `workmux add --help` and `workmux docs` for flags and receipt
details. `--base`, `--name`, `--no-hooks`, and `--no-file-ops` are available
when appropriate. This build does not combine `--headless` with PR checkout,
prompt, multiplexer, or dry-run options. The global settings in
`~/.config/workmux/config.yaml` retain `base_branch: auto` and `merge_keep: true`;
check project `.workmux.yaml` overrides before provisioning.

## Inventory and status

```sh
git worktree list --porcelain
```

Use Git for paths and branch inventory. Use the ownership ledger, exact saved
OpenCode session, owned process identity, and captured results for worker
status and task outcome. Stock Workmux status is multiplexer-specific and does
not report headless workers; do not substitute a lookalike. An existing
checkout does not prove that a worker is running or that work succeeded.

Retirement retains the checkout, branch, conversation, and results. Do not
integrate or remove a checkout without separate authorization and verified
source/target, ownership, inactivity, and Git state. See the `coordinator`
skill for the evidence and recovery gates; missing facts are a blocker, not a
reason to launch another worker.
