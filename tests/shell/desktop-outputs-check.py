"""Offline checks for the installed compositor output boundary."""
import fcntl
import hashlib
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import runpy
import select
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / "packages/hyprland/.local/bin"


def load(name):
    loader = importlib.machinery.SourceFileLoader(name, str(BIN / name))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(module)
    return module


outputs = load("dragon-session-outputs")
desktop = load("dragon-desktop-session")

COMPOSITOR = """
from contextlib import ExitStack
import socket, sys
with ExitStack() as stack:
    for path in sys.argv[1:]:
        server = stack.enter_context(socket.socket(socket.AF_UNIX))
        server.bind(path)
        server.listen(256)
    print('ready', flush=True)
    sys.stdin.read()
"""

FIXTURE_PYTHON = r"""
import os, socket, subprocess, sys
from pathlib import Path

class FixtureSocket(socket.socket):
    def fixture_address(self, address):
        if address == f"\0dragon-session-outputs-v1-{os.getuid()}":
            return "\0" + os.environ["FIXTURE_ADDRESS"] + "-owner"
        if address == f"\0dragon-output-wob-lease-v1-{os.getuid()}":
            return "\0" + os.environ["FIXTURE_ADDRESS"] + "-wob"
        return address

    def bind(self, address):
        return super().bind(self.fixture_address(address))

    def connect(self, address):
        return super().connect(self.fixture_address(address))

socket.socket = FixtureSocket
read_bytes = Path.read_bytes
def fixture_read(path):
    if str(path) == "/etc/dragonarchy/thermal-control.json":
        return b'{"battery": {"enabled": false}}'
    return read_bytes(path)
Path.read_bytes = fixture_read

iterdir = Path.iterdir
def fixture_iterdir(path):
    if path == Path("/proc"):
        return iter(())  # No incumbent workspace executable in this fixture.
    return iterdir(path)
Path.iterdir = fixture_iterdir

isfile, lexists, access = os.path.isfile, os.path.lexists, os.access
providers = ("/usr/local/bin/clipse", "/usr/bin/wl-paste", "/usr/bin/wl-clip-persist")
applets = ("/usr/bin/fcitx5", "/usr/bin/swayosd-server", "/usr/bin/nm-applet", "/usr/bin/udiskie")
providers += applets
polkit = "/usr/libexec/polkit-mate-authentication-agent-1"
orbit = "/usr/local/bin/pleamar"
is_file = Path.is_file
Path.is_file = lambda path: str(path) in (polkit, orbit) or is_file(path)
def fixture_isfile(path):
    if str(path) == "/usr/bin/nm-applet" and (Path(os.environ["FIXTURE_DIR"]) / "failure").read_text() == "missing-nm":
        return False
    return str(path) in providers or isfile(path)
os.path.isfile = fixture_isfile
os.path.lexists = lambda path: (str(path) in providers if str(path).endswith("/wl-clip-persist")
                               else lexists(path))
os.access = lambda path, mode: str(path) in (*providers, polkit, orbit) or access(path, mode)

execv = os.execv
def fixture_execv(path, argv):
    if path == orbit:
        import json
        assert os.environ["PLEAMAR_NO_RELAUNCH"] == "1"
        assert "WAYLAND_SOCKET" not in os.environ
        with (Path(os.environ["FIXTURE_DIR"]) / "calls").open("a") as log:
            print(json.dumps(["orbit-provider", *argv, os.environ["PLEAMAR_SOCKETS"]]), file=log)
        raise SystemExit(0)
    if path in applets:
        import json
        with (Path(os.environ["FIXTURE_DIR"]) / "calls").open("a") as log:
            print(json.dumps(["provider", *argv]), file=log)
        raise SystemExit(0)
    return execv(path, argv)
os.execv = fixture_execv
if sys.argv[1:2] == ["applet-run"]:
    (Path(os.environ["FIXTURE_DIR"]) / (sys.argv[3] + ".pid")).write_text(str(os.getpid()))
if sys.argv[1:2] == ["orbit-run"]:
    (Path(os.environ["FIXTURE_DIR"]) / (sys.argv[2] + ".pid")).write_text(str(os.getpid()))

class FixturePopen(subprocess.Popen):
    def __init__(self, args, **kwargs):
        if args == ["/usr/bin/wob"]:
            args = [sys.executable, "-c", '''
import os, sys
from pathlib import Path
fixture = Path(os.environ["FIXTURE_DIR"])
assert "WAYLAND_SOCKET" not in os.environ
with (fixture / "wob-values").open("a", buffering=1) as log:
    (fixture / "wob-pid").write_text(str(os.getpid()))
    config = Path(os.environ["XDG_CONFIG_HOME"]) / "wob/wob.ini"
    (fixture / "wob-config").write_text(config.read_text())
    for line in sys.stdin:
        log.write(line)
        if (fixture / "wob-exit-after-value").exists():
            (fixture / "wob-exit-after-value").unlink()
            break
''']
        super().__init__(args, **kwargs)
subprocess.Popen = FixturePopen
"""

