# Repository priority: outcome parity and direct managed cutover

User directive (2026-10-23): **"The highest priority is parity and removing legacy in totality BEFORE we add any new features."**

Owner clarification (2026-10-23): the Omarchy reconciliation, removal of cruft, corrective refactoring and cohesive desktop orchestration belong inside parity work. Preserve required outcomes, not obsolete implementations. All three incumbent acceptance hosts must function when the work is complete; their completion requirements remain binding.

Current owner directive: **Hard cut to `./install` backed by declarative Ansible and chezmoi.** Remove legacy installers, Stow provisioning, fallback dispatch, compatibility and migration machinery, and their obsolete CI dependencies and instructions. Do not ship built-in onboarding from legacy. Older hosts are handled manually, case by case, under separate authorization.

Dragonarchy's product vision is reproducible, opinionated Linux host management: users compose reliable capabilities and personalize declared hosts. The current fleet is the acceptance baseline, not a reason to hard-code the product around one user's machines.

## Start and resume here

- Read [the managed lifecycle contract](docs/architecture/managed-lifecycle.md), especially **Retirement priority and session protocol** and **Parity and retirement closure ledger**, before choosing work. This policy supersedes conflicting lifecycle text that requires legacy compatibility, migration, or Stow-seeded qualification before removal. Keep using the ledger to track retained outcomes and evidence.
- Hard removal need not wait for Stow-seeded qualification. Trace dependencies, preserve required outcomes under explicit system, static-user and runtime owners, and remove superseded paths rather than fencing them with deprecation guards. Keep managed safety checks and crash recovery for interrupted managed operations; these are not legacy adoption or migration paths.
- Cohesive command/session lifecycles, Quickshell/plugin integration, provider and ownership fixes, and removal of duplicate writers are in-scope parity work when tied to retained capabilities and the closure ledger. Do not port obsolete glue merely to replace it again.
- Unrelated new capabilities, platforms and speculative frameworks remain deferred. Existing dirty mobile/Wayle/Wleave/theme/opencode work is not blanket permission to extend it; preserve it without staging or reverting it. Changes in those areas need a specific parity/replacement rationale, not a filename-based prohibition or a feature-expansion loophole.
- Use the closure ledger to choose the first actionable gap or a bounded replacement that closes its dependencies. If blocked, advance another existing gap. Ask only for genuine product dispositions, changes to required outcomes or safety authorization; approved architectural improvements do not need repeated priority overrides.
- Capability parity is not blind file parity: retain supported behavior, explicitly retire unwanted behavior with the user, and do not port stale scripts, generated files, or broken absolute/package-relative links wholesale. No silent scope reduction.

## Evidence and handoff

- Reinspect source and Git state; the reconciliation snapshot at `068f0fa` is evidence, not timeless current status. Uncommitted additions are not the committed baseline.
- Use the lifecycle closure ledger as the current gap record; update it with exact changed paths, checks/results, unresolved decisions, and the next actionable step. Use existing task IDs where applicable; do not create competing plans or completion percentages.
- Retirement and native qualification are separate gates. Do not claim native managed behavior is qualified or parity is complete without actual evidence on the final post-deletion revision: managed clean-home acceptance with Stow absent, repeat convergence, and managed interruption/recovery for the declared roles and retained capabilities of all three incumbents. Empty pending package tiers, role/manifest presence, static checks, or success on a legacy-seeded home do not qualify native behavior. A working replacement desktop alone cannot certify server or hardware behavior.
- Bounded repository fixes, replacements and removal of proven obsolete source are authorized. Native qualification remains deferred and blocks parity completion, not legacy removal. No live host, SSH, native package, VM, service, boot, apply, cutover, recovery execution or destructive target operations are authorized. Get separate scoped approval before those operations. No Git writes (including staging, committing, or pushing) or PR creation without separate authorization.

## Preservation boundaries

- Incumbent acceptance fleet: `firedragon`, `microdragon`, `ubuntu-mobile-dev`. `dev-vm` is a separate inventory profile, not an incumbent acceptance target. Preserve archived `hosts/legacy/{dragon,goldendragon}`; they are not active qualification targets.
- Preserve canonical `rm-bg` behavior and unrelated user files and edits.
- Keep shared or still-used payloads/helpers even if they originated under legacy: `packages/sddm`, `hosts/firedragon/etc`, theme-manager, hardware, Walker, icons, and bootloader helpers until dependency tracing proves a specific item obsolete. Do not delete `packages/`, `hosts/`, or `scripts/` wholesale.
- No invented providers, download URLs, versions, installers, or readiness claims. Every selected inventory package group is required; selected AUR/script tiers without a provider must fail closed. Host extras require explicit disposition, not quiet omission.
