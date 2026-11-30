# SDDM theme selection

The managed Ansible SDDM role is the only system publisher. The six bundled
themes are `catppuccin-mocha-sky-sddm`, `chili`, `darkevil`, `flateos`,
`sugar-dark`, and `sugar-light`.

To use a controller choice, explicitly set the non-secret inventory policy
`sddm_controller_selection_required: true` for that host. Without that
opt-in the role uses `sddm_theme` from inventory or its default and does not
read controller selection state. The selector refuses a host without the opt-in.

On the controller, export the same state location for selection **and** every
subsequent convergence, then choose for an explicit inventory file and host:

```sh
export XDG_STATE_HOME="${XDG_STATE_HOME:-$HOME/.local/state}"
export DRAGONARCHY_SDDM_STATE_HOME="$XDG_STATE_HOME"
python3 -B scripts/sddm-selection select --inventory /absolute/path/to/hosts.yml --host firedragon
# Or choose directly:
python3 -B scripts/sddm-selection select --inventory /absolute/path/to/hosts.yml --host firedragon --theme sugar-dark
```

The first command opens a terminal picker. Selection records desired state on
the controller only and does not run provisioning. It resolves the explicit
static YAML/JSON inventory with `ansible-inventory`; inventory and local vars
plugins are controller code and must be trusted. Converge the same
inventory and host through `./install --host ... --user ...` to apply it. An
SDDM restart ends current login sessions. `install --update` does not run the
SDDM role. Neither the installed desktop `dragon-cli` nor desktop theme
switching writes SDDM configuration.

The selection is stored outside the checkout under
`$XDG_STATE_HOME/dragonarchy-sddm-selection`, or under
`$HOME/.local/state/dragonarchy-sddm-selection` when XDG is unset. The second
environment variable is an explicit expected location; a mismatch, missing
declaration, missing selected state, changed controller UID, or changed
inventory identity fails rather than silently using the default theme. A
different location intentionally configured in both environment variables is
not automatically migrated; back up and manage state explicitly. Selection
binds to the real inventory file identity and host and does not edit YAML.
Controller state must not be placed inside a Git repository. Root, inventory
and host owners are built as private, uniquely named candidates and published
only when complete. Interrupted or losing candidates and unreferenced choice
records are preserved, not adopted or removed. A retry creates a new candidate
or choice; reads do not create state and a missing published choice is an
error. A missing current pointer cannot distinguish an interrupted first
selection from later deletion of that pointer; orphan records are never used
to infer a selection. Foreign or incomplete final state is refused.

This relies on a trusted controller UID, cooperating writers, stable
parents and mounts, and filesystem support for durable fsync, hard links to
symlinks and Linux `renameat2(RENAME_NOREPLACE)`. It does not protect against
hostile same-UID or root processes, mount races or storage failure. There is no
protection against bind-mounted aliases of a repository. There is no automatic
migration of earlier state layouts. Orphans consume space and
require explicit evidence-preserving administration.

The `sddm_theme` inventory variable remains supported directly. Resolve a
conflict between that declaration and a controller choice explicitly before
converging; neither silently wins. Disabling the explicit opt-in deliberately
stops consuming controller choices. See the [role contract](../infra/ansible/roles/sddm/README.md)
for check-mode limitations, restart and recovery boundaries, and qualification
gaps. This source is not yet approved for production activation.
