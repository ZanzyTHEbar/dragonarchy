#!/usr/bin/env python3
"""Offline candidate gates; no systemd, filesystem reservation or popup."""

from dataclasses import replace
from pathlib import Path
import socket
import struct
import sys
import unittest
from unittest.mock import MagicMock, Mock, call

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "prototype/launcher"))
from pair_transition import (  # noqa: E402
    Compositor, Evidence, Invocation, Pair, Refused, State, UnitEvidence,
    replacement_namespace, request_popup,
)


class CandidatePair(unittest.TestCase):
    pair = Pair(
        Compositor("boot", 11, 40, Path("/run/user/1000/wayland-1"), "compositor"),
        1000,
        Path("/run/user/1000/dragon-launcher-old"),
        Invocation("candidate-elephant.service", "elephant-old", 20, 50, "/launcher/elephant"),
        Invocation("candidate-walker.service", "walker-old", 21, 51, "/launcher/walker"),
    )
    successor = pair.namespace.with_name("dragon-launcher-new")

    def evidence(self, state):
        return Evidence(
            self.pair.compositor,
            UnitEvidence(self.pair.elephant, state, state),
            UnitEvidence(self.pair.walker, state, state),
        )

    def connection(self, pid=21, uid=1000, response=(b"A", b"")):
        client = Mock(spec=socket.socket)
        client.getsockopt.return_value = struct.pack("iII", pid, uid, 1000)
        client.recv.side_effect = response
        manager = MagicMock()
        manager.__enter__.return_value = client
        return Mock(return_value=manager), client

    def test_popup_dispatches_once_after_exact_peer_and_compositor_proof(self):
        connect, client = self.connection()
        observe = Mock(return_value=self.evidence(State.LIVE))
        trace = Mock()
        trace.attach_mock(observe, "observe")
        trace.attach_mock(connect, "connect")
        trace.attach_mock(client.getsockopt, "peer")
        trace.attach_mock(client.sendall, "write")
        trace.attach_mock(client.shutdown, "half_close")

        request_popup(self.pair, observe, connect)

        self.assertEqual(trace.mock_calls, [
            call.observe(),
            call.connect(self.pair.namespace / "walker.sock"),
            call.peer(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("iII")),
            call.observe(),
            call.write(b"P"),
            call.half_close(socket.SHUT_WR),
            call.observe(),
        ])

    def test_passive_connect_sends_nothing_to_wrong_pid_or_uid(self):
        for pid, uid in [(20, 1000), (21, 1001)]:
            with self.subTest(pid=pid, uid=uid):
                connect, client = self.connection(pid, uid)
                with self.assertRaisesRegex(Refused, "not served by the recorded Walker"):
                    request_popup(self.pair, Mock(return_value=self.evidence(State.LIVE)), connect)
                client.sendall.assert_not_called()
                client.shutdown.assert_not_called()

    def test_loss_of_exact_invocation_or_compositor_before_send_does_not_dispatch(self):
        live = self.evidence(State.LIVE)
        for changed in (
            replace(live, compositor=None),
            replace(live, compositor=replace(live.compositor, start_ticks=41)),
            replace(live, walker=replace(live.walker, invocation=replace(self.pair.walker, start_ticks=52))),
            replace(live, elephant=replace(live.elephant, group=State.UNKNOWN)),
        ):
            with self.subTest(changed=changed):
                connect, client = self.connection()
                with self.assertRaises(Refused):
                    request_popup(self.pair, Mock(side_effect=[live, changed]), connect)
                client.sendall.assert_not_called()

    def test_unknown_pair_prevents_even_a_passive_connect(self):
        connect, _ = self.connection()
        live = replace(self.evidence(State.LIVE), walker=None)
        with self.assertRaises(Refused):
            request_popup(self.pair, Mock(return_value=live), connect)
        connect.assert_not_called()

    def test_lost_or_malformed_acknowledgment_does_not_replay(self):
        for response in ([b""], [TimeoutError()], [b"A", b"A"]):
            with self.subTest(response=response):
                connect, client = self.connection(response=response)
                with self.assertRaisesRegex(Refused, "uncertain; do not retry"):
                    request_popup(self.pair, Mock(return_value=self.evidence(State.LIVE)), connect)
                connect.assert_called_once()
                client.sendall.assert_called_once_with(b"P")

    def test_acknowledged_dispatch_does_not_hide_new_compositor(self):
        connect, client = self.connection()
        live = self.evidence(State.LIVE)
        with self.assertRaisesRegex(Refused, "ownership changed; do not retry"):
            request_popup(self.pair, Mock(side_effect=[live, live, replace(live, compositor=None)]), connect)
        client.sendall.assert_called_once_with(b"P")

    def test_replacement_needs_both_exact_terminal_children_and_groups(self):
        terminal = self.evidence(State.TERMINAL)
        self.assertEqual(replacement_namespace(self.pair, terminal, self.successor), self.successor)
        for role in ("elephant", "walker"):
            recorded = getattr(terminal, role)
            for observed in (
                None,
                replace(recorded, child=State.LIVE),
                replace(recorded, child=State.UNKNOWN),
                replace(recorded, group=State.LIVE),
                replace(recorded, group=State.UNKNOWN),
                replace(recorded, invocation=replace(recorded.invocation, invocation_id="different")),
                replace(recorded, invocation=replace(recorded.invocation, cgroup="/other")),
            ):
                with self.subTest(role=role, observed=observed):
                    with self.assertRaises(Refused):
                        replacement_namespace(self.pair, replace(terminal, **{role: observed}), self.successor)
        with self.assertRaisesRegex(Refused, "compositor"):
            replacement_namespace(self.pair, replace(terminal, compositor=None), self.successor)

    def test_replacement_refuses_reuse_or_another_runtime(self):
        terminal = self.evidence(State.TERMINAL)
        for successor in (self.pair.namespace, Path("/elsewhere/dragon-launcher-new"), Path("dragon-launcher-new")):
            with self.subTest(successor=successor):
                with self.assertRaisesRegex(Refused, "different private namespace"):
                    replacement_namespace(self.pair, terminal, successor)


if __name__ == "__main__":
    unittest.main()
