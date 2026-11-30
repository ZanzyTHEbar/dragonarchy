## Dragon (AMD Workstation Desktop)

This host config targets **Dragon**, an all-AMD desktop with:

- **AIO cooler management** via `liquidctl` + `liquidctl-dragon.service`
- **Dynamic LED** control based on coolant temp via `dynamic_led.service`
- **Host DNS** via Ansible `roles/resolved` role-local payloads
- **Sleep / power button policy** via `hosts/dragon/etc/systemd/*`
- **Audient iD22 PipeWire config** in [`pipewire/`](pipewire/) (archived payload)

### Archive Status

Dragon is not in active inventory and has no supported install route. The
payloads here document the workstation; the retired setup is in Git history.

### Workstation GPU setup

See [AMD_WORKSTATION.md](docs/AMD_WORKSTATION.md) for:

- Vulkan / Mesa verification
- CoreCtrl setup notes
- Optional AMDGPU overdrive notes (opt-in)
