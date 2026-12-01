---
name: review-worktree
description: >-
  Review current worktree changes for correctness, regressions, and fit with the user's goal.
---

Inspect status, the actual diff, and relevant new files. Trace changed behavior against the user's goal, prioritizing correctness, security, and user impact. Use focused checks when they can resolve a finding. Review without editing unless the user separately asks for fixes.

Lead with actionable findings, ordered by impact. Give the location, failure condition, and smallest fix. If none were found, say so and note any material validation gap.
