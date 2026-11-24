# Dotfiles Migration System

## Overview

This reference describes the migration system retained for the guarded `install.sh` legacy flow. The managed Ansible + chezmoi installer and updater do not run these migrations. **Do not use this system for new managed changes or managed-host cutover.** Do not bypass the legacy ownership checks or run the payloads directly.

## Running Migrations

The guarded legacy `./install.sh` invokes `scripts/install/run-migrations.sh` after host configuration when the runner is executable and the request is neither package-only nor secrets-only. The four retained payloads in `migrations/` require explicit `DOTFILES_SYSTEM_OWNER=legacy` and `DOTFILES_USER_OWNER=stow` markers, which the legacy installer supplies by default. Those markers describe ownership; they do not establish it.

Canonical `./install` does not invoke the runner in install or `--update` mode. The public `scripts/install/update.sh` and `dragon-cli update` delegate to `install --update` without running migrations.

### Migration Runner

On an already confirmed legacy checkout, use the runner to inspect pending work:

```bash
./scripts/install/run-migrations.sh --list
./scripts/install/run-migrations.sh --dry-run
./scripts/install/run-migrations.sh --report
```

`--dry-run` previews pending payloads in dependency order without applying them. The runner initializes its state directory even for inspection. With no flags it applies pending migrations; `--reset` clears their install-state markers and, used alone, proceeds to apply. Neither is an inspection command.

### Rollback Support

`scripts/install/run-migrations.sh --rollback FILE` requires a matching `migrations/<name>.rollback.sh` companion and fails if it is absent. A successful companion run clears the migration's completion marker and records the rollback. None of the four retained migrations ships with a companion. For legacy recovery, review the affected payload and any backups it recorded before taking action; clearing markers does not undo file changes.

## State Tracking

Applied migrations are recorded using `scripts/lib/install-state.sh`.

- Default state directory: `~/.local/state/dotfiles/install/` (overridable with `STATE_DIR`)
- Step IDs: `update:migration:<filename>`
- History log: `~/.local/state/dotfiles/migration-history/migration.log`

When applying, the runner imports legacy markers from `~/.local/state/dotfiles/migrations/` to avoid re-running migrations applied by older versions.
