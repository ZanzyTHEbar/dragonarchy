---
name: visual-development-loop
description: Exercise a rendered UI when its layout, interaction, or accessibility needs browser evidence.
---

# Visual Development Loop

Use this for evidence a code read or existing check cannot provide. Load a companion skill only if needed for the chosen method.

## Workflow

1. Identify the app surface: repo, start command, local URL, target page, auth needs, and privacy risk.
2. Discover existing tooling: Playwright, Cypress, Storybook, dev server scripts, Electron launchers, or CDP debug ports.
3. Start or reuse the local app using the repo's documented command.
4. Use a permitted browser surface already available in this role: the repo's harness for repeatable local checks, or Browse for interactive browser work when exposed. Use `control-ui` for CDP or app-specific harness work. Do not install another integration or route around a tool denial.
5. Inspect the initial state, perform the scoped interaction or change, and verify the result. Match viewport and data when making a comparison.
6. Check the relevant failure modes. Use a focused existing smoke check when it provides evidence the browser interaction didn't.
7. For an explicit proof request, use `verify-this` if the evidence needs a formal verdict.

## Artifact Policy

- Prefer inline summaries when screenshots, traces, network bodies, or heap data may contain private content.
- Save artifacts only when safe and useful, in a private job directory created under the global `AGENTS.md` scratch policy.
- Name artifacts by phase and viewport, for example `baseline-desktop.png`, `treatment-mobile.png`, or `after-accessibility.json`.
- Remove temporary browser profiles and dev servers after the check.

## Quality Bar

- Prefer stable selectors: roles, labels, landmarks, and project-owned `data-*` attributes.
- Avoid coordinate clicks unless a fresh screenshot proves the target and no semantic selector exists.
- Do not add project dependencies for one-off visual probing unless explicitly requested.
- Do not invent MCP servers, plugin packages, credentials, routes, or auth flows.
- Keep shared MCP browser service registration out of this loop unless a separate infrastructure change has been approved.

## Output

Return the surface tested, browser path used, evidence captured, validation commands run, verdict for any proof claim, and residual risk or blocked checks.
