#!/usr/bin/env python3
"""Exercise the installed wallpaper entry point with an offline manager mock."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[2] / "scripts/theme-manager/wallpaper-apply"
INVOCATION = "a" * 32


class WallpaperRefresh(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory(prefix="wallpaper-refresh-")
        self.addCleanup(fixture.cleanup)
        root = Path(fixture.name)
        self.bin = root / ".local/bin"
        self.bin.mkdir(parents=True)
        self.env = {
            **os.environ,
            "HOME": str(root),
            "PATH": f"{self.bin}:/usr/bin:/bin",
            "XDG_CONFIG_HOME": str(root / "config"),
            "XDG_RUNTIME_DIR": str(root / "runtime"),
            "WAYLAND_DISPLAY": "wayland-test",
            "WALLPAPER_BACKEND": "swaybg",
            "COMMANDS": str(root / "commands"),
            "SWWW_TRANSITION_TYPE": "wipe",
            "SWWW_TRANSITION_FPS": "30",
            "SWWW_TRANSITION_STEP": "42",
            "SWWW_TRANSITION_ANGLE": "12",
            "SWWW_TRANSITION_POS": "0.5,0.5",
        }
        for key in ("WAYLAND_SOCKET", "BASH_ENV", "SWWW_DAEMON_ARGS"):
            self.env.pop(key, None)
        self.log = Path(self.env["COMMANDS"])
        self.log.touch()
        # Backend selection sees the stand-ins; no graphical process is run.
        for name in ("swaybg", "swww-daemon"):
            self.executable(name, "#!/bin/sh\nexit 99\n")
        self.executable(
            "systemctl",
            """#!/usr/bin/python3
import json
import os
from pathlib import Path
import sys

args = sys.argv[1:]
state = Path(os.environ["COMMANDS"] + ".owner")
with open(os.environ["COMMANDS"], "a") as log:
    print(json.dumps(args), file=log)
if args[1] == "show":
    if "MOCK_SHOW_ERROR" in os.environ:
        sys.exit(1)
    print(state.read_text() if state.exists() else os.environ["MOCK_OWNER"])
elif args[1] == "import-environment":
    pass
elif args[1] == "daemon-reload":
    if "MOCK_NEW_OWNER" in os.environ:
        state.write_text(os.environ["MOCK_NEW_OWNER"])
elif args[1] == "show-environment":
    print("WAYLAND_DISPLAY=" + os.environ["WAYLAND_DISPLAY"])
    print("XDG_CONFIG_HOME=" + os.environ["XDG_CONFIG_HOME"])
    print("WALLPAPER_BACKEND=" + os.environ["WALLPAPER_BACKEND"])
elif args[1] == "--job-mode=fail":
    if "MOCK_OWNER_AFTER_ACTION" in os.environ:
        state.write_text(os.environ["MOCK_OWNER_AFTER_ACTION"])
else:
    sys.exit(99)
""",
        )
        self.executable("pgrep", '#!/bin/sh\nexit "${MOCK_PGREP_STATUS:-1}"\n')
        self.executable(
            "swww",
            """#!/usr/bin/python3
import json
import os
from pathlib import Path
import sys
with open(os.environ["COMMANDS"], "a") as log:
    print(json.dumps(["swww", *sys.argv[1:]]), file=log)
if sys.argv[1] == "query" and "MOCK_OWNER_AFTER_QUERY" in os.environ:
    Path(os.environ["COMMANDS"] + ".owner").write_text(os.environ["MOCK_OWNER_AFTER_QUERY"])
""",
        )
        self.owner()

    def executable(self, name, content):
        path = self.bin / name
        path.write_text(content)
        path.chmod(0o700)

    def owner(self, active="inactive", job="", pid=0, invocation=INVOCATION):
        self.env["MOCK_OWNER"] = (
            f"LoadState=loaded\nActiveState={active}\nJob={job}\n"
            f"MainPID={pid}\nInvocationID={invocation}\nDropInPaths=\n"
            f"Environment=XDG_RUNTIME_DIR={self.env['XDG_RUNTIME_DIR']} "
            f"PATH=/usr/local/bin:{self.bin}:/usr/bin:/bin\n"
            "EnvironmentFiles=\nUnsetEnvironment="
        )

    def launch_owner(self, name="swaybg"):
        # An inert process with a real Linux comm, without ptrace or proc mocks.
        proc = subprocess.Popen(
            [sys.executable, "-c", """
