# Dotfiles Packages

This directory contains canonical shared user-state payloads for the dotfiles control plane.

Use `./install --host HOST --user USER --user-only` from the repository root for managed user-state convergence. Ansible roles separately select any system-scoped payloads, such as the SDDM theme. A directory here is not an installable profile.

## Chezmoi Manifest Ownership

`packages/<name>/` is source content. A file becomes managed user state only when an `infra/chezmoi/manifests/*.manifest` entry maps it into the chezmoi source tree.

When adding or changing managed user-state payloads:

1. Put the canonical file under the appropriate `packages/<name>/` tree.
2. Add or update a manifest entry under `infra/chezmoi/manifests/` if the file should be managed by chezmoi.
3. Run `./install --host HOST --user USER --user-only --dry-run` before applying on a real host.

Runtime-generated files, secrets, caches, and local state should stay out of manifests unless an explicit architecture decision says otherwise.

## Host-Specific Configurations

### Professional Audio Interfaces

Audio configurations are **host-specific** and stored in the corresponding host payload tree:

- **Archived `dragon` payload**: Audient iD22 stereo proxy configuration
- **Other hosts**: Use system default audio (no custom config needed)

**Documentation**: See [`../docs/AUDIO_CONFIGURATION.md`](../docs/AUDIO_CONFIGURATION.md)

The dragon configuration creates a virtual stereo sink that routes audio to the Audient iD22's front-left/right channels, perfect for gaming and desktop use while preserving full multi-channel capability for pro audio work.

## Application-Specific Fixes

Some applications require special configuration to work properly on Hyprland/Wayland:

### Zoom

Zoom experiences rendering issues (transparent/blurred windows) on Hyprland due to XWayland compatibility problems. A comprehensive fix is available:

- **Managed defaults**: [`session-zoom.manifest`](../infra/chezmoi/manifests/session-zoom.manifest)
  is selected for Hyprland hosts with `host_zoom_external: true`. The Zoom
  client is supplied externally. Existing personal Zoom preferences are not
  static manifest entries.

The fix forces Zoom to run in X11 mode and applies compositor workarounds.

### Future Fixes

Additional application-specific fixes will be documented here as needed.

## Related Scripts

- `../infra/chezmoi/bin/chezmoi-sync` - permanent manifest-to-chezmoi sync
- `../install` - canonical managed-host entrypoint

## More Information

- [Main dotfiles README](../README.md)
