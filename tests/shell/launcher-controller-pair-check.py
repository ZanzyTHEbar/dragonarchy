#!/usr/bin/env python3
"""Exercise the installed controller source without a user manager or sockets."""
from contextlib import nullcontext
import errno
import os
from pathlib import Path
import runpy
import socket
import stat
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, call, patch


OUTPUTS = Path(__file__).resolve().parents[2] / "packages/hyprland/.local/bin/dragon-session-outputs"
COMPOSITOR_FD, BACKEND_FD, WALKER_FD = 10010, 10021, 10022


class LauncherControllerPair(unittest.TestCase):
    def setUp(self):
        self.g = runpy.run_path(str(OUTPUTS))["_require_launcher_pair"].__globals__
        invocation = self.g["_LauncherInvocation"]
        self.backend = invocation("backend-owned.service", "1" * 32, "41:500",
                                  ("/owner/backend", 8, 30), 30, ("3" * 32, ":1.1"), 100)
        self.walker = invocation("popup-owned.service", "2" * 32, "42:501",
                                 ("/owner/popup", 8, 31), 31, ("3" * 32, ":1.1"), 101)
        self.base = Path(self.enterContext(TemporaryDirectory()))
        self.runtime = self.base / "runtime"
        self.runtime.mkdir(mode=0o700)
        self.namespace = self.runtime / ("dragon-launcher-" + "a" * 32)
        self.namespace.mkdir(mode=0o700)
        self.namespace_fd = os.open(self.namespace, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, self.namespace_fd)
        self.successor = self.runtime / ("dragon-launcher-" + "b" * 32)
        self.pair = self.g["_LauncherPair"](
            "11:400", COMPOSITOR_FD, self.namespace, self.namespace_fd,
            (self.backend, BACKEND_FD), (self.walker, WALKER_FD))
        self.processes = {COMPOSITOR_FD: self.pair.compositor, BACKEND_FD: self.backend.process,
                          WALKER_FD: self.walker.process}
        self.pinned = Mock(side_effect=self.processes.__getitem__)
        self.exited = Mock(return_value=False)
        self.live = Mock()
        self.token = Mock(return_value="b" * 32)
        self.ctl = Mock(side_effect=AssertionError("no user manager operation"))
        self.real_connect = Mock(side_effect=AssertionError("no real socket connection"))
        self.enterContext(patch.dict(self.g, pinned_identity=self.pinned, exited=self.exited,
                                     live=self.live, ctl=self.ctl, transient=self.ctl,
                                     connect_stream=self.real_connect))
        self.enterContext(patch.object(self.g["secrets"], "token_hex", self.token))
        self.real_fstat = os.fstat
        self.fstat = self.enterContext(patch.object(
            os, "fstat", side_effect=lambda fd: object() if fd in (BACKEND_FD, WALKER_FD) else self.real_fstat(fd)))
        self.observe = Mock(side_effect=lambda name: self.units.get(name))
        self.enterContext(patch.dict(self.g,
            _observe_launcher_invocation=lambda member, *_: self.observe(member.unit),
            _launcher_group_populated=Mock(return_value=False)))
        self.set_state("live")
        self.real_mkdir = os.mkdir
        self.mkdir = self.enterContext(patch.object(os, "mkdir", wraps=self.real_mkdir))
        self.addCleanup(self.ctl.assert_not_called)
        self.addCleanup(self.real_connect.assert_not_called)

    def set_state(self, state):
        self.units = {member.unit: (member, state) for member in (self.backend, self.walker)}
        self.exited.return_value = state == "terminal"

    def connection(self, pid=42, uid=None, response=(b"A", b"")):
        client = Mock(spec=socket.socket)
        client.getsockopt.return_value = struct.pack("3i", pid, os.getuid() if uid is None else uid, 1000)
        client.recv.side_effect = response
        return Mock(return_value=nullcontext(client)), client

    def popup(self, connect):
        self.g["_launcher_private_popup"](self.pair, self.runtime, connect)

    def replace(self):
        return self.g["_launcher_replacement_namespace"](self.pair, self.runtime)

    def refuse(self, error, message=None):
        expected = self.assertRaises(error) if message is None else self.assertRaisesRegex(error, message)
        with expected, self.replace():
            self.fail("unexpected namespace reservation")

    def swap_incumbent(self):
        self.namespace.rename(self.base / "incumbent")
        self.namespace.mkdir(mode=0o700)

    def test_private_popup_checks_exact_pair_and_passive_peer_before_one_fixed_request(self):
        connect, client = self.connection()
        trace = Mock()
        trace.attach_mock(self.observe, "observe")
        trace.attach_mock(connect, "connect")
        trace.attach_mock(client.getsockopt, "credentials")
        trace.attach_mock(client.sendall, "send")
        trace.attach_mock(client.shutdown, "half_close")
        self.popup(connect)
        sample = [call.observe(self.backend.unit), call.observe(self.walker.unit)]
        self.assertEqual(trace.mock_calls, [
            *sample, call.connect(self.namespace / "walker.sock"),
            call.credentials(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")),
            *sample, call.send(b"P"), call.half_close(socket.SHUT_WR), *sample,
        ])

    def test_wrong_socket_pid_or_uid_receives_no_bytes(self):
        for pid, uid in [(41, os.getuid()), (42, os.getuid() + 1)]:
            with self.subTest(pid=pid, uid=uid):
                connect, client = self.connection(pid, uid)
                with self.assertRaisesRegex(RuntimeError, "not served by the pinned unit"):
                    self.popup(connect)
                client.sendall.assert_not_called()
                client.shutdown.assert_not_called()

    def test_unknown_invocation_prevents_even_passive_connect(self):
        del self.units[self.walker.unit]
        connect, _ = self.connection()
        with self.assertRaisesRegex(RuntimeError, "exact live"):
            self.popup(connect)
        connect.assert_not_called()

    def test_reused_process_or_namespace_changed_after_connect_prevents_send(self):
        for lose_identity in (
            lambda: self.processes.update({WALKER_FD: "42:502"}),
            lambda: self.processes.update({COMPOSITOR_FD: "11:401"}),
            self.swap_incumbent,
        ):
            with self.subTest(case=lose_identity):
                connect, client = self.connection()
                manager = connect.return_value

                def change_on_connect(_):
                    lose_identity()
                    return manager

                connect.side_effect = change_on_connect
                with self.assertRaisesRegex(RuntimeError, "changed"):
                    self.popup(connect)
                client.sendall.assert_not_called()
                self.processes.update({WALKER_FD: self.walker.process, COMPOSITOR_FD: self.pair.compositor})

    def test_no_retry_or_argv_fallback_after_lost_or_malformed_reply(self):
        for reply in [(b"",), (TimeoutError(),), (b"A", b"extra")]:
            with self.subTest(reply=reply):
                connect, client = self.connection(response=reply)
                with patch.object(self.g["subprocess"], "run") as run:
                    with self.assertRaisesRegex(RuntimeError, "uncertain; do not retry"):
                        self.popup(connect)
                    run.assert_not_called()
                connect.assert_called_once()
                client.sendall.assert_called_once_with(b"P")

    def test_pair_lost_after_acknowledgment_does_not_repeat(self):
        connect, client = self.connection()
        self.observe.side_effect = [*self.units.values(), *self.units.values(), None]
        with self.assertRaisesRegex(RuntimeError, "uncertain; do not retry"):
            self.popup(connect)
        client.sendall.assert_called_once_with(b"P")

    def test_exact_terminal_pair_reserves_empty_private_pinned_namespace(self):
        self.set_state("terminal")
        with self.replace() as reservation:
            self.assertEqual(reservation.namespace, self.successor)
            fd = reservation.namespace_fd
            info = os.fstat(fd)
            self.assertTrue(os.path.samestat(info, self.successor.lstat()))
            self.assertTrue(stat.S_ISDIR(info.st_mode))
            self.assertEqual((info.st_uid, stat.S_IMODE(info.st_mode)), (os.getuid(), 0o700))
            self.assertFalse(os.path.samestat(info, os.fstat(self.namespace_fd)))
            self.assertEqual(os.listdir(fd), [])
            self.assertFalse(os.get_inheritable(fd))
        self.assertEqual(self.observe.call_args_list, [call(self.backend.unit), call(self.walker.unit)] * 2)
        self.assertEqual(self.exited.call_args_list, [call(BACKEND_FD), call(WALKER_FD)] * 2)
        self.assertEqual(self.pinned.call_args_list, [call(COMPOSITOR_FD)] * 2)
        self.token.assert_called_once_with(16)
        with self.assertRaises(OSError) as closed:
            os.fstat(fd)
        self.assertEqual(closed.exception.errno, errno.EBADF)
        self.assertTrue(os.path.samestat(info, self.successor.lstat()))
        self.assertTrue(os.path.samestat(self.namespace.lstat(), os.fstat(self.namespace_fd)))

    def test_live_pidfd_for_either_member_blocks_replacement_even_with_terminal_group(self):
        self.set_state("terminal")
        for fd in (BACKEND_FD, WALKER_FD):
            with self.subTest(fd=fd):
                self.exited.side_effect = lambda checked: checked != fd
                self.refuse(RuntimeError, "recorded launcher process is still live")
        self.mkdir.assert_not_called()
        self.token.assert_not_called()

    def test_unavailable_retained_pidfd_is_not_terminal_evidence(self):
        self.set_state("terminal")
        self.fstat.side_effect = self.real_fstat
        self.refuse(OSError)
        self.mkdir.assert_not_called()

    def test_refuses_unknown_live_reused_or_foreign_unit_process_and_group(self):
        for member in (self.backend, self.walker):
            path, dev, ino = member.cgroup
            for evidence in (
                None, (member, "unknown"), (member, "live"),
                (member._replace(unit="foreign.service"), "terminal"),
                (member._replace(invocation="3" * 32), "terminal"),
                (member._replace(process=member.process.split(":")[0] + ":999"), "terminal"),
                (member._replace(process="444:999"), "terminal"),
                (member._replace(cgroup=("/foreign", dev, ino)), "terminal"),
                (member._replace(cgroup=(path, dev, ino + 100)), "terminal"),
            ):
                with self.subTest(member=member.unit, evidence=evidence):
                    self.set_state("terminal")
                    self.units[member.unit] = evidence
                    self.refuse(RuntimeError, "exact terminal")
        self.mkdir.assert_not_called()
        self.token.assert_not_called()

    def test_foreign_compositor_or_reused_namespace_blocks_replacement(self):
        self.set_state("terminal")
        self.processes[COMPOSITOR_FD] = "11:401"
        self.refuse(RuntimeError, "compositor changed")
        self.processes[COMPOSITOR_FD] = self.pair.compositor
        self.swap_incumbent()
        self.mkdir.reset_mock()
        self.refuse(RuntimeError, "namespace changed")
        self.mkdir.assert_not_called()
        self.token.assert_not_called()

    def test_rejects_incumbent_name_without_mkdir(self):
        self.set_state("terminal")
        self.token.return_value = "a" * 32
        self.refuse(RuntimeError, "fresh private launcher namespace unavailable")
        self.mkdir.assert_not_called()

    def test_one_winner_and_no_adoption_even_after_pin_closes(self):
        self.set_state("terminal")
        with self.replace() as reservation:
            self.refuse(RuntimeError, "fresh private launcher namespace unavailable")
            info = os.fstat(reservation.namespace_fd)
            self.assertTrue(os.path.samestat(info, self.successor.lstat()))
        self.refuse(RuntimeError, "fresh private launcher namespace unavailable")
        self.assertTrue(os.path.samestat(info, self.successor.lstat()))
        self.assertEqual(self.token.call_args_list, [call(16)] * 3)
        self.assertEqual(self.mkdir.call_count, 3)

    def test_existing_dangling_symlink_is_neither_followed_nor_removed(self):
        self.set_state("terminal")
        missing = self.base / "missing"
        self.successor.symlink_to(missing)
        self.refuse(RuntimeError, "fresh private launcher namespace unavailable")
        self.assertEqual(self.successor.readlink(), missing)
        self.assertFalse(missing.exists())
        self.mkdir.assert_called_once()

    def test_symlinked_runtime_ancestor_is_refused_before_mutation(self):
        self.set_state("terminal")
        alias = self.base / "alias"
        alias.symlink_to(self.base)
        self.runtime = alias / "runtime"
        self.pair = self.pair._replace(namespace=self.runtime / self.namespace.name)
        self.refuse(OSError)
        self.mkdir.assert_not_called()
        self.observe.assert_not_called()

    def test_runtime_rebound_before_mkdir_never_creates_in_either_tree(self):
        self.set_state("terminal")
        old_root = self.base / "old-runtime"

        def swap_root(_):
            self.runtime.rename(old_root)
            self.real_mkdir(self.runtime, mode=0o700)
            return "b" * 32

        self.token.side_effect = swap_root
        self.refuse(RuntimeError, "private launcher runtime changed")
        self.mkdir.assert_not_called()
        self.assertFalse(self.successor.exists())
        self.assertFalse((old_root / self.successor.name).exists())

    def test_mkdir_does_not_follow_runtime_replacement_after_anchor_check(self):
        self.set_state("terminal")
        old_root = self.base / "old-runtime"

        def swap_then_mkdir(name, **kwargs):
            self.runtime.rename(old_root)
            self.real_mkdir(self.runtime, mode=0o700)
            self.real_mkdir(name, **kwargs)

        self.mkdir.side_effect = swap_then_mkdir
        self.refuse(FileNotFoundError)
        self.mkdir.assert_called_once()
        self.assertFalse(self.successor.exists())
        self.assertTrue((old_root / self.successor.name).is_dir())

    def test_nonprivate_runtime_refuses_without_mkdir(self):
        self.set_state("terminal")
        self.runtime.chmod(0o755)
        self.refuse(RuntimeError, "directory is not private")
        self.mkdir.assert_not_called()

    def test_lost_terminal_proof_after_mkdir_refuses_and_closes_opened_fds(self):
        self.set_state("terminal")
        self.observe.side_effect = [*self.units.values(), self.units[self.backend.unit], None]
        opened = []
        real_open = os.open

        def track_open(*args, **kwargs):
            fd = real_open(*args, **kwargs)
            opened.append(fd)
            return fd

        with patch.object(os, "open", side_effect=track_open):
            self.refuse(RuntimeError, "exact terminal")
        self.assertTrue(opened)
        for fd in opened:
            with self.assertRaises(OSError) as closed:
                os.fstat(fd)
            self.assertEqual(closed.exception.errno, errno.EBADF)
        self.mkdir.assert_called_once()
        self.assertEqual(list(self.successor.iterdir()), [])
        self.assertTrue(os.path.samestat(self.namespace.lstat(), os.fstat(self.namespace_fd)))

    def test_replaced_successor_during_second_proof_is_not_returned_or_removed(self):
        self.set_state("terminal")
        moved = self.base / "moved"
        foreign = self.base / "foreign"

        def observe(unit):
            if self.successor.is_dir():
                self.successor.rename(moved)
                self.successor.symlink_to(foreign)
            return self.units[unit]

        self.observe.side_effect = observe
        self.refuse(RuntimeError, "directory is not private")
        self.assertEqual(self.successor.readlink(), foreign)
        self.assertTrue(moved.is_dir())
        self.assertFalse(foreign.exists())

    def test_nonempty_successor_during_second_proof_is_not_returned_or_emptied(self):
        self.set_state("terminal")
        marker = self.successor / "foreign"

        def observe(unit):
            if self.successor.is_dir():
                marker.write_text("keep")
            return self.units[unit]

        self.observe.side_effect = observe
        self.refuse(RuntimeError, "namespace is not empty")
        self.assertEqual(marker.read_text(), "keep")

    def test_no_public_or_owner_dispatch_for_private_operations(self):
        values = [str(self.runtime), "hypr", "wayland-1", "session"]
        with patch.dict(self.g, identity=Mock(return_value=values)):
            for operation in ("launcher-popup", "launcher-recover", "launcher-replace"):
                with self.subTest(operation=operation), patch.object(self.g["sys"], "argv", [str(OUTPUTS), operation]):
                    with self.assertRaisesRegex(ValueError, "usage:"):
                        self.g["main"]()
                    with self.assertRaisesRegex(ValueError, "invalid output owner request"):
                        self.g["dispatch"](operation, "owner.service", {}, set())


if __name__ == "__main__":
    unittest.main()
