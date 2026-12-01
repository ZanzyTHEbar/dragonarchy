---
description: Build the project and resolve build failures methodically
agent: build
---

Build the project for the requested scope: $ARGUMENTS

Run the repository's relevant build. Fix the first actionable in-scope failure and rerun the closest check. Preserve unrelated changes. Report what passed and what remains blocked.
