# Edge-case contracts by domain

Use the relevant subset. This is a hazard taxonomy, **not** a blanket requirement for every coding task.

## Representation and indexing

- Proven key range vs observed test fixture; underflow/overflow and unknown enum cases.
- Empty collections; nil vs allocated empty output; capacity vs length; index conversion; signed to unsigned; 32-bit vs 64-bit portability.
- Dense vs sparse/high-cardinality inputs; expansion of schema; input size/resource limits.
- Fixed arrays: validate out-of-range values or make the precondition explicit and enforce it at a trusted boundary. Do not silently discard values.

## Numerics and vectorization

- Integer wrap vs checked/saturating arithmetic; language-specific shifts and rotates on signed values; constant-time requirements when security-sensitive.
- Floats: NaN, signed zero, ±Inf, subnormals, rounding, reassociation, overflow, and total/partial ordering.
- SIMD/vector lanes: tails, alignment, masks, out-of-bounds reads, noncontiguous strides, aliasing, and deterministic reductions.
- Pure math identity is not always a bitwise-equivalent floating-point rewrite; preserve precision and rounding contract.

## Parsing and serialization

- Empty input vs a single empty field; leading/trailing/repeated separators, whitespace, Unicode and encoding, quotes/escapes when actually supported.
- `int64` boundaries, sign-only fields, malformed tokens, overflow, exact error category, location, early error, partial output.
- Input with huge field count but tiny valid payload, or giant first invalid token; cap memory/time only according to the real interface requirement.
- Count pass vs one-pass scan: compare early failure cost, extra traversal, cache locality, output allocation and streaming requirements.

## Memory and ownership

- In-place exact alias vs partial alias; overlap direction; input mutation; copy-on-write; buffer ownership/lifetime and escaping references.
- Zero-allocation claims must include exceptional paths if relevant; bytes/op, allocs/op and retained memory are separate metrics.
- Concurrent writers/readers, false sharing, alignment and cache-line ownership, lock ordering, race freedom.

## Effects and orchestration

- Validation before/after side effects; observable logging/metrics/events, error order, retry timing and deadlines.
- Cancellation while waiting on I/O or mid-transaction; exactly-once is not implied by idempotency; cleanup on every exit.
- State-machine unknown inputs and invalid transitions; persistence boundaries, message duplication/reordering and replay.
- Preserve externally visible sequence of effects, including failure cases; a fused pipeline can change when effects occur.

## Measurement

- Warm/cold, small/large input, skewed/uniform distributions, success/early-failure paths, p50/p95/p99, throughput vs latency.
- Same build flags/CPU/GC/GOMAXPROCS, repeated samples; hardware counters/assembly only when the claim requires them.
- Account for benchmark harness work and allocations. Do not extrapolate one synthetic case to an entire service.
