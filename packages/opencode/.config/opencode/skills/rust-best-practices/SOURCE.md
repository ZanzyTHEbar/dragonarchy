# Source and OpenCode adaptation

- Upstream: [BeautifulRust](https://github.com/morganlinton/BeautifulRust), Morgan Linton.
- Exact revision: `2b2d53a66f6f36ab4b8d6a93070183d91e77fad4`.
- Original: `skills/rust-best-practices/SKILL.md` and all five files in its `references/`.
- License: MIT, copyright (c) 2026 Morgan Linton; see the unmodified `LICENSE`.
- Adapted 2026-10-25 for [OpenCode V2 skills](https://opencode.ai/v2/docs/skills).
  Invoke `@rust-best-practices` or `@rust-review`; IDs come from the directory names.

The SKILL.md preserves the Rust guidance while giving project conventions, MSRV,
toolchain, features, scope, and global instructions precedence. Checks follow real
project scripts rather than forced all-features/lint policy. No automatic manifest,
lint-config, dependency, toolchain, or public-contract changes. Testing follows the
local minimal high-signal acceptance/contract policy, not blanket unit tests or matrices.
Review is nonmutating, findings are impact-first, and commands/results must be reported.
The five reference digests are preserved byte-for-byte as upstream source context;
their prescriptive wording is subordinate to the adapted SKILL.md local contract.
No upstream scripts, evals, Claude plugin, or lint configurations are installed.
