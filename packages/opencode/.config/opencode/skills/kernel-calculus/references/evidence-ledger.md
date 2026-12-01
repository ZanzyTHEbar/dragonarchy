# Evidence ledger — KΛ v1.1

**Source:** the November 2026 KΛ implementation-level benchmark package. Go 1.23.2, linux/amd64, AMD EPYC 9V74, GOMAXPROCS=1, synthetic inputs. Both arms were manually constructed; this was **not** an LLM/agent A/B. Median observed `ns/op`, not a transferable expectation, uncertainty interval, or causal skill effect.

| Workload | Baseline -> KΛ median ns/op | Observation | Transferable rule | Countercondition |
|---|---:|---|---|---|
| 65,536-element numeric transform/filter | 915,581 → 648,979 (1.41×) | 3 materialized slices→1; bytes/op 786,432→262,144, allocs/op 3→1 | Examine redundant intermediate materializations | Fusion can change evaluation order, aliasing, error behavior, cache/vectorization |
| Event filtering | 59,765 → 89,208 (0.67×) | Flattening nested conditions regressed; recheck direction persisted | **Never** optimize indentation as a performance objective | Predicate ordering, compiler and branch prediction dominate |
| Bounded 16-bin histogram | 1,836,034 → 27,792 (66.06×) | Dense fixed array beat generic map for values `[0,15]` | Specialize representation to a **proven** bounded domain | Unbounded values panic or invalidate assumptions; map can be right for sparse domain |
| CSV-ish signed-int parser | 15,320 → 12,498 (1.23×) | Scanning eliminated split array; bytes/op 13,568→7,936, but allocs/op 2→5 | Track **bytes and allocation count separately** | Output slice capacity 32 caused growth; malformed/streaming semantics matter |
| Opcode dispatcher negative control | 419,463 → 406,775 (~1.03×) | Equivalent `switch` bodies; difference likely noise | Keep clear branches when they are already suitable | Don't interpret small deltas as architectural evidence |

## Post-hoc third-arm CSV refinement

Delimiter counting + exact output capacity yielded 12,463 ns/op, 4,096 bytes/op, 1 alloc/op on a 512-integer input. This was designed **after** inspecting the initial results, was not a pre-registered A/B arm, and performed an extra full input scan. It is evidence that iterative refinement *can* help allocation behavior on that workload, **not** evidence that pre-counting is universally preferable. Consider hostile delimiter density, early parse failures, streaming, input length/overflow, and extra pass cost. “CSV” in this exercise means delimiter-separated signed decimal integers; **it is not a general RFC 4180 CSV parser**.

## Experimental interpretation

- Correctness: test equivalence under the benchmark's stated domain. The original agent's universal correctness was not proven by those tests.
- Structural metrics: 78 → 69 source lines across five functions and one nesting decrease; neither is a general performance/quality indicator.
- The histogram and numeric cases bundle multiple design changes; measurements do not isolate every individual effect.
- The event case establishes a *counterexample* to “flat code must be faster” for this compiler/workload, not that nesting is globally faster.
- Microbenchmarks omit real I/O, concurrency, saturation, p95/p99, cross-architecture sampling, and broad input distributions.
- No controlled treatment of coding agents has been run. Do not claim KΛ improves correctness, token cost, developer experience, or generated-code performance until real agent trials exist.

## Change control for future evidence

For each proposed rule, store: **hypothesis → workload/contract → baseline implementation → candidate implementation → correctness tests → raw benchmark settings/samples → observed tradeoff → scope and uncertainty**. Label exploratory post-hoc improvements. Prefer negative controls and counterexamples, not only successful optimizations. Retire advice contradicted by repeated representative results.
