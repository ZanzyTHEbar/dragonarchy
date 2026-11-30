# Retained printing, Bluetooth and Docker system owners

`playbooks/site.yml` runs this role after canonical package convergence and before
the edge roles. Tranche 1 and `packages/tasks/{install,upgrade}.yml` import
**preflight only** before base provisioning, native installation and package
updates, because native maintainers can activate services during those
transactions. Update does not enroll missing Docker packages or enable units.
This is not an independent installer or an approval to apply.

## Selection and ownership

| Selection | Provider in selected canonical plan | Activation owner |
| --- | --- | --- |
| `cups` in resolved native plan | Arch `cups`, `cups-filters`, `cups-pdf`; Debian/Ubuntu `cups`, explicit `cups-daemon`, `cups-filters`, `printer-driver-cups-pdf` | `cups.service` enabled/started; vendor `Requires=cups.socket`, `Install.Also=cups.socket cups.path` owns the trigger family, not independent competing daemon/socket policies |
| `bluetooth` in `host_capabilities` | `bluez` must already be selected | `bluetooth.service` enabled/started; vendor D-Bus alias/condition retained |
| `docker` in `host_capabilities` on a supported native systemd target | Capability-derived `native_docker`: Arch `docker`, `docker-compose`, `docker-buildx`; Debian-family `docker.io`, `docker-compose`, `docker-buildx` | `docker.socket` enabled; `docker.service` enabled/started, its native `Requires=docker.socket` starts the Unix socket; native containerd dependency retained |

Both active desktops select `hyprland_session`, now with the retained printing
providers previously present only in unselected legacy `hyprland_base`. BlueZ was
already selected for Elephant/audio; package presence alone does **not** declare
Bluetooth hardware. `firedragon` explicitly declares Bluetooth from its retained
AX210 recovery/udev payload. `ubuntu-mobile-dev` has no declared adapter and gains
no Bluetooth activation capability. `microdragon` selects only `core_cli` and
has no desktop unit inspection or activation. `dev-vm` opts in to Docker only;
no CUPS or Bluetooth units are selected there. No hostname dispatch exists in
the role. The ASUS role no longer independently enables Bluetooth;
its hardware recovery hook remains untouched (not certified cut over).

Preflight checks the complete selected unit family before explicit activation:
vendor `/usr/lib/systemd/system` or `/lib/systemd/system` fragments only, no
drop-ins, masks or linked/alias owners. Missing units are allowed **only** before
package convergence; the activation pass requires all selected units. Failed
metadata queries fail closed. This trusts distro-owned vendor files; it does not
cryptographically attest them or discover arbitrary hand-started daemons. Native
qualification must establish quiescence and rule out other incumbent processes.
No unknown owner is removed, masked, stopped, adopted or silently repaired.

CUPS configuration and queues are never written or queried through CUPS tools.
Existing regular-file `cupsd.conf` is read only: indirect/non-regular config,
nonlocal/unknown `Listen`/`SSLListen`, `Port`,
`SSLPort` or `Include` refuse before related package/service changes. Only native
Unix sockets and localhost:631 forms are admitted; custom even-local ports or
indirect profiles require separate disposition, not guessed parsing/adoption.
No `cupsctl`, remote administration, new network listener, sharing setting,
queue creation or printer discovery is selected. Existing printer files, queue
definitions and Bluetooth pairing/history remain personal/native state. No
adapter creation, radio unblock, pairing or hardware-readiness claim is made.

Native apt/dpkg, pacman hooks and dependencies can enable/start CUPS/BlueZ (and
other services) **before** this role's explicit start. Debian's CUPS maintainer
script initializes absent `cupsd.conf`, manages printcap and may adjust printer
file ownership/mode; generated debhelper scripts own native service activation.
Package-plan checks and role ordering cannot suppress those effects or imply
approval for installation. They are part of separately authorized native
qualification. No policy-rc.d shim, preset override or personal-state rewrite is
introduced here. A host without the Bluetooth capability can still have BlueZ
package-maintainer/D-Bus behavior: the gate governs our explicit activation, not
an invented guarantee that the package can never activate.

