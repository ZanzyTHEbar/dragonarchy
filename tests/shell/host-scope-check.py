"""Run with python3 tests/shell/host-scope-check.py; no live tools or hosts."""
import json
import os
from pathlib import Path
import pty
import subprocess
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[2]
INCUMBENTS = {"firedragon", "microdragon", "ubuntu-mobile-dev"}
ACTIVE = INCUMBENTS | {"dev-vm"}
ARCHIVED = {"dragon", "goldendragon"}
LEGACY_FIXTURES = {"desktop", "headless"}


class HostScope(unittest.TestCase):
    def test_inventory_and_archived_payload_boundary(self):
        inventory = yaml.safe_load((ROOT / "infra/ansible/inventory/hosts.yml").read_text())
        hosts = set()

        def collect(group):
            hosts.update(group.get("hosts") or {})
            for child in (group.get("children") or {}).values():
                collect(child)

        collect(inventory["all"])
        host_vars = ROOT / "infra/ansible/inventory/host_vars"
        # Reserve fixture names even in host_vars that are not yet attached to
        # inventory. The desktop *group* is not a host enrollment.
        host_vars_names = {path.name.split(".")[0].lower() for path in host_vars.iterdir()}
        short_names = {host.split(".")[0].lower() for host in hosts}
        self.assertFalse(LEGACY_FIXTURES & (short_names | host_vars_names))
        for host in hosts - INCUMBENTS:
            self.assertNotIn(host.split(".")[0].lower(), INCUMBENTS)
            host_dir = ROOT / "hosts" / host
            for incumbent in INCUMBENTS:
                canonical = ROOT / "hosts" / incumbent
                if host_dir.exists() and canonical.exists():
                    self.assertFalse(host_dir.samefile(canonical), host)
        self.assertEqual(hosts, ACTIVE)
        for host in ACTIVE:
            self.assertTrue((host_vars / host / "00-defaults.yml").is_file())
        for host in ARCHIVED:
            archive = ROOT / "hosts/legacy" / host
            for payload in (".hyprland", ".traits", "host_vars.yml",
                            f"dotfiles/.config/zsh/hosts/{host}.zsh"):
                self.assertTrue((archive / payload).is_file(), archive / payload)
            self.assertTrue((archive / "etc").is_dir())
            self.assertFalse((ROOT / "hosts" / host).exists())
            # Ansible accepts host_vars as YAML/JSON files or per-host directories.
            self.assertFalse(any(path.name.split(".")[0] == host for path in host_vars.iterdir()))

    def test_shared_manifest_has_no_archived_watchdog(self):
        manifest = (ROOT / "infra/chezmoi/manifests/session-shell.manifest").read_text()
        self.assertNotIn("fprintd-watchdog", manifest)

    def test_dev_vm_profile_is_headless_and_has_no_checked_in_target_binding(self):
        inventory = ROOT / "infra/ansible/inventory"
        groups = yaml.safe_load((inventory / "hosts.yml").read_text())["all"]["children"]
        self.assertEqual({name for name, group in groups.items()
                          if "dev-vm" in (group.get("hosts") or {})}, {"debian", "server"})
        defaults = yaml.safe_load((inventory / "host_vars/dev-vm/00-defaults.yml").read_text())
        self.assertEqual(defaults["host_profile_packages"], ["core_cli", "dev", "dev_vm_toolchain"])
        self.assertEqual(defaults["host_desktop_stack"], "none")
        self.assertEqual(defaults["host_capabilities"], ["docker"])
        self.assertEqual(defaults["host_gpu_stack"], [])
        self.assertEqual(defaults["ansible_connection"], "ssh")
        self.assertEqual(defaults["managed_users"], [])
        for field in ("ansible_host", "ansible_user", "target_home", "target_source"):
            self.assertNotIn(field, defaults)

    @unittest.skipIf(os.geteuid() == 0, "The developer command explicitly refuses root")
    def test_android_installer_requires_interactive_consent_before_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory) / "home"
            home.mkdir()
            # Guard against any accidental download if the consent check regresses.
            curl = Path(directory) / "curl"
            curl.write_text("#!/bin/sh\nexit 97\n")
            curl.chmod(0o755)
            env = dict(os.environ, HOME=str(home), PATH=f"{directory}:{os.environ['PATH']}")
            cmd = ["/bin/bash", str(ROOT / "infra/ansible/roles/packages/files/dragonarchy-android-sdk")]
            noninteractive = subprocess.run(cmd, input="accept\n", capture_output=True,
                                            text=True, env=env, timeout=10)
            self.assertNotEqual(noninteractive.returncode, 0)
            self.assertIn("interactive terminal", noninteractive.stderr)
            master, slave = pty.openpty()
            try:
                os.write(master, b"\n")
                refused = subprocess.run(cmd, stdin=slave, stdout=slave, stderr=subprocess.PIPE,
                                         text=True, env=env, timeout=10)
            finally:
                os.close(slave)
                os.close(master)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("Declined; no download was made", refused.stderr)
            self.assertEqual(list(home.iterdir()), [])

    def test_parity_requires_membership_not_successful_host_query(self):
        with tempfile.TemporaryDirectory() as directory:
            mock = Path(directory) / "ansible-inventory"
            inventory = json.dumps({"all": {"children": ["active"]},
                                    "active": {"hosts": sorted(ACTIVE)},
                                    "_meta": {"hostvars": {}}})
            # Real Ansible can return {} and success for --host on a nonmember.
            mock.write_text("#!/bin/sh\ncase \"$*\" in\n"
                            f"  *--list*) printf '%s\\n' '{inventory}' ;;\n"
                            "  *) printf '%s\\n' '{}' ;;\nesac\n")
            mock.chmod(0o755)
            env = dict(os.environ, PATH=f"{directory}:{os.environ['PATH']}")
            for host in sorted(ACTIVE | ARCHIVED | {"unknown-host"}):
                with self.subTest(host=host):
                    result = subprocess.run(
                        ["bash", str(ROOT / "infra/validate-parity.sh"), "--host", host],
                        env=env, capture_output=True, text=True, timeout=30)
                    if host in ACTIVE:
                        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    else:
                        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                        self.assertIn("not found in inventory", result.stderr)
                        self.assertNotIn("==> Chezmoi manifest parity", result.stdout)


if __name__ == "__main__":
    unittest.main()
