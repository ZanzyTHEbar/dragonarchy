---
name: open-pr
description: Prepare a PR title and description; optionally open the browser composer for an already-pushed branch.
disable-model-invocation: true
---

Inspect the intended base, committed diff, and relevant validation. Draft a short title and a description covering why, what changed, and checks actually run. Mention if uncommitted changes are outside the proposed PR.

Return the draft in chat by default. If the user asks to open the composer, confirm the intended remote branch already contains the intended commits. Open the repository's compare URL with the intended base and head. Do not submit it. If the branch isn't ready, return the draft and explain what is missing.

Do not stage, commit, push, create a PR, or post a comment in this workflow. Use `ship` only for explicitly authorized publishing steps.
