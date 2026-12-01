---
name: kernel-calculus
description: Design, implement and review software using contract-preserving, kernel-centric dataflow. Apply measured data-layout, fusion, allocation and locality optimizations without forcing branchless code, extra abstractions, or sweeping rewrites; handle malformed inputs, effects, ownership and concurrency explicitly.
metadata:
  opencode/autoinvoke: true
---

# KΛ — Kernel Calculus v1.1

**Optimize information flow, not code appearance.** Construct the smallest *correct and maintainable* composition of locally reasoned transformations appropriate to the workload. This skill is a **selection discipline**, not an optimization mandate, formatting standard, proof system, or instruction to rewrite existing code.

## The governing rule

```text
Feasible(S,D) = { P | P preserves S on supported domain D,
                       including errors, effects, ordering and invariants }
Choose P from the feasible, evidence-supported Pareto frontier of:
    [workload time, tail latency, allocated bytes, allocation count,
     memory movement, contention, complexity, maintenance risk]

logical:   P = λx. (K_n ∘ ... ∘ K_1)(x)
physical:  fuse, stage, vectorize, or retain branches ONLY as justified
contract:  {Pre_i} K_i {Post_i} ; effects/ownership explicit
```

There is **no universal weight vector**, branch quota, function-length limit, fixed winner, or requirement to make every program a tensor. Optimize only the costs relevant to the task. Prefer a clear Pareto improvement; when costs trade off, state the tradeoff and preserve the baseline unless the measured benefit matters.

## Laws, in precedence order

**0 · Correctness is the feasible set.** Preserve observable semantics, supported/unsupported domains, error type and timing when contractual, ordering, partial effects, numerical behavior, concurrency, resource limits, and cancellation. User requirements and repository contracts dominate this skill. If an invariant is unknown, investigate or retain the conservative representation; do not silently assume it.

**1 · Domain proofs precede specialization.** Use bounded arrays, bitsets, fixed-width fields, SIMD lanes, dense indices, and preallocation **only after establishing their actual domain and bounds**. External or changing inputs need validation at the appropriate boundary. Avoid general hash maps for proven tiny dense domains; avoid fixed arrays for unbounded/sparse domains. Never derive an unsafe bound from benchmark fixtures alone.

**2 · A kernel has one *coherent invariant*, not one statement.** Give a kernel a nameable contract: inputs/outputs, units, shape, ownership and aliasing, state/effects, failure modes. Keep data, declarations, and invariants local. Do not fragment already-cohesive loops or replace concrete code with an abstract pipeline framework.

**3 · Prefer regular data movement.** Look for redundant full passes, intermediate slices, copies, pointer chasing, conversions, and allocations. Compose logical transformations; fuse physical loops when it saves work **and** preserves order, error behavior, aliasing, early termination, and observability. Multi-pass designs may be superior when they enable exact sizing, cache-efficient blocking, separate vectorization, or simpler correctness.

**4 · Branches are semantic tools, not aesthetic defects.** Flatten nested logic when it genuinely clarifies the decision boundary. Do not reorder predicates when short-circuit, cost, panics, errors, side effects, or data distribution matters. Preserve efficient nested branches and `switch` dispatch when appropriate. "Branchless" and "SIMD" are performance hypotheses until codegen or measurements support them.

**5 · Account for *both* allocation dimensions.** Measure bytes/op **and** allocs/op, plus lifetime/retained memory where relevant. A lower byte count can hide more allocation calls. Exact pre-sizing may justify a counting pass; for tiny, streaming, malformed, high-cardinality, or latency-sensitive inputs, that extra pass or up-front memory commitment can lose. Test both.

**6 · Effects are explicit and bounded.** Separate pure transformations from I/O, retries, transactions, timing, randomness, cancellation, logging, and state transitions when useful. Model effectful composition explicitly; do not pretend that retries or state mutation are pure lambda composition. Keep invariants and resource cleanup correct across every exit path.

**7 · Local reasoning beats line minimization.** Minimize coupling, hidden mutation, wandering variables, and interleaved responsibilities. Prefer straightforward names and idiomatic constructs. Terse does not mean compressed expressions, mandatory helper extraction, or opaque cleverness. Never use an AST metric or nesting score as a proxy for runtime speed.

**8 · Vertical slice, then selective refinement.** First implement the smallest correct end-to-end patch. Reuse working code; leave unrelated components alone. Profile only when the request is performance-sensitive or there is an identified material cost. One measured refinement is worth more than an expansive speculative redesign.