MOCK_COMMAND = r"""
import json, os, signal, socket, subprocess, sys
from pathlib import Path

fixture = Path(os.environ["FIXTURE_DIR"])
name = Path(sys.argv[0]).name
args = sys.argv[1:]
with (fixture / "calls").open("a") as log:
    print(json.dumps([name, *args]), file=log)
phase = args[1] if name == "systemctl" else name
failure = (fixture / "failure").read_text()
if failure == phase:
    sys.exit(1)
if failure == f"interrupted:{phase}":
    os.kill(os.getpid(), signal.SIGKILL)
if name == "systemd-run" and args[-3] == "serve":
    address = os.environ["FIXTURE_ADDRESS"] + "-notify"
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as ready, \
         (fixture / "anchor-log").open("a") as log:
        ready.bind("\0" + address)
        ready.settimeout(4)
        anchor = subprocess.Popen(args[args.index("--") + 1:], stdout=log, stderr=log,
                                  env={**os.environ, "NOTIFY_SOCKET": "@" + address,
                                       "INVOCATION_ID": "a" * 32})
        (fixture / "anchor-pid").write_text(str(anchor.pid))
        assert ready.recv(32) == b"READY=1"
    if failure == "lost-claim-reply":
        sys.exit(1)
elif name == "systemd-run" and args[-3] == "clipboard-run":
    unit = args[-2]
    anchor = next(arg.removeprefix("--property=BindsTo=") for arg in args
                  if arg.startswith("--property=BindsTo="))
    worker_code = '''
import socket, sys
from pathlib import Path
unit = Path(sys.argv[1])
with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as gate:
    try:
        gate.connect(chr(0) + unit.name.removesuffix(".service"))
        decision = gate.recv(16)
    except OSError:
        decision = b""
staging = unit.with_suffix(".decision-new")
staging.write_bytes(decision)
staging.replace(unit.parent / (unit.name + ".decision"))
'''
    with (fixture / "anchor-log").open("a") as log:
        worker = subprocess.Popen([sys.executable, "-c", worker_code, fixture / unit],
                                  stdout=log, stderr=log)
    (fixture / unit).write_text(json.dumps([worker.pid, anchor]))
    if failure == "lost-clipboard-reply":
        sys.exit(1)
elif name == "systemd-run" and args[-4] == "applet-run":
    role, unit = args[-3:-1]
    anchor = next(arg.removeprefix("--property=BindsTo=") for arg in args
                  if arg.startswith("--property=BindsTo="))
    (fixture / unit).write_text(anchor)
    if role == "swayosd" and failure == "lost-applet-reply":
        sys.exit(1)
elif name == "systemd-run" and args[-3] == "orbit-run":
    unit = args[-2]
    anchor = next(arg.removeprefix("--property=BindsTo=") for arg in args
                  if arg.startswith("--property=BindsTo="))
    (fixture / unit).write_text(anchor)
    (Path(os.environ["XDG_RUNTIME_DIR"]) / unit.removesuffix(".service")).mkdir(mode=0o700)
    if failure == "lost-orbit-reply":
        sys.exit(1)
elif name == "systemd-run" and (
        args[-2:] in (["run", "monitors"], ["run", "workspace"])
        or args[-3:-1] == ["run", "idle"]
        or (args[-4] == "polkit-run" and args[-3].startswith("dragon-output-polkit-"))):
    pass  # Record the submission; never run these workers in the fixture.
elif name == "hyprctl":
    assert args == ["version", "-j"]
    print('{"version":"0.57.2"}')
elif name == "busctl":
    assert args[:6] == ["--user", "call", "org.freedesktop.DBus", "/org/freedesktop/DBus",
                        "org.freedesktop.DBus", "NameHasOwner"]
    print("b true" if args[-1] == "org.fcitx.Fcitx5" and failure == "fcitx-bus" else "b false")
elif name == "systemctl" and phase == "list-unit-files":
    if "dragon-udiskie.service" in args and failure == "unloaded-fixed-applet":
        print("dragon-udiskie.service disabled")
    if "dragon-wob.service" in args and failure == "unloaded-fixed-wob":
        print("dragon-wob.service disabled")
elif name == "systemctl" and phase == "list-units":
    if any(arg.startswith(("dragon-output-applet-", "dragon-output-orbit-")) for arg in args):
        from fnmatch import fnmatch
        for entry in fixture.glob("dragon-output-*.service"):
            if any(fnmatch(entry.name, pattern) for pattern in args):
                print(f"{entry.name} loaded active running")
elif name == "systemctl" and args[:3] == ["--user", "show", "--all"]:
    unit = args[-1]
    states = dict(Id=unit, LoadState="loaded", ActiveState="inactive", UnitFileState="static",
                  Job="0", Transient="no", FragmentPath=f"/usr/lib/systemd/user/{unit}",
                  SourcePath="", DropInPaths="", NeedDaemonReload="no", Following="",
                  OnSuccess="", OnFailure="", Wants="", Requires="", BindsTo="", Upholds="",
                  Requisite="", Conflicts="", ConflictedBy="", RequiredBy="", RequisiteOf="",
                  BoundBy="", ConsistsOf="", PropagatesStopTo="")
    if unit == "gnome-keyring-daemon.socket":
        states.update(Listen=f"{os.environ['XDG_RUNTIME_DIR']}/keyring/control (Stream)",
                      Accept="no", Triggers="gnome-keyring-daemon.service", Conflicts="shutdown.target")
    elif unit == "gnome-keyring-daemon.service":
        states.update(Requires="gnome-keyring-daemon.socket", Conflicts="shutdown.target")
    else:
        assert unit == "shutdown.target", args
    assert args[3:] == [*(f"--property={key}" for key in states), "--", unit], args
    print("".join(f"{key}={value}\n" for key, value in states.items()), end="")
elif name == "systemctl" and phase == "show":
    if args[2] == "hypridle.service" and failure == "legacy-idle":
        print("LoadState=loaded\nActiveState=active\nUnitFileState=static")
        sys.exit(0)
    if args[2].startswith("dragon-output-idle-") and (fixture / "idle-state").exists():
        token = json.loads((fixture / "calls").read_text().splitlines()[0])[-2]
        state = (fixture / "idle-state").read_text()
        print(f"LoadState=loaded\nActiveState={state}\nSubState=running\nTransient=yes\n"
              f"BindsTo=dragon-output-owner-{token}.service")
        sys.exit(0)
    if (args[2] in ("clipse-text.service", "clipse-image.service", "wl-clip-persist.service")
            or args[2].startswith("dragon-output-clipboard-")):
        unit = args[2]
        states = dict(Id=unit, LoadState="not-found", ActiveState="inactive", UnitFileState="",
                      SubState="dead", MainPID="0", ControlGroup="", BindsTo="", Transient="no",
                      NeedDaemonReload="no", Job="", DropInPaths="", WantedBy="", RequiredBy="",
                      BoundBy="", UpheldBy="", TriggeredBy="")
        if unit == "clipse-text.service" and failure == "fixed-clipboard":
            states.update(LoadState="loaded", UnitFileState="enabled")
        if unit.startswith("dragon-output-clipboard-") and (fixture / unit).exists():
            pid, anchor = json.loads((fixture / unit).read_text())
            states.update(LoadState="loaded", ActiveState="activating", SubState="start",
                          Job="42", MainPID=pid, Transient="yes", BindsTo=anchor,
                          ControlGroup="/fixture", UnitFileState="transient")
            if (fixture / (unit + ".decision")).exists():
                decision = (fixture / (unit + ".decision")).read_bytes()
                if decision == b"start":
                    states.update(ActiveState="active", SubState="running", Job="")
            if failure == "foreign-clipboard":
                states["BindsTo"] = "foreign.service"
        print("".join(f"{key}={value}\n" for key, value in states.items()), end="")
        sys.exit(0)
    if (args[2] in ("dragon-fcitx5.service", "dragon-swayosd.service",
                    "dragon-network-applet.service", "dragon-udiskie.service", "dragon-wob.service",
                    "polkit-agent.service", "dragon-quiet-orbit.service")
            or args[2].startswith(("dragon-output-applet-", "dragon-output-orbit-"))):
        unit = args[2]
        states = dict(Id=unit, LoadState="not-found", ActiveState="inactive", UnitFileState="",
                      SubState="dead", MainPID="0", ControlGroup="", BindsTo="", Transient="no",
                      NeedDaemonReload="no", Job="", FragmentPath="", DropInPaths="", WantedBy="",
                      RequiredBy="", BoundBy="", UpheldBy="", TriggeredBy="")
        if unit == "dragon-swayosd.service" and failure in (
                "fixed-applet-static", "fixed-applet-queued", "fixed-applet-active"):
            states.update(LoadState="loaded", UnitFileState="static", FragmentPath="/fixture/fixed")
            if failure == "fixed-applet-queued":
                states.update(Job="42")
            if failure == "fixed-applet-active":
                states.update(ActiveState="active", MainPID="42", ControlGroup="/fixture")
            if failure == "fixed-applet-static":
                states.update(UnitFileState="disabled")
        if unit == "dragon-wob.service" and failure == "active-fixed-wob":
            states.update(LoadState="loaded", ActiveState="active", UnitFileState="static",
                          FragmentPath="/fixture/fixed", MainPID="42", ControlGroup="/fixture")
        if unit == "dragon-quiet-orbit.service" and failure == "active-fixed-orbit":
            states.update(LoadState="loaded", ActiveState="active", UnitFileState="static",
                          FragmentPath="/fixture/fixed", MainPID="42", ControlGroup="/fixture")
        if unit.startswith(("dragon-output-applet-", "dragon-output-orbit-")) and (fixture / unit).exists():
            anchor = (fixture / unit).read_text()
            pid = (fixture / (unit + ".pid"))
            if failure == "foreign-applet" and unit.startswith("dragon-output-applet-swayosd-"):
                anchor = "foreign.service"
            states.update(LoadState="loaded", ActiveState="active", SubState="running",
                          MainPID=pid.read_text() if pid.exists() else "42",
                          Transient="yes", BindsTo=anchor, ControlGroup="/fixture", UnitFileState="transient")
            if unit.startswith("dragon-output-orbit-"):
                if failure == "foreign-orbit":
                    states["BindsTo"] = "foreign.service"
                elif failure == "inactive-orbit":
                    states.update(ActiveState="inactive", SubState="dead", MainPID="0", ControlGroup="")
        asked = next(arg.removeprefix("--property=") for arg in args if arg.startswith("--property="))
        print("".join(f"{key}={states[key]}\n" for key in asked.split(",")), end="")
        sys.exit(4 if states["LoadState"] == "not-found" else 0)
    if args[2] in ("dynamic-monitors.service", "workspace-indicator.service", "hypridle.service",
                   "walker.service", "elephant.service") or args[2].startswith("dragon-output-idle-"):
        print("LoadState=not-found\nActiveState=inactive")
        sys.exit(4)
    sys.exit(f"unexpected manager query: {args}")
elif name == "systemctl" and phase == "stop" and args[2].startswith("dragon-output-clipboard-"):
    if failure == "lost-clipboard-stop":
        sys.exit(1)
    (fixture / args[2]).unlink()
elif name == "systemctl" and phase == "try-restart" and args[2].startswith("dragon-output-orbit-"):
    assert (fixture / args[2]).is_file()
    if failure == "lost-orbit-restart":
        sys.exit(1)
elif name == "systemctl" and args[:3] == ["--user", "--no-block", "stop"]:
    (fixture / args[3]).unlink()
elif name == "systemctl" and phase == "stop" and len(args) == 3 and args[2].startswith(
        ("dragon-output-idle-", "dragon-output-monitors-", "dragon-output-workspace-")):
    pass
elif name == "systemctl" and (
        args in (["--user", "daemon-reload"],
                 ["--user", "--job-mode=fail", "start", "--", "gnome-keyring-daemon.socket"])
        or args in (["--user", "start", unit] for unit in ("dragon-hokum.service", "elephant.service", "walker.service"))
        or (args[:2] == ["--user", "import-environment"]
            and all(arg in os.environ and arg != "SSH_AUTH_SOCK" for arg in args[2:]))):
    pass
elif (name == "dbus-update-activation-environment" and all(arg in os.environ and arg != "SSH_AUTH_SOCK" for arg in args)
      or name in ("theme-bootstrap", "dragon-audio-session") and not args
      or name == "theme-bg-apply" and args == ["--startup"]
      or name == "notify-send" and args[:1] == ["--app-name=Idle"]):
    pass
elif name == "pactl" and args == ["get-sink-volume", "@DEFAULT_SINK@"]:
    print("Volume: front-left: 5000 / 38% / -10 dB, front-right: 6000 / 64% / -8 dB")
elif name == "pactl" and args == ["get-sink-mute", "@DEFAULT_SINK@"]:
    print("Mute: yes")
elif name == "pactl" and args in (["set-sink-volume", "@DEFAULT_SINK@", "-5%"],
                                  ["set-sink-mute", "@DEFAULT_SINK@", "toggle"]):
    pass
else:
    sys.exit(f"unexpected fixture command: {name} {args}")
"""


