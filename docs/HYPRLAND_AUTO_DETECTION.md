# Hyprland Host Declaration

Declare `host_desktop_stack: hyprland` for a desktop host in Ansible inventory.
The [host model](architecture/host-model.md) defines platform, target and
capability declarations. Marker files and host-directory names do not select
Hyprland.

Ansible resolves inventory-selected package and system roles; the chezmoi
selector includes the corresponding [desktop manifests](../infra/chezmoi/README.md#manifest-model).
Waybar and SwayNC are not fallback owners. Selected packages and manifest
coverage do not establish native session readiness.

From the repository root, substitute the declared inventory host and user:

```bash
ansible-inventory -i infra/ansible/inventory/hosts.yml --host HOST
./infra/validate-parity.sh --host HOST
./install --host HOST --user USER --dry-run
```

For an authorized clean managed target, run `./install --host HOST --user USER`.
See the [lifecycle qualification boundary](architecture/managed-lifecycle.md#qualification-and-operating-boundary)
for the remaining managed acceptance requirements.
