# Application payloads

This directory retains earlier application-specific payloads. It is not an
installable package for managed hosts. For managed Zoom defaults, declare
`host_zoom_external: true` on an inventory-selected Hyprland host and use
`./install --host HOST --user USER`. Zoom itself is supplied externally.

The active [Zoom manifest](../../infra/chezmoi/manifests/session-zoom.manifest)
selects the initializer and defaults from `packages/theme-runtime/`. Personal
Zoom preferences and the initialized launcher remain outside static ownership.