class InstalledStartupChecks(unittest.TestCase):
    def setUp(self):
        work = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="s-")))
        self.runtime = work / "r"
        self.runtime.mkdir(mode=0o700)
        self.installed = work / ".local/bin"
        self.installed.mkdir(parents=True)
        self.fixture = work
        (work / "sitecustomize.py").write_text(FIXTURE_PYTHON)
        config = work / "personal/clipse"
        config.mkdir(parents=True)
        (config / "config.json").write_text('{"maxHistory":100}')
        wob_config = work / "personal/wob"
        wob_config.mkdir(parents=True)
        (wob_config / "wob.ini").write_text("# personal WOB\n")
        config_home = work / "personal"
        self.orbit_config = config_home / "quiet-orbit"
        self.orbit_config.mkdir()
        (self.orbit_config / "orbit.plm").write_text("# personal scene\n")
        (self.orbit_config / "orbit.luau").write_text("# personal logic\n")
        orbit_palette = b"palette publication\n"
        (self.orbit_config / "palette.plm").write_bytes(orbit_palette)
        current = config_home / "current"
        generation = current / ".theme-snapshots/fixture/theme"
        generation.mkdir(parents=True)
        (generation.parent / "source").write_text(str(work / "theme-source"))
        (generation / "quiet-orbit-palette.plm").write_bytes(orbit_palette)
        (current / "theme").symlink_to(generation)
        (current / ".theme-bootstrap.lock").touch(mode=0o600)
        (config_home / "hypr").mkdir()
        colors = b"hypr colors\n"
        (config_home / "hypr/colors-theme.lua").write_bytes(colors)
        (current / ".published-palette").write_text(hashlib.sha256(colors).hexdigest())
        provider = work / ".config/dragon/polkit-agent"
        provider.parent.mkdir(parents=True)
        provider.write_bytes((ROOT / "packages/hyprland/platforms/debian/polkit-agent.conf").read_bytes())
        command = work / "mock-command"
        command.write_text(f"#!{sys.executable}\n" + MOCK_COMMAND)
        command.chmod(0o700)
        (self.installed / "python3").symlink_to(sys.executable)
        for name in ("bash", "awk"):
            (self.installed / name).symlink_to(f"/usr/bin/{name}")
        for source, names in (
            (BIN, ("dragon-desktop-session", "dragon-session-outputs", "dragon-wob", "dragon-media-local")),
            (ROOT / "packages/theme-runtime/.local/bin", ("toggle-idle", "idle-status", "dragon-cli")),
            (ROOT / "packages/quiet-orbit/.local/bin", ("dragon-orbit", "dragon-orbit-action", "dragon-orbit-status")),
        ):
            for name in names:
                shutil.copy2(source / name, self.installed / name)
        for name in ("systemctl", "systemd-run", "dbus-update-activation-environment",
                     "theme-bootstrap", "dragon-audio-session", "busctl",
                     "notify-send", "theme-bg-apply", "dragon-notifications", "pactl", "hyprctl"):
            (self.installed / name).symlink_to(command)
        shutil.copy2(BIN.parent / "libexec/dragon/clipboard-session",
                     self.installed / "dragon-clipboard-session")
        self.env = {
            "HOME": str(work), "PATH": str(self.installed), "XDG_CONFIG_HOME": str(work / "personal"),
            "PYTHONPATH": str(work), "PYTHONDONTWRITEBYTECODE": "1",
            "FIXTURE_DIR": str(work), "FIXTURE_ADDRESS": f"dragon-fixture-{os.getpid()}-{work.name}",
            "XDG_RUNTIME_DIR": str(self.runtime), "XDG_SESSION_ID": "s1",
            "HYPRLAND_INSTANCE_SIGNATURE": "s", "WAYLAND_DISPLAY": "wayland-1",
        }
        self.addCleanup(self.wait_for_anchor)
        self.compositor = self.launch_compositor(self.env)
        self.fail_at("")

    def wait_for_anchor(self):
        path = self.fixture / "anchor-pid"
        if path.exists():
            try:
                fd = os.pidfd_open(int(path.read_text()))
            except ProcessLookupError:
                return
            try:
                poll = select.poll()
                poll.register(fd, select.POLLIN)
                self.assertTrue(poll.poll(4000), "fixture output owner did not exit")
            finally:
                os.close(fd)

    def launch_compositor(self, env):
        path = self.runtime / "hypr" / env["HYPRLAND_INSTANCE_SIGNATURE"]
        path.mkdir(parents=True, exist_ok=True)
        process = self.enterContext(subprocess.Popen(
            [sys.executable, "-c", COMPOSITOR, path / ".socket2.sock", path / ".socket.sock",
             self.runtime / env["WAYLAND_DISPLAY"]],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True))
        self.addCleanup(process.stdin.close)
        self.assertEqual(process.stdout.readline().strip(), "ready")
        return process

    def fail_at(self, phase):
        (self.fixture / "failure").write_text(phase)

    def desktop(self, mode="start", *, env=None, failure=None):
        result = subprocess.run([self.installed / "dragon-desktop-session", mode],
                                env=env or self.env, capture_output=True, text=True, timeout=12)
        if failure is None:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn(failure, result.stderr)
        return result

    def calls(self):
        return [json.loads(line) for line in (self.fixture / "calls").read_text().splitlines()]

    def theme_startup_calls(self):
        return [call for call in self.calls()
                if call[0] in ("theme-bootstrap", "theme-bg-apply")
                or "dragon-hokum.service" in call or "org.freedesktop.Notifications" in call]

    def helper(self, command, *args, env=None, rc=0):
        result = subprocess.run([self.installed / command, *args], env=env or self.env,
                                capture_output=True, text=True, timeout=8)
        self.assertEqual(result.returncode, rc, result.stderr)
        return result

    def test_installed_power_menu_refuses_stale_logout_even_with_reused_socket_paths(self):
        shutil.copy2(ROOT / "scripts/theme-manager/power-menu", self.installed / "power-menu")
        config = Path(self.env["XDG_CONFIG_HOME"]) / "wlogout"
        config.mkdir()
        for name in ("layout", "style.css"):
            shutil.copy2(ROOT / "packages/wlogout/.config/wlogout" / name, config / name)
        wlogout = self.installed / "wlogout"
        wlogout.write_text('#!/bin/bash\nprintf "%s\\n" "$DRAGON_POWER_MENU_COMPOSITOR"\n')
        wlogout.chmod(0o700)
        action = next(json.loads(line)["action"] for line in (config / "layout").read_text().splitlines()
                      if json.loads(line)["label"] == "logout")

        def logout(binding):
            return subprocess.run(["/bin/sh", "-c", action], capture_output=True, text=True, timeout=5,
                                  env={**self.env, "DRAGON_POWER_MENU_COMPOSITOR": binding})

        self.desktop()
        old = self.helper("power-menu").stdout.strip()
        self.assertEqual(old, outputs.process_identity(self.compositor.pid))
        old_anchor = (self.fixture / "anchor-pid").read_text()
        before = self.calls()
        self.compositor.stdin.close()
        self.assertEqual(self.compositor.wait(timeout=2), 0)
        self.wait_for_anchor()
        self.assertEqual(self.calls(), before)
        for path in (self.runtime / "hypr/s/.socket2.sock", self.runtime / "hypr/s/.socket.sock",
                     self.runtime / "wayland-1"):
            path.unlink()
        replacement = self.launch_compositor(self.env)
        # The manager mock keeps old applet/Orbit entries visible; the new
        # anchor comes up, but startup must refuse ambiguous incumbents.
        self.desktop(failure="approved cutover required")
        self.assertNotEqual((self.fixture / "anchor-pid").read_text(), old_anchor)
        before = self.calls()

        self.assertIn("verified Hyprland session", logout("").stderr)
        refused = logout(old)
        self.assertEqual(refused.returncode, 1)
        self.assertIn("another compositor process", refused.stderr)
        self.assertIsNone(replacement.poll())

        current = self.helper("power-menu").stdout.strip()
        self.assertEqual(current, outputs.process_identity(replacement.pid))
        result = logout(current)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(replacement.wait(timeout=2), -signal.SIGTERM)
        self.wait_for_anchor()
        self.assertEqual(self.calls(), before)

    def test_wob_uses_only_the_exact_live_owner_and_native_stdin(self):
        legacy = self.runtime / "dragon-wob/s"
        legacy.mkdir(parents=True)
        fifo = legacy / "input"
        os.mkfifo(fifo, 0o600)
        before = fifo.stat()
        self.helper("dragon-wob", "12")
        self.desktop(env={**self.env, "WAYLAND_SOCKET": "7"})
        self.assertTrue(self.helper("dragon-wob", "--serve", rc=1).stderr)
        env = {**self.env, "HYPRLAND_INSTANCE_SIGNATURE": "foreign"}
        self.helper("dragon-wob", "13", env=env)
        record = self.runtime / "dragon-desktop-startup.json"
        original = record.read_text()
        startup = json.loads(original)
        for key, value in (("token", "9" * 32), ("process", "1:1")):
            record.write_text(json.dumps({**startup, key: value}))
            self.helper("dragon-wob", "14")
        record.write_text(original)
        self.helper("dragon-media-local", "volume-down")
        self.helper("dragon-media-local", "mute")
        self.helper("dragon-wob", "007")  # Same numeric API used by the brightness key.
        values = self.fixture / "wob-values"
        deadline = time.monotonic() + 2
        while (not values.exists() or values.read_text() != "64\n0\n7\n") and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertEqual(values.read_text(), "64\n0\n7\n")
        self.assertEqual((self.fixture / "wob-config").read_text(), "# personal WOB\n")
        self.assertEqual(fifo.stat().st_ino, before.st_ino)
        self.assertEqual(fifo.stat().st_mode, before.st_mode)
        child = os.pidfd_open(int((self.fixture / "wob-pid").read_text()))
        try:
            poll = select.poll()
            poll.register(child, select.POLLIN)
            self.desktop()
            self.desktop("restart")
            self.assertFalse(poll.poll(0))
            self.compositor.stdin.close()
            self.assertEqual(self.compositor.wait(timeout=2), 0)
            self.wait_for_anchor()
            self.assertTrue(poll.poll(2000))
        finally:
            os.close(child)
        self.helper("dragon-wob", "15")
        self.assertEqual(values.read_text(), "64\n0\n7\n")

    def test_wob_refuses_unloaded_fixed_ownership_without_mutation(self):
        self.fail_at("unloaded-fixed-wob")
        result = self.desktop(failure="owner requests failed: owned WOB renderer")
        self.assertIn("existing WOB owner requires approved cutover", result.stderr)
        self.assertFalse((self.fixture / "wob-pid").exists())
        self.helper("dragon-wob", "19")
        self.assertFalse((self.fixture / "wob-pid").exists())
        self.assertEqual([call[2] for call in self.calls() if "dragon-wob.service" in call],
                         ["show", "list-unit-files"])

    def test_wob_refuses_loaded_fixed_ownership_without_mutation(self):
        self.fail_at("active-fixed-wob")
        result = self.desktop(failure="owner requests failed: owned WOB renderer")
        self.assertIn("dragon-wob.service is not provably absent", result.stderr)
        self.assertFalse((self.fixture / "wob-pid").exists())
        self.assertEqual([call[2] for call in self.calls() if "dragon-wob.service" in call], ["show"])

    def test_wob_recovers_after_its_child_exits_without_another_keypress(self):
        self.desktop()
        pid = self.fixture / "wob-pid"
        values = self.fixture / "wob-values"

        def wait_for(condition):
            deadline = time.monotonic() + 6
            while not condition():
                self.assertLess(time.monotonic(), deadline, "fixture WOB state did not converge")
                time.sleep(0.01)

        wait_for(lambda: pid.exists() and pid.read_text().isdigit())
        first = pid.read_text()
        startup = (self.runtime / "dragon-desktop-startup.json").read_bytes()
        (self.fixture / "wob-exit-after-value").touch()
        self.helper("dragon-wob", "42")
        wait_for(lambda: pid.read_text().isdigit() and pid.read_text() != first)
        self.assertEqual(values.read_text(), "42\n")
        self.assertFalse(Path(f"/proc/{first}").exists(), "old renderer was not reaped")
        self.assertEqual((self.runtime / "dragon-desktop-startup.json").read_bytes(), startup)
        self.helper("dragon-wob", "43")
        wait_for(lambda: values.read_text() == "42\n43\n")
        self.assertEqual([call[2] for call in self.calls() if "dragon-wob.service" in call],
                         ["show", "list-unit-files"] * 2)

    def test_launcher_check_does_not_fence_startup_or_restart_fixed_units(self):
        result = self.desktop()
        self.assertIn("launcher check unconfirmed", result.stderr)
        self.assertIn("startup requests already recorded", self.desktop().stdout)
        self.assertIn("no restart or socket cleanup attempted",
                      self.helper("dragon-cli", "launcher-check", rc=1).stderr)
        calls = [call for call in self.calls() if "elephant.service" in call or "walker.service" in call]
        self.assertEqual([call[2] for call in calls], ["start", "start", "show", "show"])

    def test_installed_idle_start_and_orbit_toggle_share_exact_owned_worker(self):
        result = self.desktop()
        self.assertIn("idle worker pending (not confirmed)", result.stdout)
        spawn = [call for call in self.calls() if call[0] == "systemd-run" and "idle" in call]
        self.assertEqual(len(spawn), 1)
        self.assertIn("--service-type=notify", spawn[0])
        self.assertIn("--property=Restart=no", spawn[0])
        self.assertEqual(spawn[0][-1], self.calls()[0][-1])  # compositor process identity
        idle_unit = next(arg.removeprefix("--unit=") for arg in spawn[0] if arg.startswith("--unit="))
        statuses = self.fixture / "idle-state"
        statuses.write_text("activating")
        waiting = json.loads(self.helper("idle-status").stdout)
        self.assertEqual(waiting["class"], "pending")
        self.assertFalse(waiting["available"])
        waiting = json.loads(self.helper("dragon-orbit-status", "idle").stdout)
        self.assertIn("not yet confirmed", waiting["idle"])
        self.assertFalse(waiting["idle_available"])
        self.assertEqual(json.loads(self.helper("dragon-cli", "idle-status").stdout)["class"], "pending")
        self.helper("toggle-idle", "--start")
        statuses.write_text("active")
        self.assertEqual(json.loads(self.helper("idle-status").stdout)["class"], "on")
        self.helper("dragon-orbit-action", "5")
        self.assertEqual(json.loads(self.helper("idle-status").stdout)["class"], "off")
        self.assertIn(["systemctl", "--user", "stop", idle_unit], self.calls())
        self.assertIn(["notify-send", "--app-name=Idle", "Idle Inhibited",
                       "Automatic idle locking and idle sleep are inhibited."], self.calls())
        self.desktop()
        self.assertEqual(len([call for call in self.calls() if call[0] == "systemd-run" and "idle" in call]), 1)
        self.helper("dragon-orbit-action", "5")
        self.assertIn(["notify-send", "--app-name=Idle", "Idle Enabled",
                       "Computer will now lock when idle."], self.calls())
        self.assertEqual(json.loads(self.helper("idle-status").stdout)["class"], "on")

        self.compositor.stdin.close()
        self.assertEqual(self.compositor.wait(timeout=2), 0)
        self.wait_for_anchor()
        stops = [call[3] for call in self.calls() if call[:3] == ["systemctl", "--user", "stop"]]
        self.assertEqual(stops, [idle_unit])  # The explicit live idle toggle only.

    def applet_submissions(self):
        return {call[-3]: call for call in self.calls()
                if call[0] == "systemd-run" and call[-4] == "applet-run"}

    def orbit_submissions(self):
        return [call for call in self.calls() if call[0] == "systemd-run" and call[-3] == "orbit-run"]

    def test_quiet_orbit_refresh_targets_exact_unit_and_exit_uses_anchor_dependency(self):
        self.desktop()
        submit, = self.orbit_submissions()
        unit, process = submit[-2:]
        anchor = f"dragon-output-owner-{self.calls()[0][-2]}.service"
        self.assertEqual(process, self.calls()[0][-1])
        self.assertIn(f"--property=BindsTo={anchor}", submit)
        self.assertIn(f"--property=After={anchor}", submit)
        self.assertIn("--property=KillMode=control-group", submit)
        self.assertEqual(self.helper("dragon-orbit", "status").stdout.strip(), f"orbit:{unit}:on")
        env = {**self.env, "INVOCATION_ID": "a" * 32, "WAYLAND_SOCKET": "42"}
        self.helper("dragon-session-outputs", *submit[-3:], env=env)
        self.assertIn(["orbit-provider", "pleamar", str(self.orbit_config / "orbit.plm"),
                       str(self.runtime / unit.removesuffix(".service"))], self.calls())
        restart = ["systemctl", "--user", "try-restart", unit]
        self.fail_at("inactive-orbit")
        self.helper("dragon-orbit", "reload")
        self.assertNotIn(restart, self.calls())
        self.fail_at("foreign-orbit")
        self.assertIn("cannot verify ownership", self.helper("dragon-orbit", "reload", rc=1).stderr)
        self.assertNotIn(restart, self.calls())
        self.fail_at("")
        palette = self.orbit_config / "palette.plm"
        original = palette.read_bytes()
        palette.unlink()
        self.assertIn(str(palette), self.helper("dragon-orbit", "reload", rc=1).stderr)
        palette.write_bytes(b"stale palette")
        self.assertIn("does not match", self.helper("dragon-orbit", "reload", rc=1).stderr)
        self.assertNotIn(restart, self.calls())
        palette.write_bytes(original)
        self.helper("dragon-orbit", "reload")
        self.assertEqual(self.calls().count(restart), 1)
        self.assertEqual(self.orbit_submissions(), [submit])
        self.assertEqual((self.orbit_config / "orbit.plm").read_text(), "# personal scene\n")
        self.assertEqual((self.orbit_config / "orbit.luau").read_text(), "# personal logic\n")
        self.compositor.stdin.close()
        self.assertEqual(self.compositor.wait(timeout=2), 0)
        self.wait_for_anchor()
        self.assertFalse(any(call[0] == "systemctl" and "stop" in call for call in self.calls()))

    def test_quiet_orbit_leaves_fixed_incumbent_alone_and_does_not_reload_it(self):
        self.fail_at("active-fixed-orbit")
        self.desktop(failure="owner requests failed: owned Quiet Orbit scene")
        self.assertEqual(self.orbit_submissions(), [])
        self.assertEqual(self.helper("dragon-orbit", "status").stdout.strip(), "orbit:unrecorded")
        self.helper("dragon-orbit", "reload")
        calls = [call for call in self.calls() if "dragon-quiet-orbit.service" in call]
        self.assertEqual([call[:3] for call in calls], [["systemctl", "--user", "show"]])

    def test_quiet_orbit_refuses_missing_generation_even_with_existing_palette(self):
        (self.orbit_config.parent / "current/theme").unlink()
        self.assertTrue((self.orbit_config / "palette.plm").is_file())
        result = self.desktop(failure="owner requests failed: owned Quiet Orbit scene")
        self.assertIn("no committed Quiet Orbit theme generation", result.stderr)
        self.assertEqual(self.orbit_submissions(), [])

    def test_quiet_orbit_lost_start_does_not_admit_retry_or_explicitly_stop(self):
        self.fail_at("lost-orbit-reply")
        self.desktop(failure="Quiet Orbit start submission unconfirmed")
        submit, = self.orbit_submissions()
        self.fail_at("")
        env = {**self.env, "INVOCATION_ID": "a" * 32}
        self.assertIn("submission was not confirmed",
                      self.helper("dragon-session-outputs", *submit[-3:], env=env, rc=1).stderr)
        self.assertIn("unconfirmed", self.helper("dragon-orbit", "reload", rc=1).stderr)
        self.compositor.stdin.close()
        self.assertEqual(self.compositor.wait(timeout=2), 0)
        self.wait_for_anchor()
        self.assertFalse(any("stop" in call and submit[-2] in call for call in self.calls()))
        self.assertFalse(any(call[0] == "orbit-provider" for call in self.calls()))

    def test_quiet_orbit_lost_restart_fences_later_changes_and_admission(self):
        self.desktop()
        submit, = self.orbit_submissions()
        self.fail_at("lost-orbit-restart")
        self.assertIn("restart unconfirmed", self.helper("dragon-orbit", "reload", rc=1).stderr)
        self.fail_at("")
        self.assertIn("previous Quiet Orbit operation unconfirmed",
                      self.helper("dragon-orbit", "reload", rc=1).stderr)
        env = {**self.env, "INVOCATION_ID": "a" * 32}
        self.assertIn("submission was not confirmed",
                      self.helper("dragon-session-outputs", *submit[-3:], env=env, rc=1).stderr)
        restart = ["systemctl", "--user", "try-restart", submit[-2]]
        self.assertEqual(self.calls().count(restart), 1)
        self.fail_at("foreign-orbit")
        self.compositor.stdin.close()
        self.assertEqual(self.compositor.wait(timeout=2), 0)
        self.wait_for_anchor()
        self.assertNotIn(["systemctl", "--user", "--no-block", "stop", submit[-2]], self.calls())

    def test_installed_applets_preserve_argv_environment_restart_and_exact_exit_ownership(self):
        env = {**self.env, "XMODIFIERS": "@im=fcitx", "GTK_IM_MODULE": "fcitx"}
        self.desktop(env=env)
        submissions = self.applet_submissions()
        expected = {
            "fcitx5": ["/usr/bin/fcitx5"],
            "swayosd": ["/usr/bin/swayosd-server"],
            "network-applet": ["/usr/bin/nm-applet", "--indicator"],
            "udiskie": ["/usr/bin/udiskie", "--tray", "--notify", "--automount"],
        }
        self.assertEqual(set(submissions), set(expected))
        anchor = f"dragon-output-owner-{self.calls()[0][-2]}.service"
        units = set()
        for role, call in submissions.items():
            unit, process = call[-2:]
            units.add(unit)
            self.assertIn(f"--unit={unit}", call)
            self.assertIn(f"--property=BindsTo={anchor}", call)
            self.assertIn(f"--property=After={anchor}", call)
            self.assertIn("--service-type=exec", call)
            self.assertIn("--property=Restart=on-failure", call)
            self.assertIn("--property=RestartSec=2s", call)
            self.assertIn("--property=StartLimitIntervalSec=30s", call)
            self.assertIn("--property=StartLimitBurst=3", call)
            self.assertIn("--property=KillMode=control-group", call)
            self.assertIn("--property=TimeoutStopSec=10s", call)
            self.assertIn("--property=UMask=0077", call)
            self.assertIn("--setenv=XMODIFIERS=@im=fcitx", call)
            self.assertIn("--setenv=GTK_IM_MODULE=fcitx", call)
            self.assertFalse(any(arg.startswith("--setenv=PATH=") for arg in call))
            self.assertEqual(process, self.calls()[0][-1])
            self.helper("dragon-session-outputs", *call[-4:], env={**env, "INVOCATION_ID": "a" * 32})
            self.assertIn(["provider", *expected[role]], self.calls())
        self.assertEqual(len(units), 4)
        self.desktop("restart")
        self.desktop(env=env)
        self.assertEqual(self.applet_submissions(), submissions)
        before_exit = self.calls()
        self.compositor.stdin.close()
        self.assertEqual(self.compositor.wait(timeout=2), 0)
        self.wait_for_anchor()
        self.assertEqual(self.calls(), before_exit)

    def test_applet_refusal_does_not_block_other_roles_or_take_over(self):
        self.fail_at("fixed-applet-queued")
        result = self.desktop(failure="owner requests failed: owned native applets")
        self.assertIn("dragon-swayosd.service is not provably absent", result.stderr)
        self.assertNotIn("swayosd", self.applet_submissions())
        self.assertEqual(set(self.applet_submissions()), {"fcitx5", "network-applet", "udiskie"})
        self.assertIn(["systemctl", "--user", "start", "walker.service"], self.calls())
        calls = self.calls()
        self.fail_at("")
        self.desktop(failure="outcome unconfirmed")
        self.assertEqual(self.calls(), calls)
        self.compositor.stdin.close()
        self.assertEqual(self.compositor.wait(timeout=2), 0)
        self.wait_for_anchor()
        self.assertFalse(any("dragon-swayosd.service" in call and ("start" in call or "stop" in call)
                             for call in self.calls()))

    def test_unknown_applet_submission_is_not_replayed_or_explicitly_stopped(self):
        self.fail_at("lost-applet-reply")
        result = self.desktop(failure="owner requests failed: owned native applets")
        self.assertIn("swayosd: applet start submission unconfirmed", result.stderr)
        submissions = self.applet_submissions()
        self.assertEqual(len(submissions), 4)
        calls = self.calls()
        self.fail_at("")
        self.desktop(failure="outcome unconfirmed")
        self.assertEqual(self.calls(), calls)
        rejected = self.helper("dragon-session-outputs", *submissions["swayosd"][-4:],
                               env={**self.env, "INVOCATION_ID": "a" * 32}, rc=1)
        self.assertIn("submission was not confirmed", rejected.stderr)
        self.assertFalse(any(call[0] == "provider" for call in self.calls()))
        self.compositor.stdin.close()
        self.assertEqual(self.compositor.wait(timeout=2), 0)
        self.wait_for_anchor()
        self.assertNotIn(["systemctl", "--user", "--no-block", "stop", submissions["swayosd"][-2]], self.calls())

    def test_worker_rechecks_late_applet_conflicts_without_executing_provider(self):
        self.desktop()
        worker_env = {**self.env, "INVOCATION_ID": "a" * 32}
        submits = self.applet_submissions()
        for role, phase, error in (
            ("swayosd", "fixed-applet-static", "not provably absent"),
            ("swayosd", "fixed-applet-active", "not provably absent"),
            ("udiskie", "unloaded-fixed-applet", "conflicting applet unit"),
            ("fcitx5", "fcitx-bus", "not provably unowned"),
            ("network-applet", "missing-nm", "missing native applet"),
        ):
            with self.subTest(phase=phase):
                self.fail_at(phase)
                result = self.helper("dragon-session-outputs", *submits[role][-4:], env=worker_env, rc=1)
                self.assertIn(error, result.stderr)
        self.assertFalse(any(call[0] == "provider" for call in self.calls()))
        self.fail_at("foreign-applet")
        self.compositor.stdin.close()
        self.assertEqual(self.compositor.wait(timeout=2), 0)
        self.wait_for_anchor()
        self.assertNotIn(["systemctl", "--user", "--no-block", "stop", submits["swayosd"][-2]], self.calls())

    def clipboard_submissions(self):
        return [call for call in self.calls() if call[0] == "systemd-run" and call[-3] == "clipboard-run"]

    def test_installed_clipboard_restart_stops_only_the_recorded_group(self):
        self.desktop()
        first, = self.clipboard_submissions()
        anchor = f"dragon-output-owner-{self.calls()[0][-2]}.service"
        self.assertIn(f"--property=BindsTo={anchor}", first)
        self.assertIn(f"--property=After={anchor}", first)
        self.assertIn("--property=KillMode=control-group", first)
        self.assertIn("--property=Restart=no", first)
        self.assertEqual(first[-1], self.calls()[0][-1])
        self.helper("dragon-clipboard-session", "--start")
        self.assertEqual(self.clipboard_submissions(), [first])
        self.fail_at("foreign-clipboard")
        result = self.helper("dragon-session-outputs", "clipboard-restart", rc=1)
        self.assertIn("cannot verify ownership", result.stderr)
        self.assertNotIn(["systemctl", "--user", "stop", first[-2]], self.calls())
        self.assertEqual(self.clipboard_submissions(), [first])
        self.fail_at("")
        self.helper("dragon-session-outputs", "clipboard-restart")
        _, second = self.clipboard_submissions()
        self.assertNotEqual(first[-2], second[-2])
        calls = self.calls()
        stop = ["systemctl", "--user", "stop", first[-2]]
        self.assertLess(calls.index(stop), calls.index(second))
        self.assertEqual([call for call in calls if call[:3] == stop[:3]], [stop])

    def test_fixed_clipboard_refusal_preserves_other_startup_and_installed_files(self):
        self.fail_at("fixed-clipboard")
        personal = self.fixture / ".config/systemd/user/clipse-text.service"
        personal.parent.mkdir(parents=True)
        personal.write_text("personally managed")
        self.desktop(failure="owner requests failed: owned clipboard group")
        self.assertEqual(self.clipboard_submissions(), [])
        self.assertIn(["systemctl", "--user", "start", "walker.service"], self.calls())
        self.assertEqual(personal.read_text(), "personally managed")

    def test_lost_clipboard_submission_closes_gate_and_fences_restart(self):
        self.fail_at("lost-clipboard-reply")
        result = self.desktop(failure="owner requests failed: owned clipboard group")
        self.assertIn("start gate closed", result.stderr)
        submit, = self.clipboard_submissions()
        result = self.helper("dragon-session-outputs", "clipboard-restart", rc=1)
        self.assertIn("unconfirmed", result.stderr)
        self.assertEqual((self.fixture / (submit[-2] + ".decision")).read_bytes(), b"")
        self.assertEqual(self.clipboard_submissions(), [submit])
        self.assertNotIn(["systemctl", "--user", "stop", submit[-2]], self.calls())

    def test_failed_clipboard_stop_fences_replacement_and_leaves_exact_exit_cleanup(self):
        self.desktop()
        submit, = self.clipboard_submissions()
        self.fail_at("lost-clipboard-stop")
        self.helper("dragon-session-outputs", "clipboard-restart", rc=1)
        self.fail_at("")
        result = self.helper("dragon-session-outputs", "clipboard-restart", rc=1)
        self.assertIn("previous clipboard operation unconfirmed", result.stderr)
        self.assertEqual(self.clipboard_submissions(), [submit])
        stop = ["systemctl", "--user", "stop", submit[-2]]
        self.assertEqual(self.calls().count(stop), 1)
        self.compositor.stdin.close()
        self.assertEqual(self.compositor.wait(timeout=2), 0)
        self.wait_for_anchor()
        self.assertEqual(self.calls().count(stop), 1)

    def test_idle_legacy_refusal_never_starts_or_stops_fixed_unit_and_can_retry_explicitly(self):
        self.fail_at("legacy-idle")
        self.desktop(failure="owner requests failed: owned idle worker")
        result = self.helper("idle-status", rc=1)
        self.assertEqual(json.loads(result.stdout)["class"], "error")
        result = json.loads(self.helper("dragon-orbit-status", "idle").stdout)
        self.assertFalse(result["idle_available"])
        self.assertIn("approved cutover", result["idle"])
        self.helper("dragon-orbit-action", "5", rc=1)
        for call in self.calls():
            if "hypridle.service" in call:
                self.assertEqual(call[:3], ["systemctl", "--user", "show"])
        self.assertFalse(any(call[0] == "systemd-run" and "idle" in call for call in self.calls()))
        self.fail_at("")
        self.assertIn("pending", self.helper("toggle-idle", "--start").stdout)

    def test_idle_foreign_compositor_cannot_read_or_change_owned_worker(self):
        self.desktop()
        foreign = {**self.env, "HYPRLAND_INSTANCE_SIGNATURE": "second", "WAYLAND_DISPLAY": "wayland-2"}
        self.launch_compositor(foreign)
        calls = self.calls()
        self.assertIn("another compositor",
                      self.helper("idle-status", env=foreign, rc=1).stderr)
        self.assertIn("another compositor",
                      self.helper("toggle-idle", "--start", env=foreign, rc=1).stderr)
        self.assertEqual(self.calls(), calls)

    def test_installed_start_retries_remaining_preparation_once_under_the_same_owner(self):
        for phase in ("import-environment", "dbus-update-activation-environment", "daemon-reload"):
            self.fail_at(phase)
            self.desktop(failure="retry start from this compositor")
        calls = self.calls()
        self.assertEqual([call[2] if call[0] == "systemctl" else call[0] for call in calls], [
            "systemd-run", "import-environment", "import-environment",
            "dbus-update-activation-environment", "dbus-update-activation-environment", "daemon-reload",
        ])
        self.assertNotIn("--systemd", calls[3])
        self.fail_at("")
        self.desktop()
        self.assertEqual(self.calls()[len(calls)], ["systemctl", "--user", "daemon-reload"])
        self.assertEqual(self.theme_startup_calls(), [
            ["theme-bootstrap"],
            ["systemctl", "--user", "start", "dragon-hokum.service"],
            ["busctl", "--user", "call", "org.freedesktop.DBus", "/org/freedesktop/DBus",
             "org.freedesktop.DBus", "NameHasOwner", "s", "org.freedesktop.Notifications"],
            ["theme-bg-apply", "--startup"],
        ])
        self.assertEqual(len(self.orbit_submissions()), 1)
        self.assertEqual(sum(call[0] == "systemd-run" and call[-3] == "serve" for call in self.calls()), 1)
        calls = self.calls()
        self.assertIn("already recorded", self.desktop().stdout)
        self.assertEqual(self.calls(), calls)

    def test_unreachable_claim_is_not_recreated(self):
        self.fail_at("systemd-run")
        self.desktop(failure="output owner creation unconfirmed")
        calls = self.calls()
        self.assertEqual(len(calls), 1)
        self.fail_at("")
        self.desktop(failure="output owner unreachable")
        self.assertEqual(self.calls(), calls)

    def test_lost_claim_reply_can_progress_only_through_the_exact_owner(self):
        self.fail_at("lost-claim-reply")
        self.desktop()
        self.assertIn(["theme-bg-apply", "--startup"], self.calls())

    def test_foreign_compositor_and_changed_environment_cannot_resume_startup(self):
        self.fail_at("daemon-reload")
        self.desktop(failure="retry start from this compositor")
        calls = self.calls()
        foreign = {**self.env, "HYPRLAND_INSTANCE_SIGNATURE": "second", "WAYLAND_DISPLAY": "wayland-2"}
        self.launch_compositor(foreign)
        self.desktop(env=foreign, failure="belongs to another compositor")
        self.desktop(env={**self.env, "QT_QPA_PLATFORM": "changed"}, failure="graphical environment changed")
        self.assertEqual(self.calls(), calls)

    def test_same_socket_names_after_compositor_exit_are_a_fresh_start_not_a_resume(self):
        self.fail_at("daemon-reload")
        self.desktop(failure="retry start from this compositor")
        previous_claim = self.calls()[0]
        self.compositor.stdin.close()
        self.assertEqual(self.compositor.wait(timeout=2), 0)
        self.wait_for_anchor()
        for path in (self.runtime / "hypr/s/.socket2.sock", self.runtime / "hypr/s/.socket.sock",
                     self.runtime / self.env["WAYLAND_DISPLAY"]):
            path.unlink()
        self.launch_compositor(self.env)
        self.desktop(failure="retry start from this compositor")
        new_claim = [call for call in self.calls() if call[0] == "systemd-run"][-1]
        self.assertNotEqual(previous_claim[-2:], new_claim[-2:])
        self.assertEqual(sum(call[:3] == ["systemctl", "--user", "import-environment"]
                             for call in self.calls()), 2)

    def test_interrupted_preparation_is_not_replayed(self):
        self.fail_at("interrupted:daemon-reload")
        self.desktop(failure="unit definitions outcome unconfirmed")
        calls = self.calls()
        self.fail_at("")
        self.desktop(failure="unit definitions outcome unconfirmed")
        self.assertEqual(self.calls(), calls)

    def test_partial_shared_activation_stays_fenced_and_restart_stays_output_only(self):
        self.fail_at("theme-bootstrap")
        result = self.desktop(failure="owner requests failed: required theme generation;")
        self.assertIn("required theme generation failed:", result.stderr)
        self.assertIn("; no fallback", result.stderr)
        calls = self.calls()
        self.assertEqual(self.theme_startup_calls(), [["theme-bootstrap"]])
        self.assertEqual(self.orbit_submissions(), [])
        self.assertIn(["dragon-audio-session"], calls)
        self.assertIn(["systemctl", "--user", "start", "elephant.service"], calls)
        self.assertIn(["systemctl", "--user", "start", "walker.service"], calls)
        self.fail_at("")
        self.desktop(failure="shared owner activation (including theme and service requests) outcome unconfirmed")
        self.assertEqual(self.calls(), calls)
        self.desktop("restart")
        self.assertEqual(
            [call[2] if call[0] == "systemctl" else call[-2] for call in self.calls()[len(calls):]],
            ["stop", "show", "run", "stop", "show", "run"])
        calls = self.calls()
        self.desktop("stop", env={"PATH": self.env["PATH"]},
                     failure="usage: dragon-desktop-session start|restart|hokum-recover")
        self.assertEqual(self.calls(), calls)


