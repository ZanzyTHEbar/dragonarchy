"""Offline battery lifecycle checks; no user manager, compositor or hardware."""

import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import unittest
from unittest import mock

import yaml


ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / "packages/hyprland/.local/bin"
TOKEN = "a" * 32
PROCESS = "123:45"
ANCHOR = f"dragon-output-owner-{TOKEN}.service"
PAIR = "dragon-output-battery-" + "b" * 32
VALUES = ["/fixture/runtime", "current", "wayland-1", "session"]


def load(name, directory=BIN, suffix=""):
    loader = importlib.machinery.SourceFileLoader(name, str(directory / (name + suffix)))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(module)
    return module


outputs = load("dragon-session-outputs")
desktop = load("dragon-desktop-session")


def result(code=0, stdout=""):
    return subprocess.CompletedProcess([], code, stdout, "")


def fixed_properties(name, **changes):
    props = dict(Id=name, LoadState="not-found", ActiveState="inactive", UnitFileState="",
                 Job="", Transient="no", NeedDaemonReload="no", TriggeredBy="",
                 WantedBy="", RequiredBy="", BoundBy="", UpheldBy="")
    if name == outputs.BATTERY_SERVICE:
        props["ControlGroup"] = ""
    props.update(changes)
    return result(stdout="".join(f"{key}={value}\n" for key, value in props.items()))


