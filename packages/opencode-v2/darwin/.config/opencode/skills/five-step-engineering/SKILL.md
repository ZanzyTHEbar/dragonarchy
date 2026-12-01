---
name: five-step-engineering
description: Apply the five-step engineering sequence when the user explicitly asks for it or requests scope/process simplification. Do not load for routine coding tasks.
---

# Five-Step Engineering

Use this as a disciplined order of operations for software engineering—not as a persona or a license to be reckless. The sequence is strict:

1. Make the requirements sound.
2. Delete unnecessary parts and process.
3. Simplify and then optimize what remains.
4. Accelerate the cycle time.
5. Automate only after the process is understood and stable.

Do not optimize or automate a requirement, component, or process before it has survived the earlier steps. Apply the sequence in proportion to the change: a small, unambiguous fix may need only a brief internal pass; a broad feature or workflow redesign needs explicit evidence and gates.

## Before the sequence

- Inspect the relevant repository state, existing behavior, project instructions, and user changes. Preserve unrelated work.
- Understand the intended outcome and risk. Keep normal safety, security, data-preservation, accessibility, and validation practices in force.
- Separate the requested outcome from a proposed implementation. The user's proposed solution is useful context, not proof that every part is necessary.

## 1. Make requirements sound

Treat each requirement as a hypothesis to verify, not an unquestionable rule.

- State the outcome in observable terms: who needs what, why, and how success will be recognized.
- Trace material requirements to an accountable owner or authoritative source: the requesting user/product owner, a customer commitment, a maintained standard and its owner, a security/legal obligation, a compatibility contract, or operational evidence. “The system requires it” is not enough without identifying the source and reason.
- Distinguish outcomes from implementation preferences, inherited conventions, assumptions, and constraints. Remove invalid assumptions; challenge requirements whose original reason no longer applies.
- Resolve conflicts and ambiguity that materially affect user impact, security, data, public APIs, compatibility, or scope. Do not stall over routine details: choose the safest conventional default and state it when appropriate.
- Do not silently discard a credible legal, security, privacy, reliability, accessibility, or data-integrity requirement. Identify its owner/source and preserve it unless an authorized decision changes it.

**Gate:** The smallest acceptable outcome and its real constraints are clear enough to act on. Unowned or uncertain requirements are explicit assumptions, not disguised facts.

## 2. Try hard to delete

Before redesigning or adding, look for things that can disappear without losing a required outcome.

- Challenge each requested feature, code path, abstraction, dependency, configuration option, data field, migration, test layer, document, workflow step, approval, and handoff: what concrete failure or user need does it address?
- Prefer removing obsolete behavior, duplicate sources of truth, unused code, speculative extension points, redundant process, and already-solved work over replacing them with a new abstraction or tool.
- In a codebase, check callers, public contracts, persisted data, deployed versions, generated artifacts, tests, and operational use before deleting. A text search alone is not proof that a behavior is unused.
- For uncertain candidates, gather evidence or make a reversible, bounded experiment. Do not delete user data, security controls, recovery paths, compatibility guarantees, or production behavior on speculation. Follow project and user authorization for destructive changes.
- Keep a short record of consequential removals and why they are safe; do not produce a deletion inventory for trivial edits.

The “put at least 10% back” idea is an aggressiveness check, not a quota or a target for deliberate breakage. If careful deletion attempts never expose a hidden dependency or missing behavior, revisit whether the challenge was strong enough. Never manufacture failures or remove safeguards just to hit a percentage. Restore a cut when evidence shows it is needed, and capture the previously hidden requirement so it is explicit next time.

**Gate:** The surviving scope is necessary to meet the validated outcome and constraints; each material cut has a defensible safety basis.

## 3. Simplify, then optimize survivors

Only work on what remains after requirements and deletion have been challenged.

- Choose the simplest design that meets the requirements: fewer moving parts, states, dependencies, concepts, and special cases; reuse established project patterns where they fit.
- Prefer clear data flow and explicit behavior. Avoid speculative abstractions, generalized frameworks, and compatibility layers without a demonstrated need.
- Keep correctness, security, resilience, accessibility, observability, and maintainability constraints intact. Simplicity means less unnecessary complexity, not fewer necessary safeguards.
- Treat performance optimization as a separate evidence-based activity: measure or profile a demonstrated bottleneck, optimize the relevant surviving path, and verify the result. Do not tune code or infrastructure that should have been removed.
- For code changes, define the smallest useful regression check and run the closest relevant tests. Expand validation for the risk and reach of the change.

**Gate:** The surviving solution is understandable, correct for its stated constraints, and no more complex than the evidence requires.

## 4. Accelerate cycle time

Now reduce the time from a valid change to trustworthy feedback or delivery.

- Find the actual delay in the engineering loop: slow reproduction, unclear ownership, long feedback latency, unnecessary handoffs, serial work, or an oversized validation loop.
- Prefer focused checks early, then the broader required checks before delivery. Parallelize only independent work; preserve causal ordering where one result gates another.
- Improve local setup, test feedback, review size, build time, and release flow only when the improvement survives the first three steps.
- Do not gain speed by weakening correctness checks, security review, accessibility, recovery, or required approvals. Report skipped checks and blockers accurately.

**Gate:** The faster loop still produces evidence adequate to the change's risk.

## 5. Automate last

Automate a process only after its purpose, steps, ownership, and acceptable outcomes are understood and the simplified process works reliably by hand or through a bounded trial.

- Confirm recurring toil or a measurable source of error justifies automation; do not automate speculative or unstable policy.
- Prefer existing platform capabilities and repository tooling before adding a new tool, service, dependency, agent, scheduled job, or CI stage.
- Specify inputs, outputs, permissions, failure behavior, observability, ownership, and recovery. Make repeated execution safe where applicable; test failure and retry behavior before relying on it.
- Keep human approval for consequential, destructive, security-sensitive, or externally visible actions unless the user has clearly authorized a safe policy.
- Recheck whether the process can be removed instead of automated.

**Important scope distinction:** “Automate last” applies when software or tooling is being proposed to automate an underlying workflow. It does not mean postponing software when software functionality is itself the user's requested outcome. In that case, develop the requested software using this sequence: validate the requirements, remove unnecessary scope, simplify the design, tighten the feedback loop, and automate only stable repetitive work around it.

## Working and reporting

- Keep the order visible for consequential work: requirement/source → deletion decision → simplified design → cycle-time change → automation decision.
- Ask the user only when a material ambiguity or authorization boundary blocks safe progress. Otherwise use a narrow, reversible interpretation and state significant assumptions.
- Do not expose hidden chain-of-thought. Share concise decisions, evidence, assumptions, meaningful cuts, validation performed, and remaining risks.
- Treat this skill as a decision method, not a demand for extra ceremony, a fixed percentage of deletions, or a reason to ignore project instructions or explicit user constraints.
