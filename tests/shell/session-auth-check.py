"""Check vendor auth socket activation without a live manager, bus, or agent."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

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


if __name__ == "__main__":
    unittest.main()
