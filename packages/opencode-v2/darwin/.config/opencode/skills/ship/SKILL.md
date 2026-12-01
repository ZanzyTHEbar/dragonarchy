---
name: ship
description: Commit, push, and open or reuse a pull request when the user explicitly requests those steps.
---

# Ship

Commit the intended changes, push the branch, and open or reuse a PR when authorized. A request to create a PR for an already-pushed branch does not authorize committing unrelated work. Post a review-triggering comment only if the user separately requests it.

## Workflow

Run only the steps the user authorized. For a PR on an already-pushed branch, skip staging, committing, and pushing. Stop before an affected write on a relevant failed check, auth problem, unresolved conflict, or unexpected unrelated staged change.

### 1. Inspect State

Prefer `jj` for local inspection when available in the repo. If `.jj` is missing but the user explicitly wants a jj stacked workflow, propose `jj git init --colocate`; do not run it without approval.

```bash
jj status
jj diff
jj log -r 'latest(ancestors(@), 10)'
```

Also inspect git-compatible state before committing or pushing:

```bash
git status
git diff
git diff --staged
git log --oneline -10
git remote -v
```

Use this to identify the branch/bookmark, changed files, recent message style, remote, and any unrelated user changes.

Detect stacked PR tooling before choosing the PR path:

```bash
command -v jjpr || command -v jj-spr || command -v jj-stack || true
```

### 2. Validate Before Commit

Run targeted tests for the changed area first. If project lint/build/test commands are discoverable, run the relevant broader checks before committing.

Abort on failure unless the user explicitly asks to ship despite known failures. Report exact commands and results.

### 3. Stage Atomic Changes

Stage only files that belong to one reviewable causal unit. Exclude secrets, `.env`, credentials, databases, generated noise, and unrelated work.

Use `jj new`, `jj split`, `jj squash`, or `jj rebase` for atomic local stack construction when safe and appropriate. Do not rewrite user-created history without explicit approval.

Verify staging:

```bash
git status
git diff --staged
```

### 4. Commit

Use a Conventional Commit message:

```text
<type>[optional scope]: <imperative summary>
```

Prefer <= 50 characters for the subject, hard max 72 unless the repo style differs. Add a body only when the why, risk, or migration detail is not obvious.

Commit with the repository's active workflow (`jj describe` plus bookmark/export, companion stacked-PR tool, or `git commit`) as appropriate. Record the resulting git-compatible commit hash before reporting.

### 5. Prepare Push

Derive the repo and default branch dynamically:

```bash
SLUG=$(gh repo view --json nameWithOwner -q .nameWithOwner)
BASE=$(gh repo view --json defaultBranchRef -q .defaultBranchRef.name)
BRANCH=$(git branch --show-current)
REMOTE=$(git config "branch.$BRANCH.remote" 2>/dev/null || true)
```

If `BRANCH` is empty, stop and inspect the active `jj` bookmark or detached git state before pushing. Do not guess a branch name.

If `REMOTE` is empty, derive it from `git remote -v` and `SLUG`. If exactly one remote points at the GitHub repo, use it. If none or multiple match, stop and ask which remote to push.

Fetch remote state before pushing:

```bash
git fetch "$REMOTE"
```

Do not force-push. If the branch needs a history rewrite, stop and ask for explicit approval.

Push with upstream if needed:

```bash
git push -u "$REMOTE" "$BRANCH"
```

or, if upstream already exists:

```bash
git push
```

### 6. Open Or Reuse PR

If this is a stacked PR workflow and a companion CLI is available, prefer the repo-documented tool. Otherwise use this detection order: `jjpr`, then `jj-spr`, then `jj-stack`. Use dry-run/preview mode first when the tool supports it. If no companion CLI is available, fall back to explicit `gh` PR creation below and report that stacked PR automation was unavailable.

Deduplicate by branch first:

```bash
EXISTING_PR=$(gh pr list --repo "$SLUG" --head "$BRANCH" --state open --json url -q '.[0].url' 2>/dev/null || true)
```

If a PR exists, reuse it. Otherwise create a newline-safe body file and pass it with `-F`:

```bash
PR_BODY=$(mktemp)
cat > "$PR_BODY" <<'EOF'
## Summary

- <what changed>
- <why>

## Validation

- <commands and PASS/FAIL status>

## Risks

- <known limitations or none>
EOF
gh pr create --repo "$SLUG" --base "$BASE" --head "$BRANCH" --title "<title>" -F "$PR_BODY"
```

The PR body must include a short summary and validation commands/results.

### 7. Report Back

Report:

- commit hash and message
- PR URL
- validation commands and PASS/FAIL status

## Safety Rules

- Never commit secrets, credentials, token files, databases, or unrelated work.
- Never force-push, rewrite public history, or amend user work without explicit approval.
- Do not assume `origin/main`; derive remote and base branch.
- If `gh` is not authenticated, stop and tell the user the exact failing command.
