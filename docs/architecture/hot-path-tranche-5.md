# Hot-Path Batch 5

## Scope

The fifth hot-path playbook selects the following system roles from host
capabilities. NetBird is retired. OpenFortiVPN remains a separately selected
role in `site.yml`, with no active host currently selecting it.

Included roles:

- `tlp`
- `resolved`
- `aio-cooler`

This batch intentionally keeps the boundary narrow:

- `tlp` owns laptop power-policy system state.
- `resolved` owns systemd-resolved configuration and service state.
- `aio-cooler` retains cooler service and resume-hook sources, but selection is
  blocked until a device-specific owner and cooling policy are admitted.

## Ownership

### `tlp`

Owns:

- TLP package selection through the manifest-backed packages role
- host-specific `/etc/tlp.d/*.conf`
- `tlp.service`; verification also checks the vendor sleep/udev hooks
- masking conflicting `systemd-rfkill` units
- disabling conflicting `power-profiles-daemon`

Does not own:

- GPU driver state
- fingerprint PAM state
- user aliases or user power UX files

### `resolved`

Owns:

- host-specific `/etc/systemd/resolved.conf.d/*.conf`
- `systemd-resolved.service`

Payload sources are explicitly declared by inventory in
`resolved_managed_paths`; no host name selects a file. Firedragon declares its
existing role-local DNS source.

Does not own:

- VPN credential files
- user-facing network menus

## No-overlap rule

If a change primarily affects `$HOME`, launcher rendering, Waybar host markers, or Hyprland session files, it belongs to chezmoi.

If a change primarily affects PAM, fprintd, or GPU recovery, it belongs to the batch-4 roles.
