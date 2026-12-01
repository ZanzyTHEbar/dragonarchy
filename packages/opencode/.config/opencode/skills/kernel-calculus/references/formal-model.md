# KΛ v1.1 — Typed compositional model

## Denotational layer

A pure kernel `K : X -> Y` is a typed transformation. For composable kernels with matching types:

`P = λx. (K_n ∘ … ∘ K_1)(x)`.

For effects, `K : X -> E(Y)` requires an explicit effectful composition operation (such as `bind` for `Result`/`Option`, a state transition, or an asynchronous protocol). Simple composition is not valid when side effects, failure, cancellation or ordering are hidden.

The functional law describes **logical** stages, which may be fused in their concrete representation. Compositionality is about contracts, **not** a runtime function call per stage.

## Semantics and feasible set

Let `S` be the required specification and `D` its supported input/state domain. Define:

`F(S,D) = { P | ∀x∈D, Obs(P,x) ≈ Obs(S,x) ∧ Invariants(P,x) }`

`Obs` may include output value, error class/timing, effect trace and ordering, resources, cancellation and concurrency behavior, as required by the interface. `≈` is the **specified** observational equivalence relation; it need not mean byte identity unless specified. When formal verification is absent, tests and reasoning give partial evidence, **not proof**.

A kernel contract can be written as `{Pre_i} K_i {Post_i}` with explicit effect and ownership annotations. A pipeline's intermediate obligations must align. A validator cannot be moved after a side effect if that changes the observable trace.

## Multidimensional domain

For genuine independent axes `V_1, …, V_d`, one may describe `X = V_1 ⊗ … ⊗ V_d`. This is optional mathematical notation; it does not authorize allocating tensor objects or claiming vectorization. Validity ranges, shape, stride, units, ownership and lifetime are **constraints/metadata** unless a given domain truly models them as vector axes.

## Performance and maintainability

For a workload distribution `W`, define a cost vector:

`C_W(P) = [median latency, tail latency, bytes/op, allocs/op, peak live memory, memory traffic, synchronization/contension, complexity, maintenance risk]`

Not every metric is measured on every task; complexity and risk may be ordinal judgments. Choose from the **non-dominated feasible candidates** under relevant measurements and constraints, not a fictional scalar `argmin` with universal weights. If the task supplies priorities, those resolve tradeoffs. Otherwise prefer the simpler feasible implementation unless evidence supports change.

Formally, `P* ∈ ParetoMin{ C_W(P) | P ∈ F(S,D) }` subject to explicit requirements and budgets; this is a **design heuristic**, not an executable optimizer. A design can be Pareto-efficient yet unsuitable due to debugging, portability or domain-evolution risk.

## Constructive principles

1. Establish `D` (including non-happy paths) before specializing to a dense representation.
2. Factor for local proof obligations, not an arbitrary function length.
3. Fuse only across boundaries that preserve `Obs` and improve real cost.
4. Preserve expected branches if removing them has no measured gain.
5. Treat multiple scans, buffers, and allocations as choices to compare, not universal prohibitions.
6. Halt when a correct, comprehensible, scoped implementation satisfies the request.

## Alien observer questions

- What information *must* exist, and which constraints on it are proven?
- Which transformations are semantically necessary, which are accidental?
- Which results or effects are observable to the outside world?
- Where is information copied, revalidated, reallocated or synchronized?
- Is there a **measured** cheaper feasible design, or only a prettier-looking one?
