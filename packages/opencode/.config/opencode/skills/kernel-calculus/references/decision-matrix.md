# Decision matrix — when not to optimize

Use only for material decisions; do not invent an optimization project for a trivial bug fix.

## 0. Keep-as-is baseline

If the code is correct, locally comprehensible, and no evidence suggests significant overhead, **do nothing**. A nesting/line-count change is not a performance rationale.

## 1. Data specialization

Ask: is domain size and value distribution part of an actual API/data contract, a type-level guarantee, or trusted upstream validation? If **yes**, a fixed array, bitset, dense lookup, or shape-specialized kernel may reduce hashing/indirection. If **no**, retain a general representation or validate before using the specialized path. Benchmark memory footprint with both dense and sparse distributions. Never confuse fixtures with domain proofs.

## 2. Fuse or stage

Fuse when intermediate values are not externally observable and the rewrite preserves evaluation order, aliasing, error timing, partial results, concurrency synchronization, and early exits. Stage when intermediate data is reused, exact sizing pays for a first pass, block processing helps cache, batching/vectorization requires layout changes, or effects cannot be reordered. Benchmark both; compilation may optimize the straightforward form anyway.

## 3. Allocation strategy

Consider `make(cap)`, `reserve`, pools, in-place writes, streaming, or exact sizing. Distinguish:

- **Allocated bytes:** cumulative allocation volume.
- **Allocations:** number of allocation operations.
- **Peak live/retained memory:** footprint and GC pressure.
- **Pass count and latency:** additional scans may be more expensive than growing a buffer.

For malformed inputs, a delimiter-count prepass can allocate proportional to delimiter count before detecting the first invalid field; this may be an avoidable denial-of-service amplifier. Bound memory and reject oversized input when required by the application contract; do not add arbitrary caps to an existing API.

## 4. Branch structure

Prefer clarity and correct ordering. Guard clauses are often useful at entry boundaries; a well-predicted nested `if` or `switch` can outperform a flat compound predicate. Logical short-circuit is observable if predicates panic, have side effects, or are costly. A compiler's generated branch instructions matter more than indentation. Use low-branch or predication only when correctness and measurements favor it.

## 5. Edge/error and effect model

Preserve exact error semantics when public/contractual. Error timing is observable when the original performs effects or accumulates partial outputs. Transactions, retries, cancellation, idempotency, unknown opcodes and state-machine transition validity are not incidental. Flattening or fusing across effect boundaries requires explicit equivalence reasoning.

## 6. Decision rule

Prefer an option if: (a) it preserves the full supported domain; (b) it has a credible improvement in the actual target workload; (c) the improvement outweighs measured regressions and maintenance risk; (d) the patch remains scoped. Otherwise keep the baseline. If measurements are noisy or unavailable, state uncertainty instead of manufacturing confidence.
