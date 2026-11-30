---
name: Workmux
description: Verify Workmux headless provisioning and inventory isolated Git checkouts.
metadata:
  opencode/autoinvoke: false
---

# Workmux headless checkouts

The `coordinator` skill governs when to dispatch and how to verify ownership,
capacity, and inactivity. Workmux provisions isolated Git checkouts; OpenCode
owns sessions and agents. This reference does not authorize checkout creation
or removal.

## Preflight and provision

1. Check `workmux --version`, `workmux add --help`, and `workmux docs` for
   the installed build. Require `--headless --json`, including the versioned
   provisioning receipt. Headless disables multiplexer and agent pane
   creation, but still applies configured copy/symlink operations and runs
   post-create hooks.
2. Inspect effective user and project settings, including `.workmux.yaml`
   for the actual starting directory. Resolve the effective base (current
   branch by default, or applicable `base_branch`, including `auto`) to a
   full intended commit. Check the effective worktree destination and all
   hooks, file operations and metadata effects. Unknown or unauthorized
   effects block provisioning. Do not skip them to get around the gate.
3. Check the effective branch name with `git check-ref-format --branch`;
   require a literal, fresh local name. Check the exact local ref and
   `git worktree list --porcelain`; reject existing branches, handles or
   paths. Do not adopt a checkout.
4. From the intended Git checkout, after the coordinator's gates are met:

   ```sh
   workmux add NAME --headless --json
   ```

   Capture stdout as the receipt and stderr as diagnostics. Verify the
   receipt's handle, branch, `worktree_path`, and `working_directory`
   against the expected values. Check the registered worktree, actual
   branch and full Git `HEAD` before dispatching. Provisioning is not proof
   of a launched worker. Never use the prompt or multiplexer options for
   this flow, or add flags to bypass a base or lifecycle mismatch.

Run `oc2-worker` only from the verified receipt's working directory and
under the coordinator's launch gates.

## Inventory and cleanup

`git worktree list --porcelain` is the checkout inventory. For worker status
use the exact saved OpenCode session, ownership records, process identity,
and output. Workmux's multiplexer-specific views do not report headless
execution; there is no replacement status command to infer it.

Retirement preserves the checkout, branch, session and results. Separately
authorized integration or removal must pass the `coordinator` skill's Git,
worktree, ownership, inactivity and lifecycle checks; consult the installed
merge/remove help for `--keep`, `--into`, and `--keep-branch`.
