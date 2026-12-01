---
name: merge
description: Fast-forward an explicitly requested local Git branch into a confirmed local destination.
disable-model-invocation: true
allowed-tools: Read, Bash, Glob, Grep
---

# Local fast-forward integration

**Arguments:** `$ARGUMENTS`

Integrate only when explicitly requested. `--keep` (`-k`) is accepted and
matches the default: preserve both checkouts and branches. Reject
`--no-verify` (`-n`) and other unsupported flags before any mutation.
Do not bypass hooks, require notifications, access the network, push, or
change OpenCode sessions. Use only local Git data.
Set `GIT_NO_LAZY_FETCH=1` for Git commands so missing objects in a partial
clone stop the workflow instead of being fetched.

1. Confirm the exact repository, source local branch, and destination local
   branch from the request. Ask if ambiguous or missing; never infer the
   destination from `HEAD`, upstream, or a default branch. Use
   `git worktree list --porcelain` to locate the destination checkout. Verify
   it belongs to the same repository and has the exact destination branch
   checked out. Do not switch a checkout or touch another owner's active work.
   If no suitable destination checkout is available, report the blocker.
2. Resolve the exact `refs/heads/…` source and destination to commit IDs.
   Review the commits, diff, and validation for the source tip. Integrate only
   committed changes; report source edits that will not be included and stop
   if the request depends on them. Require empty output and a successful exit
   from `git status --porcelain --untracked-files=all --ignore-submodules=none`
   in the destination, and verify no merge, rebase, or other Git operation
   is in progress there.
3. If the source is already contained in the destination, report a no-op.
   Otherwise require destination to be an ancestor of source using
   `git merge-base --is-ancestor` on the verified commit IDs. Report
   divergence without changing anything; distinguish an ancestry check error
   from a negative result. Recheck both tips, destination checkout and
   cleanliness immediately before running, in the destination checkout:

   ```sh
   git merge --ff-only --no-autostash --no-overwrite-ignore "$source_oid"
   ```

   Here `source_oid` is the full commit ID just verified, not raw user input.
   If the command fails, report the error; do not retry with force or another
   strategy. Verify the destination now points to the intended commit and
   report the outcome.

Authorization to integrate does not authorize staging, committing, rebasing
existing work, or cleanup such as deleting a checkout or branch. Stop and get
separate explicit authorization for any of those actions; never bulk-stage
changes.
