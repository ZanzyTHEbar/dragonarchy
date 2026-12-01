# Worked Go decisions (with runnable examples)

The package's `examples/go/` contains `kernel.go`, `kernel_test.go`, and `go.mod`. Run `cd examples/go && go test ./...` to check the examples. These are **contract examples**, not speed benchmarks.

## 1. Bounded histogram, only with a bounded contract

`Histogram16([]uint8)` accepts arbitrary bytes at its API boundary but only **counts** values `[0,15]`. On an invalid value it returns an error and zeroed counts, never panics or silently discards the value. This adds a validation branch per element; correctness is more important than reproducing the original benchmark's unchecked index loop. A separate internal unchecked variant is acceptable only if its caller proves or validates the domain.

## 2. Keep good branches

The previous A/B's event-filter comparison was already a single pass and zero allocation in both versions; its nested form was measurably faster on the test data. Prefer readable conditional structure over forced guards; predicate order, short-circuit cost and branch predictability matter. A `switch` can be an excellent kernel dispatcher. Branchless code is not synonymous with faster or clearer code.

## 3. A second pass can be the *correct* choice

`Calibrate` rejects nonfinite bounds, parameters, inputs and intermediate results, then allocates a fresh result and clamps in a second pass. It returns `nil,error` for invalid input and does not mutate caller memory. Its allocation happens **after** validating the entire input, which avoids preallocating a potentially huge result on invalid data. The second read pass is a deliberate tradeoff; a single-pass allocation may be faster for overwhelmingly valid input. Test both on representative workloads before claiming superiority.

The example does not support concurrent mutation of the input while processing. Float rounding/reassociation and handling of signed zero follow Go's expression semantics; a change to evaluation order would require verifying the application contract.

## 4. Parser allocation tradeoff

For comma-delimited signed decimal integers (not full RFC 4180 CSV), the previous proxy benchmark measured:

- `strings.Split` + `strconv.ParseInt`: straightforward behavior, 2 allocs/op on the test input.
- A single-pass separator scanner with growing output: 42% fewer bytes but **5 allocs/op** on the test input.
- An exploratory delimiter pre-count + exact-capacity scanner: **1 alloc/op** on that input, but an extra scan and potential memory amplification on high-delimiter malformed input.

Never promise the third approach is globally best. Preserve integer-overflow and error behavior, compare both allocations and bytes, and account for early failure, streaming and hostile input sizes.
