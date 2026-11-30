#!/usr/bin/env python3
"""Exercise the installed private evidence path with mocked manager and kernel I/O."""
from contextlib import ExitStack, nullcontext
import errno
import io
import json
import os
from pathlib import Path
import runpy
import socket
import stat
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


OUTPUTS = Path(__file__).resolve().parents[2] / "packages/hyprland/.local/bin/dragon-session-outputs"
RUNTIME = Path("/synthetic/runtime")
MOUNT = "/sys/fs/cgroup"
BACKEND, WALKER = "backend-owned.service", "popup-owned.service"
BUS_ID, MANAGER = "a" * 32, ":1.7"


class LauncherCgroupEvidence(unittest.TestCase):
    def setUp(self):
        self.g = runpy.run_path(str(OUTPUTS))["_require_launcher_pair"].__globals__
        self.namespace = RUNTIME / ("dragon-launcher-" + "a" * 32)
        self.paths = {name: f"/owner.slice/{name}" for name in (BACKEND, WALKER)}
        self.pidfiles = {41: 500, 42: 501, 11: 400}
        self.pids = {10: 11, 21: 41, 22: 42}
        self.ended = set()
        self.invalid = set()
        self.pinned = {}
        self.fd_paths = {}
        self.next_fd = 100
        self.nodes = {name: (1, inode, 4) for inode, name in enumerate(("/", "/sys", "/sys/fs"), 1)}
        self.nodes.update({name: (8, inode, 12) for inode, name in enumerate(
            (MOUNT, f"{MOUNT}/owner.slice", *(MOUNT + group for group in self.paths.values())), 10)})
        self.nodes.update({"/synthetic": (5, 8, 9), str(RUNTIME): (5, 9, 9),
                           str(self.namespace): (5, 10, 9)})
        self.events = {MOUNT + group: b"populated 1\nfrozen 0\n" for group in self.paths.values()}
        self.blocked_paths = {}
        self.open_log = []
        self.properties = {unit: self.running(unit, pid, byte)
                           for unit, pid, byte in ((BACKEND, 41, 0x11), (WALKER, 42, 0x22))}
        self.get_snapshot = lambda unit: self.properties[unit]
        self.manager = MANAGER
        self.bus_id = BUS_ID
        self.mount_type = "cgroup2"
        self.forbid_numeric_proc = False
        self.cli = Mock(side_effect=self.busctl)
        self.enterContext(patch.object(self.g["subprocess"], "run", self.cli))
        self.enterContext(patch.dict(self.g,
            ctl=Mock(side_effect=AssertionError("no systemctl")),
            transient=Mock(side_effect=AssertionError("no submission")),
            connect_stream=Mock(side_effect=AssertionError("no real socket")),
        ))
        self.real_stat = os.stat
        for name, action in (
            ("open", self.open), ("close", self.close), ("fstat", self.fstat),
            ("fdopen", self.fdopen), ("dup", self.dup),
            ("stat", self.stat), ("listdir", self.listdir),
            ("pidfd_open", Mock(side_effect=AssertionError("no numeric PID reopen"))),
        ):
            self.enterContext(patch.object(os, name, side_effect=action))
        self.mkdir_call = self.enterContext(patch.object(os, "mkdir", side_effect=self.mkdir))
        self.enterContext(patch.object(self.g["select"], "poll", side_effect=self.poll))
        self.enterContext(patch.object(Path, "read_text", autospec=True, side_effect=self.read_text))
        self.enterContext(patch.object(Path, "lstat", autospec=True, side_effect=self.lstat))
        self.enterContext(patch.object(Path, "resolve", autospec=True, side_effect=lambda path, **_: path))
        self.token = self.enterContext(patch.object(self.g["secrets"], "token_hex", return_value="b" * 32))
        self.held = self.enterContext(ExitStack())

    def running(self, unit, pid, byte):
        return {
            "Id": unit, "Transient": True, "LoadState": "loaded", "InvocationID": [byte] * 16,
            "ControlGroup": self.paths[unit], "ActiveState": "active", "SubState": "running",
            "Job": [0, "/"], "Restart": "no", "NRestarts": 0, "RestartForceExitStatus": [[], []],
            "MainPID": pid, "ControlPID": 0, "ExecMainPID": pid, "ExecMainStartTimestampMonotonic": 1000,
            "ExecMainExitTimestampMonotonic": 0, "NeedDaemonReload": False, "UnitFileState": "transient",
            "RefuseManualStart": True, **dict.fromkeys(self.g["_LAUNCHER_ACTIVATORS"], []),
        }

    def busctl(self, argv, **kwargs):
        self.assertEqual(argv[0], "/usr/bin/busctl")
        self.assertIn("--auto-start=no", argv)
        self.assertLessEqual(kwargs["timeout"], 2)
        dest, path, interface, method, *args = argv[argv.index("call") + 1:]
        if method in ("GetId", "GetNameOwner"):
            self.assertEqual((dest, path, interface), (
                "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus"))
            signature, value = "s", self.bus_id if method == "GetId" else self.manager
        elif method == "GetUnit":
            self.assertEqual((dest, path, interface), (
                self.manager, "/org/freedesktop/systemd1", "org.freedesktop.systemd1.Manager"))
            self.assertEqual(args[0], "s")
            if args[1] not in self.properties:
                return SimpleNamespace(returncode=1, stdout="", stderr="Unit not loaded")
            signature = "o"
            value = "/org/freedesktop/systemd1/unit/" + str(tuple(self.properties).index(args[1]))
        elif method == "GetAll":
            self.assertEqual((dest, interface, args),
                             (self.manager, "org.freedesktop.DBus.Properties", ["s", ""]))
            unit = tuple(self.properties)[int(path.rpartition("/")[2])]
            signature, value = "a{sv}", {
                name: {"type": self.g["_LAUNCHER_PROPERTIES"][name], "data": data}
                for name, data in self.get_snapshot(unit).items()
            }
        else:
            self.fail(f"non-read-only manager method: {method}")
        return SimpleNamespace(returncode=0, stdout=json.dumps({"type": signature, "data": [value]}), stderr="")

    def allocate(self):
        self.next_fd += 1
        return self.next_fd

    def metadata(self, device, inode, mode=stat.S_IFDIR | 0o700):
        return SimpleNamespace(st_dev=device, st_ino=inode, st_mode=mode, st_uid=os.getuid())

    def open(self, part, flags, *, dir_fd=None):
        self.assertEqual(flags & os.O_ACCMODE, os.O_RDONLY)
        self.assertTrue(flags & os.O_NOFOLLOW)
        self.assertTrue(flags & os.O_CLOEXEC)
        self.assertTrue((part == "/" and dir_fd is None) or ("/" not in part and part not in (".", "..")))
        path = "/" if dir_fd is None else self.fd_paths[dir_fd].rstrip("/") + "/" + part
        self.open_log.append(path)
        if path in self.blocked_paths:
            raise self.blocked_paths[path]
        fd = self.allocate()
        if part == "cgroup.events":
            self.assertIn(self.fd_paths[dir_fd], self.events)
            device, inode, mount = self.pinned[dir_fd]
            self.pinned[fd] = device, inode + 1000, mount
        else:
            self.assertTrue(flags & os.O_DIRECTORY)
            if path not in self.nodes:
                raise FileNotFoundError(path)
            self.pinned[fd] = self.nodes[path]
        self.fd_paths[fd] = path
        return fd

    def fdopen(self, fd, mode):
        self.assertEqual(mode, "rb")
        return EventsFile(self.events[self.fd_paths[fd].removesuffix("/cgroup.events")], lambda: self.close(fd))

    def dup(self, fd):
        copy = self.allocate()
        self.pids[copy] = self.pids[fd]
        return copy

    def close(self, fd):
        if fd in self.pids:
            del self.pids[fd]
        else:
            del self.fd_paths[fd]
            del self.pinned[fd]

    def fstat(self, fd):
        if fd == 20:
            return self.metadata(5, 10)
        if fd in self.pids:
            return self.metadata(1, self.pids[fd], stat.S_IFREG)
        device, inode, _ = self.pinned[fd]
        mode = stat.S_IFREG if self.fd_paths[fd].endswith("/cgroup.events") else stat.S_IFDIR | 0o700
        return self.metadata(device, inode, mode)

    def lstat(self, path):
        if str(path) not in self.nodes:
            raise FileNotFoundError(path)
        device, inode, _ = self.nodes[str(path)]
        return self.metadata(device, inode)

    def stat(self, name, *, dir_fd=None, follow_symlinks=True):
        if dir_fd is None:
            return self.real_stat(name, follow_symlinks=follow_symlinks)
        self.assertFalse(follow_symlinks)
        self.assertEqual(self.fd_paths[dir_fd], str(RUNTIME))
        return self.lstat(RUNTIME / name)

    def mkdir(self, name, *, mode, dir_fd):
        self.assertEqual(mode, 0o700)
        self.assertEqual(self.fd_paths[dir_fd], str(RUNTIME))
        self.assertEqual(name, "dragon-launcher-" + "b" * 32)
        path = str(RUNTIME / name)
        self.assertNotIn(path, self.nodes)
        self.nodes[path] = 5, 11, 9

    def listdir(self, fd):
        self.assertEqual(self.pinned[fd], (5, 11, 9))
        return []

    def read_text(self, path):
        if str(path) == "/proc/self/mountinfo":
            return f"12 1 0:8 / {MOUNT} rw - {self.mount_type} none rw\n"
        if str(path).startswith("/proc/self/fdinfo/"):
            fd = int(path.name)
            if fd in self.pids:
                pid = -1 if fd in self.ended else self.pids[fd]
                return f"mnt_id:\t1\nPid:\t{pid}\n"
            if fd == 20:
                return "mnt_id:\t9\n"
            return f"mnt_id:\t{self.pinned[fd][2]}\n"
        if path.parent.parent == Path("/proc"):
            pid = int(path.parent.name)
            if pid in (41, 42):
                self.assertFalse(self.forbid_numeric_proc, f"reopened old PID {pid}")
            if path.name == "stat":
                return f"{pid} (task) " + "x " * 19 + str(self.pidfiles[pid])
            if path.name == "cgroup":
                return "0::" + self.paths[BACKEND if pid == 41 else WALKER] + "\n"
        self.fail(f"unexpected proc read: {path}")

    def poll(self):
        def register(fd, flags):
            self.assertEqual(flags, self.g["select"].POLLIN)
            if fd in self.invalid:
                poller.poll.return_value = [(fd, self.g["select"].POLLNVAL)]
            else:
                poller.poll.return_value = [(fd, flags)] if fd in self.ended else []

        poller = Mock()
        poller.register.side_effect = register
        return poller

    def capture(self):
        pin = self.g["_pin_launcher_invocation"]
        members = [self.held.enter_context(pin(RUNTIME, name, fd)) for name, fd in ((BACKEND, 21), (WALKER, 22))]
        return self.g["_LauncherPair"]("11:400", 10, self.namespace, 20, *members)

    def finish(self, pair):
        for member, fd in (pair.elephant, pair.walker):
            self.properties[member.unit].update(
                ActiveState="failed", SubState="failed", MainPID=0, ExecMainExitTimestampMonotonic=1010)
            self.ended.add(fd)
            self.events[MOUNT + member.cgroup[0]] = b"populated 0\nfrozen 0\n"
        self.forbid_numeric_proc = True

    def replace(self, pair):
        with self.g["_launcher_replacement_namespace"](pair, RUNTIME) as reservation:
            self.assertEqual(self.fd_paths[reservation.namespace_fd], str(reservation.namespace))
            self.assertEqual(self.pinned[reservation.namespace_fd], (5, 11, 9))
            return reservation.namespace

    def test_live_evidence_drives_private_popup_without_actual_socket(self):
        pair = self.capture()
        client = Mock(spec=socket.socket)
        client.getsockopt.return_value = struct.pack("3i", 42, os.getuid(), 1000)
        client.recv.side_effect = [b"A", b""]
        connect = Mock(return_value=nullcontext(client))
        self.g["_launcher_private_popup"](pair, RUNTIME, connect)
        connect.assert_called_once_with(self.namespace / "walker.sock")
        client.sendall.assert_called_once_with(b"P")
        self.assertIn(MOUNT + self.paths[WALKER] + "/cgroup.events", self.open_log)

    def test_exact_terminal_evidence_reserves_successor_without_reopening_reused_pid(self):
        pair = self.capture()
        self.finish(pair)
        self.pidfiles.update({41: 999, 42: 998})
        pinned = self.pinned.copy()
        self.assertEqual(self.replace(pair), RUNTIME / ("dragon-launcher-" + "b" * 32))
        self.mkdir_call.assert_called_once()
        self.assertEqual(self.pinned, pinned)
        fds = (pair.elephant[0].cgroup_fd, pair.walker[0].cgroup_fd)
        self.held.close()
        for fd in fds:
            self.assertNotIn(fd, self.pinned)
        self.assertIn(str(RUNTIME / ("dragon-launcher-" + "b" * 32)), self.nodes)

    def test_reused_pid_start_identity_cannot_pass_live_pair(self):
        pair = self.capture()
        self.pidfiles[42] = 999
        connect = Mock()
        with self.assertRaisesRegex(RuntimeError, "recorded launcher process changed"):
            self.g["_launcher_private_popup"](pair, RUNTIME, connect)
        connect.assert_not_called()

    def test_reused_manager_main_pid_does_not_pass_terminal_pair(self):
        pair = self.capture()
        self.finish(pair)
        self.properties[WALKER].update(ActiveState="active", SubState="running", MainPID=42)
        with self.assertRaisesRegex(RuntimeError, "no final stop state"):
            self.replace(pair)
        self.token.assert_not_called()
        self.mkdir_call.assert_not_called()

    def test_inaccessible_group_and_events_are_not_terminal(self):
        pair = self.capture()
        self.finish(pair)
        path = MOUNT + self.paths[WALKER]
        for name in (path, path + "/cgroup.events"):
            with self.subTest(path=name):
                self.blocked_paths[name] = PermissionError(errno.EACCES, "denied", name)
                with self.assertRaisesRegex(RuntimeError, "exact terminal.*denied"):
                    self.replace(pair)
                del self.blocked_paths[name]
        self.token.assert_not_called()

    def test_replaced_or_deleted_group_cannot_use_old_pinned_fd(self):
        pair = self.capture()
        self.finish(pair)
        path = MOUNT + self.paths[WALKER]
        del self.nodes[path]
        with self.assertRaisesRegex(RuntimeError, "exact terminal"):
            self.replace(pair)
        self.nodes[path] = 8, 999, 12
        with self.assertRaisesRegex(RuntimeError, "pinned cgroup identity changed"):
            self.replace(pair)
        self.token.assert_not_called()

    def test_first_group_removed_during_second_observation_blocks_replacement(self):
        pair = self.capture()
        self.finish(pair)
        first = MOUNT + self.paths[BACKEND]

        def snapshot(unit):
            if unit == WALKER:
                self.nodes.pop(first, None)
            return self.properties[unit]

        self.get_snapshot = snapshot
        with self.assertRaisesRegex(RuntimeError, "terminal cgroup no longer confirmed"):
            self.replace(pair)
        self.token.assert_not_called()

    def test_symlink_traversal_foreign_mount_and_cgroup_v1_refused(self):
        pair = self.capture()
        self.finish(pair)
        parent = f"{MOUNT}/owner.slice"
        self.blocked_paths[parent] = OSError(errno.ELOOP, "symlink", parent)
        with self.assertRaisesRegex(RuntimeError, "exact terminal.*symlink"):
            self.replace(pair)
        del self.blocked_paths[parent]
        path = MOUNT + self.paths[WALKER]
        self.nodes[path] = 8, 13, 99
        with self.assertRaisesRegex(RuntimeError, "crosses the cgroup v2 mount"):
            self.replace(pair)
        self.mount_type = "tmpfs"
        with self.assertRaisesRegex(RuntimeError, "canonical cgroup v2 mount not confirmed"):
            self.replace(pair)
        for group in (f"/owner.slice/../{WALKER}", f"//{WALKER}", f"/owner.slice/./{WALKER}"):
            self.properties[WALKER]["ControlGroup"] = group
            with self.subTest(group=group), self.assertRaisesRegex(RuntimeError, "invalid exact ControlGroup"):
                self.g["_launcher_unit_snapshot"](RUNTIME, WALKER)
        self.token.assert_not_called()

    def test_descendants_or_ambiguous_events_cannot_be_treated_as_empty(self):
        pair = self.capture()
        self.finish(pair)
        path = MOUNT + self.paths[WALKER]
        for contents in (b"populated 1\n", b"", b"populated 0", b"populated 0\npopulated 1\n", b"populated 2\n"):
            with self.subTest(contents=contents):
                self.events[path] = contents
                with self.assertRaisesRegex(RuntimeError, "recursive cgroup population"):
                    self.replace(pair)
        self.token.assert_not_called()

    def test_pending_job_restart_or_activator_blocks_terminal(self):
        pair = self.capture()
        self.finish(pair)
        fields = self.properties[WALKER]
        for name, value in (("Job", [3, "/org/freedesktop/systemd1/job/3"]), ("ControlPID", 45),
                            ("Restart", "on-failure"), ("NRestarts", 1), ("RestartForceExitStatus", [[0], []]),
                            ("RefuseManualStart", False), ("NeedDaemonReload", True), ("UnitFileState", "enabled"),
                            *((name, ["activator.unit"]) for name in self.g["_LAUNCHER_ACTIVATORS"])):
            with self.subTest(property=name), patch.dict(fields, {name: value}):
                with self.assertRaisesRegex(RuntimeError, "pending launcher job|relaunch fence"):
                    self.replace(pair)
        self.token.assert_not_called()

    def test_collected_unit_missing_invocation_and_unknown_property_fail_closed(self):
        pair = self.capture()
        self.finish(pair)
        fields = self.properties[WALKER]
        for name, value, diagnostic in (
            ("LoadState", "not-found", "exact loaded transient"),
            ("InvocationID", [0] * 16, "exact InvocationID unavailable"),
            ("ControlGroup", "", "missing or invalid exact ControlGroup"),
            ("OnSuccessOf", None, "unknown launcher property"),
            ("Job", [False, "/"], "pending launcher job"),
        ):
            with self.subTest(property=name), patch.dict(fields, {name: value}):
                with self.assertRaisesRegex(RuntimeError, diagnostic):
                    self.replace(pair)
        del fields["RestartForceExitStatus"]
        with self.assertRaisesRegex(RuntimeError, "unknown launcher property RestartForceExitStatus"):
            self.replace(pair)
        del self.properties[WALKER]
        with self.assertRaisesRegex(RuntimeError, "GetUnit unavailable.*Unit not loaded"):
            self.replace(pair)
        self.token.assert_not_called()

    def test_fixed_and_aliased_units_cannot_be_admitted_as_private(self):
        pin = self.g["_pin_launcher_invocation"]
        with self.assertRaisesRegex(RuntimeError, "exact transient service name"), pin(RUNTIME, "walker.service", 22):
            self.fail("fixed unit accepted")
        self.cli.assert_not_called()
        self.properties[WALKER]["Id"] = "another.service"
        with self.assertRaisesRegex(RuntimeError, "exact loaded transient unit"), pin(RUNTIME, WALKER, 22):
            self.fail("aliased unit accepted")
        self.assertEqual(set(self.pids), {10, 21, 22})
        self.assertFalse(self.pinned)

    def test_changed_manager_snapshot_or_manager_identity_does_not_pass(self):
        pair = self.capture()
        self.finish(pair)
        original = self.properties[WALKER]
        replies = iter([original, {**original, "InvocationID": [3] * 16}])
        self.get_snapshot = lambda unit: next(replies) if unit == WALKER else self.properties[unit]
        with self.assertRaisesRegex(RuntimeError, "manager snapshot changed"):
            self.replace(pair)
        self.manager = ":1.8"
        with self.assertRaisesRegex(RuntimeError, "recorded launcher invocation or cgroup changed"):
            self.replace(pair)
        self.token.assert_not_called()

    def test_terminal_requires_original_pidfd_exit_not_just_empty_and_inactive(self):
        pair = self.capture()
        self.finish(pair)
        fd = pair.walker[1]
        self.ended.remove(fd)
        with self.assertRaisesRegex(RuntimeError, "recorded launcher process is still live"):
            self.replace(pair)
        self.ended.add(fd)
        self.invalid.add(fd)
        with self.assertRaisesRegex(RuntimeError, "invalid launcher pidfd exit evidence"):
            self.replace(pair)
        self.token.assert_not_called()


class EventsFile(io.BytesIO):
    def __init__(self, contents, on_close):
        super().__init__(contents)
        self.on_close = on_close

    def close(self):
        if not self.closed:
            self.on_close()
        super().close()


if __name__ == "__main__":
    unittest.main()
