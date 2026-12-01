---
description: Load project-scoped Android skills when implementing, debugging, testing, or reviewing Android code or builds. Skip unrelated work, even in a repo that also has an Android app.
---

For Android work, use the relevant Android skill if already available. Otherwise find the narrowest Android app or Gradle project root covering the task. Add `{env:HOME}/.local/share/opencode/android-skills` to the local OpenCode config's `skills` array there, preserving other entries and comments. Use `.opencode/opencode.jsonc` if no scoped config exists. Do this once, without asking or creating a duplicate entry, when the active role may edit project config. Keep a new machine-local file out of Git using existing ignores or a repo-local Git exclude; don't edit tracked ignore rules or commit setup.

Use the skill after discovery refreshes. If the session is outside that scope or setup is unavailable under this role, use the relevant local `SKILL.md` as reference where permitted and continue; don't move the session, restart the service, or install anything just to load the bundle. Bundle root: `~/.local/share/opencode/android-skills/`.
