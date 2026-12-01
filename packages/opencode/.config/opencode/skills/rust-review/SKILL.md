---
name: Rust Review
description: >-
  Review or audit Rust code, crates, .rs files, diffs, or pull requests without edits.
  Prioritize correctness, security, soundness, and user impact before API design and
  idiom; cite actual file locations and the smallest concrete fixes. Pairs with
  rust-best-practices for Rust implementation guidance.
---

# Rust review

Invoke in OpenCode with `@rust-review`; the folder supplies the skill ID.
For implementation use `@rust-best-practices` (`../rust-best-practices/SKILL.md`).
Source, revision, license, and adaptation details: `SOURCE.md`.

Review Rust code against the same rules the `rust-best-practices` skill uses for writing
it, and report what to change. The output is a review, not a rewrite: the reader decides
what to fix. Do not edit source, manifests, lockfiles, lint/formatter config, CI, or
tests, run automatic fixes, or commit/push during review. Only implement fixes when
the user separately asks for that work; this review workflow remains nonmutating.

Project instructions, conventions, MSRV, edition, toolchain, supported targets/features,
and requested scope take precedence over this guide and the upstream reference digests.
Treat reference prescriptions for unit tests, mocks, matrices, config and toolchain
changes as source context, not mandates. Follow the minimal high-signal testing policy
in `../rust-best-practices/SKILL.md` section 11; missing helper unit tests are not findings.

## 1. Decide the scope

- **What to read.** Review exactly what the user pointed at: a file, a module, a crate,
  or a diff. For a diff, review the changed lines and anything they break, not the whole
  file.
- **Library or application.** Check for a `lib.rs`, `pub` items used by other crates, or
  a published `Cargo.toml`. Library code is held to the API-design rules strictly.
  Application code gets the simplicity rules instead: concrete types, `anyhow`-style
  errors, and no speculative generality. Say which you assumed at the top of the report.
- **The edition and MSRV**, from `Cargo.toml`, so you don't recommend features the
  project can't use. Inspect workspace inheritance, `rust-toolchain.toml`/`rust-toolchain`,
  CI and task scripts, existing checks and feature constraints as well.

## 2. Run the tools first, if you can

If a Rust toolchain is available, inspect and use the project's existing nonmutating
check commands with its pinned toolchain and supported targets/features. Run the smallest
relevant checks; do not execute scripts that rewrite files or affect external data.
Where no project commands exist, these are possible starting points, not a required suite:

```bash
cargo fmt --check
cargo clippy --locked
cargo test --locked
```

Never run `cargo fmt` without `--check`, `clippy --fix`, or other automatic edits.
Do not force `--all-features` (features may be mutually exclusive), add pedantic lint
policy, install tools, or change configuration. Cargo checks may create build artifacts
and execute project build scripts/tests: inspect those first, and skip/report checks
that risk source, lockfile or external-data changes. `--locked` prevents incidental
lockfile updates; if it fails, report the limitation rather than editing the lockfile.

Don't paste raw clippy output. Group repeated warnings into one finding, and skip pedantic
lints that don't matter for this code. If the tools aren't available, say so in the report
and review by reading.

## 3. What to look for, in priority order

Prioritize demonstrated correctness, security, soundness, regressions, and user impact
before API design, maintainability, and style. Guideline deviations alone are not bugs.

**Security and user impact**

- Untrusted input reaching unsafe operations, unchecked sizes, injection, traversal,
  auth/permission bypass, secret exposure (including Debug/log output), or resource
  exhaustion. Trace actual callers and trust boundaries before claiming a vulnerability.
- Data loss, persistence/compatibility regressions, cancellation or partial-failure
  hazards, and behavior changes visible to users or downstream callers.

**Correctness and soundness**

- Potential undefined behavior: inspect the invariants of `unsafe` blocks, `transmute` to
  cast enums or extend lifetimes, `unsafe impl Send`/`Sync` used to silence the compiler,
  or a safe function that can cause UB through safe calls (unsound). A missing
  `// SAFETY:` comment is a documentation gap, not by itself proof of UB.
- Panics on reachable paths: `unwrap()`, `expect()`, indexing, `as` casts that wrap, or
  integer overflow, wherever input from outside can reach them.
- Trait contracts: a hand-written `Ord` with a derived `PartialEq`, or `Hash` that
  disagrees with `Eq`. These silently corrupt `BTreeMap`, `HashMap`, `sort`, and `dedup`.
- Lock hazards: a `MutexGuard` held across `.await` or returned to a caller, user
  closures called under a lock, or a poisoned lock recovered with `into_inner`.
- Destructors that panic, block, or can fail.

**Error handling**

- Errors that callers can't use: `()`, `String`, or `Box<dyn Error>` as a library's
  public error type, an error enum without `Display` and `std::error::Error`, or
  `anyhow::Error` in a library's public API.
- Errors that lose information: `map_err(|_| ...)`, no `source()`, or messages without
  the path, line, or value that failed.
- Panics used for expected failures, or `catch_unwind` used as control flow.

