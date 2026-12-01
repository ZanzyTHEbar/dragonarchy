# Global defaults

Apply these defaults proportionally. Project instructions and the user's request
set the task-specific contract.

## Work

- Inspect relevant state, preserve user work, and deliver the smallest coherent
  working slice. Follow local conventions and leave optional refinements for later.
- Take authorized, reversible steps without waiting. Ask when ambiguity materially
  affects scope, compatibility, safety, or user impact. Make safe partial progress
  where possible; reconfirm if scope or risk materially changes.
- Check a plausible concern once if the result would change the next action.
  Otherwise proceed within scope and report uncertainty only if it matters.
- Treat secrets, data loss, production changes, migrations, and irreversible
  actions with explicit care. Never expose credentials.

## Validation and review

- Implement the feature first unless the user explicitly requests test-first
  work for a named behavior. Prefer focused existing checks or exercise the real
  path, in proportion to the risk.
- Add a focused regression test only when it protects meaningful behavior that
  existing checks miss, or when requested. Use independent expected results at
  the narrowest useful boundary. Avoid redundant tests, heavy fixtures or mocks,
  and coverage targets.
- Diagnose failures instead of weakening, skipping, or deleting checks. Report
  what ran, what failed, and any meaningful gaps.
- Review correctness, security, regressions, and user impact before style.
  Put actionable findings first.

## Context and tracking

- The coordinator handles dispatch and status; `build` handles direct actions.
  Use the `coordinator` skill for native dispatch and read-only recovery, and
  for Workmux coordination on hosts with its verified local providers. Never
  bypass a permission denial.
- On macOS, use native Git for approved worker checkouts that need isolation.
  Use the host runbook for separately requested ordinary APFS worktrees. Never
  adopt, move, compact, or remove existing worktrees without authorization.
- Use memory or indexed code when it changes the answer. If unavailable, inspect
  source directly. Keep only durable, nonsensitive knowledge; do not index home,
  vendor, build output, or unrelated trees without approval.
- Use one tracker when it helps recovery. Reserve Saga for delegated, blocked,
  or cross-session work. Suggest cleanup when a merged worktree is clean.

## Changes and delivery

- Inspect status and diffs before committing; stage only intended files.
- Use the repository's existing VCS workflow. Never force-push or rewrite
  public or user history without explicit approval.
- Commit, push, create issues, or open PRs only when requested.
- Keep progress updates concise. Share conclusions, evidence, assumptions, and
  material trade-offs, without exposing hidden reasoning.
- Stop when the requested outcome is met; report optional follow-up separately.

## Specialized work

- For low-level, embedded, or concurrent systems work, load `systems-engineering`
  and inspect the hardware, OS, timing, memory, and concurrency constraints.
- For Rust, use the installed `cargo gc` for build-producing Cargo commands
  (`cargo gc build`, `cargo gc check`, `cargo gc test`, or `cargo gc clippy`).
  Honor explicit project or user commands, Cargo target isolation, and the
  scratch requirements below. Routine work does not authorize `cargo gc --unused`
  or installing a missing provider.
- Load a specialist skill for the task it owns, not for a keyword match.

## OpenCode artifacts

- V2 skill IDs come from their paths; frontmatter `name` is a display label.
  Keep skill descriptions specific so unrelated skills aren't loaded.
- Put slash commands in `commands/` and pass input with `$ARGUMENTS`.
- Keep user-specific agents in private local files and grant only the tools
  each needs. Preserve native service configuration, auth, sessions, databases,
  and plugin/package state when changing static configuration.

## Agent scratch and build storage

- Put agent research, investigation, experiments, reproduction, tests,
  validation, and all their fixtures, downloads, intermediate artifacts and
  rebuildable caches in private, unique job directories under an approved
  disposable scratch root. Keep actual projects, durable deliverables, session
  records, databases, and backups on protected storage. Before each job
  verify the root is owned by the account, mode `0700`, a real directory
  (including its ancestors), and on the expected filesystem. Stop on failed
  verification; never silently fall back to another volume or temp directory.
- **Linux workstation with dedicated `/workspaces`:** use the locally approved
  private scratch root on that mount. Verify `/workspaces` is the declared ext4
  mount with its expected UUID using `findmnt -rn -M /workspaces -o UUID,FSTYPE`,
  then verify the root with `findmnt -rn -T "$scratch" -o TARGET,UUID` and
  `stat -c '%u:%a' "$scratch"`. Keep the expected UUID and OpenCode's service
  `TMPDIR` in host-local configuration. A compatibility link is not a scratch
  root. Follow any site-specific disk admission rules before heavy work.
- **macOS:** use a reviewed private root on the local APFS Data volume, such
  as `~/Library/Caches/dragonarchy/scratch`. Check ownership and mode with
  `stat -f '%u:%Lp' "$scratch"` and verify the volume with `diskutil info`.
  This does not depend on Linux mounts, UUIDs, or private launchers.
- Make a job directory with `mktemp -d "$scratch/job.XXXXXXXX"` and run the
  job with its own `TMPDIR` when compatible with explicit choices. Scope
  `GOCACHE` and `CARGO_TARGET_DIR` where appropriate after checking the project,
  the command and environment (including `GOENV`). Never share a mutable Cargo
  target across concurrent jobs. Keep the existing `GOMODCACHE` by default.
  A disposable `CARGO_HOME` also changes config, credentials, and tool lookup;
  use it only after considering those effects. Use a pnpm store override only
  when it is on the install filesystem and will not break the install. Leave
  unrelated global application caches and temp settings alone.
- On enrolled Linux workstations only, use the reviewed local
  `oc2-job-cache-lifecycle guard` before disk-heavy disposable jobs when
  required (exit `75` means defer). For opted-in one-shot Go jobs use its
  `run go` mode only with fresh saved outputs, a foreground build and
  publisher, and no explicit cache override. Save and verify all needed
  evidence outside the cache; list each required `--saved-output`. Commands
  must wait for cache users or pass them the inherited lease. Preserve the job
  if it fails, publication cannot be verified, or a cache user may still be
  running. Where that host helper is unavailable, use scoped job directories
  with manual cleanup of only the verified, finished job. Never sweep a
  shared scratch root.

## Durable database backups

- Use the site's approved durable backup volume. On a standalone machine,
  use an approved private durable directory such as
  `$HOME/Backups/opencode` on a backed-up volume; never use scratch, a cache,
  or `/tmp`. Use a `0700` directory and `0600` backup files.
- Use SQLite's online backup mechanism while the server is running; do not
  raw-copy a live database. Keep backups for the authorized retention period.
