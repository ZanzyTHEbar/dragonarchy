"""Offline checks of managed Polkit source selection and compositor ownership."""

from contextlib import ExitStack
import json
import os
from pathlib import Path
import runpy
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

import yaml


ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / "packages/hyprland/.local/bin"
sys.path.insert(0, str(ROOT / "infra/chezmoi/lib"))
from host_selection import manifest_paths, selection_from_data
from sync_manifest import plan

OUTPUTS = runpy.run_path(str(BIN / "dragon-session-outputs"))["main"].__globals__
DESKTOP = runpy.run_path(str(BIN / "dragon-desktop-session"))["main"].__globals__
TOKEN = "a" * 32
PROCESS = "123:45"
ANCHOR = f"dragon-output-owner-{TOKEN}.service"
NAME = "dragon-output-polkit-" + "b" * 32 + ".service"
FIXED = "polkit-agent.service"
VALUES = ["/fixture/runtime", "instance", "wayland-1", "session"]
ARCH = "/usr/lib/mate-polkit/polkit-mate-authentication-agent-1"
DEBIAN = "/usr/libexec/polkit-mate-authentication-agent-1"


def reply(stdout="", code=0):
    return subprocess.CompletedProcess([], code, stdout, "")


class PolkitLifecycle(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="polkit-")))
        self.provider = self.work / "provider"
        self.enterContext(mock.patch.dict(OUTPUTS, POLKIT_PROVIDER=self.provider))

    def test_selected_source_plans_for_baseline_hosts(self):
        defaults = yaml.safe_load((ROOT / "infra/ansible/roles/hyprland/defaults/main.yml").read_text())
        for host, platform, binary in (
            ("firedragon", "arch", ARCH), ("ubuntu-mobile-dev", "debian", DEBIAN),
            ("microdragon", None, None),
        ):
            with self.subTest(host=host):
                vars_path = ROOT / f"infra/ansible/inventory/host_vars/{host}/00-defaults.yml"
                selection = selection_from_data(yaml.safe_load(vars_path.read_text()), host)
                entries, excludes = plan(ROOT, manifest_paths(ROOT, selection), host, self.work / host)
                self.assertFalse(any(FIXED in target for target in entries))
                target = "dot_config/dragon/polkit-agent"
                if platform:
                    self.assertEqual(entries[target][0].read_bytes(), binary.encode() + b"\n")
                    self.assertIn(binary, [row["path"] for row in
                                           defaults["hyprland_required_paths_by_platform"][platform]])
                    self.assertTrue({f"dot_config/systemd/user/{FIXED}", f"dot_config/systemd/user/{FIXED}.d"}
                                    <= excludes)
                    for helper in ("dragon-desktop-session", "dragon-session-outputs"):
                        self.assertEqual(entries[f"dot_local/bin/executable_{helper}"][0], BIN / helper)
                    self.assertIn('dragon-desktop-session" start',
                                  entries["dot_config/hypr/lua/autostart.lua"][0].read_text())
                else:
                    self.assertNotIn(target, entries)
                    self.assertNotIn("dot_local/bin/executable_dragon-session-outputs", entries)

    def test_literal_provider_selection_has_no_fallback(self):
        with mock.patch.object(OUTPUTS["Path"], "is_file", return_value=True), \
             mock.patch.object(os, "access", return_value=True) as access:
            for binary in (ARCH, DEBIAN):
                self.provider.write_text(binary + "\n")
                self.assertEqual(OUTPUTS["polkit_binary"](), binary)
                access.assert_called_with(binary, os.X_OK)
            access.reset_mock()
            for invalid in ("", "polkit-mate-authentication-agent-1\n", ARCH + " --replace\n",
                            DEBIAN + "\n" + ARCH + "\n"):
                self.provider.write_text(invalid)
                with self.assertRaisesRegex(ValueError, "invalid managed polkit"):
                    OUTPUTS["polkit_binary"]()
            access.assert_not_called()
            self.provider.write_text(ARCH + "\n")
            access.return_value = False
            with self.assertRaisesRegex(ValueError, "not executable"):
                OUTPUTS["polkit_binary"]()
            access.assert_called_once_with(ARCH, os.X_OK)
            access.reset_mock()
            self.provider.unlink()
            with self.assertRaises(FileNotFoundError):
                OUTPUTS["polkit_binary"]()
            access.assert_not_called()

    def test_desktop_start_uses_binding_and_does_not_restart_fixed_owner(self):
        env = dict(zip(OUTPUTS["IDENTITY"], (str(self.work), *VALUES[1:])))

        def manager(argv, **_):
            for unit, extra in (
                ("gnome-keyring-daemon.socket", {"Listen": f"{self.work}/keyring/control (Stream)",
                                               "Accept": "no", "Triggers": "gnome-keyring-daemon.service"}),
                ("gnome-keyring-daemon.service", {}),
            ):
                fields = dict.fromkeys((*DESKTOP["AUTH_PROPERTIES"], *extra), "")
                if argv == ["systemctl", "--user", "show", "--all",
                            *(f"--property={key}" for key in fields), "--", unit]:
                    fields.update(Id=unit, LoadState="loaded", ActiveState="active", UnitFileState="static",
                                  FragmentPath=f"/usr/lib/systemd/user/{unit}",
                                  Job="0", Transient="no", NeedDaemonReload="no", **extra)
                    return reply("".join(f"{key}={value}\n" for key, value in fields.items()))
            if argv in (
                *(["systemctl", "--user", "start", f"{unit}.service"]
                  for unit in ("dragon-hokum", "elephant", "walker")),
                *([str(DESKTOP["BIN"] / command)] for command in ("theme-bootstrap", "dragon-audio-session")),
                [str(DESKTOP["BIN"] / "theme-bg-apply"), "--startup"],
                *([str(DESKTOP["OUTPUTS"]), action] for action in ("hokum-reload", "launcher-check")),
                *([str(DESKTOP["OUTPUTS"]), action, TOKEN, PROCESS] for action in
                  ("start", "polkit-start", "wob-start", "clipboard-start", "idle-start",
                   "battery-start", "applets-start", "orbit-start")),
            ):
                return reply()
            raise AssertionError(f"unexpected startup command: {argv}")

        with mock.patch.dict(os.environ, env, clear=True), \
             mock.patch.object(sys, "argv", ["dragon-desktop-session", "start"]), \
             mock.patch.dict(DESKTOP, prepare_startup=lambda _: dict(token=TOKEN, process=PROCESS)), \
             mock.patch.object(subprocess, "run", side_effect=manager) as run, mock.patch("builtins.print"):
            DESKTOP["main"]()
        commands = [call.args[0] for call in run.call_args_list]
        self.assertIn([str(DESKTOP["OUTPUTS"]), "polkit-start", TOKEN, PROCESS], commands)
        self.assertFalse(any(FIXED in argv for argv in commands))

    def test_incumbent_and_ambiguous_manager_state_are_read_only(self):
        cases = (
            ("FragmentPath=/fixture/polkit-agent.service", "", False),
            ("DropInPaths=/fixture/polkit-agent.service.d/provider.conf", "", False),
            ("MainPID=13", "", False),
            ("", f"{NAME} loaded deactivating stop-sigterm\n", False),
            ("", "app-polkit@autostart.service loaded activating start\n", False),
            ("", "", True),
        )
        for changed, listed, running in cases:
            def show(name, *properties, **_):
                states = dict.fromkeys(properties, "")
                states.update(Id=name, LoadState="not-found", ActiveState="inactive",
                              Transient="no", NeedDaemonReload="no", MainPID="0")
                if changed:
                    key, value = changed.split("=", 1)
                    states[key] = value
                return reply(), states

            with self.subTest(case=(changed, listed, running)), mock.patch.dict(
                OUTPUTS, unit_properties=mock.Mock(side_effect=show), ctl=mock.Mock(return_value=reply(listed)),
                applet_process_present=mock.Mock(side_effect=lambda name: running and name == "hyprpolkitagent"),
                transient=mock.Mock(), polkit_binary=lambda: DEBIAN,
            ):
                with self.assertRaisesRegex(RuntimeError, "cutover"):
                    OUTPUTS["start_polkit"](ANCHOR, {}, set(), 13)
                OUTPUTS["transient"].assert_not_called()
                self.assertTrue(all(call.args[0] in ("list-unit-files", "list-units")
                                    for call in OUTPUTS["ctl"].call_args_list))

    def test_only_one_bound_cgroup_request_and_lost_reply_is_not_replayed(self):
        for uncertain_reply in (False, True):
            owned, uncertain = {}, set()
            with self.subTest(uncertain=uncertain_reply), mock.patch.dict(
                OUTPUTS, polkit_binary=lambda: ARCH, refuse_polkit_incumbents=mock.Mock(),
                pinned_identity=lambda _: PROCESS,
            ), mock.patch.object(OUTPUTS["secrets"], "token_hex", return_value="b" * 32), \
                 mock.patch.object(subprocess, "run") as run:
                if uncertain_reply:
                    run.side_effect = subprocess.TimeoutExpired("systemd-run", 12)
                    for _ in range(2):
                        with self.assertRaisesRegex(RuntimeError, "submission unconfirmed"):
                            OUTPUTS["start_polkit"](ANCHOR, owned, uncertain, 13)
                    self.assertEqual(owned, {})
                    self.assertEqual(uncertain, {"polkit"})
                else:
                    for _ in range(2):
                        OUTPUTS["start_polkit"](ANCHOR, owned, uncertain, 13)
                    self.assertEqual(owned, {"polkit": NAME})
                run.assert_called_once()
                argv = run.call_args.args[0]
                self.assertEqual(argv[:5], ["systemd-run", "--user", "--quiet", f"--unit={NAME}",
                                             "--service-type=exec"])
                for value in (f"BindsTo={ANCHOR}", f"After={ANCHOR}", "KillMode=control-group", "Restart=no"):
                    self.assertIn(f"--property={value}", argv)
                self.assertIn("--no-block", argv)
                self.assertEqual(argv[-4:], ["polkit-run", NAME, PROCESS, ARCH])

    def test_worker_requires_owner_live_compositor_and_matching_provider_and_session(self):
        for failure, message in (
            ("process", "process changed"), ("admission", "unconfirmed"),
            ("selection", "provider changed"), ("session", "different login session"),
            ("incumbent", "cutover"), ("exit", "exited"), (None, None),
        ):
            with self.subTest(failure=failure), mock.patch.dict(
                OUTPUTS, compositor_fd=mock.Mock(return_value=13),
                pinned_identity=lambda _: "124:45" if failure == "process" else PROCESS,
                owner_request=mock.Mock(side_effect=RuntimeError("unconfirmed") if failure == "admission" else None),
                polkit_binary=lambda: ARCH if failure == "selection" else DEBIAN,
                refuse_polkit_incumbents=mock.Mock(side_effect=RuntimeError("cutover") if failure == "incumbent" else None),
                live=mock.Mock(side_effect=RuntimeError("exited") if failure == "exit" else None),
            ), mock.patch.dict(os.environ, WAYLAND_SOCKET="redirected"), mock.patch.object(os, "close"), \
                 mock.patch.object(os, "execv") as execute, mock.patch.object(
                     subprocess, "run", return_value=reply("other\n" if failure == "session" else "session\n"),
                 ) as run:
                if message:
                    with self.assertRaisesRegex(RuntimeError, message):
                        OUTPUTS["run_polkit"](VALUES, NAME, PROCESS, DEBIAN)
                    execute.assert_not_called()
                else:
                    OUTPUTS["run_polkit"](VALUES, NAME, PROCESS, DEBIAN)
                    OUTPUTS["owner_request"].assert_called_once_with("polkit-admit", VALUES, NAME, PROCESS)
                    OUTPUTS["refuse_polkit_incumbents"].assert_called_once_with(NAME)
                    run.assert_called_once_with(["/usr/bin/loginctl", "show-session", "auto", "--property=Id",
                                                 "--value"], check=True, capture_output=True, text=True, timeout=5)
                    execute.assert_called_once_with(DEBIAN, [DEBIAN])
                    self.assertNotIn("WAYLAND_SOCKET", os.environ)

    def test_owner_admits_only_its_confirmed_bound_worker_and_exits_without_foreign_stop(self):
        address = f"\0polkit-test-{os.getpid()}-{self.work.name}"
        ready = threading.Event()
        errors = []

        def serve():
            try:
                OUTPUTS["serve"](VALUES, TOKEN, PROCESS)
            except Exception as error:
                errors.append(error)

        def request(operation, *binding):
            with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as connection:
                connection.settimeout(3)
                connection.connect(address)
                connection.sendall(json.dumps([operation, VALUES, *binding]).encode())
                return connection.recv(4096).decode()

        with ExitStack() as stack:
            read_fd, write_fd = os.pipe()
            for fd in (read_fd, write_fd):
                stack.callback(os.close, fd)
            state = mock.Mock(return_value=("pending", os.getpid() + 1))
            ctl = mock.Mock(side_effect=AssertionError("unexpected manager call"))
            stack.enter_context(mock.patch.dict(
                OUTPUTS, address=lambda: address, compositor_fd=lambda _: os.dup(read_fd),
                pinned_identity=lambda _: PROCESS, notify_ready=ready.set, bound_service_state=state, ctl=ctl,
                start_polkit=lambda _anchor, owned, *_: owned.update(polkit=NAME),
            ))
            thread = threading.Thread(target=serve, daemon=True)
            thread.start()
            try:
                self.assertTrue(ready.wait(3))
                self.assertIn("not confirmed", request("polkit-admit", NAME, PROCESS))
                self.assertIn("does not match", request("polkit-start", "f" * 32, PROCESS))
                self.assertIn("another compositor process", request("polkit-start", TOKEN, "124:45"))
                self.assertEqual(request("polkit-start", TOKEN, PROCESS), "ok")
                self.assertIn("not confirmed", request("polkit-admit", FIXED, PROCESS))
                self.assertIn("cannot verify", request("polkit-admit", NAME, PROCESS))
                state.return_value = ("pending", os.getpid())
                self.assertEqual(request("polkit-admit", NAME, PROCESS), "ok")
                state.assert_called_with(NAME, ANCHOR)
            finally:
                os.write(write_fd, b"exit")
                thread.join(3)
            self.assertFalse(thread.is_alive())
            self.assertEqual(errors, [])
            ctl.assert_not_called()


if __name__ == "__main__":
    unittest.main()