class OutputChecks(unittest.TestCase):
    def test_quiet_orbit_peek_never_writes_to_a_foreign_socket(self):
        connection = mock.Mock()
        with mock.patch.object(outputs, "bound_service_state", return_value=("on", 42)), \
             mock.patch.object(outputs, "connect_stream") as stream, \
             mock.patch.object(outputs, "peer", return_value=(43, os.getuid(), 0)) as peer, \
             mock.patch.object(outputs, "live"):
            stream.return_value.__enter__.return_value = connection
            args = ("orbit-peek", ["/run/fixture"], "anchor.service",
                    {"orbit": "dragon-output-orbit-fixture.service"}, set(), 10)
            with self.assertRaisesRegex(RuntimeError, "not served by the recorded unit"):
                outputs.orbit_request(*args)
            connection.sendall.assert_not_called()
            peer.return_value = (42, os.getuid(), 0)
            self.assertEqual(outputs.orbit_request(*args), "ok")
            connection.sendall.assert_called_once_with(b"emit peek\n")
            stream.assert_called_with(Path("/run/fixture/dragon-output-orbit-fixture/orbit.sock"))

    def test_wob_drops_feedback_when_pipe_is_full_or_reader_is_gone(self):
        read_fd, write_fd = os.pipe()
        try:
            os.set_blocking(write_fd, False)
            size = fcntl.fcntl(write_fd, fcntl.F_GETPIPE_SZ)
            contents = b"x" * size
            self.assertEqual(os.write(write_fd, contents), size)
            outputs.wob_write(write_fd, "73")
            self.assertEqual(os.read(read_fd, size), contents)
            os.close(read_fd)
            read_fd = None
            outputs.wob_write(write_fd, "74")
            with self.assertRaisesRegex(ValueError, "unsigned integer"):
                outputs.wob_write(write_fd, "1\n2")
        finally:
            if read_fd is not None:
                os.close(read_fd)
            os.close(write_fd)

    def test_wob_refuses_native_incumbent(self):
        with mock.patch.object(outputs, "refuse_fixed_service"), \
             mock.patch.object(outputs, "ctl", return_value=subprocess.CompletedProcess([], 0, "")), \
             mock.patch.object(outputs, "applet_process_present", return_value=True) as process, \
             mock.patch.object(outputs.subprocess, "Popen") as spawn, \
             mock.patch.object(outputs, "live"), \
             mock.patch.object(outputs, "socket"):
            with self.assertRaisesRegex(RuntimeError, "existing WOB owner"):
                outputs.start_wob(10, [], "1:1")
            process.assert_called_once_with("wob")
            spawn.assert_not_called()

    def test_wob_recovery_is_clock_driven_and_bounded(self):
        wob = outputs.WobOwner(10, [], "1:1")
        now = 0
        child = mock.Mock(pid=42)
        with mock.patch.object(outputs.time, "monotonic", side_effect=lambda: now), \
             mock.patch.object(outputs, "start_wob", return_value=(child, 11)) as launch, \
             mock.patch.object(outputs.os, "waitpid", return_value=(0, 0)) as reap, \
             mock.patch.object(outputs.os, "close") as close, \
             mock.patch.object(outputs, "wob_write") as write, \
             mock.patch.object(outputs.sys, "stderr"):
            wob.show("1")
            launch.assert_not_called()
            wob.start()
            wob.start()
            now += 1
            wob.maintain()
            wob.show("2")
            write.assert_called_with(11, "2")
            close.assert_not_called()
            reap.return_value = (42, 0)
            for attempt, delay in enumerate((1, 2, 4), start=1):
                now += 1
                wob.maintain()
                self.assertEqual(child.returncode, 0)
                wob.show("2")
                write.assert_called_with(None, "2")
                with self.assertRaisesRegex(RuntimeError, "unavailable"):
                    wob.start()
                now += delay - 0.1
                wob.maintain()
                self.assertEqual(launch.call_count, attempt)
                now = round(now + 0.1)
                wob.maintain()
                self.assertEqual(launch.call_count, attempt + 1)
            now += 1
            reap.return_value = (42, signal.SIGTERM)
            wob.maintain()
            self.assertEqual(child.returncode, -signal.SIGTERM)
            now += 100
            wob.maintain()
            self.assertEqual(wob.timeout_ms(), -1)
            self.assertEqual(launch.call_count, 4)
            self.assertEqual(reap.call_args_list, [mock.call(42, os.WNOHANG)] * 5)
            self.assertEqual(close.call_args_list, [mock.call(11)] * 4)
            child.terminate.assert_not_called()

    def test_wob_does_not_replace_an_unconfirmed_child(self):
        wob = outputs.WobOwner(10, [], "1:1")
        child = mock.Mock(pid=42, returncode=None)
        with mock.patch.object(outputs.time, "monotonic", side_effect=(0, 1, 100)), \
             mock.patch.object(outputs, "start_wob", return_value=(child, 11)) as launch, \
             mock.patch.object(outputs.os, "waitpid", side_effect=ChildProcessError), \
             mock.patch.object(outputs.os, "close") as close, \
             mock.patch.object(outputs.sys, "stderr"):
            wob.start()
            wob.maintain()
            wob.maintain()
            wob.stop()
            with self.assertRaisesRegex(RuntimeError, "unavailable"):
                wob.start()
            launch.assert_called_once_with(10, [], "1:1")
            close.assert_called_once_with(11)
            self.assertIsNone(child.returncode)
            child.terminate.assert_not_called()

    def test_wob_does_not_repeat_a_refused_recovery_attempt(self):
        wob = outputs.WobOwner(10, [], "1:1")
        child = mock.Mock(pid=42)
        with mock.patch.object(outputs.time, "monotonic", side_effect=(0, 1, 2, 100)), \
             mock.patch.object(outputs, "start_wob",
                               side_effect=[(child, 11), RuntimeError("compositor exited")]) as launch, \
             mock.patch.object(outputs.os, "waitpid", return_value=(42, 7 << 8)), \
             mock.patch.object(outputs.os, "close") as close, \
             mock.patch.object(outputs.sys, "stderr"):
            wob.start()
            wob.maintain()
            wob.maintain()
            wob.maintain()
            self.assertEqual(wob.timeout_ms(), -1)
            self.assertEqual(child.returncode, 7)
            self.assertEqual(launch.call_args_list, [mock.call(10, [], "1:1")] * 2)
            close.assert_called_once_with(11)

    def test_wob_refuses_a_rebound_compositor_socket(self):
        with mock.patch.object(outputs, "refuse_fixed_service"), \
             mock.patch.object(outputs, "ctl", return_value=subprocess.CompletedProcess([], 0, "")), \
             mock.patch.object(outputs, "applet_process_present", return_value=False), \
             mock.patch.object(outputs, "live"), \
             mock.patch.object(outputs, "compositor_fd", return_value=12), \
             mock.patch.object(outputs, "pinned_identity", return_value="2:2"), \
             mock.patch.object(outputs.os, "pipe", return_value=(13, 14)), \
             mock.patch.object(outputs.os, "set_blocking"), \
             mock.patch.object(outputs.os, "close") as close, \
             mock.patch.object(outputs.subprocess, "Popen") as spawn, \
             mock.patch.object(outputs, "socket"):
            with self.assertRaisesRegex(RuntimeError, "no longer belongs"):
                outputs.start_wob(10, [], "1:1")
            spawn.assert_not_called()
            self.assertEqual(close.call_args_list, [mock.call(12), mock.call(14), mock.call(13)])

    def test_applet_proc_detection_handles_native_and_python_entry_points(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = Path(tmp)
            process = proc / "42"
            process.mkdir()
            (process / "comm").write_text("python3\n")
            (process / "cmdline").write_bytes(b"/usr/bin/python3\0/usr/bin/udiskie\0--tray\0")
            (process / "exe").symlink_to("/usr/bin/python3")
            self.assertTrue(outputs.applet_process_present("udiskie", proc))
            self.assertFalse(outputs.applet_process_present("nm-applet", proc))
            (process / "cmdline").write_bytes(b"/usr/bin/python3\0unrelated.py\0udiskie\0")
            self.assertFalse(outputs.applet_process_present("udiskie", proc))
            (process / "exe").unlink()
            (process / "exe").symlink_to("/other/bin/nm-applet (deleted)")
            self.assertTrue(outputs.applet_process_present("nm-applet", proc))

    def test_clipboard_worker_gate_and_partial_exec_never_claim_readiness(self):
        helpers = runpy.run_path(str(BIN.parent / "libexec/dragon/clipboard-session"))
        commands = {
            "text": ("/usr/bin/wl-paste", ["wl-paste", "--type", "text", "--watch",
                                           "/usr/local/bin/clipse", "--wl-store"]),
            "image": ("/usr/bin/wl-paste", ["wl-paste", "--type", "image/png", "--watch",
                                            "/usr/local/bin/clipse", "--wl-store"]),
            "persist": ("/usr/bin/wl-clip-persist", ["wl-clip-persist", "--clipboard", "regular",
                                                   "--all-mime-type-regex", "^(?!x-kde-passwordManagerHint).+"]),
        }
        # Test real shared argv construction before replacing its provider lookup.
        with mock.patch.dict(helpers["provider_commands"].__globals__,
                             {"require_config": mock.Mock()}), \
             mock.patch.object(os.path, "isfile", return_value=True), \
             mock.patch.object(os.path, "lexists", side_effect=lambda path: path == "/usr/bin/wl-clip-persist"), \
             mock.patch.object(os, "access", return_value=True):
            self.assertEqual(helpers["provider_commands"](), commands)
        helpers["provider_commands"] = lambda: commands
        helpers["check_processes"] = mock.Mock()
        for grant in (b"", b"start"):
            with self.subTest(grant=grant), tempfile.TemporaryDirectory() as runtime:
                fd, writer = os.pipe()
                self.addCleanup(os.close, writer)
                gate = mock.MagicMock()
                gate.__enter__.return_value.recv.return_value = grant
                with mock.patch.dict(os.environ), mock.patch.object(outputs, "clipboard_helpers", return_value=helpers), \
                     mock.patch.object(outputs, "compositor_fd", return_value=fd), \
                     mock.patch.object(outputs, "pinned_identity", return_value="123:45"), \
                     mock.patch.object(outputs, "refuse_clipboard_incumbents"), \
                     mock.patch.object(outputs.socket, "socket", return_value=gate), \
                     mock.patch.object(outputs, "peer", return_value=(20, os.getuid(), 0)), \
                     mock.patch.object(outputs, "notify_ready") as ready, \
                     mock.patch.object(os, "pidfd_open", side_effect=lambda _: os.open("/dev/null", os.O_RDONLY)), \
                     mock.patch.object(subprocess, "Popen", side_effect=[
                         mock.Mock(pid=1234), FileNotFoundError("fixture image provider disappeared")
                     ]) as spawn:
                    values = [runtime, "s", "wayland-1", "s1"]
                    if not grant:
                        with self.assertRaisesRegex(RuntimeError, "submission was not confirmed"):
                            outputs.run_clipboard(values, "fixture.service", "123:45")
                        spawn.assert_not_called()
                    else:
                        with self.assertRaisesRegex(FileNotFoundError, "image provider"):
                            outputs.run_clipboard(values, "fixture.service", "123:45")
                        self.assertEqual([call.args[0] for call in spawn.call_args_list],
                                         [commands["text"][1], commands["image"][1]])
                        self.assertEqual(len(spawn.call_args_list[0].kwargs["pass_fds"]), 1)
                    ready.assert_not_called()

    def test_idle_lost_create_reply_fences_status_toggle_and_start(self):
        owned, uncertain = {}, set()
        with mock.patch.object(outputs, "refuse_known_incumbent"), \
             mock.patch.object(outputs, "pinned_identity", return_value="123:45"), \
             mock.patch.object(outputs, "submit_worker", side_effect=subprocess.TimeoutExpired("run", 12)) as start, \
             mock.patch.object(outputs, "stop_worker") as stop:
            for operation in ("idle-start", "idle-status", "idle-toggle", "idle-start"):
                with self.assertRaisesRegex(RuntimeError, "submission unconfirmed"):
                    outputs.idle_request(operation, "anchor.service", owned, uncertain, 10)
            start.assert_called_once_with("idle", "anchor.service", "123:45")
            stop.assert_not_called()

    def test_idle_loaded_under_foreign_anchor_is_not_stopped(self):
        states = {"LoadState": "loaded", "ActiveState": "active", "SubState": "running",
                  "Transient": "yes", "BindsTo": "foreign.service"}
        with mock.patch.object(outputs, "unit_properties",
                               return_value=(subprocess.CompletedProcess([], 0), states)), \
             mock.patch.object(outputs, "stop_worker") as stop:
            for operation in ("idle-status", "idle-toggle"):
                with self.assertRaisesRegex(RuntimeError, "cannot verify ownership"):
                    outputs.idle_request(operation, "anchor.service", {"idle": "known.service"}, set(), 10)
            stop.assert_not_called()

    def test_idle_gone_is_failed_not_off_and_can_be_explicitly_started(self):
        owned = {"idle": "gone.service"}
        with mock.patch.object(outputs, "unit_properties",
                               return_value=(subprocess.CompletedProcess([], 4),
                                             {"LoadState": "not-found", "ActiveState": "inactive"})), \
             mock.patch.object(outputs, "pinned_identity", return_value="123:45"), \
             mock.patch.object(outputs, "refuse_known_incumbent"), \
             mock.patch.object(outputs, "stop_worker") as stop, \
             mock.patch.object(outputs, "submit_worker", return_value="new.service") as start:
            self.assertEqual(outputs.idle_request("idle-status", "anchor.service", owned, set(), 10), "failed")
            self.assertEqual(outputs.idle_request("idle-start", "anchor.service", owned, set(), 10), "pending")
            start.assert_called_once_with("idle", "anchor.service", "123:45")
            stop.assert_not_called()
            self.assertEqual(owned, {"idle": "new.service"})

    def test_idle_worker_binds_exact_compositor_and_config_without_fallback(self):
        with tempfile.TemporaryDirectory() as runtime:
            config = Path(runtime) / "config"
            personal = config / "hypr/hypridle.conf"
            personal.parent.mkdir(parents=True)
            personal.write_text("# personal")
            host = config / "dragon/hypridle-host.conf"
            host.parent.mkdir()
            calls = [(None, personal), ("# host", host), ("broken", None)]
            for contents, wanted in calls:
                if contents == "broken":
                    host.unlink()
                    host.symlink_to(config / "missing")
                elif contents:
                    host.write_text(contents)
                end, alive = os.pipe()
                try:
                    with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": str(config)}), \
                         mock.patch.object(outputs, "compositor_fd", return_value=end), \
                         mock.patch.object(outputs, "pinned_identity", return_value="123:45"), \
                         mock.patch.object(outputs, "refuse_known_incumbent"), \
                         mock.patch.object(outputs.subprocess, "Popen", side_effect=RuntimeError("fixture exec")) as spawn:
                        with self.assertRaisesRegex(ValueError if wanted is None else RuntimeError,
                                                    "missing or unreadable" if wanted is None else "fixture exec"):
                            outputs.run_idle([runtime, "s", "wayland-1", "session"], "123:45")
                        if wanted is None:
                            spawn.assert_not_called()
                        else:
                            self.assertEqual(spawn.call_args.args[0], ["hypridle", "-c", str(wanted)])
                            self.assertEqual(len(spawn.call_args.kwargs["pass_fds"]), 1)
                finally:
                    os.close(alive)
            self.assertEqual(personal.read_text(), "# personal")
            end, alive = os.pipe()
            try:
                with mock.patch.object(outputs, "compositor_fd", return_value=end), \
                     mock.patch.object(outputs, "pinned_identity", return_value="123:46"), \
                     mock.patch.object(outputs.subprocess, "Popen") as spawn:
                    with self.assertRaisesRegex(RuntimeError, "compositor process changed"):
                        outputs.run_idle([runtime, "s", "wayland-1", "session"], "123:45")
                    spawn.assert_not_called()
            finally:
                os.close(alive)

    def test_idle_worker_confirms_exec_then_leaves_when_compositor_exits(self):
        with tempfile.TemporaryDirectory() as runtime, \
             subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE, text=True) as provider:
            config = Path(runtime) / ".config/hypr"
            config.mkdir(parents=True)
            (config / "hypridle.conf").write_text("# idle fixture")
            end, alive = os.pipe()
            ready = threading.Event()
            errors = []

            def serve():
                try:
                    outputs.run_idle([runtime, "s", "wayland-1", "session"], "123:45")
                except Exception as error:
                    errors.append(error)

            with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": str(config.parent)}), \
                 mock.patch.object(outputs, "compositor_fd", return_value=end), \
                 mock.patch.object(outputs, "pinned_identity", return_value="123:45"), \
                 mock.patch.object(outputs, "refuse_known_incumbent"), \
                 mock.patch.object(outputs.subprocess, "Popen", return_value=provider), \
                 mock.patch.object(outputs, "notify_ready", side_effect=ready.set):
                worker = threading.Thread(target=serve, daemon=True)
                worker.start()
                try:
                    self.assertTrue(ready.wait(2))
                    self.assertIsNone(provider.poll())
                    self.assertTrue(worker.is_alive())
                finally:
                    os.close(alive)
                    worker.join(2)
                    provider.stdin.write("\n")  # No service manager in this fixture; reap the child here.
                    provider.stdin.flush()
                self.assertFalse(worker.is_alive())
                self.assertEqual(errors, [])

    def test_start_admission_precedes_manager_changes_and_restart_is_scoped(self):
        with tempfile.TemporaryDirectory() as runtime:
            env = dict(zip(outputs.IDENTITY, [runtime, "hypr-abc", "wayland-1", "s1"], strict=True))
            with mock.patch.dict(os.environ, env), \
                 mock.patch.object(desktop.subprocess, "run",
                                    side_effect=[subprocess.CompletedProcess([], 0, "123:45\n"),
                                                 subprocess.CalledProcessError(1, "claim")]) as run, \
                 mock.patch.object(desktop.sys, "argv", ["desktop", "start"]):
                with self.assertRaisesRegex(RuntimeError, "no new shared desktop owners"):
                    desktop.main()
                self.assertEqual([args[0][1] for args, _ in run.call_args_list], ["identify", "claim"])
            with mock.patch.dict(os.environ, env), \
                 mock.patch.object(desktop.subprocess, "run") as run, \
                 mock.patch.object(desktop.sys, "argv", ["desktop", "restart"]):
                desktop.main()
                self.assertEqual([args[0][1:] for args, _ in run.call_args_list], [["restart"]])

    def test_worker_launch_is_unique_bound_and_uses_the_callers_environment(self):
        with mock.patch.dict(os.environ, {"WAYLAND_DISPLAY": "wayland-pinned"}, clear=True), \
             mock.patch.object(outputs.subprocess, "run") as run:
            one = outputs.submit_worker("monitors", "dragon-output-owner-test.service")
            two = outputs.submit_worker("monitors", "dragon-output-owner-test.service")
        self.assertNotEqual(one, two)
        command = run.call_args_list[0].args[0]
        self.assertIn(f"--unit={one}", command)
        self.assertIn("--property=BindsTo=dragon-output-owner-test.service", command)
        self.assertIn("--property=After=dragon-output-owner-test.service", command)
        self.assertIn("--property=KillMode=control-group", command)
        self.assertIn("--property=Restart=on-failure", command)
        self.assertIn("--no-block", command)
        self.assertIn("--setenv=WAYLAND_DISPLAY=wayland-pinned", command)
        self.assertTrue(any(arg.startswith("--property=UnsetEnvironment=") and
                            "HYPRLAND_INSTANCE_SIGNATURE" in arg for arg in command))
        self.assertEqual(command[-2:], ["run", "monitors"])

    def test_active_enabled_or_queued_fixed_monitor_is_refused_not_adopted(self):
        for properties in ("ActiveState=active\nUnitFileState=static\n",
                           "ActiveState=inactive\nUnitFileState=enabled\n",
                           "ActiveState=inactive\nUnitFileState=static\nWantedBy=graphical-session.target\n",
                           "ActiveState=inactive\nUnitFileState=static\nJob=42\n"):
            with self.subTest(properties=properties), \
                 mock.patch.object(outputs, "LEGACY", {"monitors": "dynamic-monitors.service"}), \
                 mock.patch.object(outputs, "ctl", return_value=subprocess.CompletedProcess(
                     [], 0, "LoadState=loaded\n" + properties)), \
                 mock.patch.object(outputs, "transient") as transient:
                with self.assertRaisesRegex(RuntimeError, "approved cutover"):
                    outputs.dispatch("start", "anchor.service", {}, set())
                transient.assert_not_called()

    def test_incumbent_query_timeout_does_not_poison_retry(self):
        owned, uncertain = {}, set()
        absent = subprocess.CompletedProcess([], 4, "LoadState=not-found\nActiveState=inactive\n")
        with mock.patch.object(outputs, "LEGACY", {"monitors": "dynamic-monitors.service"}), \
             mock.patch.object(outputs, "ctl", side_effect=[subprocess.TimeoutExpired("show", 12), absent]), \
             mock.patch.object(outputs, "transient") as submit:
            with self.assertRaisesRegex(RuntimeError, "monitors.*show"):
                outputs.dispatch("start", "anchor.service", owned, uncertain)
            submit.assert_not_called()
            outputs.dispatch("start", "anchor.service", owned, uncertain)
            submit.assert_called_once()
        self.assertIn("monitors", owned)
        self.assertEqual(uncertain, set())

    def test_uncertain_creation_never_submits_a_second_monitor(self):
        owned, uncertain = {}, set()
        with mock.patch.object(outputs, "refuse_known_incumbent"), \
             mock.patch.object(outputs, "submit_worker", side_effect=[
            subprocess.TimeoutExpired("transient monitor", 12), "owned-workspace.service"
        ]) as spawn:
            with self.assertRaisesRegex(RuntimeError, "monitors: transient creation outcome uncertain"):
                outputs.dispatch("start", "anchor.service", owned, uncertain)
            with self.assertRaisesRegex(RuntimeError, "previous creation outcome uncertain"):
                outputs.dispatch("start", "anchor.service", owned, uncertain)
        self.assertEqual(spawn.call_count, 2)  # Workspace progressed independently.
        self.assertEqual(owned, {"workspace": "owned-workspace.service"})
        self.assertEqual(uncertain, {"monitors"})

    def test_restart_does_not_replace_a_worker_if_stop_is_unconfirmed(self):
        owned = {"monitors": "owned-monitor.service", "workspace": "owned-workspace.service"}
        failed = subprocess.CompletedProcess([], 1, "", "stop denied")
        still_loaded = subprocess.CompletedProcess([], 0, "loaded\n", "")
        stopped = subprocess.CompletedProcess([], 0, "", "")
        with mock.patch.object(outputs, "refuse_known_incumbent"), \
             mock.patch.object(outputs, "ctl", side_effect=[failed, still_loaded, stopped]) as ctl, \
             mock.patch.object(outputs, "submit_worker", return_value="new-workspace.service") as spawn:
            with self.assertRaisesRegex(RuntimeError, "stop denied"):
                outputs.dispatch("restart", "anchor.service", owned, set())
        self.assertEqual(ctl.call_args_list[0].args, ("stop", "owned-monitor.service"))
        spawn.assert_called_once_with("workspace", "anchor.service")
        self.assertEqual(owned, {"monitors": "owned-monitor.service", "workspace": "new-workspace.service"})

    def test_only_matching_compositor_can_request_work_and_exit_without_manager_stops(self):
        values = ["/fixture/runtime", "hypr-current", "wayland-1", "s1"]
        end, vanish = os.pipe()
        ready = threading.Event()
        address = f"\0dragon-output-fixture-{os.getpid()}"
        errors = []

        def supervise():
            try:
                outputs.serve(values, "fixture", "123:45")
            except Exception as error:
                errors.append(error)

        def send(op, identity, *binding):
            with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
                client.settimeout(2)
                client.connect(address)
                client.sendall(json.dumps([op, identity, *binding]).encode())
                return client.recv(4096).decode()

        with mock.patch.object(outputs, "address", return_value=address), \
             mock.patch.object(outputs, "compositor_fd", return_value=end), \
             mock.patch.object(outputs, "pinned_identity", return_value="123:45"), \
             mock.patch.object(outputs, "notify_ready", side_effect=ready.set), \
             mock.patch.object(outputs, "refuse_known_incumbent"), \
             mock.patch.object(outputs, "peek_worker") as peek, \
             mock.patch.object(outputs, "submit_worker",
                               side_effect=["owned-monitor.service", "owned-workspace.service"]), \
             mock.patch.object(outputs, "ctl", return_value=subprocess.CompletedProcess([], 0)) as ctl:
            thread = threading.Thread(target=supervise, daemon=True)
            thread.start()
            try:
                self.assertTrue(ready.wait(2))
                self.assertIn("another compositor", send("restart", [*values[:1], "stale", *values[2:]]))
                self.assertIn("invocation does not match", send("start", values))
                self.assertIn("invocation does not match", send("verify", values, "other", "123:45"))
                self.assertIn("another compositor process", send("verify", values, "fixture", "123:46"))
                self.assertEqual(send("verify", values, "fixture", "123:45"), "ok")
                self.assertEqual(send("start", values, "fixture", "123:45"), "ok")
                self.assertEqual(send("hotplug", values), "ok")
                self.assertEqual(send("peek", values), "ok")
            finally:
                os.close(vanish)
                thread.join(2)
            self.assertFalse(thread.is_alive())
            self.assertEqual(errors, [])
            peek.assert_called_once_with("owned-workspace.service")
            self.assertEqual([call.args for call in ctl.call_args_list], [
                ("--no-block", "try-restart", "owned-monitor.service"),
            ])

    def test_pidfd_pins_the_compositor_and_refuses_mixed_socket_peers(self):
        with tempfile.TemporaryDirectory(prefix="out-") as runtime:
            path = Path(runtime) / "hypr" / "s" / ".socket2.sock"
            path.parent.mkdir(parents=True)
            command = path.with_name(".socket.sock")
            display = Path(runtime) / "wayland-1"
            with subprocess.Popen([sys.executable, "-c", COMPOSITOR, path, command, display], text=True,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE) as process:
                try:
                    self.assertEqual(process.stdout.readline().strip(), "ready")
                    values = [runtime, "s", display.name, "session"]
                    fd = outputs.compositor_fd(values)
                    try:
                        self.assertFalse(os.get_inheritable(fd))
                        for endpoint in (display, command):
                            with self.subTest(endpoint=endpoint.name), \
                                 socket.socket(socket.AF_UNIX) as other:
                                original = endpoint.with_suffix(".old")
                                endpoint.rename(original)
                                try:
                                    other.bind(str(endpoint))
                                    other.listen()
                                    with self.assertRaisesRegex(ValueError, "belongs to another compositor"):
                                        outputs.compositor_fd(values)
                                finally:
                                    original.replace(endpoint)
                        path.unlink()
                        outputs.live(fd)  # Removing the discovery pathname is not process death.
                        process.stdin.close()
                        self.assertEqual(process.wait(timeout=2), 0)
                        with self.assertRaisesRegex(RuntimeError, "compositor has already exited"):
                            outputs.live(fd)
                    finally:
                        os.close(fd)
                finally:
                    process.stdin.close()

    def test_peek_only_signals_the_pinned_invocation_after_sigusr1_is_blocked(self):
        fixture = """
import signal, sys
print('started', flush=True)
sys.stdin.readline()
signals = {signal.SIGUSR1}
signal.pthread_sigmask(signal.SIG_BLOCK, signals)
print('blocked', flush=True)
sys.stdin.readline()
print(int(signal.sigwait(signals)), flush=True)
"""
        invocation = "a" * 32
        with subprocess.Popen([sys.executable, "-c", fixture], text=True,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              env={**os.environ, "INVOCATION_ID": invocation}) as process:
            try:
                self.assertEqual(process.stdout.readline().strip(), "started")
                executable = os.readlink(f"/proc/{process.pid}/exe")
                states = {"MainPID": str(process.pid), "InvocationID": invocation}
                with mock.patch.object(outputs, "WORKSPACE_BINARY", executable), \
                     mock.patch.object(outputs, "unit_properties",
                                       return_value=(subprocess.CompletedProcess([], 0), states)):
                    with self.assertRaisesRegex(RuntimeError, "not ready"):
                        outputs.peek_worker("owned-workspace.service")
                    process.stdin.write("\n")
                    process.stdin.flush()
                    self.assertEqual(process.stdout.readline().strip(), "blocked")
                    states["InvocationID"] = "b" * 32
                    with self.assertRaisesRegex(RuntimeError, "not ready"):
                        outputs.peek_worker("owned-workspace.service")
                    states["InvocationID"] = invocation
                    outputs.peek_worker("owned-workspace.service")
                    process.stdin.write("\n")
                    process.stdin.flush()
                    self.assertTrue(select.select([process.stdout], [], [], 2)[0])
                    self.assertEqual(process.stdout.readline().strip(), str(signal.SIGUSR1.value))
                self.assertEqual(process.wait(timeout=2), 0)
            finally:
                if process.poll() is None:
                    process.terminate()

    def test_workspace_worker_cannot_overlap_an_old_anchor_worker(self):
        with tempfile.TemporaryDirectory() as runtime:
            lock = os.open(Path(runtime) / "dragon-session-workspace.lock",
                           os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
            end, live = os.pipe()
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with mock.patch.object(outputs, "compositor_fd", return_value=end), \
                     mock.patch.object(Path, "is_file", return_value=True), \
                     mock.patch.object(outputs.os, "execv") as run:
                    with self.assertRaises(BlockingIOError):
                        outputs.run_worker("workspace", [runtime, "s", "wayland-1", "session"])
                    run.assert_not_called()
            finally:
                os.close(live)
                os.close(lock)


if __name__ == "__main__":
    unittest.main()
