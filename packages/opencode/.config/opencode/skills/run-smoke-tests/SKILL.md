---
name: run-smoke-tests
description: Run and diagnose an existing Playwright or repo-native smoke suite.
---

# Run smoke tests

## Trigger

Need end-to-end smoke verification before or after changes.

## Workflow

1. Build prerequisites for the target app.
2. Run the relevant smoke suite or a focused test file.
3. If failing, inspect traces/logs and isolate the root cause.
4. If fixes are in scope, apply the smallest relevant fix and rerun the affected check; otherwise report the cause.

## Example Commands

```bash
# Run full smoke suite
npm run smoketest

# Run a specific smoke test file
npm run smoketest -- path/to/test.spec.ts

# Faster iteration when build artifacts are ready
npm run smoketest-no-compile -- path/to/test.spec.ts
```

## Guardrails

- Prefer deterministic waits and assertions over brittle timeouts.
- Re-run passing fixes to reduce flaky false positives.
- Quarantine tests only when explicitly requested and documented.
- Adapt command names to the current repository; do not assume these scripts exist.

## Output

- Test results summary.
- Root cause and fix.
- Remaining flake risk, if any.
