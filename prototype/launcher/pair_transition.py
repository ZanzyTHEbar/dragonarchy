"""Unselected Walker/Elephant controller decisions; no systemd or recovery entry point.

The caller must serialize with the compositor owner and keep pidfd and exact
unit/cgroup witnesses pinned through each operation. A missing unit or PID is
not proof that a previously observed invocation or its descendants terminated.
"""

from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path
import socket
import struct
import time


class Refused(RuntimeError):
    """Required ownership or terminal evidence was not established."""


_PEERCRED = struct.Struct("iII")


class State(Enum):
    LIVE = auto()
    TERMINAL = auto()
    UNKNOWN = auto()


@dataclass(frozen=True)
class Compositor:
    boot: str
    pid: int
    start_ticks: int
    wayland_socket: Path
    hyprland_signature: str


@dataclass(frozen=True)
class Invocation:
    unit: str
    invocation_id: str
    pid: int
    start_ticks: int
    cgroup: str


@dataclass(frozen=True)
class Pair:
    compositor: Compositor
    uid: int
    namespace: Path
    elephant: Invocation
    walker: Invocation


@dataclass(frozen=True)
class UnitEvidence:
    invocation: Invocation
    child: State
    group: State


@dataclass(frozen=True)
class Evidence:
    # None unless this exact compositor is still live and verified.
    compositor: Compositor | None
    elephant: UnitEvidence | None
    walker: UnitEvidence | None


def _require(pair: Pair, evidence: Evidence, state: State) -> None:
    if (not pair.namespace.is_absolute() or not pair.namespace.name.startswith("dragon-launcher-")
            or pair.elephant.pid <= 0 or pair.walker.pid <= 0 or pair.elephant.pid == pair.walker.pid
            or pair.elephant.unit == pair.walker.unit
            or pair.elephant.invocation_id == pair.walker.invocation_id):
        raise Refused("invalid recorded launcher pair")
    if evidence.compositor != pair.compositor:
        raise Refused("the recorded compositor is not confirmed")
    if any(
        observed != UnitEvidence(expected, state, state)
        for expected, observed in (
            (pair.elephant, evidence.elephant),
            (pair.walker, evidence.walker),
        )
    ):
        raise Refused(f"both exact launcher invocations need confirmed {state.name.lower()} children and groups")


def replacement_namespace(pair: Pair, evidence: Evidence, successor: Path) -> Path:
    """Admit a new namespace, not a stop, unlink, or bootstrap operation.

    TERMINAL must be witnessed on each recorded invocation: its pinned child
    exited and its pinned cgroup is empty and incapable of relaunch. `inactive`,
    no MainPID, an inaccessible group, or a different invocation are not this
    witness. The caller must next reserve the returned directory exclusively
    under the already verified real XDG_RUNTIME_DIR; never open an existing one.
    """
    _require(pair, evidence, State.TERMINAL)
    if (successor == pair.namespace or successor.parent != pair.namespace.parent
            or not successor.name.startswith("dragon-launcher-")):
        raise Refused("replacement requires a different private namespace")
    return successor


def request_popup(pair: Pair, observe, connect) -> None:
    """Dispatch once through the exact live pair; never replay an uncertain result.

    observe() rechecks the pinned compositor, processes and invocations, not
    cached snapshots. connect(path) opens a bounded, passive Unix connection.
    The dispatch acknowledgment is not evidence of compositor display or focus.
    """
    _require(pair, observe(), State.LIVE)
    with connect(pair.namespace / "walker.sock") as connection:
        credentials = connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, _PEERCRED.size)
        pid, uid, _gid = _PEERCRED.unpack(credentials)
        if (pid, uid) != (pair.walker.pid, pair.uid):
            raise Refused("private popup socket is not served by the recorded Walker")
        _require(pair, observe(), State.LIVE)
        try:
            deadline = time.monotonic() + 1.0
            connection.settimeout(1.0)
            connection.sendall(b"P")
            connection.shutdown(socket.SHUT_WR)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("popup dispatch timeout")
            connection.settimeout(remaining)
            if connection.recv(1) != b"A":
                raise Refused("popup dispatch not acknowledged")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("popup dispatch timeout")
            connection.settimeout(remaining)
            if connection.recv(1) != b"":
                raise Refused("popup dispatch reply exceeded one byte")
        except (OSError, Refused) as error:
            raise Refused("popup dispatch uncertain; do not retry") from error
        try:
            _require(pair, observe(), State.LIVE)
        except Refused as error:
            raise Refused("popup dispatch acknowledged, but launcher ownership changed; do not retry") from error
