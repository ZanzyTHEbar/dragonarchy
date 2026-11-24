"""Exercise the managed exporter offline with a preinstalled mikefarah yq v4."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[2]
ENV = dict(os.environ, LC_ALL="C.UTF-8")
TIERS = {"pacman": "repo", "apt": "repo", "paru": "aur", "script": "script"}
ACTIVE_SELECTIONS = {
    "firedragon": ("arch", "hyprland,sddm,battery,bluetooth,bluetooth_ui,brightness_control,resolved,tlp,asus,laptop_hardware_tools,acpi_call,amd_microcode,amd_gpu_tools,amd_gpu", [
        "core_cli", "dev", "hyprland_session", "sddm", "hardware_asus_platform",
        "hardware_laptop_tools", "hardware_acpi_call", "hardware_amd_microcode",
        "hardware_amd_gpu_tools", "laptop_power_tlp", "bluetooth_service",
        "desktop_bluetooth_support", "desktop_brightness_support", "hardware_amd_gpu",
    ]),
    "microdragon": ("debian", "", ["core_cli"]),
    "opencode-runtime": ("debian", "", ["core_cli"]),
    "ubuntu-mobile-dev": ("debian", "hyprland,sddm,power_profiles,bluetooth_ui,brightness_control", [
        "core_cli", "dev", "hyprland_session", "sddm", "desktop_power_ppd",
        "desktop_bluetooth_support", "desktop_brightness_support",
    ]),
}


def export(platform, host, features, groups, *extra):
    return subprocess.run(
        [str(ROOT / "scripts/install/export-package-plan.sh"), "--no-bootstrap", "--format", "json",
         "--platform", platform, "--host", host, "--feature-csv", features,
         "--groups", groups, *extra],
        capture_output=True, text=True, env=ENV, timeout=30,
    )


class PackagePlanExport(unittest.TestCase):
    def test_active_inventory(self):
        raw = subprocess.check_output(
            ["ansible-inventory", "-i", "infra/ansible/inventory/hosts.yml", "--list"],
            cwd=ROOT, text=True, env=ENV, timeout=30,
        )
        hosts = json.loads(raw)["_meta"]["hostvars"]
        self.assertEqual(set(hosts), set(ACTIVE_SELECTIONS))
        defaults = ROOT / "infra/ansible/roles/packages/defaults/main.yml"
        capability_groups = yaml.safe_load(defaults.read_text())["packages_capability_groups"]
        for host, selection in hosts.items():
            with self.subTest(host=host):
                platform = selection["host_platform_family"]
                desktop = selection.get("host_desktop_stack") == "hyprland"
                features = ["hyprland"] if desktop else []
                groups = list(selection["host_profile_packages"])
                if selection.get("display_manager") == "sddm":
                    features.append("sddm")
                    groups = list(dict.fromkeys([*groups, "sddm"]))
                features.extend(selection["host_capabilities"])
                if "amd-gpu" in selection["host_gpu_stack"]:
                    features.append("amd_gpu")
                groups = list(dict.fromkeys([
                    *groups,
                    *(group for capability, group in capability_groups.items()
                      if capability in selection["host_capabilities"]),
                    *(["hardware_amd_gpu"] if "amd-gpu" in selection["host_gpu_stack"] else []),
                ]))
                feature_csv = ",".join(features)
                self.assertEqual((platform, feature_csv, groups), ACTIVE_SELECTIONS[host])
                result = export(platform, host, feature_csv, ",".join(groups))
                self.assertEqual(result.returncode, 0, result.stderr)
                plan = json.loads(result.stdout)
                self.assertEqual((plan["platform"], plan["host"], plan["feature_csv"],
                                  plan["requested_groups"]), (platform, host, feature_csv, groups))
                entries = plan["groups"]
                self.assertEqual(list(dict.fromkeys(entry["group"] for entry in entries)), groups)
                for entry in entries:
                    self.assertEqual(entry["tier"], TIERS[entry["manager"]])
                flat = {manager: sorted({p for entry in entries if entry["manager"] == manager
                                         for p in entry["packages"]}) for manager in TIERS}
                self.assertEqual(plan["by_manager"], flat)
                native = "pacman" if platform == "arch" else "apt"
                self.assertIn("git", flat[native])
                for packages in flat.values():
                    self.assertNotIn("stow", packages)
                self.assertEqual(plan["ansible_install"], {m: flat[m] for m in ("pacman", "apt")})
                self.assertEqual(plan["pending"], {m: flat[m] for m in ("paru", "script")})
                if not desktop:
                    self.assertEqual(plan["pending"], {
                        "paru": [], "script": ["git-credential-libsecret", "passage"],
                    })

    def test_selected_pending_siblings_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.toml"
            manifest.write_text(
                '[platforms.arch.pacman.core_cli]\npackages = ["git"]\n'
                '[platforms.arch.paru.core_cli]\npackages = ["fixture-aur"]\n'
                '[platforms.arch.script.core_cli]\npackages = ["fixture-script"]\n'
            )
            result = export("arch", "fixture", "", "core_cli", "--manifest", str(manifest))
            self.assertEqual(result.returncode, 0, result.stderr)
            plan = json.loads(result.stdout)
            self.assertEqual(plan["ansible_install"], {"pacman": ["git"], "apt": []})
            self.assertEqual(plan["pending"], {"paru": ["fixture-aur"], "script": ["fixture-script"]})

    def test_malformed_selected_sibling_is_not_hidden_by_native_packages(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.toml"
            for invalid, diagnostic in (
                ('packages = ["helper", false]', "script.core_cli.packages[1]"),
                ('packages = ["helper"]\nexclude_hosts = "fixture"', "script.core_cli.exclude_hosts"),
                ('packages = ["helper"', "Could not decode TOML manifest"),
            ):
                with self.subTest(invalid=invalid):
                    manifest.write_text(
                        '[platforms.arch.pacman.core_cli]\npackages = ["git"]\n'
                        f'[platforms.arch.script.core_cli]\n{invalid}\n'
                    )
                    result = export("arch", "fixture", "", "core_cli", "--manifest", str(manifest))
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, "")
                    self.assertIn(diagnostic, result.stderr)


if __name__ == "__main__":
    unittest.main()
