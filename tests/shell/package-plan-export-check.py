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
DEV_VM_TOOLS = {"bun", "dragonarchy-android-sdk", "dragonarchy-rust"}
DOCKER = {"docker", "docker.io", "docker-compose", "docker-compose-v2", "docker-buildx", "docker-ce"}
UBUNTU_DOCKER = {"docker.io", "docker-compose", "docker-buildx"}
ACTIVE_SELECTIONS = {
    "dev-vm": ("debian", "docker", ["core_cli", "dev", "dev_vm_toolchain", "native_docker"]),
    "firedragon": ("arch", "hyprland,sddm,battery,bluetooth,bluetooth_ui,brightness_control,resolved,tlp,asus,laptop_hardware_tools,acpi_call,amd_microcode,amd_gpu_tools,plymouth,amd_gpu", [
        "core_cli", "hyprland_session", "sddm", "hardware_asus_platform",
        "hardware_laptop_tools", "hardware_acpi_call", "hardware_amd_microcode",
        "hardware_amd_gpu_tools", "laptop_power_tlp", "bluetooth_service",
        "desktop_bluetooth_support", "desktop_brightness_support", "plymouth", "hardware_amd_gpu",
    ]),
    "microdragon": ("debian", "", ["core_cli"]),
    "ubuntu-mobile-dev": ("debian", "hyprland,sddm,power_profiles,bluetooth_ui,brightness_control", [
        "core_cli", "hyprland_session", "sddm", "desktop_power_ppd",
        "desktop_bluetooth_support", "desktop_brightness_support",
    ]),
}


