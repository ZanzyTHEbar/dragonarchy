"""Offline checks of session admission, exact reload, and supervised teardown."""
import configparser
import os
from pathlib import Path
import runpy
import select
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, call, patch


ROOT = Path(__file__).resolve().parents[2]
HOKUM = ROOT / "packages/hokum"
OUT = runpy.run_path(str(ROOT / "packages/hyprland/.local/bin/dragon-session-outputs"))
DESKTOP = runpy.run_path(str(ROOT / "packages/hyprland/.local/bin/dragon-desktop-session"))
GLOBALS = OUT["run_hokum"].__globals__
INVOCATION = "a" * 32
VALUES = ["/run/user/1000", "hypr-fixture", "wayland-fixture", "1"]


class HokumLifecycle(unittest.TestCase):
    def test_activation_unit_is_an_entrypoint_not_a_readiness_or_stop_authority(self):
        unit = configparser.ConfigParser(interpolation=None, strict=False)
        unit.read(HOKUM / ".config/systemd/user/dragon-hokum.service")
        activation = configparser.ConfigParser()
        activation.read(HOKUM / ".local/share/dbus-1/services/org.freedesktop.Notifications.service")
        self.assertEqual(dict(activation["D-BUS Service"]), {
            "name": "org.freedesktop.Notifications", "systemdservice": "dragon-hokum.service",
            "exec": "/usr/bin/false",
        })
        self.assertEqual(unit["Service"]["Type"], "notify")
        self.assertEqual(unit["Service"]["ExecStart"], "%h/.local/bin/dragon-session-outputs hokum-run")
        self.assertEqual(unit["Service"]["KillMode"], "control-group")
        self.assertNotIn("BusName", unit["Service"])
        self.assertNotIn("PartOf", unit["Unit"])
        self.assertEqual(unit["Unit"]["StartLimitIntervalSec"], "0")

    def test_a_fixed_name_does_not_admit_an_unknown_invocation(self):
        lease = {}
        properties = dict(Id=OUT["HOKUM_UNIT"], Type="notify", MainPID=str(os.getpid()),
                          InvocationID=INVOCATION)
        result = subprocess.CompletedProcess([], 0)
        left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        with left, right, patch.dict(GLOBALS, unit_properties=MagicMock(return_value=(result, properties))):
            with self.assertRaisesRegex(RuntimeError, "main process"):
                OUT["register_hokum"](left, lease, "b" * 32)
            self.assertEqual(lease, {})
            try:
                OUT["register_hokum"](left, lease, INVOCATION)
                self.assertFalse(OUT["exited"](lease["fd"]))
                self.assertEqual(lease["pid"], os.getpid())
                with self.assertRaisesRegex(RuntimeError, "already registered"):
                    OUT["register_hokum"](left, lease, INVOCATION)
            finally:
                OUT["release_hokum"](lease)

    def test_reload_never_activates_or_addresses_an_unregistered_server(self):
        operation = OUT["hokum_owner_operation"]
        control = MagicMock(return_value=True)
        with patch.dict(GLOBALS, hokum_control=control, exited=MagicMock(return_value=False)), \
                patch.object(subprocess, "run") as run:
            run.return_value.stdout = "b false\n"
            operation("hokum-reload", {}, 10)
            self.assertEqual(run.call_args.args[0], [
                "busctl", "--user", "call", "org.freedesktop.DBus", "/org/freedesktop/DBus",
                "org.freedesktop.DBus", "NameHasOwner", "s", "org.freedesktop.Notifications",
            ])
            run.return_value.stdout = "b true\n"
            with self.assertRaisesRegex(RuntimeError, "not registered"):
                operation("hokum-reload", {}, 10)
            control.assert_not_called()
            run.reset_mock()
            lease = {"fd": 11, "child": (123, 12)}
            operation("hokum-reload", lease, 10)
            operation("hokum-check", lease, 10)
            self.assertEqual(control.call_args_list, [
                call("reload-owned", 123, 12, 10), call("check-owned", 123, 12, 10),
            ])
            run.assert_not_called()

    def test_no_prepare_or_provider_launch_without_controller_admission(self):
        admission = MagicMock(side_effect=RuntimeError("output owner unreachable"))
        with patch.dict(GLOBALS, compositor_fd=MagicMock(return_value=10),
                        pinned_identity=MagicMock(return_value="700:42"), owner_request=admission), \
                patch.object(os, "close"), patch.object(subprocess, "Popen") as launch:
            with self.assertRaisesRegex(RuntimeError, "unreachable"):
                OUT["run_hokum"](VALUES, INVOCATION)
            launch.assert_not_called()

    def test_explicit_recovery_confirms_the_live_controller_before_asking_for_start(self):
        desktop = DESKTOP["main"]
        outputs = str(DESKTOP["OUTPUTS"])
        with tempfile.TemporaryDirectory() as runtime, patch.dict(os.environ, {
                "XDG_RUNTIME_DIR": runtime, "WAYLAND_DISPLAY": "wayland-fixture",
                "HYPRLAND_INSTANCE_SIGNATURE": "hypr-fixture", "XDG_SESSION_ID": "1",
        }), patch.object(sys, "argv", ["dragon-desktop-session", "hokum-recover"]), \
                patch.object(subprocess, "run") as run, patch("builtins.print"):
            run.side_effect = subprocess.CalledProcessError(1, "fixture")
            with self.assertRaisesRegex(RuntimeError, "recovery not confirmed"):
                desktop()
            self.assertEqual([item.args[0] for item in run.call_args_list], [[outputs, "hokum-verify"]])
            run.reset_mock(side_effect=True)
            desktop()
            self.assertEqual([item.args[0] for item in run.call_args_list], [
                [outputs, "hokum-verify"], ["systemctl", "--user", "start", "dragon-hokum.service"],
                [outputs, "hokum-check"],
            ])

    def test_readiness_requires_watched_child_and_teardown_never_stops_the_unit_name(self):
        for exit_fd in (10, 11, 13):  # compositor, controller, or bus/name watcher
            with self.subTest(exit_fd=exit_fd):
                events = MagicMock()
                events.poll.side_effect = [[(14, select.POLLIN)], [], [(exit_fd, select.POLLIN)]]
                child, watcher = MagicMock(pid=123), MagicMock(pid=124)
                watcher.stdout.__enter__.return_value.fileno.return_value = 14
                owner, ready = MagicMock(return_value=11), MagicMock()
                with patch.dict(GLOBALS, compositor_fd=MagicMock(return_value=10),
                                pinned_identity=MagicMock(return_value="700:42"), owner_request=owner,
                                notify_ready=ready, live=MagicMock(), exited=MagicMock(return_value=False)), \
                        patch.object(os, "close"), patch.object(os, "read", return_value=b"ready\n"), \
                        patch.object(os, "pidfd_open", side_effect=[12, 13]), \
                        patch.object(select, "poll", return_value=events), \
                        patch.object(subprocess, "Popen", side_effect=[child, watcher]) as launch, \
                        patch.object(subprocess, "run") as run:
                    if exit_fd == 13:
                        with self.assertRaisesRegex(RuntimeError, "name watch ended"):
                            OUT["run_hokum"](VALUES, INVOCATION)
                    else:
                        OUT["run_hokum"](VALUES, INVOCATION)
                    self.assertEqual(launch.call_args_list[0].args[0], [OUT["HOKUM_PREPARE"], "--exec"])
                    self.assertEqual(launch.call_args_list[1].args[0], [
                        OUT["HOKUM_BINARY"], "notifications", "watch-owned", "123", "12", "10",
                    ])
                    owner.assert_any_call("hokum-register", VALUES, "700:42", INVOCATION, 123)
                    ready.assert_called_once_with()
                    run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
