#!/usr/bin/env python3
"""Offline contract for the native audio gate; no user manager is contacted."""
import fcntl
import os
from pathlib import Path
import runpy
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
MAIN = runpy.run_path(str(ROOT / "packages/hyprland/.local/bin/dragon-audio-session"))["main"]
PROPERTIES = MAIN.__globals__["PROPERTIES"]
START = ["systemctl", "--user", "--job-mode=fail", "start"]


def loaded(name, **fields):
    return dict(Id=name, LoadState="loaded", ActiveState="inactive", UnitFileState="static",
                FragmentPath=f"/usr/lib/systemd/user/{name}", **fields)


class AudioChecks(unittest.TestCase):
    def setUp(self):
        self.runtime = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="audio.")))
        self.display = self.enterContext(socket.socket(socket.AF_UNIX))
        self.display.bind(str(self.runtime / "wayland-1"))
        self.gate = self.runtime / "dragon-audio-session"
        self.enterContext(patch.dict(os.environ, XDG_RUNTIME_DIR=str(self.runtime), WAYLAND_DISPLAY="wayland-1"))
        self.enterContext(patch.object(sys, "argv", ["dragon-audio-session"]))
        self.enterContext(patch.object(subprocess, "run", side_effect=self.mock_run))
        self.calls = []
        self.data = {
            "pipewire.socket": loaded("pipewire.socket", Triggers="pipewire.service"),
            "pipewire.service": loaded("pipewire.service", Requires="pipewire.socket dbus.service"),
            "pipewire-pulse.socket": loaded("pipewire-pulse.socket", Conflicts="pulseaudio.socket",
                                            Triggers="pipewire-pulse.service"),
            "pipewire-pulse.service": loaded(
                "pipewire-pulse.service", Requires="pipewire-pulse.socket",
                Conflicts="pulseaudio.service", BindsTo="pipewire.service",
                Wants="pipewire.service pipewire-session-manager.service"),
            "wireplumber.service": loaded("wireplumber.service", BindsTo="pipewire.service",
                                          Conflicts="pipewire-media-session.service"),
            "dbus.service": loaded("dbus-broker.service", Requires="dbus.socket session.slice"),
            "dbus.socket": loaded("dbus.socket", Triggers="dbus-broker.service"),
            "session.slice": loaded("session.slice", Requires="-.slice"),
            "-.slice": {**loaded("-.slice"), "FragmentPath": ""},
            "shutdown.target": loaded("shutdown.target"),
        }
        self.pgrep = 1

    def mock_run(self, command, **kwargs):
        self.calls.append(command)
        if command[0] == "pgrep":
            return subprocess.CompletedProcess(command, self.pgrep)
        if command[:len(START)] == START:
            return subprocess.CompletedProcess(command, 0)
        self.assertEqual(command[:4], ["systemctl", "--user", "show", "--all"])
        self.assertEqual(command[4:-2], [f"--property={prop}" for prop in PROPERTIES])
        self.assertEqual(command[-2], "--")
        name = command[-1]
        fields = dict.fromkeys(PROPERTIES, "")
        fields.update(Transient="no", NeedDaemonReload="no", Job="0")
        unit = self.data.get(name, dict(Id=name, LoadState="not-found", ActiveState="inactive"))
        fields.update(unit)
        if name == getattr(self, "incomplete", None):
            del fields["Job"]
        return subprocess.CompletedProcess(command, 4 if fields["LoadState"] == "not-found" else 0,
                                           "".join(f"{key}={value}\n" for key, value in fields.items()))

    def assert_refused(self, reason):
        self.calls.clear()
        with self.assertRaisesRegex((ValueError, OSError), reason):
            MAIN()
        self.assertFalse(any("start" in command for command in self.calls))

    def test_vendor_requests_without_writing_legacy_lock_or_receipt(self):
        self.gate.mkdir(mode=0o700)
        sentinel = self.runtime / "sentinel"
        sentinel.write_text("preserve")
        (self.gate / "lock").symlink_to(sentinel)
        os.link(sentinel, self.gate / "owners")
        self.data["pipewire-session-manager.service"] = self.data["wireplumber.service"]
        MAIN()
        self.assertEqual(self.calls[-1], START + ["pipewire.socket", "pipewire-pulse.socket", "wireplumber.service"])
        self.assertEqual(sentinel.read_text(), "preserve")
        self.assertTrue((self.gate / "lock").is_symlink())
        self.assertEqual((self.gate / "owners").stat().st_ino, sentinel.stat().st_ino)
        self.assertEqual({entry.name for entry in self.gate.iterdir()}, {"lock", "owners"})

    def test_active_vendor_units_are_not_requested_again(self):
        for unit in ("pipewire.socket", "pipewire-pulse.socket", "wireplumber.service"):
            self.data[unit]["ActiveState"] = "active"
        MAIN()
        self.assertFalse(any("start" in command for command in self.calls))
        self.assertEqual(list(self.gate.iterdir()), [])

    def test_refuses_conflicts_and_overrides_before_any_start(self):
        for unit, properties, reason in (
            ("pulseaudio.socket", {"Job": "17"}, "queued job"),
            ("pulseaudio.service", {"ActiveState": "active"}, "not provably quiescent"),
            ("pulseaudio.service", {"UnitFileState": "enabled"}, "another activation owner"),
            ("pulseaudio.socket", {"RequiredBy": "other.service"}, "not provably quiescent"),
            ("wireplumber.service", {"DropInPaths": "/home/user/override.conf"}, "override"),
            ("pipewire-pulse.service", {"NeedDaemonReload": "yes"}, "override"),
            ("pipewire-pulse.service", {"ConflictedBy": "other.service"}, "unreviewed dependencies"),
            ("pipewire.service", {"Wants": "other.service"}, "unreviewed dependencies"),
            ("pipewire.socket", {"Triggers": "other.service"}, "unreviewed dependencies"),
            ("pipewire.service", {"FragmentPath": "/etc/systemd/user/pipewire.service"}, "distributor unit"),
            ("pipewire-session-manager.service", loaded("pipewire-media-session.service"), "session-manager alias"),
        ):
            with self.subTest(unit=unit, properties=properties), patch.dict(self.data):
                self.data[unit] = {**self.data.get(unit, loaded(unit)), **properties}
                self.assert_refused(reason)
        self.incomplete = "pulseaudio.socket"
        self.assert_refused("cannot inspect loaded state")
        self.incomplete = None
        self.pgrep = 0
        self.assert_refused("incumbent audio process is running")

    def test_refuses_redirected_or_held_gate(self):
        self.gate.symlink_to(self.runtime, target_is_directory=True)
        self.assert_refused("Not a directory")
        self.gate.unlink()
        self.gate.mkdir(mode=0o700)
        fd = os.open(self.gate, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assert_refused("activation check is in progress")
            self.assertEqual(self.calls, [])
        finally:
            os.close(fd)


if __name__ == "__main__":
    unittest.main()