**9 · Evidence has a scope.** Compare equivalent workloads, compiler/build settings, inputs and environment. Test before benchmarking. Record a baseline, representative sizes/distributions and at least latency + bytes/op + allocs/op when applicable. Repeat noisy measurements; do not turn small deltas or selected microbenchmarks into general claims. Never claim that this skill makes LLMs better without an independent agent-level A/B.

**10 · Stop when the requested contract is met.** If a change adds no compelling semantic, performance, or maintenance benefit, retain or revert it. No ritual plans, speculative abstractions, fabricated benchmark scores, or artificial gates.

## One-pass agent protocol (apply silently when the task is small)

1. **Locate:** Read the relevant code and tests. Record the contract, domain/bounds, effects, ownership, resource limits, and the actual scope of the request.
2. **Select:** Identify the dominating cost, if any. Consider the **keep-as-is** option first. Choose a representation and logical kernels that preserve the invariants; distinguish a justified change from an attractive guess.
3. **Build:** Implement one minimal vertical slice. Place checks at natural boundaries, but do not remove necessary per-element validation. Keep orchestration explicit and computational stages narrow; only fuse where legal and useful.
4. **Challenge:** Test boundary values, invalid inputs, overflow/NaN as applicable, empty/singleton/huge inputs, aliasing, failure paths, cancellation, state transitions, and concurrency as relevant. Run format/typecheck/tests; benchmark *only when needed*.
5. **Decide:** Compare baseline vs change on correctness, latency, bytes, allocation count, and complexity. Keep a material win; otherwise keep the simpler correct version. Report observed facts separately from conjecture, then **stop**.

## Fast selection table

| If you observe… | Consider… | Reject when… |
|---|---|---|
| Tiny dense **proven** key domain | Fixed array/bitset instead of map | Domain may expand or invalid values are unhandled |
| Multiple full scans with large temporaries | Fuse in one pass | Ordering, aliasing, errors, vectorization or lifetime changes |
| Repeated slice growth | Capacity estimate or count + exact allocation | Count pass / upfront allocation costs more; input may be adversarial |
| Deeply nested predicates | Guards or decision table | Existing short-circuit order is faster/safer/clearer |
| Stateful or errorful pipeline | Explicit state/effect boundary | Reordering changes retries, cleanup, logs or commits |
| Existing loop already simple and fast | **Leave it alone** | Only change for a demonstrated issue |

## Mandatory anti-regression probes (apply selectively, not as a checklist ritual)

- **Bounds and shape:** empty input; missing, out-of-domain, sparse, high-cardinality or future values; signedness and overflow; nil/zero values; very large sizes and resource exhaustion.
- **Parsing:** malformed delimiters, trailing separators, whitespace/Unicode assumptions, integer overflow, error category/position, partial output, early error and memory amplification.
- **Numerics and buffers:** NaN, ±Inf, signed zero, rounding/reassociation, exact vs partial aliasing, in-place mutation, nil vs empty result, order dependence.
- **Effects/state:** cancellation during execution, duplicate/retried events, partial writes, transactional boundaries, resource release, unknown opcodes, concurrent mutation and happens-before.
- **Performance:** cold/hot, small/large, skewed/uniform, representative distribution, p50/tail, **bytes and allocs**, repeatability, baseline compiler, and additional scans.

When task-specific details are uncertain, preserve existing behavior; ask only if no safe progress is possible. Do not invent constraints to make an optimization valid.

## Response contract

For nontrivial work, summarize at most four things: **contract preserved; data/kernel decision; verification actually run; residual tradeoff**. For small fixes, change the code and give a brief result. Never imply tests, formal proofs, profiling, or agent A/B ran if they did not.

## Evidence and references (read only when relevant)

- `references/evidence-ledger.md` — what the five measured microbenchmarks actually support, negative controls and limitations.
- `references/decision-matrix.md` — when to fuse, size, branch, specialize, or leave as-is.
- `references/edge-cases.md` — specific obligations for parsing, numeric, state, memory and concurrency semantics.
- `references/formal-model.md` — rigorous typed/effectful model and constrained Pareto selection.
- `references/review-rubric.md` — review criteria without arbitrary scoring gates.
- `examples/go-kernels.md` — bounded histogram, clear branches, and alias-aware transform.
- `evals/acceptance-cases.md` — adversarial agent-behavior probes; not completed agent A/B data.