**API design** (strict for libraries)

- Parameters: `&String`, `&Vec<T>`, or `&Box<T>` instead of `&str`, `&[T]`, or `&T`; a
  `bool` parameter in a public signature; ownership taken and then cloned, or a borrow
  cloned internally to get ownership.
- Visibility: public fields that should be private, `Rc`, `RefCell`, or `Arc` in public
  signatures, or third-party types leaking into the API.
- Missing standard traits: `Debug` on public types, `Display` on errors, `Default` next to
  a zero-argument `new()`, and `FromStr` instead of an ad-hoc `from_str` method.
- Naming: `get_` prefixes on getters, `as_`/`to_`/`into_` that don't match their cost and
  ownership, and `Manager`/`Service`/`Util` names.
- Evolution: public enums or structs that should be `#[non_exhaustive]`, or traits that
  should be sealed.

**Idiom and clarity**

- Clones that exist only to satisfy the borrow checker.
- Check-then-unwrap (`if x.is_some() { x.unwrap() }`), and `match` where a combinator is
  clearer, or the reverse.
- String building with `+`, hand loops that are clearer as iterators, or iterator chains
  long enough to need a loop.
- `HashMap` iteration order leaking into output or tests.
- `#![deny(warnings)]` in source, `#[allow]` without a reason, and glob imports of
  external crates.

**Documentation and tests**

- Public items without docs, and docs that restate the name.
- Missing `# Errors`, `# Panics`, or `# Safety` sections where they apply.
- Doc examples that use `unwrap()` instead of `?`.
- A real user-visible flow or critical external contract lacking meaningful verification,
  or tests that only restate constants. Do not flag missing helper unit tests, invent a
  test matrix, or require mocks or coverage percentages.

Read `../rust-best-practices/SKILL.md` and, when needed, its sibling reference files:
`../rust-best-practices/references/rust-api-guidelines.md`,
`../rust-best-practices/references/effective-rust.md`,
`../rust-best-practices/references/rust-design-patterns.md`,
`../rust-best-practices/references/microsoft-rust-guidelines.md`, and
`../rust-best-practices/references/google-rust-style-guide.md`.
All paths are relative to this skill directory. Use source rules to explain a
demonstrated problem, not to impose an external style policy over project conventions.

## 4. Write the report

Use this structure:

~~~markdown
# Rust review: <what was reviewed>

<One paragraph: what the code does, library or application, overall verdict, and the
single most important thing to fix.>

## Must fix
### 1. <Short title> (`src/file.rs:42`)
**Rule:** <rule name and source, e.g. "Errors implement std::error::Error (C-GOOD-ERR,
Rust API Guidelines)">
**Problem:** <what is wrong and the concrete consequence, one or two sentences>
**Fix:**
```rust
<the smallest code change that fixes it>
```

## Should fix
### 2. ...

## Consider
### 3. ...

## What's already good
- <2 to 4 specific things the code does well>

## Validation and limitations
- <Exact commands, results, skipped checks, and scope/feature/toolchain limitations.>
~~~

How to sort findings:

- **Must fix** means a demonstrated bug, security issue, soundness hole, harmful reachable
  panic, or concrete API compatibility problem. Explain impact; do not promote style
  preferences or intentional documented invariants into blockers.
- **Should fix** means it works but violates a rule with a real cost, such as worse error
  messages, harder testing, or a confusing API.
- **Consider** means style, naming, and polish.

Rules for each finding:

- **Cite an actual inspected location** as `file:line` (or a short line range) for every
  finding. Anchor cross-cutting issues to a concrete affected call site or declaration;
  never invent paths or line numbers. Cite the applicable rule with its source:
  an API Guidelines code such as `C-GETTER`, an Effective Rust item number, a Microsoft
  guideline code such as `M-PANIC-ON-BUG`, a clippy lint name, or "Google Rust Style
  Guide". A reader should be able to look the rule up.
- **Show the smallest fix**, with a short code snippet when useful. Do not apply it or
  rewrite whole functions. Call out compatibility implications of signature changes.
- **Group repeats.** One finding for "eight `unwrap()` calls on parse results", listing
  the lines, rather than eight findings.
- **Respect intent.** If something looks deliberate, such as a documented quirk or a
  comment explaining it, mention it under Consider with the trade-off. Don't mark it
  Must fix.
- **Keep it proportionate.** No minimum finding count. Say when no actionable findings
  were found, retain meaningful limitations, and do not hide bugs among style nits.
- **"What's already good" is required.** It tells the author what to keep and makes the
  rest credible.

## 5. Optional lint-policy advice

Only if relevant to an actual finding and compatible with the project's MSRV and policy,
mention a narrow existing lint that could detect it. Upstream optional examples live at
https://github.com/morganlinton/BeautifulRust/tree/2b2d53a66f6f36ab4b8d6a93070183d91e77fad4/lints;
they are not bundled here. Do not require a new `[lints]` table, automatically copy a
baseline, or modify Cargo.toml or clippy configuration.
