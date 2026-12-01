# KΛ v1.1 — Review rubric

A targeted code-review aid. **Do not introduce a quality score requirement into the user's task.**

## Hard regressions (reject the change)

- Semantics, supported domain, error/effect trace, ownership, concurrency or resource safety changed without authorization.
- Specialization assumes domain bounds that the API does not guarantee; invalid values panic, corrupt, or vanish.
- Preallocation or fusion causes unbounded memory amplification or changes parse/transaction failure behavior.
- A performance improvement is asserted from indentation, AST metrics, a single noisy benchmark, or a post-hoc example alone.
- Scope expands into unrelated architecture, or a simple working implementation is replaced without material benefit.

## Useful review dimensions (no arbitrary weights)

| Dimension | Good evidence | Anti-pattern |
|---|---|---|
| Semantic contract | Tests and explicit domain/error assumptions | Only happy-path testing |
| Data representation | Actual distribution/bounds match layout | Test fixture treated as schema |
| Kernel cohesion | Clear invariant, ownership and local dependencies | One-statement wrappers or entangled mega-loop |
| Physical execution | Copies/passes justified by workload | Forced fusion or needless temporary chain |
| Control flow | Correct ordering, readable predicates | Mandatory flatness/predication |
| Allocation | Bytes, count, live memory and pass cost | Optimizing just one allocation metric |
| Effects | Explicit retries, failures, state and cleanup | Effects reordered under "purity" argument |
| Evidence | Repeatable comparisons with limitations | Speedups presented as model/skill gains |
| Patch scope | Minimal changed surface | Architectural rewrite for a small bug |

## Review decision

Prefer the baseline when the proposed change is behaviorally equivalent but not materially better on required qualities. For actual bugs and explicit user-requested refactors, apply the smallest justified correction. Report only the highest-value issues, with concrete examples, impact and a minimal repair; don't produce a ceremonial audit.

## Evidence categories

- **Verified:** typechecked/tested under stated cases, measured on stated workload (not mathematically proven).
- **Reasoned:** plausible based on semantics/structure; unmeasured.
- **Hypothesis:** needs profiling, benchmark, or broader coverage.
- **Unknown:** missing contract, test, or runtime access. Do not silently promote to verified.
