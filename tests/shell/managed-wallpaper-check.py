#!/usr/bin/env python3
"""Offline managed wallpaper routing, publication, and renderer ownership."""

from contextlib import nullcontext
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / "packages/hyprland/.local/bin"
THEME = ROOT / "packages/theme-runtime/.local/bin/theme-bootstrap"
HELPERS = ROOT / "scripts/theme-manager"
OUT = runpy.run_path(str(BIN / "dragon-session-outputs"))["main"].__globals__
RENDER = runpy.run_path(str(THEME))["lua_palette"]
ANCHOR = "dragon-output-owner-" + "a" * 32 + ".service"
NAME = "dragon-output-wallpaper-" + "b" * 32 + ".service"
PID, INVOCATION, FD, COMPOSITOR = 44, "c" * 32, 101, 102

sys.path.insert(0, str(ROOT / "infra/chezmoi/lib"))
from host_selection import manifest_paths, selection_from_data
from sync_manifest import plan


class ManagedWallpaper(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="managed-wallpaper-")))
        self.config = self.home / "config"
        self.current = self.config / "current"
        self.ready = self.current / ".theme-snapshots/stable/local-theme"
        self.ready.mkdir(parents=True)
        (self.ready.parent / "source").write_text(str(self.home / "personal-theme"))
        (self.current / "theme").symlink_to(self.ready)
        (self.current / ".theme-bootstrap.lock").touch()
        self.palette = self.ready / "hyprland-palette.conf"
        self.palette.write_text("".join(f"${key} = rgba(123456)\n" for key in
                                        ("background", "foreground", "accent", "green", "comment", "yellow")))
        self.colors = self.config / "hypr/colors-theme.lua"
        self.colors.parent.mkdir()
        self.colors.write_bytes(RENDER(self.palette.read_bytes()))
        self.receipt = self.current / ".published-palette"
        self.receipt.write_text(hashlib.sha256(self.colors.read_bytes()).hexdigest())
        self.background = self.current / "background"
        self.binary = self.home / "swaybg"
        self.binary.touch(mode=0o700)
        self.env = {"HOME": str(self.home), "XDG_CONFIG_HOME": str(self.config),
                    "XDG_STATE_HOME": str(self.home / "state"), "PATH": "/usr/bin:/bin",
                    "XDG_RUNTIME_DIR": str(self.home / "runtime"), "WAYLAND_DISPLAY": "wayland-fixture"}
        self.enterContext(mock.patch.dict(os.environ, self.env, clear=True))
        self.enterContext(mock.patch.dict(OUT, BIN=THEME.parent, WALLPAPER_BINARY=self.binary))

    def request(self, operation, owned, uncertain):
        OUT["wallpaper_request"](operation, ANCHOR, owned, uncertain, COMPOSITOR,
                                 str(self.ready), ["fit", "#112233"])

    def test_selected_source_plans(self):
        for host in ("firedragon", "ubuntu-mobile-dev", "microdragon", "dev-vm"):
            with self.subTest(host=host):
                vars_path = ROOT / f"infra/ansible/inventory/host_vars/{host}/00-defaults.yml"
                selected = selection_from_data(yaml.safe_load(vars_path.read_text()), host)
                entries, _ = plan(ROOT, manifest_paths(ROOT, selected), host, self.home / host)
                sources = {entry[0] for entry in entries.values()}
                required = {BIN / "dragon-session-outputs", THEME, HELPERS / "theme-bg-apply",
                            HELPERS / "wallpaper-apply", HELPERS / "lib/live.py"}
                self.assertNotIn("dot_config/systemd/user/dragon-wallpaper.service", entries)
                self.assertNotIn("dot_local/libexec/dragon/theme-manager/executable_wallpaper-run", entries)
                self.assertFalse(any("wallpaper.conf" in path for path in entries))
                if host in ("firedragon", "ubuntu-mobile-dev"):
                    self.assertTrue(required <= sources)
                else:
                    self.assertTrue(required.isdisjoint(sources))

    def test_installed_route_and_after_commit_failure_preserve_personal_settings(self):
        bin_dir = self.home / ".local/bin"
        helpers = self.home / ".local/libexec/dragon/theme-manager"
        bin_dir.mkdir(parents=True)
        (helpers / "lib").mkdir(parents=True)
        shutil.copy2(THEME, bin_dir)
        for name in ("theme-bg-apply", "theme-set-background"):
            shutil.copy2(HELPERS / name, bin_dir)
        for name in ("wallpaper-apply", "lib/live.py", "lib/wallpaper-utils.sh"):
            shutil.copy2(HELPERS / name, helpers / name)
        log = self.home / "wallpaper-request"
        controller = bin_dir / "dragon-session-outputs"
        controller.write_text('#!/usr/bin/python3\nimport json, os, sys\n'
                              'with open(os.environ["TEST_LOG"], "a") as f:\n'
                              '    print(json.dumps(sys.argv[1:]), file=f)\n'
                              'sys.exit(int(os.environ.get("TEST_EXIT", "0")))\n')
        controller.chmod(0o700)
        for name in ("swaybg", "swww", "swww-daemon", "systemctl"):
            stub = bin_dir / name
            stub.write_text('#!/bin/sh\necho "unexpected provider/manager command" >&2\nexit 99\n')
            stub.chmod(0o700)
        prefs = self.config / "theme-manager/wallpaper.conf"
        prefs.parent.mkdir()
        personal = (b"WALLPAPER_BACKEND=auto\nWALLPAPER_MODE=tile\nWALLPAPER_FALLBACK_COLOR=#abcdef\n"
                    b"SWWW_TRANSITION_TYPE=wipe\n")
        prefs.write_bytes(personal)
        env = dict(self.env, TEST_LOG=str(log), WALLPAPER_BACKEND="swww")

        def run(name, *args, **extra):
            return subprocess.run([bin_dir / name, *args], env=dict(env, **extra), capture_output=True,
                                  text=True, timeout=5)

        result = run("theme-bg-apply", "--startup")
        self.assertEqual(result.returncode, 0, result.stderr)
        image = self.home / "a personal wallpaper.png"
        image.touch()
        result = run("theme-set-background", image, TEST_EXIT="1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Background selection committed; live wallpaper refresh", result.stderr)
        self.assertEqual(self.background.resolve(), image)
        self.assertEqual(prefs.read_bytes(), personal)
        calls = [json.loads(line) for line in log.read_text().splitlines()]
        self.assertEqual(calls, [[verb, str(self.ready), "tile", "#abcdef"]
                                 for verb in ("wallpaper-start", "wallpaper-refresh")])
        prefs.write_text("WALLPAPER_BACKEND=swww\n")
        for args in (("--startup",), ()):
            result = run("theme-bg-apply", *args)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("default IPC is unqualified, no fallback", result.stderr)
            self.assertNotIn("unexpected provider/manager command", result.stderr)
            self.assertEqual(len(log.read_text().splitlines()), 2)
        self.assertEqual(prefs.read_text(), "WALLPAPER_BACKEND=swww\n")
        result = subprocess.run([helpers / "wallpaper-apply", "--legacy"], env=env,
                                capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Usage:", result.stderr)
        self.assertEqual(len(log.read_text().splitlines()), 2)

    def test_plan_uses_live_image_or_color_and_refuses_stale_publication(self):
        with OUT["wallpaper_plan"](str(self.ready), "ignored", "#112233") as (args, _):
            self.assertEqual(args, ["--color", "#112233"])
        image = self.home / "image with spaces.png"
        image.touch()
        self.background.symlink_to(image)
        with OUT["wallpaper_plan"](str(self.ready), "fit", "ignored") as (args, _):
            self.assertEqual(args, ["-i", str(image), "-m", "fit"])
        with self.assertRaisesRegex(ValueError, "current managed theme"):
            with OUT["wallpaper_plan"](str(self.ready.with_name("stale")), "fit", "#112233"):
                self.fail("stale generation admitted")
        self.colors.write_bytes(b"another generation")
        self.receipt.write_text(hashlib.sha256(self.colors.read_bytes()).hexdigest())
        with self.assertRaisesRegex(ValueError, "palette is stale"):
            with OUT["wallpaper_plan"](str(self.ready), "fit", "#112233"):
                self.fail("mismatched generation admitted")
        self.assertEqual(self.background.resolve(), image)

    def test_fixed_units_and_standalone_renderers_only_veto(self):
        def properties(name, *keys, **options):
            state = dict.fromkeys(keys, "")
            absent = name == "dragon-wallpaper.service" and not fixed_present
            state.update(Id=name, LoadState="not-found" if absent else "loaded",
                         ActiveState=active, UnitFileState="" if absent else "static",
                         Transient="no", NeedDaemonReload="no", MainPID="0", Job=job)
            return subprocess.CompletedProcess([], 4 if absent else 0), state

        active, job = "inactive", ""
        fixed_present = False
        with mock.patch.dict(OUT, unit_properties=properties, ctl=mock.Mock(
                return_value=subprocess.CompletedProcess([], 0, "", "")),
                applet_process_present=mock.Mock(return_value=False)):
            OUT["refuse_wallpaper_incumbents"]()
            fixed_present = True
            job = "23"
            with self.assertRaisesRegex(RuntimeError, "fixed|dragon-wallpaper"):
                OUT["refuse_wallpaper_incumbents"]()
            job = ""
            OUT["ctl"].return_value.stdout = f"{NAME} loaded active running\n"
            with self.assertRaisesRegex(RuntimeError, "conflicting wallpaper unit"):
                OUT["refuse_wallpaper_incumbents"]()
            OUT["ctl"].return_value.stdout = "swww-daemon.service disabled\n"
            OUT["refuse_wallpaper_incumbents"]()  # Optional package present, not an incumbent.
            OUT["applet_process_present"].side_effect = lambda name, **kw: name == "swww-daemon"
            with self.assertRaisesRegex(RuntimeError, "existing swww-daemon"):
                OUT["refuse_wallpaper_incumbents"](NAME, PID)
            OUT["applet_process_present"].assert_called_with("swww-daemon", exclude=PID)

    def test_renderer_admission_binds_unit_and_exact_process(self):
        proc = self.home / "proc"
        proc.mkdir()
        (proc / "environ").write_bytes(f"INVOCATION_ID={INVOCATION}\0".encode())
        (proc / "exe").symlink_to(self.binary)
        listener, connection = mock.MagicMock(), mock.MagicMock()
        listener.__enter__.return_value = listener
        listener.accept.return_value = (connection, None)
        connection.getsockopt.return_value = struct.pack("i", FD)
        submitted, identity = mock.Mock(), mock.Mock(return_value=INVOCATION)
        with (mock.patch.dict(OUT, transient=submitted, pinned_identity=lambda fd: "24:8",
                              process_identity=lambda pid: "25:9",
                              live=mock.Mock(), peer=lambda conn: (PID, os.getuid(), 0),
                              Path=lambda name: proc if name == f"/proc/{PID}" else Path(name),
                              wallpaper_invocation=identity),
              mock.patch.object(OUT["socket"], "socket", return_value=listener),
              mock.patch.object(os, "set_inheritable"),
              mock.patch.object(os, "close")):
            lease = OUT["start_wallpaper"](ANCHOR, COMPOSITOR, ["--color", "#112233"], self.binary.stat())
            name = lease[0]
            self.assertRegex(name, r"^dragon-output-wallpaper-[a-f0-9]{32}\.service$")
            self.assertEqual(lease[1:], (PID, INVOCATION, FD))
            self.assertEqual(submitted.call_args.args[:2], (name, "exec"))
            self.assertIn(f"BindsTo={ANCHOR}", submitted.call_args.args[2])
            self.assertIn("Restart=no", submitted.call_args.args[2])
            self.assertEqual(submitted.call_args.args[3][1:],
                             ["wallpaper-run", name, "24:8", "25:9", "--color", "#112233"])
            self.assertEqual(identity.call_args_list, [mock.call(name, ANCHOR, PID, launching=True),
                                                      mock.call(name, ANCHOR, PID)])
            connection.sendall.assert_called_once_with(b"start")
            connection.reset_mock()
            submitted.side_effect = subprocess.TimeoutExpired([], 12)
            with self.assertRaises(subprocess.TimeoutExpired):
                OUT["start_wallpaper"](ANCHOR, COMPOSITOR, [], self.binary.stat())
            connection.sendall.assert_not_called()

    def test_worker_requires_compositor_peer_and_uses_the_verified_stream(self):
        values = [str(self.home), "instance", "wayland-fixture", "session"]
        display, gate = mock.Mock(), mock.Mock()
        display.fileno.return_value = 9
        gate.recv.return_value = b"start"
        gate.getsockopt.return_value = struct.pack("i", FD)
        connect = mock.Mock(return_value=nullcontext(display))
        execute = mock.Mock()
        display_pid = 25

        def peer(connection):
            return (display_pid if connection is display else 999, os.getuid(), 0)

        with (mock.patch.dict(OUT, compositor_fd=lambda values: COMPOSITOR,
                              pinned_identity=lambda fd: "24:8" if fd == COMPOSITOR else "25:9", live=mock.Mock(),
                              connect_stream=connect, peer=peer),
              mock.patch.object(OUT["socket"], "socket", return_value=nullcontext(gate)),
              mock.patch.object(os, "close"),
              mock.patch.object(os, "execv", execute),
              mock.patch.dict(os.environ, WAYLAND_SOCKET="inherited")):
            with self.assertRaisesRegex(RuntimeError, "not owned by this compositor"):
                OUT["run_wallpaper"](values, NAME, "24:8", "25:9", [])
            execute.assert_not_called()
            display_pid = 24
            with self.assertRaisesRegex(RuntimeError, "not admitted"):
                OUT["run_wallpaper"](values, NAME, "24:8", "26:9", [])
            gate.recv.return_value = b""
            with self.assertRaisesRegex(RuntimeError, "not admitted"):
                OUT["run_wallpaper"](values, NAME, "24:8", "25:9", [])
            execute.assert_not_called()
            gate.recv.return_value = b"start"
            OUT["run_wallpaper"](values, NAME, "24:8", "25:9", ["--color", "#112233"])
            self.assertEqual(os.environ["WAYLAND_SOCKET"], "9")
            display.set_inheritable.assert_called_once_with(True)
            execute.assert_called_once_with(self.binary, [str(self.binary), "--color", "#112233"])

    def test_refresh_requires_exact_record_and_signals_only_its_pidfd(self):
        plan_stub = lambda *args: nullcontext((["--color", "#112233"], self.binary.stat()))
        owned = {"wallpaper": (NAME, PID, INVOCATION, FD)}
        uncertain = set()
        invocation = mock.Mock(return_value=INVOCATION)
        replacement = mock.Mock(return_value=("new", PID + 1, "d" * 32, FD + 1))
        poll = mock.Mock()
        poll.poll.return_value = [(FD, 1)]
        with (mock.patch.dict(OUT, wallpaper_plan=plan_stub, refuse_wallpaper_incumbents=mock.Mock(),
                              live=mock.Mock(), wallpaper_invocation=invocation, start_wallpaper=replacement,
                              Path=lambda name: self.binary, bound_service_state=lambda *args: ("gone", 0)),
              mock.patch.object(OUT["select"], "poll", return_value=poll),
              mock.patch.object(signal, "pidfd_send_signal") as send,
              mock.patch.object(os, "close") as close):
            with self.assertRaisesRegex(RuntimeError, "no renderer recorded"):
                self.request("wallpaper-refresh", {}, uncertain)
            self.request("wallpaper-start", owned, uncertain)
            invocation.return_value = "e" * 32
            with self.assertRaisesRegex(RuntimeError, "invocation changed"):
                self.request("wallpaper-refresh", owned, uncertain)
            send.assert_not_called()
            replacement.assert_not_called()
            invocation.return_value = INVOCATION
            self.request("wallpaper-refresh", owned, uncertain)
            send.assert_called_once_with(FD, signal.SIGTERM)
            close.assert_called_once_with(FD)
            self.assertEqual(owned["wallpaper"], replacement.return_value)
            self.assertFalse(uncertain)

    def test_unconfirmed_start_is_not_replayed_or_used_for_refresh(self):
        uncertain = set()
        start = mock.Mock(side_effect=subprocess.TimeoutExpired([], 12))
        with mock.patch.dict(OUT, start_wallpaper=start, refuse_wallpaper_incumbents=mock.Mock()):
            with self.assertRaisesRegex(RuntimeError, "change unconfirmed"):
                self.request("wallpaper-start", {}, uncertain)
            for operation in ("wallpaper-start", "wallpaper-refresh"):
                with self.assertRaisesRegex(RuntimeError, "previous wallpaper operation unconfirmed"):
                    self.request(operation, {}, uncertain)
            start.assert_called_once()


if __name__ == "__main__":
    unittest.main()