## Docker: approved native defaults

Owner disposition (2026-11-10): use normal rootful native Docker defaults for the
retained development outcome. Docker is an explicit `host_capabilities`
opt-in; `dev-vm` is the only enrolled host. Supported targets are Hyprland
desktops/laptops on Arch, Debian 13+ or Ubuntu 26.04+, and headless Ubuntu 26.04
servers over SSH. All require systemd; container profiles, containers and
chroots are refused before Docker package or service actions. Neither
`hyprland_session`, `hyprland_base` nor `dev` selects Docker. The package role rejects direct
`native_docker` selection, Docker providers outside that group, and any
selected group that does not supply exactly the native engine, Compose and
buildx together. The package gate runs before base provisioning and package
upgrades; the service role rechecks the plan before activation.

Arch uses repository `docker`, `docker-compose`, `docker-buildx`.
Debian 13 uses `docker.io`, `docker-compose` (v2), `docker-buildx`; Ubuntu 26.04
uses the same selected names, with the official virtual `docker-compose` provided
by `docker-compose-v2`. No legacy Compose v1 fallback, external Docker repository,
AUR/script installer or version pin is introduced. Native repository updates own
package versions. Later releases still need qualification; package availability
is the native solver's responsibility, not a readiness claim.

Removing the capability opts out of managed Docker package selection and
explicit activation. It does not stop or disable units, uninstall packages, or
remove configuration and data. An already-installed engine may remain enabled
and running, and normal system-wide package upgrades may still update it and
run native maintainer hooks.

Ansible owns enable/start through the vendor units, not a generated daemon unit.
`docker.service` uses `-H fd://` and requires `docker.socket`, listening at
`/run/docker.sock` (`/var/run/docker.sock` on the usual `/var/run` link). The socket
is enabled and the service enabled/started; its dependency starts the socket.
No TCP API is enabled. The existing vendor-fragment/no-drop-in/mask checks also
cover Docker's service/socket and its containerd dependency. Native package
maintainers can activate these before explicit role start; preflight therefore
runs before package actions and again after convergence. It does not suppress
maintainer behavior, restart a running daemon or reconcile existing containers.

**Networking is the approved Docker default**, including the default bridge,
NAT/masquerading, forwarding and Docker-managed firewall chains. No custom
firewall framework, `ufw-docker`, sysctl tuning or iptables override is installed.
Base UFW defaults off. If enabled, its normal incoming policy does **not** protect
Docker-published ports: Docker forwarding/NAT can bypass UFW INPUT/OUTPUT rules.
Publishing without an address normally binds on all host addresses; bind an
application's published port explicitly to loopback when local-only access is
wanted. A Unix-only *daemon API* says nothing about container published-port
exposure. No blanket container port restriction or host firewall guarantee is
claimed. There is no further normal-network-policy approval gate.

Use `sudo docker ...`, `sudo docker compose ...` and `sudo docker buildx ...` for
local administration. No user is added to `docker`: access to its rootful socket
is root-equivalent. Native packages may create the system group/socket; existing
memberships are neither granted nor revoked. No rootless migration or user CLI
context/config writer is introduced.

Installed native Docker packages are accepted, not refused for lacking an
enrollment marker. Conflicting engine/CLI/runtime packages (including Docker CE
and its plugins, `containerd.io`, `podman-docker`, `moby-engine`, `moby-cli`), custom
unit owners and custom daemon configuration require actual cutover before
convergence. `/etc/docker` must be a real directory if present; `daemon.json`
must be absent or a regular file containing only an empty JSON object. A custom
profile, even benign tuning, is preserved and explicitly refused, not silently
adopted or overwritten. The role never writes daemon.json, prunes images/volumes,
changes storage drivers/data roots, migrates networks, uninstalls other engines
or stops unknown owners. Native defaults reuse existing engine data; starting
can restore containers with restart policies and native updates may restart the
engine. Preserve data/config and qualify recovery before actual cutover. Vendor
unit paths are trusted, not authenticated; hand-started daemons and changes racing
inspection are not ruled out by these source-only checks.

