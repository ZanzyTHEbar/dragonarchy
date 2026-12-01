# KΛ — Kernel Calculus v1.1

An **opt-in** OpenCode skill for contract-preserving, kernel-centric, data-oriented implementation and review. This release integrates five measured Go implementation comparisons, notably two counterexamples to simplistic optimization heuristics.

## Install (replace any earlier `kernel-calculus` directory)

From inside the extracted ZIP, in a target repository:

```sh
mkdir -p .opencode/skills
cp -R kernel-calculus .opencode/skills/
```

Or globally (only after project evaluation):

```sh
mkdir -p ~/.config/opencode/skills
cp -R kernel-calculus ~/.config/opencode/skills/
```

If upgrading an existing installation, inspect any local customizations first. To avoid stale legacy files, remove or archive the old `kernel-calculus` directory before copying the new one; `cp -R` alone may leave obsolete files behind. Do not enable both global and project copies unintentionally. OpenCode resolves `kernel-calculus` by directory ID and loads the highest-priority matching definition.

## Invoke

`Use @kernel-calculus to implement this change with preserved semantics. Only optimize data flow under proven constraints; validate edge cases, measure material performance claims, and do not refactor unrelated code.`

The frontmatter's `metadata.opencode/autoinvoke: true` advertises the skill for automatic selection. OpenCode's native skill path is `.opencode/skills/kernel-calculus/SKILL.md`.

## Contents

- `SKILL.md`: short operational constitution, decision table, anti-regressions and stop policy.
- `references/evidence-ledger.md`: measured results, counterexamples, and validity limits.
- `references/decision-matrix.md`: representation, fusion, allocation and branching choice points.
- `references/edge-cases.md`: semantics hazards by domain.
- `references/formal-model.md`: precise typed/effectful and Pareto model.
- `references/review-rubric.md`: material review criteria, no fake numerical score.
- `examples/go-kernels.md`: implementation patterns and their limits.
- `evals/acceptance-cases.md`: sixteen *unexecuted* agent evaluation probes.
- `scripts/verify_package.py`: deterministic package/metadata/reference validation.
- `CHANGELOG.md`: v1.0 → v1.1 changes tied to empirical findings.

## Verification level

The package validator checks structure and references; it does not prove that an LLM follows instructions. The five benchmark measurements are **implementation-level** only; repeat a controlled agent A/B to evaluate actual model improvement. The package includes runnable Go correctness/edge-case examples; run `cd kernel-calculus/examples/go && go test ./...` after unpacking.