def export(platform, host, features, groups, *extra):
    return subprocess.run(
        [str(ROOT / "scripts/install/export-package-plan.sh"), "--format", "json",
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
        self.assertEqual(capability_groups["docker"], "native_docker")
        for host, selection in hosts.items():
            with self.subTest(host=host):
                self.assertEqual("opencode-v2" in selection.get("host_config_opt_ins", []), host == "dev-vm")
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
                for manager, packages in flat.items():
                    self.assertNotIn("stow", packages)
                    self.assertNotIn("swww", packages)
                    self.assertEqual(DOCKER.intersection(packages),
                                     UBUNTU_DOCKER if host == "dev-vm" and manager == "apt" else set())
                self.assertEqual("swaybg" in flat[native], desktop)
                if desktop:
                    self.assertTrue({"kitty", "cargo", "clang", "grim", "slurp", "swappy"} <= set(flat[native]))
                    self.assertIn("wl-screenrec", flat["script"])
                    self.assertFalse({"node-lts", "fnm", "dua-cli"}.intersection(flat["script"]))
                    if platform == "debian":
                        self.assertTrue({"wlogout", "rustc", "build-essential"} <= set(flat[native]))
                        self.assertTrue({"vivaldi-stable", "yazi", "satty"} <= set(flat["script"]))
                        self.assertFalse({"eza", "lazygit", "git-delta", "golang-go", "pipx"}.intersection(flat[native]))
                    else:
                        self.assertTrue({"vivaldi", "yazi", "satty", "rust", "base-devel"} <= set(flat[native]))
                        self.assertIn("wlogout", flat["script"])
                        self.assertFalse({"go", "terraform", "python-pipx"}.intersection(flat[native]))
                plymouth = [entry for entry in entries if entry["group"] == "plymouth"]
                self.assertEqual(plymouth, [
                    {"group": "plymouth", "manager": "pacman", "tier": "repo", "packages": ["plymouth"]},
                ] if host == "firedragon" else [])
                self.assertEqual("plymouth" in flat[native], host == "firedragon")
                self.assertEqual(plan["ansible_install"], {m: flat[m] for m in ("pacman", "apt")})
                self.assertEqual(plan["pending"], {m: flat[m] for m in ("paru", "script")})
                if host != "dev-vm":
                    self.assertEqual(DEV_VM_TOOLS.intersection(flat["script"]), set())
                if not desktop:
                    scripts = ["git-credential-libsecret", "passage"]
                    if host == "dev-vm":
                        docker, = [entry for entry in entries if entry["group"] == "native_docker"]
                        self.assertEqual((docker["manager"], docker["tier"], set(docker["packages"])),
                                         ("apt", "repo", UBUNTU_DOCKER))
                        self.assertFalse(any(UBUNTU_DOCKER.intersection(entry["packages"])
                                             for entry in entries if entry != docker))
                        self.assertEqual((selection["host_role"], selection["host_desktop_stack"],
                                          selection["display_manager"]), ("server", "none", "none"))
                        self.assertFalse({"cups", "bluez", "kitty", "walker", "elephant"}
                                         .intersection(p for packages in flat.values() for p in packages))
                        scripts = sorted(DEV_VM_TOOLS.union(scripts, ["dua-cli", "fnm", "node-lts"]))
                        for package in ("cargo", "golang-go", "rustc"):
                            self.assertIn(package, flat["apt"])
                        extras = [entry for entry in entries if entry["group"] == "dev_vm_toolchain"]
                        self.assertEqual({e["manager"]: set(e["packages"]) for e in extras}, {
                            "apt": {"clang", "clang-format", "clang-tidy", "lld", "cmake",
                                    "ninja-build", "gdb", "ccache", "autoconf", "automake",
                                    "libtool", "bison", "flex", "zip", "openjdk-17-jdk-headless"},
                            "script": DEV_VM_TOOLS,
                        })
                        for package in ("sddm", "hyprland",
                                        "android-studio", "android-sdk", "adb"):
                            self.assertNotIn(package, flat["apt"])
                    self.assertEqual(plan["pending"], {
                        "paru": [], "script": scripts,
                    })

    def test_docker_is_only_exported_as_a_gated_native_triplet(self):
        for platform, manager, engine in (("arch", "pacman", "docker"),
                                          ("debian", "apt", "docker.io")):
            with self.subTest(platform=platform):
                forbidden = ("", "hyprland", "docker") if platform == "arch" else ("", "hyprland")
                for features in forbidden:
                    result = export(platform, "fixture", features, "native_docker")
                    self.assertNotEqual(result.returncode, 0, result.stdout)
                    self.assertIn("missing or disabled", result.stderr)
                result = export(platform, "fixture", "hyprland,docker",
                                "hyprland_base,hyprland_session,native_docker")
                self.assertEqual(result.returncode, 0, result.stderr)
                entries = json.loads(result.stdout)["groups"]
                swww_entries = [entry for entry in entries if "swww" in entry["packages"]]
                self.assertEqual([(entry["manager"], entry["group"]) for entry in swww_entries],
                                 [("pacman", "hyprland_base")] if platform == "arch" else [])
                docker_entries = [entry for entry in entries if entry["group"] == "native_docker"]
                self.assertEqual(len(docker_entries), 1)
                self.assertEqual((docker_entries[0]["manager"], docker_entries[0]["tier"]), (manager, "repo"))
                self.assertEqual(set(docker_entries[0]["packages"]), {engine, "docker-compose", "docker-buildx"})
                for entry in entries:
                    if entry["group"] != "native_docker":
                        self.assertFalse(DOCKER.intersection(entry["packages"]))

    def test_explicit_dev_retains_native_and_script_providers(self):
        for platform, manager, native, scripts in (
            ("arch", "pacman", {"go", "rust", "ruby", "python-pipx"}, {"node-lts", "fnm"}),
            ("debian", "apt", {"golang-go", "rustc", "cargo", "ruby", "pipx",
                              "eza", "lazygit", "git-delta"}, {"node-lts", "fnm", "dua-cli"}),
        ):
            with self.subTest(platform=platform):
                result = export(platform, "fixture", "hyprland", "core_cli,hyprland_session,dev")
                self.assertEqual(result.returncode, 0, result.stderr)
                dev = {entry["manager"]: set(entry["packages"])
                       for entry in json.loads(result.stdout)["groups"] if entry["group"] == "dev"}
                self.assertTrue(native <= dev[manager])
                self.assertEqual(dev["script"], scripts)

    def test_plymouth_requires_arch_desktop_and_explicit_selection(self):
        for platform, features in (("debian", "hyprland,plymouth"),
                                   ("arch", "plymouth"), ("arch", "hyprland")):
            with self.subTest(platform=platform, features=features):
                result = export(platform, "fixture", features, "plymouth")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn("missing or disabled", result.stderr)

    def test_dev_vm_toolchain_cannot_resolve_on_another_host(self):
        for host, (platform, features, groups) in ACTIVE_SELECTIONS.items():
            if host == "dev-vm":
                continue
            with self.subTest(host=host):
                result = export(platform, host, features, ",".join([*groups, "dev_vm_toolchain"]))
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn("missing or disabled", result.stderr)
                self.assertIn("dev_vm_toolchain", result.stderr)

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