class BatteryLifecycle(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="battery-")))
        check = self.work / "battery-monitor"
        check.touch(mode=0o700)
        self.policy = self.work / "policy.json"
        self.policy.write_text('{"battery":{"enabled":true}}')
        self.enterContext(mock.patch.object(outputs, "BIN", self.work))
        self.enterContext(mock.patch.object(outputs, "POWER_POLICY", self.policy))
        self.fd, self.writer = os.pipe()
        self.addCleanup(os.close, self.writer)
        self.addCleanup(os.close, self.fd)
        self.enterContext(mock.patch.object(outputs, "pinned_identity", return_value=PROCESS))

    def test_inventory_only_selects_battery_payload_and_policy_on_firedragon(self):
        selector = load("host_selection", ROOT / "infra/chezmoi/lib", ".py")
        inventory = ROOT / "infra/ansible/inventory/host_vars"
        defaults = yaml.safe_load((ROOT / "infra/ansible/roles/thermal_control/defaults/main.yml").read_text())
        battery_manifest = ROOT / "infra/chezmoi/manifests/session-battery.manifest"
        payload = [line for line in battery_manifest.read_text().splitlines()
                   if line and not line.startswith("#")]
        self.assertEqual(payload, ["required|scripts/hardware/battery-monitor|dot_local/bin/battery-monitor"])
        fixed_dir = ROOT / "packages/hardware/.config/systemd/user"
        for name in (outputs.BATTERY_TIMER, outputs.BATTERY_SERVICE):
            self.assertFalse(os.path.lexists(fixed_dir / name))
        self.assertIn(
            "required|packages/hyprland/.local/bin/dragon-session-outputs|dot_local/bin/dragon-session-outputs",
            (ROOT / "infra/chezmoi/manifests/session-core.manifest").read_text().splitlines(),
        )
        for host in ("firedragon", "ubuntu-mobile-dev", "microdragon"):
            with self.subTest(host=host):
                values = yaml.safe_load((inventory / host / "00-defaults.yml").read_text())
                selection = selector.selection_from_data(values, host)
                manifests = selector.manifest_paths(ROOT, selection)
                policy = values.get("thermal_control_battery", defaults["thermal_control_battery"])
                self.assertIs(policy["enabled"], host == "firedragon")
                self.assertEqual(battery_manifest in manifests, host == "firedragon")
                for manifest in manifests:
                    source = manifest.read_text()
                    self.assertNotIn("dot_config/systemd/user/battery-monitor.timer", source)
                    self.assertNotIn("dot_config/systemd/user/battery-monitor.service", source)

    def test_desktop_routes_battery_only_to_exact_owner(self):
        runtime = self.work / "runtime"
        runtime.mkdir(mode=0o700)
        env = dict(zip(outputs.IDENTITY, [str(runtime), *VALUES[1:]], strict=True))

        def manager(argv, **_):
            for unit, extra in (
                ("gnome-keyring-daemon.socket", {"Listen": f"{runtime}/keyring/control (Stream)",
                                               "Accept": "no", "Triggers": "gnome-keyring-daemon.service"}),
                ("gnome-keyring-daemon.service", {}),
            ):
                fields = dict.fromkeys((*desktop.AUTH_PROPERTIES, *extra), "")
                if argv == ["systemctl", "--user", "show", "--all",
                            *(f"--property={key}" for key in fields), "--", unit]:
                    fields.update(Id=unit, LoadState="loaded", ActiveState="active", UnitFileState="static",
                                  FragmentPath=f"/usr/lib/systemd/user/{unit}",
                                  Job="0", Transient="no", NeedDaemonReload="no", **extra)
                    return result(stdout="".join(f"{key}={value}\n" for key, value in fields.items()))
            if argv in (
                *(["systemctl", "--user", "start", f"{unit}.service"]
                  for unit in ("dragon-hokum", "elephant", "walker")),
                *([str(desktop.BIN / command)] for command in ("theme-bootstrap", "dragon-audio-session")),
                [str(desktop.BIN / "theme-bg-apply"), "--startup"],
                *([str(desktop.OUTPUTS), action] for action in ("hokum-reload", "launcher-check")),
                *([str(desktop.OUTPUTS), action, TOKEN, PROCESS] for action in
                  ("start", "polkit-start", "wob-start", "clipboard-start", "idle-start",
                   "battery-start", "applets-start", "orbit-start")),
            ):
                return result()
            raise AssertionError(f"unexpected startup command: {argv}")

        with mock.patch.dict(os.environ, env, clear=True), \
             mock.patch.object(desktop, "prepare_startup", return_value={"token": TOKEN, "process": PROCESS}), \
             mock.patch.object(desktop.sys, "argv", ["dragon-desktop-session", "start"]), \
             mock.patch.object(desktop.subprocess, "run", side_effect=manager) as run, \
             mock.patch.object(desktop.sys, "stdout"):
            desktop.main()
        commands = [call.args[0] for call in run.call_args_list]
        self.assertIn([str(desktop.OUTPUTS), "battery-start", TOKEN, PROCESS], commands)
        self.assertFalse(any(unit in command for command in commands
                             for unit in (outputs.BATTERY_TIMER, outputs.BATTERY_SERVICE)))

    def test_disabled_and_invalid_policy_never_contact_manager(self):
        with mock.patch.object(outputs.subprocess, "run") as run:
            for value in (False, "false", 1, None):
                self.policy.write_text(json.dumps({"battery": {"enabled": value}}))
                if value is False:
                    outputs.start_battery(ANCHOR, {}, set(), self.fd)
                else:
                    with self.assertRaisesRegex(ValueError, "battery.enabled must be boolean"):
                        outputs.start_battery(ANCHOR, {}, set(), self.fd)
            self.policy.unlink()
            with self.assertRaisesRegex(ValueError, "battery policy unavailable"):
                outputs.start_battery(ANCHOR, {}, set(), self.fd)
            run.assert_not_called()

    def test_status_lists_only_exact_recorded_units_without_a_manager_write(self):
        with mock.patch.object(outputs, "identity", return_value=VALUES), \
             mock.patch.object(outputs, "identify", return_value=PROCESS) as identify, \
             mock.patch.object(outputs, "owner_request", side_effect=[PAIR, None, RuntimeError("unconfirmed")]) as request, \
             mock.patch.object(outputs, "ctl") as ctl, \
             mock.patch.object(outputs.sys, "argv", ["dragon-session-outputs", "battery-status"]), \
             mock.patch.object(outputs.sys, "stdout"):
            outputs.main()
            identify.assert_called_once_with(VALUES)
            request.assert_called_once_with("battery-status", VALUES, PROCESS)
            ctl.assert_called_once_with("list-units", "--all", "--full", "--no-pager",
                                        f"{PAIR}.timer", f"{PAIR}.service", check=True)
            ctl.reset_mock()
            outputs.main()
            with self.assertRaisesRegex(RuntimeError, "unconfirmed"):
                outputs.main()
            ctl.assert_not_called()

    def test_fixed_owners_are_read_only_and_fail_closed(self):
        for unit, invalid in (
            (outputs.BATTERY_TIMER, {"ActiveState": "active"}),
            (outputs.BATTERY_TIMER, {"LoadState": "loaded", "UnitFileState": "enabled"}),
            (outputs.BATTERY_TIMER, {"Job": "12"}),
            (outputs.BATTERY_TIMER, {"NeedDaemonReload": "yes"}),
            (outputs.BATTERY_SERVICE, {"WantedBy": "graphical-session.target"}),
            (outputs.BATTERY_SERVICE, {"UpheldBy": "foreign.target"}),
            (outputs.BATTERY_SERVICE, {"TriggeredBy": "other.timer"}),
            (outputs.BATTERY_SERVICE, {"Id": "foreign.service"}),
            (outputs.BATTERY_SERVICE, {"Transient": "yes"}),
            (outputs.BATTERY_SERVICE, {"ControlGroup": "/fixture/remnants"}),
        ):
            with self.subTest(unit=unit, invalid=invalid), \
                 mock.patch.object(outputs, "ctl", side_effect=lambda verb, name, *args, **kw:
                                   fixed_properties(name, **(invalid if name == unit else {}))) as ctl, \
                 mock.patch.object(outputs, "transient") as start:
                with self.assertRaisesRegex(RuntimeError, "approved battery cutover"):
                    outputs.start_battery(ANCHOR, {}, set(), self.fd)
                self.assertTrue(all(call.args[0] == "show" for call in ctl.call_args_list))
                start.assert_not_called()
        for reply in (result(1), result(stdout="LoadState=not-found\nActiveState=inactive\n")):
            with mock.patch.object(outputs, "ctl", return_value=reply):
                with self.assertRaisesRegex(RuntimeError, "not provably quiescent"):
                    outputs.refuse_fixed_battery()

    def test_disabled_fixed_pair_may_retain_its_inert_trigger_relationship(self):
        with mock.patch.object(outputs, "ctl", side_effect=[
            fixed_properties(outputs.BATTERY_TIMER, LoadState="loaded", UnitFileState="disabled"),
            fixed_properties(outputs.BATTERY_SERVICE, LoadState="loaded", UnitFileState="static",
                             TriggeredBy=outputs.BATTERY_TIMER),
        ]):
            outputs.refuse_fixed_battery()

    def test_pair_is_one_submission_with_original_cadence_and_cgroup_timeout(self):
        owned = {}
        with mock.patch.object(outputs, "ctl", side_effect=[
            fixed_properties(outputs.BATTERY_TIMER), fixed_properties(outputs.BATTERY_SERVICE), result(),
        ]) as ctl, mock.patch.object(outputs.subprocess, "run") as run:
            outputs.start_battery(ANCHOR, owned, set(), self.fd)
            outputs.start_battery(ANCHOR, owned, set(), self.fd)
        run.assert_called_once()
        command = run.call_args.args[0]
        self.assertRegex(owned["battery"], r"^dragon-output-battery-[0-9a-f]{32}$")
        self.assertEqual(command[:5], ["systemd-run", "--user", "--quiet",
                                      f"--unit={owned['battery']}.service", "--service-type=oneshot"])
        for prefix in ("--timer-property", "--property"):
            for property_ in (f"BindsTo={ANCHOR}", f"After={ANCHOR}", "CollectMode=inactive-or-failed"):
                self.assertIn(f"{prefix}={property_}", command)
        for timer in ("OnActiveSec=1min", "OnUnitInactiveSec=30sec", "AccuracySec=10sec"):
            self.assertIn(f"--timer-property={timer}", command)
        for service in ("TimeoutStartSec=3min", "KillMode=control-group", "SendSIGKILL=yes",
                        "RemainAfterExit=no", "Restart=no"):
            self.assertIn(f"--property={service}", command)
        self.assertNotIn("--no-block", command)
        self.assertEqual(command[-3:], [str(self.work / "dragon-session-outputs"), "battery-check", PROCESS])
        self.assertEqual(ctl.call_args.args[-2:], ("dragon-output-battery-*.timer", "dragon-output-battery-*.service"))

    def test_previous_pair_draining_or_manager_failure_blocks_new_submission(self):
        for reply in (result(stdout=f"{PAIR}.service loaded deactivating stop-sigterm\n"), result(1)):
            with self.subTest(reply=reply), mock.patch.object(outputs, "refuse_fixed_battery"), \
                 mock.patch.object(outputs, "ctl", return_value=reply), \
                 mock.patch.object(outputs, "transient") as start:
                with self.assertRaisesRegex(RuntimeError, "previous battery schedule not provably absent"):
                    outputs.start_battery(ANCHOR, {}, set(), self.fd)
                start.assert_not_called()

    def test_uncertain_submission_cannot_be_replayed_or_recorded_for_direct_stop(self):
        owned, uncertain = {}, set()
        with mock.patch.object(outputs, "refuse_fixed_battery"), \
             mock.patch.object(outputs, "ctl", return_value=result()), \
             mock.patch.object(outputs, "transient", side_effect=subprocess.TimeoutExpired("run", 12)) as start:
            for _ in range(2):
                with self.assertRaisesRegex(RuntimeError, "submission unconfirmed"):
                    outputs.start_battery(ANCHOR, owned, uncertain, self.fd)
            start.assert_called_once()
        self.assertEqual(owned, {})
        self.assertEqual(uncertain, {"battery"})
        with self.assertRaisesRegex(RuntimeError, "submission unconfirmed"):
            outputs.battery_owner_reply(owned, uncertain)

    def test_worker_revalidates_policy_fixed_owners_and_process_before_spawning(self):
        for identity, enabled, incumbent, message in (
            ("124:45", True, False, "process changed"),
            (PROCESS, False, False, "not declared"),
            (PROCESS, True, True, "cutover"),
        ):
            self.policy.write_text(json.dumps({"battery": {"enabled": enabled}}))
            with self.subTest(message=message), \
                 mock.patch.object(outputs, "pinned_identity", return_value=identity), \
                 mock.patch.object(outputs, "compositor_fd", side_effect=lambda _values: os.dup(self.fd)), \
                 mock.patch.object(outputs, "refuse_fixed_battery",
                                   side_effect=RuntimeError("cutover") if incumbent else None), \
                 mock.patch.object(outputs.subprocess, "Popen") as spawn:
                with self.assertRaisesRegex((RuntimeError, ValueError), message):
                    outputs.battery_check(VALUES, PROCESS)
                spawn.assert_not_called()

    def test_in_flight_check_aborts_on_pinned_exit_even_if_anchor_is_busy(self):
        check_fd, check_writer = os.pipe()
        self.addCleanup(os.close, check_writer)
        child = mock.Mock(pid=42)
        with mock.patch.object(outputs, "compositor_fd", side_effect=lambda _values: os.dup(self.fd)), \
             mock.patch.object(outputs, "refuse_fixed_battery"), \
             mock.patch.object(outputs.os, "pidfd_open", return_value=check_fd), \
             mock.patch.object(outputs.subprocess, "Popen") as spawn:
            def launch(*args):
                os.write(self.writer, b"exit")
                return child

            spawn.side_effect = launch
            with self.assertRaisesRegex(RuntimeError, "compositor exited during battery check"):
                outputs.battery_check(VALUES, PROCESS)
            spawn.assert_called_once_with([str(self.work / "battery-monitor")])
            child.wait.assert_not_called()

    def test_owner_refuses_foreign_start_and_leaves_pair_teardown_to_anchor_dependency(self):
        address = f"\0dragon-battery-fixture-{os.getpid()}-{self.work.name}"
        ready = threading.Event()
        errors = []

        def serve():
            try:
                outputs.serve(VALUES, TOKEN, PROCESS)
            except Exception as error:
                errors.append(error)

        def request(operation, values, *binding):
            with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as conn:
                conn.settimeout(3)
                conn.connect(address)
                conn.sendall(json.dumps([operation, values, *binding]).encode())
                return conn.recv(4096).decode()

        with mock.patch.object(outputs, "address", return_value=address), \
             mock.patch.object(outputs, "compositor_fd", side_effect=lambda _values: os.dup(self.fd)), \
             mock.patch.object(outputs, "notify_ready", side_effect=ready.set), \
             mock.patch.object(outputs, "start_battery", side_effect=lambda _anchor, owned, *_: owned.update(battery=PAIR)) as arm, \
             mock.patch.object(outputs, "ctl") as ctl:
            thread = threading.Thread(target=serve, daemon=True)
            thread.start()
            try:
                self.assertTrue(ready.wait(3))
                other = [VALUES[0], "other", *VALUES[2:]]
                self.assertIn("another compositor", request("battery-start", other, TOKEN, PROCESS))
                self.assertIn("does not match", request("battery-start", VALUES, "f" * 32, PROCESS))
                self.assertIn("another compositor process", request("battery-start", VALUES, TOKEN, "124:45"))
                self.assertIn("another compositor", request("battery-status", other, PROCESS))
                self.assertIn("another compositor process", request("battery-status", VALUES, "124:45"))
                self.assertIsNone(outputs.owner_request("battery-status", VALUES, PROCESS))
                arm.assert_not_called()
                self.assertEqual(request("battery-start", VALUES, TOKEN, PROCESS), "ok")
                self.assertEqual(outputs.owner_request("battery-status", VALUES, PROCESS), PAIR)
                arm.assert_called_once()
            finally:
                os.write(self.writer, b"exit")
                thread.join(3)
            self.assertFalse(thread.is_alive())
            self.assertEqual(errors, [])
            ctl.assert_not_called()


if __name__ == "__main__":
    unittest.main()