import ctypes
import sys
import time
assert ctypes.CDLL(None).prctl(15, sys.argv[1].encode(), 0, 0, 0) == 0
print("ready", flush=True)
time.sleep(30)
""", name],
            stdout=subprocess.PIPE, text=True,
        )
        self.addCleanup(proc.stdout.close)
        self.addCleanup(proc.wait)
        self.addCleanup(proc.terminate)
        self.assertEqual(proc.stdout.readline(), "ready\n")
        self.owner(active="active", pid=proc.pid)

    def apply(self, *arguments):
        result = subprocess.run(
            ["bash", str(SCRIPT), "--legacy", *arguments], env=self.env, capture_output=True,
            text=True, timeout=5, check=False,
        )
        commands = [
            args for args in map(json.loads, self.log.read_text().splitlines())
            if args[1] not in ("show", "show-environment")
        ]
        return result, commands

    def test_unexpected_process_refuses_before_contacting_swww(self):
        self.env["WALLPAPER_BACKEND"] = "swww"
        self.launch_owner("unexpected")
        result, commands = self.apply()
        self.assertIn("unexpected active wallpaper process", result.stderr)
        self.assertEqual(commands, [])

    def test_failed_manager_inspection_refuses_without_import(self):
        self.env["MOCK_SHOW_ERROR"] = "1"
        result, commands = self.apply()
        self.assertIn("cannot inspect", result.stderr)
        self.assertEqual(commands, [])

    def test_active_swaybg_can_restart(self):
        self.launch_owner()
        result, commands = self.apply()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(commands, [
            ["--user", "import-environment", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR"],
            ["--user", "daemon-reload"],
            ["--user", "--job-mode=fail", "restart", "dragon-wallpaper.service"],
        ])

    def test_active_swww_retains_transition_settings(self):
        self.env["WALLPAPER_BACKEND"] = "swww"
        self.launch_owner("swww-daemon")
        background = Path(self.env["XDG_CONFIG_HOME"]) / "current/background"
        background.parent.mkdir(parents=True)
        background.touch()
        result, commands = self.apply()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Legacy swww refresh uses unqualified default-socket IPC.", result.stderr)
        self.assertEqual(commands, [
            ["swww", "query"],
            ["swww", "img", str(background), "--transition-type", "wipe",
             "--transition-fps", "30", "--transition-step", "42",
             "--transition-angle", "12", "--transition-pos", "0.5,0.5"],
        ])

    def test_swww_owner_change_after_query_refuses_write(self):
        self.env["WALLPAPER_BACKEND"] = "swww"
        self.launch_owner("swww-daemon")
        self.env["MOCK_OWNER_AFTER_QUERY"] = self.env["MOCK_OWNER"].replace(INVOCATION, "b" * 32)
        result, commands = self.apply()
        self.assertIn("changed during admission", result.stderr)
        self.assertEqual(commands, [["swww", "query"]])

    def test_active_swww_retains_fallback_color(self):
        self.env.update(WALLPAPER_BACKEND="swww", WALLPAPER_FALLBACK_COLOR="#123456")
        self.launch_owner("swww-daemon")
        result, commands = self.apply()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(commands, [["swww", "query"], ["swww", "clear", "123456"]])

    def test_start_that_launches_wrong_backend_does_not_contact_swww(self):
        self.env["WALLPAPER_BACKEND"] = "swww"
        self.launch_owner("swaybg")
        self.env["MOCK_OWNER_AFTER_ACTION"] = self.env["MOCK_OWNER"]
        self.owner()
        result, commands = self.apply()
        self.assertIn("start did not launch swww-daemon", result.stderr)
        self.assertEqual(commands[-1], [
            "--user", "--job-mode=fail", "start", "dragon-wallpaper.service",
        ])
        self.assertFalse(any(args[0] == "swww" for args in commands))

    def test_queued_job_refuses_without_import(self):
        self.owner(job="42")
        result, commands = self.apply()
        self.assertIn("already has a job", result.stderr)
        self.assertEqual(commands, [])

    def test_failed_process_inspection_does_not_admit_idle_start(self):
        self.env["MOCK_PGREP_STATUS"] = "2"
        result, commands = self.apply()
        self.assertIn("cannot check for swaybg", result.stderr)
        self.assertEqual(commands, [])

    def test_confirmed_idle_owner_can_start(self):
        result, commands = self.apply()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(commands[-1], [
            "--user", "--job-mode=fail", "start", "dragon-wallpaper.service",
        ])

    def test_changed_owner_after_reload_is_not_restarted(self):
        self.launch_owner()
        self.env["MOCK_NEW_OWNER"] = self.env["MOCK_OWNER"].replace(INVOCATION, "b" * 32)
        result, commands = self.apply()
        self.assertIn("changed during admission", result.stderr)
        self.assertEqual(commands, [
            ["--user", "import-environment", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR"],
            ["--user", "daemon-reload"],
        ])

    def test_swww_startup_still_refuses_without_fallback(self):
        for backend in ("swww", "auto"):
            with self.subTest(backend=backend):
                self.env["WALLPAPER_BACKEND"] = backend
                result, commands = self.apply("--startup")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("requires a socket owned by this service invocation", result.stderr)
                self.assertEqual(commands, [])


if __name__ == "__main__":
    unittest.main()
