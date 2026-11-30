#!/usr/bin/env python3
"""Offline tests for the pinned launcher's read-only compositor check."""
from contextlib import contextmanager
from pathlib import Path
import runpy
import shlex
import stat
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import yaml


ROOT = Path(__file__).resolve().parents[2]
OUTPUTS = ROOT / "packages/hyprland/.local/bin/dragon-session-outputs"
CLI = ROOT / "packages/theme-runtime/.local/bin/dragon-cli"
WALKER_UNIT = "packages/hyprland/.config/systemd/user/walker.service"
VALUES = ("/runtime", "hypr", "wayland-1", "session")


class LauncherCheck(unittest.TestCase):
    def setUp(self):
        self.g = runpy.run_path(str(OUTPUTS))["check_launcher"].__globals__

    def roundtrip(self, received, credentials=(41, 1000, 1000)):
        connection = Mock()
        connection.recv.side_effect = received

        @contextmanager
        def connect(path):
            self.assertEqual(path, Path("/runtime/elephant/elephant.sock"))
            yield connection

        overrides = dict(connect_stream=connect, peer=Mock(return_value=credentials), live=Mock())
        with patch.dict(self.g, overrides), patch.object(self.g["os"], "getuid", return_value=1000):
            try:
                self.g["elephant_roundtrip"]("/runtime", 41, 9)
            finally:
                self.connection = connection
        return connection

    def test_exact_peer_must_acknowledge_real_protocol(self):
        connection = self.roundtrip([b"\xfe\0", b"\0\0\0\xff\0\0\0\0"])
        connection.sendall.assert_called_once_with(b"\x00\x01\x00\x00\x00\x02{}")

    def test_foreign_peer_gets_no_request(self):
        with self.assertRaisesRegex(RuntimeError, "not served by the pinned unit"):
            self.roundtrip([], (42, 1000, 1000))
        self.connection.sendall.assert_not_called()

    def test_connection_alone_and_wrong_reply_do_not_confirm_readiness(self):
        for response, message in (([b""], "without a complete reply"),
                                  ([b"\x00" * 10], "did not acknowledge")):
            with self.subTest(response=response), self.assertRaisesRegex(RuntimeError, message):
                self.roundtrip(response)

    def test_invocation_and_compositor_must_match_pinned_process(self):
        invocation = "1" * 32
        env = b"\0".join(f"{key}={value}".encode() for key, value in
                         zip(self.g["IDENTITY"], VALUES)) + b"\0INVOCATION_ID=" + invocation.encode()
        snapshot = Mock(side_effect=[(41, invocation), (42, "2" * 32)])
        with (patch.dict(self.g, launcher_snapshot=snapshot, live=Mock()),
              patch.object(self.g["os"], "pidfd_open", return_value=9),
              patch.object(self.g["os"], "close") as close,
              patch.object(self.g["os"], "readlink",
                           return_value=str(self.g["LAUNCHER_RELEASE"] / "elephant-linux-amd64")),
              patch.object(Path, "read_bytes", return_value=env) as environ):
            with self.assertRaisesRegex(RuntimeError, "invocation changed"):
                with self.g["launcher_process"]("elephant.service", VALUES) as process:
                    self.assertEqual(process, (41, 9))
            close.assert_called_once_with(9)
            snapshot.side_effect = None
            snapshot.return_value = (41, invocation)
            environ.return_value = env.replace(b"wayland-1", b"wayland-2")
            with self.assertRaisesRegex(RuntimeError, "does not match this compositor"):
                with self.g["launcher_process"]("elephant.service", VALUES):
                    self.fail("accepted a different Wayland display")

    def test_curated_walker_exec_uses_the_role_publication(self):
        manifest = ROOT / "infra/chezmoi/manifests/session-core.manifest"
        self.assertIn(f"required|{WALKER_UNIT}|dot_config/systemd/user/walker.service",
                      manifest.read_text().splitlines())
        exec_starts = [shlex.split(line.removeprefix("ExecStart="))
                       for line in (ROOT / WALKER_UNIT).read_text().splitlines()
                       if line.startswith("ExecStart=")]
        self.assertEqual(exec_starts, [["/usr/local/bin/walker", "--gapplication-service"]])
        executable = exec_starts[0][0]
        self.assertEqual(self.g["LAUNCHER_UNITS"]["walker.service"], Path(executable))

        tasks = yaml.safe_load((ROOT / "infra/ansible/roles/packages/tasks/launcher.yml").read_text())
        extract, = [task["ansible.builtin.unarchive"]["dest"] for task in tasks
                    if "ansible.builtin.unarchive" in task and "walker" in task["loop"]]
        publish, = [task["ansible.builtin.copy"] for task in tasks
                    if task.get("ansible.builtin.copy", {}).get("dest") == executable]
        self.assertEqual(publish, dict(src=f"{extract}/walker", dest=executable, remote_src=True,
                                       owner="root", group="root", mode="0755"))
        self.assertNotEqual(publish["src"], executable)

    def test_walker_requires_current_root_owned_inode_at_exact_published_path(self):
        invocation = "1" * 32
        env = b"\0".join(f"{key}={value}".encode() for key, value in
                         zip(self.g["IDENTITY"], VALUES)) + b"\0INVOCATION_ID=" + invocation.encode()
        published = "/usr/local/bin/walker"
        proc_exe = Path("/proc/42/exe")
        metadata = dict(st_mode=stat.S_IFREG | 0o755, st_uid=0, st_gid=0, st_dev=7, st_ino=21)

        with (patch.dict(self.g, launcher_snapshot=Mock(return_value=(42, invocation)), live=Mock()),
              patch.object(self.g["os"], "pidfd_open", return_value=10),
              patch.object(self.g["os"], "close"),
              patch.object(self.g["os"], "readlink", return_value=published) as readlink,
              patch.object(Path, "lstat", autospec=True,
                           return_value=SimpleNamespace(**metadata)) as lstat,
              patch.object(Path, "stat", autospec=True,
                           return_value=SimpleNamespace(**metadata)) as proc_stat,
              patch.object(Path, "read_bytes", return_value=env)):
            with self.g["launcher_process"]("walker.service", VALUES) as process:
                self.assertEqual(process, (42, 10))
            readlink.assert_called_once_with(proc_exe)
            lstat.assert_called_once_with(Path(published))
            proc_stat.assert_called_once_with(proc_exe)

            for changes in (dict(st_dev=8), dict(st_ino=22)):
                with self.subTest(executing=changes):
                    proc_stat.return_value = SimpleNamespace(**(metadata | changes))
                    with self.assertRaisesRegex(RuntimeError, "not the current root-owned Walker"):
                        with self.g["launcher_process"]("walker.service", VALUES):
                            self.fail("accepted a distinct executable inode")
            proc_stat.return_value = SimpleNamespace(**metadata)
            for changes in (dict(st_mode=stat.S_IFLNK | 0o777), dict(st_mode=stat.S_IFREG | 0o775),
                            dict(st_uid=1000), dict(st_gid=1000)):
                with self.subTest(publication=changes):
                    lstat.return_value = SimpleNamespace(**(metadata | changes))
                    with self.assertRaisesRegex(RuntimeError, "not the current root-owned Walker"):
                        with self.g["launcher_process"]("walker.service", VALUES):
                            self.fail("accepted an unmanaged publication")

            readlink.return_value = str(self.g["LAUNCHER_RELEASE"] / "walker")
            with self.assertRaisesRegex(RuntimeError, "not running /usr/local/bin/walker"):
                with self.g["launcher_process"]("walker.service", VALUES):
                    self.fail("accepted the private release instead of the published executable")

    def test_walker_readiness_checks_bus_pid_without_connecting_toggle_socket(self):
        @contextmanager
        def owner(name, values):
            self.assertEqual(values, VALUES)
            yield (41, 9) if name == "elephant.service" else (42, 10)

        roundtrip = Mock()
        with (patch.dict(self.g, compositor_fd=Mock(return_value=11), launcher_process=owner,
                         elephant_roundtrip=roundtrip, live=Mock()),
              patch.object(self.g["os"], "close"),
              patch.object(subprocess, "run", return_value=Mock(returncode=0, stdout="u 42\n")) as run):
            self.g["check_launcher"](VALUES)
            roundtrip.assert_called_once_with("/runtime", 41, 9)
            self.assertEqual(run.call_args.args[0], [
                "busctl", "--address=unix:path=/runtime/bus", "--timeout=2s", "call",
                "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                "GetConnectionUnixProcessID", "s", "dev.benz.walker",
            ])
            run.return_value.stdout = "u 43\n"
            with self.assertRaisesRegex(RuntimeError, "not registered by the verified"):
                self.g["check_launcher"](VALUES)

    def test_cli_check_preserves_failure(self):
        dispatch = runpy.run_path(str(CLI))["dispatch"]
        helper = Mock(return_value=17)
        with patch.dict(dispatch.__globals__, run=helper, BIN=Path("/helpers")):
            self.assertEqual(dispatch(["launcher-check"]), 17)
            helper.assert_called_once_with([Path("/helpers/dragon-session-outputs"), "launcher-check"])

    def test_cli_has_no_restart_alias(self):
        dispatch = runpy.run_path(str(CLI))["dispatch"]
        helper = Mock()
        with patch.dict(dispatch.__globals__, run=helper):
            with self.assertRaisesRegex(ValueError, "unknown action: walker-restart"):
                dispatch(["walker-restart"])
        helper.assert_not_called()


if __name__ == "__main__":
    unittest.main()
