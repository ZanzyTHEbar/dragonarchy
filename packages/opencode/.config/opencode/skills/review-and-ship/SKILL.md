---
name: review-and-ship
description: Review the current branch for bugs, intent fit, and test coverage, then commit and open or update a PR when explicitly requested. Use for review-and-ship workflows.
---

# Review and ship

## Trigger

Reviewing changes before shipping. Close key issues, verify behavior, and open or update a PR when the user has explicitly requested shipping.

## Workflow

1. Review the intended diff for correctness, regressions, security, and fit. Run a focused check when it can change the decision. Delegate only when authorized and materially useful.
2. Fix blockers if fixes are in scope and recheck the affected behavior.
3. If publishing is authorized, use `ship` for the requested commit, push, or PR steps. Reuse checks already run when they cover the current diff.

## Suggested Checks

```bash
BASE=$(gh repo view --json defaultBranchRef -q .defaultBranchRef.name)
REMOTE=$(git config --get remote.pushDefault || git remote | head -n 1)
git fetch "$REMOTE" "$BASE"
git diff "$REMOTE/$BASE"...HEAD
git status
gh pr checks --json name,bucket,state,workflow,link
```

## Guardrails

- Prioritize correctness, security, and regressions over style-only comments.
- Keep commits focused and avoid unrelated file changes.
- If pre-commit checks fail, fix the issues rather than bypassing hooks.
- Use `gh pr checks` instead of GitHub Actions-only commands when judging PR readiness.
- Deduplicate by branch before creating a PR and use body files for newline-safe issue/PR content.
- Follow the repository's VCS workflow. Do not commit, push, or open a PR without authorization.

## Output

- Findings summary: critical, warning, note.
- Tests run and outcomes.
- PR URL when one was created or updated.
