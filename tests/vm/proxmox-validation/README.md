# Proxmox Validation Templates

Use the [Packer templates](../../../infra/packer/README.md) and
[disposable validation workflow](../../../docs/runbooks/proxmox-validation-template-workflow.md)
to test the managed installer on an authorized guest. Debian and Arch guests
can exercise clean-home installation without Stow, repeat convergence and
interrupted managed source recovery. The graphical Arch lane can also exercise
a tty-backed Hyprland session. These are validation scenarios, not completed
runs or native acceptance.

`firedragon-suspend-verify.sh` retains older hardware checks, including
hibernation assumptions that do not match the current
[FireDragon power policy](../../../docs/architecture/firedragon-power-policy.md).
It is not a current guest or incumbent acceptance gate.
