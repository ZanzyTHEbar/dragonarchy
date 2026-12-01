# Source and OpenCode adaptation

- Upstream: [BeautifulRust](https://github.com/morganlinton/BeautifulRust), Morgan Linton.
- Exact revision: `2b2d53a66f6f36ab4b8d6a93070183d91e77fad4`.
- Original: `skills/rust-review/SKILL.md`.
- License: MIT, copyright (c) 2026 Morgan Linton; see the unmodified `LICENSE`.
- Adapted 2026-10-25 for [OpenCode V2 skills](https://opencode.ai/v2/docs/skills).
  Invoke `@rust-review`; for implementation use `@rust-best-practices`.

The review remains nonmutating: no edits, formatter writes, clippy fixes, or commits.
Project conventions, MSRV/toolchain, targets/features, and real check scripts govern
validation. Findings prioritize correctness/security/user impact, cite actual inspected
locations, and propose the smallest fixes. No mandatory lint baseline, feature matrix,
helper unit tests, or test scaffolding. References resolve through the sibling
`../rust-best-practices/references/`; its five digests are preserved upstream context,
subordinate to the adapted skills' local contract. No evals, upstream scripts, Claude
plugin, or lint configurations are installed.
