# Legacy → managed parity: 2026-11-09

> Historical audit, not an operating checklist. Its original next steps,
> commands and status claims do not define the current hard-cut policy. See
> the [managed lifecycle contract](../../architecture/managed-lifecycle.md).

**Source parity is incomplete; ubuntu-mobile-dev is a running legacy-seeded desktop, not an independently deployed or qualified managed host.** This is the requested documentation synthesis of two completed finite, read-only audits—not another audit, implementation plan or readiness claim.

## Read the deliverable

| Document | Contents |
|---|---|
| [Source catalogue](legacy-to-managed.md) | **305 retained capability IDs**, concrete legacy actions/key sets, observed owners, status, source line evidence and limits. |
| [Ubuntu host report](ubuntu-mobile-dev.md) | Retained producer observations, evidence batches A–H, platform/runtime versions, management state, fingerprints, commands and limitations. |
| [Joined matrix](matrix.md) | **Each of the 305 retained source rows** applied to Ubuntu, with separate source status, applicability, host evidence/status and outstanding work. |

Three entries concerning a subsequently retired integration were removed from
this copy; Git history retains the original audit. The retained source
classifications are **115 IMPLEMENTED, 98 PARTIAL, 63 MISSING, 7 LEGACY
BROKEN, 8 UNKNOWN, 13 NA, 1 INTENTIONALLY RETIRED**. Host joins: **228** rows
cite related observations, **38** lack capability-specific host evidence and
explicitly say UNKNOWN, **39** are NOT APPLICABLE. These are catalogue/coverage
counts, not counts of functioning features; observation-linked rows can
contain UNKNOWN or mixed states.

## Snapshot and authority

- Authoritative tree: `/home/ubuntu/projects/dragonarchy`, dirty branch `chore/reconcile-dotfiles`, HEAD `502c642ad0e99989a888d05bbaef1db9206c6366`. HEAD alone does not contain the inspected implementation.
- Source audit: **2026-11-09 21:23:20–21:26:57 UTC**, producer `ses_e3dce6f50ffe4xmjeMrd0Td2O0`.
- Host evidence: **2026-11-09 21:23:59–21:29:33 UTC**, producer `ses_e3dcdc8edffedhP7CfXCm1H6nB`.
- Source final observation: 84 modified tracked files, 7 deleted tracked files, 54 untracked files. These are snapshot quantities, **not completion measurements**. The producer explicitly says the dirty tree was not frozen.
- Existing audit worktrees remain clean and retained: `dragonarchy__worktrees/parity-source-matrix` and `dragonarchy__worktrees/parity-ubuntu-matrix`, corresponding branches, same HEAD. They are worker metadata, not the dirty source authority.
- **Post-baseline exclusion:** concurrent Bootvine producer `e3dc44e00ffeR6JkaVvjhpg33v` adds a **new feature after this baseline**. It is neither audited legacy support nor deployment evidence here; no later files or claims are merged into the matrices.
- The [managed lifecycle contract](../../architecture/managed-lifecycle.md) remains the priority/closure authority. This dated evidence set does not update its ledger or certify the fleet.

## What the comparison establishes

1. **The new architecture is materially implemented, not merely proposed:** Ansible system owners, selected static chezmoi manifests, runtime exclusions, journal safeguards and a coherent launcher/theme family exist in source. “IMPLEMENTED” means bounded source ownership—not deployed behavior.
2. **Provider closure is narrower than legacy outcome parity.** Browser, Yazi runtime/preview tools, audio stack, recording, printing, Docker, MIME/default apps, development bootstrap and security/authentication still have missing or partial managed owners/providers, even where the host already supplies them.
3. **Platform admission is explicit:** Linux x86_64, glibc ≥2.39, Arch family / Debian 13 / Ubuntu 26.04 for the selected launcher pair. Ubuntu 26.04, x86_64 and glibc 2.43 match these facts, not native compatibility acceptance. ARM support cannot be inferred from individual artifact recipes.
4. **The deployed launcher is a different release/ownership model:** Walker 2.17.0 + Elephant 2.22.0 and five incumbent plugins, versus selected 2.17.2 + 2.22.1 and 15 plugins. New release directory, CSS, private fd shim, session helper and Walker unit are missing.
5. **Existing ownership is a cutover blocker:** chezmoi v1 `complete`, 289 recorded paths, sample desired/source differences, Stow installed and checkout-linked commands. Source journals do not authorize replacing personal target files or prove adoption/recovery.
6. **Hyprland compatibility is a critical boundary:** host 0.57.1 plus a local Lua configuration versus product Hyprlang and no product Lua file. Empty current-session config errors do not certify the different product configuration.
7. **The independent theme engine is absent on the host.** Source transactions, renderers, defaults, wallpaper service and live commands cannot be inferred from existing legacy colors or linked helpers. Preserve mutable settings/history through any future cutover.
8. **Selected requirements are concretely missing:** GTK2 fcitx frontend, imv, qalc and CaskaydiaMono Nerd Font. Font Awesome family compatibility also differs. Controller `/usr/bin/yq` is not required mikefarah v4.
9. **Clipboard behavior is not qualified:** Clipse 1.2.1 is installed but no listener was observed; persistence runs without proven version/provenance or copy/paste qualification. Installed schemas/defaults/renderers differ.
10. **Waybar and SwayNC are current owners; Quiet Orbit/Pleamar/Hokum are undeployed source prototypes.** Selecting a direction is not completing notification history/status/DND/actions, panel controls, keyboard/focus, theme integration or recovery.
11. **Concrete shortcut sets are retained in the catalogue, with unresolved conflicts:** Super+C copy/close, Super+Tab group/monitor, Super+Shift+M logout/minimized, and Waybar USR2 hide versus its misleading reload label. None was input-tested.
12. **Security is not silently complete:** Git gh/libsecret precedence and providers, private-key supply, keyring/GCR ownership and lock authentication remain open. Package-owned Hyprlock PAM was observed; unlock was not tested. UFW `ENABLED=no` **matches the new default**, but differs from legacy first-run enablement.
13. **Host hardware limits matter:** QEMU, no exposed battery/backlight, no Bluetooth adapter; ASUS/TLP/fingerprint/VPN/AMD managed roles are not selected. An AMD PCI display device does not select the AMD policy role. Suspend already has a failed unit with “not supported” journal category; no new suspend action ran.
14. **The Elephant Copilot plugin was intentionally retired in the audited baseline.** OpenCode/Zed Copilot, AI browser shortcuts and other retained integrations are not swept into that retirement. Later dispositions are recorded in the lifecycle ledger. Missing secrets/database/setup targets and obsolete launcher schemas are labeled legacy-broken, not proven working features lost.
15. **Legacy retirement and final fleet qualification remain open:** clean-home, populated-home adoption, recovery, repeat convergence, legacy CI/execution removal and final post-deletion acceptance across the incumbent fleet were not established.