## Source evidence and qualification

Official source/file metadata inspected (2026-11-10):

- [Arch cups file list](https://archlinux.org/packages/extra/x86_64/cups/files/),
  [Arch bluez file list](https://archlinux.org/packages/extra/x86_64/bluez/files/).
- [Ubuntu 26.04 cups-daemon files](https://packages.ubuntu.com/resolute/amd64/cups-daemon/filelist),
  [bluez files](https://packages.ubuntu.com/resolute/amd64/bluez/filelist).
- [Debian official CUPS source packaging](https://deb.debian.org/debian/pool/main/c/cups/cups_2.4.10-3+deb13u2.debian.tar.xz):
  `debian/cups-daemon.install`, `debian/cups-daemon.postinst`.
- [Debian official BlueZ source packaging](https://deb.debian.org/debian/pool/main/b/bluez/bluez_5.82-1.1.debian.tar.xz):
  `debian/bluez.install` explicitly installs `bluetooth.service`.
- Upstream CUPS 2.4.14
  [service](https://raw.githubusercontent.com/OpenPrinting/cups/v2.4.14/scheduler/cups.service.in),
  [socket](https://raw.githubusercontent.com/OpenPrinting/cups/v2.4.14/scheduler/cups.socket.in),
  [path](https://raw.githubusercontent.com/OpenPrinting/cups/v2.4.14/scheduler/cups.path.in);
  [BlueZ 5.85 service](https://raw.githubusercontent.com/bluez/bluez/5.85/src/bluetooth.service.in).
- [Docker firewall/UFW behavior](https://docs.docker.com/engine/network/packet-filtering-firewalls/),
  upstream [service](https://raw.githubusercontent.com/moby/moby/master/contrib/init/systemd/docker.service)
  and [socket](https://raw.githubusercontent.com/moby/moby/master/contrib/init/systemd/docker.socket).
- [Arch Docker unit files](https://archlinux.org/packages/extra/x86_64/docker/files/),
  [Compose](https://archlinux.org/packages/extra/x86_64/docker-compose/) and
  [buildx](https://archlinux.org/packages/extra/x86_64/docker-buildx/).
- [Ubuntu 26.04 engine](https://packages.ubuntu.com/resolute/docker.io),
  [engine unit files](https://packages.ubuntu.com/resolute/amd64/docker.io/filelist)
  and [Compose virtual provider](https://packages.ubuntu.com/resolute/docker-compose).
  Engine metadata names `docker-buildx` and `docker-compose-v2` explicitly.
- [Debian 13 archive package metadata](https://deb.debian.org/debian/dists/trixie/main/binary-amd64/Packages.xz):
  `docker.io` 26.1.5+dfsg1-9+deb13u1, `docker-compose` 2.26.1-4 and
  `docker-buildx` 0.13.1+ds1-3. These are observed metadata, not pins.
- Official packaging unit inputs: [Debian](https://deb.debian.org/debian/pool/main/d/docker.io/docker.io_26.1.5+dfsg1-9+deb13u1.debian.tar.xz)
  links the engine's upstream service/socket; [Ubuntu](https://archive.ubuntu.com/ubuntu/pool/universe/d/docker.io-app/docker.io-app_29.1.3-0ubuntu4.1.debian.tar.xz)
  supplies `debian/docker.io.docker.{service,socket}` with `-H fd://`,
  `Requires=docker.socket`, `Wants=containerd.service` and `/run/docker.sock`.

These verify names and trigger semantics, not target package availability or
hardware/readiness. No native operation ran. Separate approval is still required
for installation, unknown-owner inspection/cutover/recovery, printing and adapter
acceptance, repeat convergence and final all-host qualification. Preserve current
configs/state and record incumbent unit/config ownership before any approved
cutover; do not use this role as rollback or disable an unknown owner. Existing
iwd/NetworkManager and TLP/PPD selection/activation gaps are outside this pass;
their roles are unchanged. Legacy installer deletion and full row9 closure remain
blocked, not certified by a compatibility refusal.
