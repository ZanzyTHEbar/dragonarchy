# Global defaults

- Inspect relevant state and preserve user work. Make the smallest coherent
  change, check the normal entry point, and report what ran and what remains
  unverified. Keep sensitive data and credentials out of content and logs.
- Use reversible local steps within the request. Ask before destructive
  operations, production changes, or a material change in scope. Commit, push,
  open a pull request, or delegate only when requested.
- Keep static user settings under their declared owner. Do not edit OpenCode
  auth, sessions, databases, or plugin/package state to fix config problems.

## Local Rust work

Use `cargo gc build`, `cargo gc check`, `cargo gc test`, or `cargo gc clippy`
when the project or user has not supplied a different command. Keep each
worktree's build output in its own real, writable target directory. Do not
share a mutable target or run `cargo gc --unused` without explicit approval.

## Local Git worktrees

Use the native Git worktree mechanism for OpenCode coordinator worker checkouts.
For explicitly requested ordinary APFS worktrees, the `babygirl` runbook
documents `twignew` and how to confirm Twig's native backend. Do not create,
move, adopt, compact, or remove existing worktrees without authorization.