## Single best next meaningful step

Use this joined catalogue as the input to **one bounded, source-level cutover design for ubuntu-mobile-dev's existing ownership and Hyprland 0.57 configuration boundary**, with its separate compositor owner. Specify what existing personal/configuration state is preserved, which incumbent writers must be quiescent, how the new coherent runtime is admitted, and the rollback boundary. This is the first dependency that prevents interpreting a package installation as a safe managed transition. It is not an instruction to apply, reboot or approve a live operation, and it does not waive missing capability owners or incumbent fleet acceptance.

## Reading statuses and evidence

- **Source:** IMPLEMENTED, PARTIAL, MISSING, INTENTIONALLY RETIRED, LEGACY BROKEN, UNKNOWN, NA. These describe inspected implementation, not proven historical functionality or current host behavior.
- **Host:** OBSERVED ACTIVE, INSTALLED NOT QUALIFIED, MISSING, DIFFERS FROM NEW, UNKNOWN, NOT APPLICABLE. Active means only the particular observed state; a daemon, binary or plugin mapping is never an end-to-end functional test.
- Applicability comes from host selection and observed hardware. Conditional legacy apps without a disposition stay conditional/UNKNOWN; omission does not retire them. Arch-specific or explicitly unselected host/hardware capabilities are NOT APPLICABLE, not Ubuntu failures.
- Each joined row links back to the complete source entry. Host evidence is an explicit observation or **UNKNOWN**. Related configuration/process evidence does not substantiate an unexercised action. Multiple observations in one cell retain their individual classifications.
- The producer stdout paths in the side-report appendices are local provenance links, not portable repository artifacts. Raw tool streams, reasoning and secret contents are not published.

## Synthesis validation

No new product tests, simulations, renderers, research, host probes or native acceptance ran for the original synthesis. Its documentation check covered the then-complete set of 308 IDs and all cited observation anchors; three entries were removed from this copy later. Exact original command/results are recorded in the final handoff and private receipt. The two corrected reporting details are explicit: identical literal `ILoveCandy` in both source paths (native Arch behavior unqualified; Ubuntu NA), and UFW disabled matching the current default.

Only these four new Markdown files are owned by this synthesis. Existing source, lifecycle ledger, audit stdout and worktrees are preserved; no staging, commits, worker/runtime launches or live changes are part of this deliverable.

### Actual document-check results

The inline `python3 - <<'PY'` consistency command in the synthesis transcript read the original final source-text event and the then-current Markdown files. It compared original/published/joined ID sequences, uniqueness, seven-cell table shape, populated host statuses, host-anchor references, classification totals and the two editorial corrections. These historical results precede the later three-entry removal:

```text
PASS: all 308 original IDs unique, preserved in order and joined once; 7 columns per matrix row.
PASS: 228 observation-linked / 38 explicit no-observation UNKNOWN / 42 NOT APPLICABLE rows.
PASS: 212 cited host anchors resolve; 254 host observation anchors preserved.
Source row classifications: IMPLEMENTED 116; INTENTIONALLY RETIRED 1;
LEGACY BROKEN 7; MISSING 63; NA 13; PARTIAL 100; UNKNOWN 8.
PASS: four documents exist; baseline exclusions and pacman/UFW reporting corrections present.
```

The first consistency attempt failed because its counting expression counted any NOT APPLICABLE observation inside a mixed host cell as an entirely non-applicable source row. The corrected check counts the dedicated applicability column; document row data did not need changing. This was a documentation-check expression failure, not a product test or host result.

`git diff --check -- docs/retirement/parity-2026-11-09` returned 0/no output, but these are new untracked files; that command alone does not inspect their contents. Direct new-file whitespace checks and a compact reproducible consistency command are recorded in the synthesis handoff/private receipt. No functional qualification is implied by any of these checks.
