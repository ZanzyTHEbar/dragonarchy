# Developer VM pinned release tools

This role is for the canonical headless `dev-vm` inventory profile on an
Ubuntu 26.04 x86-64 VM. It installs [OpenCode V2 2.4.1][opencode],
[Workmux 0.1.276][workmux], [Twig 0.6.0][twig] and [Cargo-GC 0.1][cargo-gc].
It does not follow upstream `latest`, run a vendor installer or the
downloaded programs, or start or enable services. It checks that the guest's
native Git is at least 2.40 after native package actions and before
installing the releases.

The role downloads the exact GitHub release assets over HTTPS and verifies
the reviewed SHA-256 pins in `vars/main.yml`. The OpenCode pin matches upstream
`SHA256SUMS` and GitHub release metadata. Upstream attestation metadata was
identified; this role does not verify an attestation cryptographically. The
Workmux pin matches its upstream checksum sidecar and the inspected asset.
No signed or attested Workmux distribution was established; its trust basis
here is the reviewed digest and HTTPS, not a signature or provenance proof.
The OpenCode and Workmux archives each contain one top-level regular x86-64
ELF executable. The Twig pin matches upstream `SHA256SUMS` and GitHub release
metadata; the role extracts only `./git-twig` and checks its executable hash
before publication. The Cargo-GC pin matches upstream `SHA256SUMS` and GitHub
release metadata; the download permits HTTPS redirects only. The role
extracts and verifies just the regular `./cargo-gc` executable. The checksum
pins are not a signature or provenance proof.

Ansible owns the versioned `/opt/dragonarchy-dev-vm-agent-tools-2.4.1-0.1.276`
directory and its `opencode` and `workmux` links under `/usr/local/bin`.
Twig uses a separate `/opt/dragonarchy-dev-vm-twig-0.6.0` directory and
`/usr/local/bin/git-twig`, so adding it doesn't replace the existing set.
Cargo-GC uses `/opt/dragonarchy-dev-vm-cargo-gc-0.1` and `/usr/local/bin/cargo-gc`.
Each release is verified before its link is published. A repeat run verifies
the markers, bytes and links without downloading again. The role refuses
foreign commands, redirected directories, dangling or repointed links, and
unmarked or modified releases. It doesn't switch old links or delete old
versions automatically. Keep other privileged writers quiescent during provisioning.
If an apply is interrupted after publishing the verified release directory,
a repeat can add missing links; investigate any mismatched state. An abrupt
interruption may leave the private staging directory under `/opt` for review.

The role neither changes shell permissions or PATH order nor touches user
tools, OpenCode config, sessions, credentials, Workmux state or OCI state.
Twig is a manual developer tool; Workmux still owns worker worktree
lifecycle. The role installs no Twig hooks, settings or agent skills.
Chezmoi remains responsible for declared static user config. A user-local
installation can still take precedence on PATH. `oc2-worker` and `oc2-mcp`
are not installed; their distribution belongs to their owner.

The canonical package tier calls `preflight` before native package actions
and the main entrypoint after them on both install and update. The main
entrypoint repeats admission before writing. Ansible check mode inspects the
target and does not download, stage or publish anything. This wiring does
not qualify these tools or their integration on a live guest.

[opencode]: https://github.com/anomalyco/opencode/releases/tag/v2.4.1
[workmux]: https://github.com/raine/workmux/releases/tag/v0.1.276
[twig]: https://github.com/leostera/git-twig/releases/tag/v0.6.0
[cargo-gc]: https://github.com/leostera/cargo-gc/releases/tag/v0.1
