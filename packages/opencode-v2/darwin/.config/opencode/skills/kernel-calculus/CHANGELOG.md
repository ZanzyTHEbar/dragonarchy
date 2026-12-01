# Changelog

## v1.1 — evidence-integrated revision (2026-11-22)

### Substantive changes

- Replaced scalarized `argmin` rhetoric with **semantics-constrained Pareto selection**; no universal weight vector or numeric branch/line targets.
- Made **baseline/keep-as-is** an explicit first-class choice, particularly after event-filter flattening regressed in the measured implementation proxy.
- Elevated **proven domain bounds** as prerequisite for arrays/bitsets. Clarified that an unchecked `[16]` histogram is unsafe for arbitrary `uint8` input.
- Made **allocated bytes + allocation count + retained memory + extra-pass cost** explicit, motivated by the CSV scanner's 42% fewer bytes but 2→5 allocations.
- Encoded post-hoc CSV refinement as an **exploratory third arm**; warns that delimiter pre-counting can amplify memory use on malformed/hostile inputs.
- Tightened contract checks for error timing, failure paths, numeric edge cases, aliasing, cancellation, concurrency and state transitions.
- Downgraded branch flattening and SIMD claims from laws to **conditional hypotheses** requiring measurement/codegen evidence.
- Added a workload-sensitive decision matrix, evidentiary provenance ledger, adversarial acceptance probes, and explicit stopping policy.
- Retained explicit opt-in default to avoid global instruction/scope contamination.

### Evidence limits

The source benchmarks compared human-authored implementation pairs, not agents. KΛ's effect on coding-agent outcomes **remains unmeasured**. This release improves instructions based on plausible mechanisms and negative controls; it has **not** passed an independent LLM A/B.
