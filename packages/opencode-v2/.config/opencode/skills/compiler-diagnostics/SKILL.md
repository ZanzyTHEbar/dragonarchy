---
name: Compiler diagnostics
description: Use focused compile and type-check commands to diagnose failures that block validation.
---

# Compiler diagnostics

1. Find the project's declared compiler or type-check command in its scripts,
   task files, CI, or documentation. Respect project toolchain, cache,
   and scratch requirements.
2. Run the narrowest relevant check first. Distinguish compiler diagnostics
   from dependency, environment, or infrastructure failures.
3. Group related failures by file and cause. Fix the highest-confidence
   in-scope cause, using the existing toolchain and checks.
4. Re-run the failing check and broaden only as needed. Report commands,
   results, and blockers. Do not suppress failures or weaken a check to
   obtain a passing result.
