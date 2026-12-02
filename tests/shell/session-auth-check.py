"""Check desktop startup admission and auth without a live manager or bus."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
from io import StringIO
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
DESKTOP = runpy.run_path(str(ROOT / "packages/hyprland/.local/bin/dragon-desktop-session"))
KEYRING = "gnome-keyring-daemon.socket"
GCR = "gcr-ssh-agent.socket"
SHUTDOWN = "shutdown.target"
UNITS = {
    KEYRING: ("keyring/control", "gnome-keyring-daemon.service"),
    GCR: ("gcr/ssh", "gcr-ssh-agent.service"),
}
START = ["systemctl", "--user", "--job-mode=fail", "start", "--"]


class Manager:
    def __init__(self, runtime):
        self.runtime = Path(runtime)
        self.changed = {}
        self.missing = set()
        self.duplicate = set()
        self.fail_start = False
        self.inspected = []
        self.starts = []

    def __call__(self, argv, **kwargs):
        if argv[:3] == ["systemctl", "--user", "show"]:
            unit = argv[-1]
            self.inspected.append(unit)
            fields = dict.fromkeys((arg.split("=", 1)[1] for arg in argv[3:-2]
                                    if arg.startswith("--property=")), "")
            fields.update(Id=unit, LoadState="loaded", ActiveState="inactive",
                          UnitFileState="static", FragmentPath=f"/usr/lib/systemd/user/{unit}",
                          Transient="no", NeedDaemonReload="no", Job="0")
            if unit in UNITS:
                path, service = UNITS[unit]
                fields.update(Listen=f"{self.runtime / path} (Stream)", Accept="no", Triggers=service,
                              Conflicts=SHUTDOWN)
            for socket, (_, service) in UNITS.items():
                if unit == service:
                    fields.update(Requires=socket, Conflicts=SHUTDOWN)
            if unit == "app.slice":
                fields.update(ActiveState="active", Requires="-.slice", Conflicts=SHUTDOWN)
            if unit == "-.slice":
                fields.update(ActiveState="active", FragmentPath="", UnitFileState="")
            fields.update(self.changed.get(unit, {}))
            if unit in self.missing:
                fields.pop("Job")
            reply = "".join(f"{key}={value}\n" for key, value in fields.items())
            if unit in self.duplicate:
                reply += "Job=0\n"
            return subprocess.CompletedProcess(argv, 0, stdout=reply)
        if set(UNITS).intersection(argv):
            if argv[:-1] != START or argv[-1] not in UNITS:
                raise AssertionError(f"unexpected auth mutation: {argv}")
            self.starts.append(argv)
            if self.fail_start:
                raise subprocess.CalledProcessError(1, argv)
        return subprocess.CompletedProcess(argv, 0, stdout="42:77\n")


class DesktopAuthChecks(unittest.TestCase):
    def test_agent_selection_stays_local_to_the_graphical_session(self):
        cases = (
            ("vendor endpoint", "{runtime}/gcr/ssh", True),
            ("personal endpoint", "/fixture/personal.sock", False),
            ("forwarded endpoint", "/fixture/forwarded/agent.42", False),
            ("explicit opt-out", "", False),
            ("unexpanded legacy value", "${XDG_RUNTIME_DIR}/gcr/ssh", False),
            ("unset outside Lua startup", None, False),
        )
        for label, agent, start_gcr in cases:
            with self.subTest(selection=label), TemporaryDirectory(prefix="session-auth-") as runtime:
                session = dict(XDG_RUNTIME_DIR=runtime, WAYLAND_DISPLAY="wayland-0",
                               HYPRLAND_INSTANCE_SIGNATURE="fixture", XDG_SESSION_ID="fixture")
                if agent is not None:
                    session["SSH_AUTH_SOCK"] = agent.replace("{runtime}", runtime)
                manager = Manager(runtime)
                with patch.dict(os.environ, session, clear=True), \
                      patch.object(sys, "argv", ["dragon-desktop-session", "start"]), \
                     patch.object(subprocess, "run", side_effect=manager) as run, patch("builtins.print"):
                    DESKTOP["main"]()
                    self.assertEqual(os.environ.get("SSH_AUTH_SOCK"), session.get("SSH_AUTH_SOCK"))

                commands = [call.args[0] for call in run.call_args_list]
                for prefix in (["systemctl", "--user", "import-environment"],
                               ["dbus-update-activation-environment"]):
                    imports = [argv for argv in commands if argv[:len(prefix)] == prefix]
                    self.assertEqual(len(imports), 1)
                    self.assertEqual(set(imports[0][len(prefix):]), session.keys() - {"SSH_AUTH_SOCK"})
                expected = [START + [KEYRING]]
                if start_gcr:
                    expected.append(START + [GCR])
                self.assertEqual(manager.starts, expected)
                self.assertEqual(GCR in manager.inspected, start_gcr)
                self.assertEqual(UNITS[GCR][1] in manager.inspected, start_gcr)

    def test_active_vendor_socket_and_service_are_left_alone(self):
        with TemporaryDirectory(prefix="session-auth-") as runtime:
            manager = Manager(runtime)
            for unit in (KEYRING, UNITS[KEYRING][1]):
                manager.changed[unit] = {"ActiveState": "active"}
            with patch.object(subprocess, "run", side_effect=manager):
                self.assertFalse(DESKTOP["auth_socket_needs_start"](KEYRING, Path(runtime)))
            self.assertEqual(manager.inspected, [KEYRING, UNITS[KEYRING][1]])
            self.assertEqual(manager.starts, [])

    def test_accepts_known_layout_and_active_slice_dependency(self):
        with TemporaryDirectory(prefix="session-auth-") as runtime:
            manager = Manager(runtime)
            manager.changed[GCR] = {"FragmentPath": f"/lib/systemd/user/{GCR}", "Wants": "app.slice"}
            with patch.object(subprocess, "run", side_effect=manager):
                self.assertTrue(DESKTOP["auth_socket_needs_start"](GCR, Path(runtime)))
            self.assertCountEqual(manager.inspected, [GCR, UNITS[GCR][1], SHUTDOWN, "app.slice", "-.slice"])

    def test_refuses_overrides_unstable_state_and_stop_or_activation_edges(self):
        service = UNITS[KEYRING][1]
        cases = (
            (KEYRING, "Id", "personal.socket"),
            (KEYRING, "FragmentPath", f"/etc/systemd/user/{KEYRING}"),
            (KEYRING, "FragmentPath", "/usr/lib/systemd/user/other.socket"),
            (KEYRING, "LoadState", "masked"),
            (KEYRING, "UnitFileState", "linked"),
            (KEYRING, "DropInPaths", "/fixture/socket.d/override.conf"),
            (KEYRING, "NeedDaemonReload", "yes"),
            (KEYRING, "Transient", "yes"),
            (KEYRING, "SourcePath", "/fixture/generator"),
            (KEYRING, "Following", "another.socket"),
            (KEYRING, "Listen", "/fixture/wrong (Stream)"),
            (KEYRING, "Triggers", "another.service"),
            (KEYRING, "Accept", "yes"),
            (KEYRING, "Job", "92"),
            (KEYRING, "ActiveState", "activating"),
            (KEYRING, "Conflicts", "personal.service"),
            (KEYRING, "ConflictedBy", "personal.service"),
            (KEYRING, "Wants", "personal.service"),
            (KEYRING, "OnFailure", "personal.service"),
            (service, "DropInPaths", "/fixture/service.d/override.conf"),
            (service, "Job", "93"),
            (service, "ActiveState", "active"),
            (service, "Requires", "personal.service"),
            (SHUTDOWN, "ActiveState", "active"),
            (SHUTDOWN, "Job", "94"),
            (SHUTDOWN, "ConsistsOf", "personal.service"),
            (SHUTDOWN, "PropagatesStopTo", "personal.service"),
        )
        with TemporaryDirectory(prefix="session-auth-") as runtime:
            for unit, field, value in cases:
                with self.subTest(unit=unit, field=field, value=value):
                    manager = Manager(runtime)
                    manager.changed[unit] = {field: value}
                    with patch.object(subprocess, "run", side_effect=manager):
                        with self.assertRaises(ValueError):
                            DESKTOP["auth_socket_needs_start"](KEYRING, Path(runtime))
                    self.assertEqual(manager.starts, [])
                    self.assertNotIn("personal.service", manager.inspected)

    def test_incomplete_or_duplicate_reply_is_not_idle_evidence(self):
        with TemporaryDirectory(prefix="session-auth-") as runtime:
            for condition in ("missing", "duplicate"):
                manager = Manager(runtime)
                getattr(manager, condition).add(KEYRING)
                with self.subTest(condition=condition), patch.object(subprocess, "run", side_effect=manager):
                    with self.assertRaisesRegex(ValueError, "manager reply"):
                        DESKTOP["auth_socket_needs_start"](KEYRING, Path(runtime))

    def test_inactive_socket_with_existing_endpoint_is_not_replaced(self):
        with TemporaryDirectory(prefix="session-auth-") as runtime:
            runtime = Path(runtime)
            endpoint = runtime / "keyring/control"
            endpoint.parent.mkdir()
            endpoint.symlink_to("missing")
            with patch.object(subprocess, "run", side_effect=Manager(runtime)):
                with self.assertRaisesRegex(ValueError, "endpoint already exists"):
                    DESKTOP["auth_socket_needs_start"](KEYRING, runtime)
            self.assertTrue(endpoint.is_symlink())

    def test_conflicting_start_is_not_retried_or_replaced(self):
        with TemporaryDirectory(prefix="session-auth-") as runtime:
            manager = Manager(runtime)
            manager.fail_start = True
            session = dict(XDG_RUNTIME_DIR=runtime, WAYLAND_DISPLAY="wayland-0",
                           HYPRLAND_INSTANCE_SIGNATURE="fixture", XDG_SESSION_ID="fixture")
            with patch.dict(os.environ, session, clear=True), \
                 patch.object(sys, "argv", ["dragon-desktop-session", "start"]), \
                 patch.object(subprocess, "run", side_effect=manager), patch("builtins.print"):
                with self.assertRaisesRegex(RuntimeError, "owner requests failed: " + KEYRING):
                    DESKTOP["main"]()
                with self.assertRaisesRegex(RuntimeError, "explicit reconciliation required"):
                    DESKTOP["main"]()
            self.assertEqual(manager.starts, [START + [KEYRING]])
            state = json.loads((Path(runtime) / "dragon-desktop-startup.json").read_text())
            self.assertTrue(state["pending"])


class DevVmStartupChecks(unittest.TestCase):
    """The launcher publishes a real private record; external observations are local fixtures."""

    def setUp(self):
        self.home = Path(self.enterContext(TemporaryDirectory(prefix="vm-core-")))
        self.runtime = self.home / "run"
        self.runtime.mkdir(mode=0o700)
        self.state = self.runtime / "dragonarchy-desktop"
        self.state.mkdir(mode=0o700)
        self.record = self.state / "owner.json"
        self.startup = self.runtime / "dragon-desktop-startup.json"
        self.bin = self.home / ".local/bin"
        self.bin.mkdir(parents=True)
        self.toggle = self.bin / "dragonarchy-desktop"
        self.toggle.touch(mode=0o700)
        self.boot = self.home / "boot-id"
        self.boot.write_text("a" * 32)
        self.machine = self.home / "machine-id"
        self.machine.write_text("b" * 32)
        self.marker = self.home / "quiet-orbit-machine-id"
        self.marker.write_text("dev-vm " + self.machine.read_text() + "\n")
        self.keyboard = self.home / "keyboard.lua"
        keyboard = ROOT / "infra/ansible/roles/keyboard/templates/keyboard.lua.j2"
        self.keyboard.write_text(keyboard.read_text().replace("{{ keyboard_xkb_layout }}", "us")
                                 .replace("{{ keyboard_xkb_variant }}", ""))
        self.config = self.home / ".config"
        self.alias_target = self.config / "hypr/hyprland.lua"
        self.vm = runpy.run_path(str(ROOT / "packages/quiet-orbit/.local/bin/dragonarchy-desktop"))["main"].__globals__
        self.outputs = runpy.run_path(str(ROOT / "packages/hyprland/.local/bin/dragon-session-outputs"))["main"].__globals__
        self.launch = dict(nonce="c" * 32, boot=self.boot.read_text(), session="c2", vt="1",
                           launcher="12:30", leader="11:29", owner=None)
        self.owner = dict(bind="d" * 32, unit="e" * 32, watchdog="13:31", compositor="14:32",
                          signature="fixture", display="wayland-7")
        (self.state / (self.launch["nonce"] + ".lua")).symlink_to(self.alias_target)
        self.save_launch()
        self.cgroup = "/fixture/" + self.vm["WM"]
        self.env = dict(HOME=str(self.home), PATH=str(self.bin), XDG_RUNTIME_DIR=str(self.runtime),
                        XDG_SESSION_ID="c2", HYPRLAND_INSTANCE_SIGNATURE="fixture", WAYLAND_DISPLAY="wayland-7",
                        INVOCATION_ID=self.owner["unit"], **self.vm["VM_HYPR_ENV"])
        self.calls = []
        self.error = None
        self.lose = None
        trusted_file, trusted_dir = self.vm["trusted_file"], self.vm["trusted_dir"]
        uid = os.getuid()
        self.enterContext(patch.dict(self.vm, UID=uid, HOME=self.home, CONFIG=self.config, PROFILE=self.marker,
                                     KEYBOARD=self.keyboard, MACHINE_ID=self.machine, BOOT_ID=self.boot,
                                     HYPR_CONFIG=self.alias_target, RUNTIME=self.runtime, RECORD=self.record,
                                     STATE=self.state, user_bus=lambda: True, live_owner=self.observe,
                                     proc_cgroup=lambda _: self.cgroup,
                                     trusted_file=lambda path, *_, **kw: trusted_file(path, uid, **kw),
                                     trusted_dir=lambda info, path, *_, **kw: trusted_dir(info, path, uid, **kw)))
        self.enterContext(patch.object(self.vm["platform"], "freedesktop_os_release",
                                       return_value={"ID": "ubuntu", "VERSION_ID": "26.04"}))
        self.enterContext(patch.object(self.vm["pwd"], "getpwuid",
                                       return_value=SimpleNamespace(pw_name="ubuntu", pw_dir=str(self.home))))
        self.enterContext(patch.dict(DESKTOP["main"].__globals__, BIN=self.bin,
                                     VM_TOGGLE=self.toggle, VM_PROFILE=self.marker,
                                     OUTPUTS=self.bin / "dragon-session-outputs"))
        self.enterContext(patch.dict(self.outputs, VM_TOGGLE=self.toggle, VM_PROFILE=self.marker))
        self.enterContext(patch.dict(os.environ, self.env, clear=True))
        self.enterContext(patch.object(subprocess, "run", side_effect=self.run_command))

    def save_launch(self, **fields):
        staging = self.state / ".fixture-record"
        staging.touch(mode=0o600)
        staging.write_text(json.dumps(self.launch | fields))
        staging.replace(self.record)

    def ticket(self):
        return f'{self.launch["nonce"]}:{self.owner["unit"]}:{self.owner["compositor"]}'

    def observe(self, record, *, vm_core, settling=False):
        self.assertTrue(vm_core)
        self.assertFalse(settling)
        self.assertEqual(record["nonce"], self.launch["nonce"])
        return self.owner

    def run_command(self, command, **_):
        program, *args = map(str, command)
        if program == str(self.toggle):
            with redirect_stdout(StringIO()) as reply, redirect_stderr(StringIO()) as error:
                status = self.vm["main"](args)
            if status:
                self.error = error.getvalue()
                raise subprocess.CalledProcessError(status, command)
            return subprocess.CompletedProcess(command, status, reply.getvalue())
        if self.lose == [program, *args]:
            raise subprocess.TimeoutExpired(command, 90)
        self.calls.append([Path(program).name, *args])
        if program.endswith("/dragon-session-outputs") and args[0] == "claim":
            self.outputs["verify_vm_claim"](args[3], args[2])
        return subprocess.CompletedProcess(command, 0, stdout=self.owner["compositor"] + "\n")

    def start(self):
        with patch.object(sys, "argv", ["dragon-desktop-session", "start"]), redirect_stdout(StringIO()):
            DESKTOP["main"]()

    def test_pending_launch_admits_only_core_requests_and_does_not_replay(self):
        def publish(_):
            self.assertFalse((self.runtime / "dragon-desktop-session.lock").exists())
            self.assertFalse(self.startup.exists())
            self.assertEqual(self.calls, [])
            self.save_launch(owner=self.owner)

        with patch.object(self.vm["time"], "sleep", side_effect=publish) as wait:
            self.start()
        wait.assert_called_once()
        attempt = json.loads(self.startup.read_text())
        token, compositor = attempt["token"], self.owner["compositor"]
        self.assertEqual(attempt["launch"], self.ticket())
        self.assertFalse(attempt["pending"])
        owner = "dragon-session-outputs"
        unit = ["systemctl", "--user", "--job-mode=fail", "start", "--"]
        self.assertEqual(self.calls, [
            [owner, "identify", compositor], [owner, "identify"],
            [owner, "claim", token, compositor, self.ticket()], [owner, "identify", compositor],
            [owner, "verify", token, compositor], ["theme-bootstrap"], [*unit, "dragon-hokum.service"],
            [owner, "hokum-reload"], [owner, "start", token, compositor],
            [owner, "clipboard-start", token, compositor], ["theme-bg-apply", "--startup"],
            [*unit, "elephant.service"], [*unit, "walker.service"],
            [owner, "orbit-start", token, compositor], [owner, "launcher-check"],
        ])
        self.calls.clear()
        self.start()
        self.assertEqual(self.calls, [
            [owner, "identify", compositor], [owner, "identify", compositor],
            [owner, "verify", token, compositor],
        ])

    def test_unverified_vm_never_claims_or_changes_the_manager(self):
        self.save_launch(owner=self.owner)
        cases = (
            ("direct", patch.object(self, "cgroup", "/fixture/session-c2.scope"), "explicitly launched"),
            ("ssh", patch.dict(os.environ, SSH_CONNECTION="fixture"), "explicitly launched"),
            ("mismatched invocation", patch.dict(os.environ, INVOCATION_ID="f" * 32), "match the confirmed"),
        )
        for label, change, reason in cases:
            with self.subTest(label=label), change, self.assertRaises(subprocess.CalledProcessError):
                self.start()
            self.assertIn(reason, self.error)
        self.marker.unlink()
        with self.assertRaises(subprocess.CalledProcessError):
            self.start()  # The VM-only toggle is still positive evidence.
        self.assertIn("quiet-orbit-machine-id", self.error)
        self.marker.write_text("dev-vm " + self.machine.read_text())
        original = self.keyboard.read_text()
        self.keyboard.write_text("invalid Lua")
        with self.assertRaises(subprocess.CalledProcessError):
            self.start()
        self.assertIn("invalid root-owned", self.error)
        self.keyboard.write_text(original)
        self.save_launch(boot="0" * 32, owner=self.owner)
        with self.assertRaises(subprocess.CalledProcessError):
            self.start()
        self.assertIn("stale", self.error)
        self.save_launch()
        with patch.object(self.vm["time"], "sleep", side_effect=lambda _: self.save_launch(nonce="f" * 32)), \
                self.assertRaises(subprocess.CalledProcessError):
            self.start()
        self.assertIn("launch changed", self.error)
        self.save_launch()
        with patch.object(self.vm["time"], "monotonic", side_effect=[0, 51]), \
                self.assertRaises(subprocess.CalledProcessError):
            self.start()
        self.assertIn("was not confirmed", self.error)
        self.assertFalse(self.startup.exists())
        self.assertEqual(self.calls, [])

    def test_lost_core_activation_is_not_replayed(self):
        self.save_launch(owner=self.owner)
        self.lose = [str(self.bin / "theme-bg-apply"), "--startup"]
        with self.assertRaisesRegex(RuntimeError, "wallpaper startup"), redirect_stderr(StringIO()):
            self.start()
        self.assertTrue(json.loads(self.startup.read_text())["pending"])
        self.calls.clear()
        with self.assertRaisesRegex(RuntimeError, "explicit reconciliation required"):
            self.start()
        self.assertEqual([argv[1] for argv in self.calls], ["identify", "identify", "verify"])

    def test_uncertain_display_publication_leaves_launch_pending(self):
        self.record.unlink()
        child = Mock(pid=12)
        child.poll.return_value = None
        session = {"Id": self.launch["session"]}
        variables = {"XDG_SESSION_ID": self.launch["session"], "PATH": "/usr/bin:/bin"}
        publish = Mock(side_effect=subprocess.TimeoutExpired("set-environment", 8))
        admission = Mock(return_value=set())
        with patch.object(subprocess, "Popen", return_value=child) as start, patch.dict(
                self.vm, prerequisites=lambda: None, no_desktop=lambda: variables,
                guard_preloader=lambda v: v["PATH"], guard_activation=admission,
                guard_runtime_inputs=lambda: None, guard_shared_teardown=lambda: None,
                caller=lambda **_: session, process=lambda _: (self.launch["launcher"], 1),
                origin=lambda _: {k: self.launch[k] for k in ("vt", "session", "leader")},
                manager_environment=lambda: variables, live_owner=lambda *_, **kw: self.owner,
                unit_command=publish), self.assertRaises(subprocess.TimeoutExpired):
            self.vm["enable"](session)
        publish.assert_called_once_with("set-environment", "WAYLAND_DISPLAY=wayland-7",
                                        "HYPRLAND_INSTANCE_SIGNATURE=fixture")
        self.assertEqual([call.args for call in admission.call_args_list],
                         [(variables["PATH"],), (variables["PATH"], "wayland-session-bindpid@12.service")])
        self.assertEqual(admission.call_args.kwargs, {"phase": "preloader"})
        self.assertEqual(start.call_args.kwargs["env"]["PATH"], variables["PATH"])
        self.assertEqual(start.call_args.kwargs["env"]["HYPRLAND_NO_SD_VARS"], "1")
        self.assertIsNone(self.vm["load_record"]()["owner"])
        self.assertFalse(self.startup.exists())
        self.assertEqual(self.calls, [["dragon-session-outputs", "identify", self.owner["compositor"]]] * 2)

    def test_workstation_controls_are_blocked_with_tools_present(self):
        for command in ("kitty", "pavucontrol", "nmtui", "blueman-manager", "thermal-profile-cycle",
                        "power-menu", "power-saving-mode", "uwsm", "hypridle"):
            (self.bin / command).touch(mode=0o700)
        action = ROOT / "packages/quiet-orbit/.local/bin/dragon-orbit-action"
        with patch.object(os, "execvp") as execute, redirect_stderr(StringIO()) as error:
            for name in ("1", "2", "3", "5", "6", "8", "11", "12", "brightness-up", "brightness-down"):
                with self.subTest(action=name), patch.object(sys, "argv", [str(action), name]), \
                        self.assertRaises(SystemExit) as result:
                    runpy.run_path(str(action))
                self.assertEqual(result.exception.code, 1)
            execute.assert_not_called()
        self.assertIn("unavailable in the dev-vm desktop", error.getvalue())
        with patch.object(sys, "argv", ["dragon-session-outputs", "idle-toggle"]), \
                self.assertRaisesRegex(RuntimeError, "idle is unavailable"):
            self.outputs["main"]()
        with patch.object(sys, "argv", ["dragon-session-outputs", "claim", "f" * 32, self.owner["compositor"]]), \
                self.assertRaisesRegex(ValueError, "bound UWSM startup"):
            self.outputs["main"]()
        power = runpy.run_path(str(ROOT / "scripts/theme-manager/power-menu"))
        with patch.object(sys, "argv", ["power-menu", "--action", "reboot"]), \
                self.assertRaisesRegex(RuntimeError, "Power and lock are unavailable"):
            power["main"]()
        self.assertEqual(self.calls, [])

    def test_scene_worker_uses_the_admitted_core_scene(self):
        name = "dragon-output-orbit-" + "7" * 32 + ".service"
        sockets = self.runtime / name.removesuffix(".service")
        sockets.mkdir(mode=0o700)
        scene = self.config / "quiet-orbit/orbit-core.plm"
        fd = os.open(self.state, os.O_RDONLY)
        select_scene = Mock(return_value=scene)
        admit = Mock(return_value="vm-core")
        with patch.object(os, "execv") as execute, patch.dict(
                self.outputs, compositor_fd=lambda _: fd, pinned_identity=lambda _: self.owner["compositor"],
                live=lambda _: None, owner_request=admit, orbit_scene=select_scene,
                refuse_orbit_incumbents=lambda *_: None):
            values = [str(self.runtime), "fixture", "wayland-7", "c2"]
            self.outputs["run_orbit"](values, name, self.owner["compositor"])
        admit.assert_called_once_with("orbit-admit", values, name, self.owner["compositor"])
        select_scene.assert_called_once_with(vm_core=True)
        execute.assert_called_once_with("/usr/local/bin/pleamar", ["pleamar", str(scene), "--answer-as", "orbit"])
        self.assertEqual(os.environ["PLEAMAR_NO_PORTAL"], "1")

    def packaged_graph(self):
        manager = SimpleNamespace(phase="preflight", overrides={}, enabled=True)
        vendor = self.home / "usr/lib/systemd/user"
        manager.etc = self.home / "etc/systemd/user"
        manager.bin = self.home / "usr/bin"
        xdg = self.home / "etc/xdg"
        fm, slice_, updater = "fumon.service", "background-graphical.slice", "xdg-user-dirs.service"
        graphical, pre = "graphical-session.target", "graphical-session-pre.target"
        packaged = {
            "uwsm": ("0.25.2+ds-1", [vendor / fm, vendor / slice_, manager.bin / "fumon"]),
            "xdg-user-dirs": ("0.19-1", [vendor / updater, manager.bin / "xdg-user-dirs-update",
                                       xdg / "autostart/xdg-user-dirs.desktop"]),
        }
        sha = {}
        for _, paths in packaged.values():
            for path in paths:
                # Byte witnesses are local fixture data; the real package
                # digests are validated separately from this fake manager.
                data = f"packaged fixture: {path.name}\n".encode()
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                if path.parent == manager.bin:
                    path.chmod(0o700)
                sha[path.name] = hashlib.sha256(data).hexdigest()
        for command in ("busctl", "notify-send"):
            (manager.bin / command).touch(mode=0o700)
        manager.links = {}
        for name, target in ((fm, graphical), (updater, pre)):
            link = manager.etc / (target + ".wants") / name
            link.parent.mkdir(parents=True)
            link.symlink_to(vendor / name)
            manager.links[name] = link
        fixed = {name: self.config / "systemd/user" / name for name in
                 ("dragon-hokum.service", "elephant.service", "walker.service")}
        for name, package in (("dragon-hokum.service", "hokum"), ("elephant.service", "hardware"),
                              ("walker.service", "hyprland")):
            path = fixed[name]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / "packages" / package / ".config/systemd/user" / name).read_bytes())
        for name in self.vm["OWNED_UNITS"] | {"wayland-session-shutdown.target"}:
            (vendor / name.replace("@hyprland.desktop", "@")).touch()

        graph = {
            graphical: dict(Wants=fm, RequisiteOf=fm, ConsistsOf=slice_),
            pre: dict(Wants=updater),
            fm: dict(Requires=f"{slice_} basic.target", Requisite=graphical, WantedBy=graphical,
                     Before="shutdown.target", After=f"{graphical} {slice_} basic.target",
                     Conflicts="shutdown.target", Result="success", Slice=slice_, UnitFileState="enabled"),
            slice_: dict(Requires="background.slice", RequiredBy=fm, PartOf=graphical,
                         Before=f"shutdown.target {fm} wayland-session-shutdown.target",
                         After=f"{graphical} background.slice", Conflicts="wayland-session-shutdown.target shutdown.target"),
            updater: dict(Requires="app.slice basic.target", Before=f"{pre} shutdown.target",
                          After="app.slice basic.target", Conflicts="shutdown.target", WantedBy=pre,
                          Slice="app.slice", Result="success", UnitFileState="enabled"),
            "walker.service": dict(Requires="elephant.service app.slice basic.target"),
        }
        manager.scope = (f"/user.slice/user-{os.getuid()}.slice/user@{os.getuid()}.service"
                         f"/background.slice/{slice_}/{fm}")

        def read(program, *args, **_):
            if program == "/usr/bin/dpkg-query":
                version, paths = packaged[args[-1]]
                if args[0] == "-W":
                    return "install ok installed\t" + version
                self.assertEqual(args[0], "-L")
                return "\n".join(map(str, paths))
            self.assertEqual(program, "/usr/bin/systemctl")
            self.assertEqual(args[:2], ("--user", "--no-pager"))
            args = args[2:]
            if args == ("show", "--property=UnitPath", "--value"):
                return f"{self.config}/systemd/user {manager.etc} {vendor}\n"
            if args == ("is-enabled", "--", updater):
                if not manager.enabled:
                    raise subprocess.CalledProcessError(1, args, output="disabled\n")
                return "enabled\n"
            if args == ("--failed", "--plain", "--no-legend", "list-units"):
                return ""
            if args == ("show-environment",):
                return f"PATH={manager.bin}\n"
            if args[:2] == ("--no-legend", "list-jobs"):
                self.assertIn(fm, args)
                self.assertIn(updater, args)
                return "5 fumon.service start waiting\n" if manager.phase == "preloader" else ""
            if args[:3] == ("--plain", "--no-legend", "list-units"):
                if "--all" in args:
                    self.assertIn(fm, args)
                    self.assertIn(updater, args)
                return "fumon.service loaded active running\n" if manager.phase == "owned" else ""
            self.assertEqual(args[0], "show")
            name = args[-1]
            fields = dict(Id=name, Names=name, LoadState="loaded", Transient="no", NeedDaemonReload="no",
                          ActiveState="inactive", SubState="dead", Job="0", MainPID="0", UnitFileState="static",
                          FragmentPath=str(fixed.get(name, vendor / name.replace("@hyprland.desktop", "@"))))
            fields.update(graph.get(name, {}))
            if name == fm and manager.phase == "preloader":
                fields["Job"] = "5"
            if name == fm and manager.phase == "owned":
                fields.update(ActiveState="active", SubState="running", InvocationID="d" * 32,
                              MainPID="40", ControlGroup=manager.scope)
            fields.update(manager.overrides.get(name, {}))
            names = [arg.removeprefix("--property=") for arg in args if arg.startswith("--property=")]
            return "".join(f"{key}={fields.get(key, '')}\n" for key in names)

        self.enterContext(patch.dict(
            self.vm, SYSTEM_UID=os.getuid(), SYSTEMD_USER=vendor, SYSTEMD_ETC_USER=manager.etc,
            SYSTEM_BIN=manager.bin, SYSTEM_XDG=xdg, SYSTEM_EXEC_PATH=str(manager.bin),
            PACKAGED_SHA256=sha, read_command=read, process=lambda pid: (f"{pid}:32", 1),
            proc_cgroup=lambda _: manager.scope,
        ))
        return manager

    def test_stock_packaged_edges_in_preflight_preloader_and_owned_teardown(self):
        manager = self.packaged_graph()
        for phase in ("preflight", "preloader", "owned"):
            with self.subTest(phase=phase):
                manager.phase = phase
                self.assertEqual(self.vm["guard_activation"](str(manager.bin), phase=phase),
                                 {"fumon.service", "xdg-user-dirs.service"})
        # An active monitor cannot be adopted before launch, or ignored when
        # waiting for the graphical graph to drain.
        with self.assertRaisesRegex(RuntimeError, "during preflight"):
            self.vm["guard_activation"](str(manager.bin))
        with self.assertRaisesRegex(RuntimeError, "graphical owner"):
            self.vm["no_desktop"]()
        record = self.launch | {"owner": self.owner, "fumon": "d" * 32 + ":40:32"}
        self.vm["guard_shared_teardown"](record)
        with self.assertRaisesRegex(RuntimeError, "unrelated unit: fumon"):
            self.vm["guard_shared_teardown"](self.launch)
        manager.overrides["fumon.service"] = {"InvocationID": "f" * 32}
        with self.assertRaisesRegex(RuntimeError, "monitor and teardown graph"):
            self.vm["guard_shared_teardown"](record)

    def test_refuses_vendor_graph_drift_or_inline_updater(self):
        manager = self.packaged_graph()
        for unit, fields, reason in (
            ("xdg-desktop-autostart.target", {"Wants": "app-unowned@autostart.service"}, "unowned@autostart"),
            ("graphical-session.target", {"Wants": "fumon.service nm-applet.service"}, "nm-applet"),
            ("graphical-session-pre.target", {"Wants": "xdg-user-dirs.service fumon.service"}, "fumon.service"),
            ("fumon.service", {"DropInPaths": "/unreviewed.conf"}, "unreviewed loaded"),
            ("fumon.service", {"Requires": "basic.target app.slice"}, "vendor activation or teardown"),
            ("background-graphical.slice", {"PartOf": ""}, "vendor activation or teardown"),
            ("xdg-user-dirs.service", {"Result": "exit-code"}, "during preflight"),
        ):
            with self.subTest(unit=unit, fields=fields), patch.dict(manager.overrides, {unit: fields}):
                with self.assertRaisesRegex(RuntimeError, reason):
                    self.vm["guard_activation"](str(manager.bin))
        manager.enabled = False
        with self.assertRaisesRegex(RuntimeError, "inline xdg-user-dirs-update"):
            self.vm["guard_activation"](str(manager.bin))
        manager.enabled = True
        link = manager.links["xdg-user-dirs.service"]
        approved = link.readlink()
        link.unlink()
        with self.assertRaisesRegex(RuntimeError, "inline xdg-user-dirs-update"):
            self.vm["guard_activation"](str(manager.bin))
        link.symlink_to(approved)
        shadow = self.home / "shadow"
        shadow.mkdir()
        (shadow / "xdg-user-dirs-update").symlink_to(manager.bin / "xdg-user-dirs-update")
        with self.assertRaisesRegex(RuntimeError, "inline xdg-user-dirs-update"):
            self.vm["guard_activation"](f"{shadow}:{manager.bin}")
        manager.phase = "preloader"
        with patch.dict(manager.overrides, {"fumon.service": {"Job": "9"}}):
            with self.assertRaisesRegex(RuntimeError, "during preloader"):
                self.vm["guard_activation"](str(manager.bin), phase="preloader")
        manager.phase = "preflight"
        duplicate = self.config / "systemd/user/graphical-session.target.wants/fumon.service"
        duplicate.parent.mkdir()
        duplicate.symlink_to(manager.links["fumon.service"].readlink())
        with self.assertRaisesRegex(RuntimeError, "only the vendor enablement link"):
            self.vm["guard_activation"](str(manager.bin))
        duplicate.unlink()
        elephant = self.config / "systemd/user/elephant.service"
        with elephant.open("a") as stream:
            stream.write("ExecStart=/unreviewed/command\n")
        with self.assertRaisesRegex(RuntimeError, "unreviewed core service command"):
            self.vm["guard_activation"](str(manager.bin))
        (manager.bin / "fumon").write_text("different bytes")
        with self.assertRaisesRegex(RuntimeError, "unreviewed vendor bytes"):
            self.vm["guard_activation"](str(manager.bin))


if __name__ == "__main__":
    unittest.main()
