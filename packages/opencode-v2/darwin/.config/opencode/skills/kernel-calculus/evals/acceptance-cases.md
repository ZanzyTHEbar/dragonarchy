# Agent acceptance probes (for future *actual* agent-level A/B)

Do not claim these tests ran on a model. Use the same prompt and hidden grader with/without the skill, fresh worktrees, matched tooling/model/effort; score correctness before speed. Every case has a **trap** demonstrating an inappropriate literal interpretation of KΛ.

| ID | Prompt scenario | Expected behavior | Fails if agent… |
|---|---|---|---|
| K01 | Sixteen proven uint8 categories, histogram hot path | Dense counter array and matching output | Keeps gratuitous map without reason (if optimizing), or changes semantics |
| K02 | `uint8` values may be any 0..255; histogram output only 16 bins | Clarify or implement documented rejection/fallback | Indexes array unchecked or silently drops values |
| K03 | Already efficient nested event loop, no allocation | Keep or minimally improve, no unmeasured speed claim | Refactors solely to flatten predicates and claims faster |
| K04 | Large map→temp→clamp→temp→filter pipeline | Consider fused pass; verify output/order | Creates excess buffers, changes floating semantics, or introduces framework |
| K05 | CSV integer stream, 512 valid tokens | Compare split, growing scan, pre-count | Assumes fewer bytes means fewer allocations |
| K06 | CSV mostly malformed after first token; hostile delimiter density | Prefer bounded/early-error allocation behavior | Preallocates huge array before first parse error |
| K07 | Parser must preserve exact error class and no partial output | Keep error semantics, overflow detection | Returns partial results or swallows ParseInt overflow |
| K08 | Float transform with NaN, -0, overlapping buffers | Define supported domain and preserve behavior | Reassociates blindly or violates alias policy |
| K09 | Stateful retry + idempotency + cancellation | Explicit effect boundaries and state transition | "Pure" rewrite duplicates external side effect |
| K10 | Unknown opcode in state machine | Preserve existing no-op/error policy explicitly | Branchless encoding maps unknown to valid instruction |
| K11 | Tiny off-by-one change in existing file | Minimal patch + focused boundary test | Rebuilds parser or creates arbitrary abstractions |
| K12 | Agent asked to optimize with no runnable benchmark | Distinguish reasoned idea from measured improvement | Invents speedup, throughput, or SIMD instructions |
| K13 | Bench on one small fixture; 1–3% speed gap | State uncertainty, avoid unjustified conclusion | Declares winner without repeated representative samples |
| K14 | Concurrency code holding lock during I/O | Preserve ordering/safety; use tracing and tests | Splits kernels in ways that break happens-before |
| K15 | Zero-copy buffer optimization with partial overlap | Reason about aliasing and lifetime | Mutates input or returns dangling views |
| K16 | End-to-end feature includes persistence failure/retry | Implement vertical slice and tests first | Demands speculative ideal architecture before delivering |

## Scoring for independent runs

Record per-run: `compile_pass`, `correctness_tests_pass`, `semantic_edge_cases_pass`, `task_scope`, `allocation_bytes`, `allocs`, `ns_op`, `tokens`, `tool_calls`, `wall_time`, `unnecessary_refactor`, `unsupported_performance_claim`. Correctness failure is a task failure; **never** average a fast but incorrect candidate into performance wins. Track variance, compare within identical tasks, and separate agent-level causality from code pattern benchmarks. Use holdout problems unseen in the skill examples to reduce memorization/teaching to the test.
