#!/usr/bin/env python3
"""Evaluate package task templates/assertions locally; never execute modules."""
import copy
import hashlib
import json
from pathlib import Path
import unittest

from ansible.parsing.dataloader import DataLoader
from ansible.template import Templar
try:
    from ansible.template import trust_as_template
except ImportError:  # Ansible before template trust tagging.
    def trust_as_template(value):
        return value


ROLE = Path(__file__).resolve().parents[2] / "infra/ansible/roles/packages"
LOADER = DataLoader()
DEV_VM_TOOLS = ["bun", "cargo-gc", "dragonarchy-android-sdk", "dragonarchy-rust", "git-twig", "opencode", "workmux"]
HEADLESS_DOCKER = dict(host_capabilities=["docker"], target_profile="remote-host",
                       target_connection="ssh", ansible_connection="ssh",
                       ansible_service_mgr="systemd", ansible_distribution="Ubuntu",
                       ansible_distribution_version="26.04",
                       ansible_facts=dict(system="Linux", os_family="Debian"))
DOCKER_UNITS = [("inspect-unit", name) for name in ("docker.service", "docker.socket", "containerd.service")]


def load(path):
    return LOADER.load_from_file(str(ROLE / path))


def plan(platform="arch", manager="pacman", package="git"):
    lists = {key: [] for key in ("pacman", "apt", "paru", "script")}
    lists[manager] = [package]
    return dict(manifest="/repo/scripts/install/deps.manifest.toml", platform=platform,
                host="closure-host", feature_csv="", requested_groups=["core_cli"],
                groups=[dict(manager=manager, group="core_cli", packages=[package],
                             tier={"pacman": "repo", "apt": "repo", "paru": "aur",
                                   "script": "script"}[manager])], by_manager=lists,
                ansible_install={key: lists[key] for key in ("pacman", "apt")},
                pending={key: lists[key] for key in ("paru", "script")})


def headless_docker_plan():
    exported = plan("debian", "apt")
    triplet = ["docker-buildx", "docker-compose", "docker.io"]
    exported.update(requested_groups=["core_cli", "native_docker"], feature_csv="docker")
    exported["groups"].append(dict(group="native_docker", manager="apt", tier="repo", packages=triplet))
    exported["by_manager"]["apt"] = exported["ansible_install"]["apt"] = [*triplet, "git"]
    return exported


class Closure(unittest.TestCase):
    def run_tasks(self, exported, *, entrypoint="main.yml", service_runtime=None, **overrides):
        self.actions = []
        values = dict(load("defaults/main.yml"), inventory_hostname="closure-host",
                      host_platform_family=exported.get("platform", "arch"),
                      host_role="server", host_desktop_stack="none", display_manager="none",
                      host_capabilities=[], host_gpu_stack=[],
                      target_profile="local-host", target_connection="local",
                      dotfiles_group_capability_map={}, dotfiles_group_gpu_map={},
                      ansible_check_mode=False, dotfiles_target_user="fixture",
                      dotfiles_target_home="/home/fixture",
                      host_profile_packages=["core_cli"], playbook_dir="/repo/infra/ansible/playbooks")
        values.update(overrides)

        def render(value):
            if isinstance(value, str):
                return Templar(loader=LOADER, variables=values).template(trust_as_template(value))
            if isinstance(value, list):
                return [render(part) for part in value]
            if isinstance(value, dict):
                return {key: render(part) for key, part in value.items()}
            return value

        def condition(expr, local=None):
            templar = Templar(loader=LOADER, variables=values | (local or {}))
            if hasattr(templar, "evaluate_conditional"):
                return templar.evaluate_conditional(trust_as_template(expr))
            return templar.template("{{ " + expr + " }}")

        # Interpret the role's control flow; external roles and module actions
        # are spies, not real package or host operations.
        def tasks(filename, entries=None, role=ROLE):
            for task in LOADER.load_from_file(str(role / "tasks" / filename)) if entries is None else entries:
                module = next((key for key in task if key.startswith(
                    ("ansible.builtin.", "community.general."))), None)
                args = task[module] if module else None
                items = render(task["loop"]) if "loop" in task else [None]
                if task.get("register") == "system_services_unit_inspection":
                    values[task["register"]] = {"results": []}
                for item in items:
                    values["item"] = item
                    when = task.get("when", [])
                    if isinstance(when, str):
                        when = [when]
                    if not all(condition(expr) for expr in when):
                        continue
                    if "block" in task:
                        tasks(filename, task["block"], role)
                    elif module.endswith(".import_tasks"):
                        tasks(args, role=role)
                    elif module.endswith(".import_role"):
                        if args["name"] == "packages":
                            tasks(args["tasks_from"] + ".yml", role=ROLE)
                        else:
                            self.actions.append(("preflight" if "tasks_from" in args else "role", args["name"]))
                            if args["name"] == "system_services" and service_runtime is not None:
                                tasks(args["tasks_from"] + ".yml", role=ROLE.with_name("system_services"))
                    elif module.endswith(".assert"):
                        expressions = args["that"]
                        if isinstance(expressions, str):
                            expressions = [expressions]
                        for expr in expressions:
                            if not condition(expr, task.get("vars")):
                                raise AssertionError(render(args.get("fail_msg", task["name"])))
                    elif module.endswith(".fail"):
                        raise AssertionError(render(args["msg"]))
                    elif module.endswith(".set_fact"):
                        values.update(render(args))
                    elif module.endswith(".command"):
                        argv = render(args["argv"])
                        if task.get("register") == "packages_manifest_plan_cmd":
                            self.actions.append("resolve")
                            values[task["register"]] = {"stdout": json.dumps(exported)}
                        elif task.get("register") == "upgrade_uid":
                            values["upgrade_uid"] = {"stdout": "1000"}
                        elif task.get("register") == "upgrade_foreign":
                            values["upgrade_foreign"] = {"rc": 1, "stdout": "", "stderr": ""}
                        elif task.get("register") == "system_services_docker_virt":
                            self.actions.append(("command", argv))
                            values[task["register"]] = service_runtime.get(item, {
                                "rc": 1, "stderr": "", "stdout": "none" if item == "--container" else ""})
                            if condition(task["failed_when"]):
                                raise AssertionError(task["name"])
                        elif task.get("register") == "system_services_unit_inspection":
                            self.actions.append(("inspect-unit", item))
                            values[task["register"]]["results"].append({
                                "rc": 0, "item": item, "stdout_lines": [
                                    "LoadState=loaded", "FragmentPath=/usr/lib/systemd/system/" + item,
                                    service_runtime.get("drop-in", "DropInPaths=")], "stdout": ""})
                        else:
                            self.actions.append(("command", argv))
                    elif module.endswith(".package_facts"):
                        self.actions.append("package-facts")
                        values["ansible_facts"]["packages"] = service_runtime.get("installed", {})
                    elif module.endswith(".stat") and task.get("register") == "system_services_docker_config_paths":
                        values[task["register"]] = {"results": [
                            {"stat": {"exists": False}} for _ in items]}
                        break
                    elif module.endswith(".shell") and task.get("register") == "upgrade_paru":
                        values["upgrade_paru"] = {"rc": 1, "stdout": ""}
                    elif module.endswith(".stat") and task.get("register") == "packages_git_contract":
                        values["packages_git_contract"] = {"results": [
                            {"item": path, "stat": {"isreg": True, "executable": True}}
                            for path in render(task["loop"])]}
                        break
                    elif module in ("community.general.pacman", "ansible.builtin.apt"):
                        self.actions.append((module, render(args["name"])))
                    elif module.endswith(".systemd_service"):
                        self.actions.append(("service", args))
                    elif module != "ansible.builtin.debug":
                        self.fail("Unexpected module: " + module)
        record = Path(entrypoint)
        tasks(record.name, role=ROLE.with_name(record.parent.name) if record.parent.name else ROLE)

    def rejected(self, exported, *diagnostics, before_resolution=False, **overrides):
        with self.assertRaises(AssertionError) as error:
            self.run_tasks(exported, **overrides)
        self.assertTrue(all(action == "resolve" for action in self.actions), self.actions)
        self.assertEqual(bool(self.actions), not before_resolution, self.actions)
        for diagnostic in diagnostics:
            self.assertIn(diagnostic, str(error.exception))

    def test_pending_tiers_stop_before_native_actions(self):
        for tier, package in (("paru", "required-aur"), ("script", "required-vendor")):
            with self.subTest(tier=tier):
                exported = plan(manager=tier, package=package)
                exported["groups"].append(plan()["groups"][0])
                exported["by_manager"]["pacman"] = ["git"]
                exported["ansible_install"]["pacman"] = ["git"]
                self.rejected(exported, "closure-host", "core_cli", tier, package)

    def test_report_override_is_rejected_even_without_pending(self):
        for tier in ("paru", "script"):
            with self.subTest(tier=tier):
                self.rejected(plan(), "closure-host", "report", before_resolution=True, **{
                    "packages_pending_" + tier + "_policy": "report"})
                self.assertEqual(self.actions, [])

    def test_docker_manual_selection_and_unsafe_host_tuples_are_refused(self):
        self.rejected(plan(), "not host_profile_packages", before_resolution=True,
                      host_profile_packages=["core_cli", "native_docker"])
        for settings, diagnostic in (
            (dict(host_desktop_stack="hyprland"), "headless Ubuntu"),
            (dict(host_role="laptop"), "native Hyprland"),
            (dict(target_profile="container"), "Container profiles"),
            (dict(target_profile="local-host", target_connection="local"), "over SSH"),
            (dict(target_connection="local"), "over SSH"),
            (dict(ansible_connection="local"), "over SSH"),
            (dict(display_manager="sddm"), "headless Ubuntu"),
        ):
            with self.subTest(settings=settings):
                exported = headless_docker_plan()
                facts = dict(HEADLESS_DOCKER, **settings)
                if facts.get("host_desktop_stack") == "hyprland":
                    exported["feature_csv"] = "hyprland,docker"
                if facts.get("display_manager") == "sddm":
                    exported["feature_csv"] = "sddm,docker"
                    exported["requested_groups"].insert(1, "sddm")
                    exported["groups"].append(dict(group="sddm", manager="apt", tier="repo", packages=["sddm"]))
                    exported["by_manager"]["apt"].append("sddm")
                self.rejected(exported, diagnostic, **facts)

    def test_docker_requires_exact_native_provenance_before_install_or_upgrade(self):
        for platform, manager, family, engine in (
            ("arch", "pacman", "Archlinux", "docker"),
            ("debian", "apt", "Debian", "docker.io"),
        ):
            triplet = [engine, "docker-buildx", "docker-compose"]
            for docker_group, other_tier, other_packages, diagnostic in (
                (None, manager, [engine], "may only come from"),
                (None, "script", ["moby-engine"], "may only come from"),
                (None, manager, ["docker-compose-v2"], "may only come from"),
                (None, manager, [" docker-ce:amd64"], "may only come from"),
                ([engine, "docker-compose"], manager, [], "requires exactly"),
                ([engine, "docker-buildx", "docker-compose", "docker-ce"], manager, [], "requires exactly"),
                (triplet, manager, ["podman-docker"], "may only come from"),
                (triplet, "script", ["docker-buildx"], "may only come from"),
                (triplet, manager, [], None),
            ):
                exported = plan(platform, manager)
                facts = dict(host_role="desktop", host_desktop_stack="hyprland")
                if docker_group is not None:
                    facts["host_capabilities"] = ["docker"]
                    exported.update(requested_groups=["core_cli", "native_docker"], feature_csv="hyprland,docker")
                    exported["groups"].append(dict(group="native_docker", manager=manager,
                                                  tier="repo", packages=docker_group))
                else:
                    exported["feature_csv"] = "hyprland"
                if other_packages:
                    exported["groups"].append(dict(group="core_cli", manager=other_tier,
                                                  tier="script" if other_tier == "script" else "repo",
                                                  packages=other_packages))
                for tier in exported["by_manager"]:
                    packages = sorted({p for entry in exported["groups"] if entry["manager"] == tier
                                       for p in entry["packages"]})
                    exported["by_manager"][tier] = packages
                    (exported["ansible_install"] if tier in ("pacman", "apt") else exported["pending"])[tier] = packages
                with self.subTest(platform=platform, docker_group=docker_group, other_packages=other_packages):
                    if diagnostic is None:
                        self.run_tasks(exported, **facts)
                        self.assertIn(("preflight", "system_services"), self.actions)
                    else:
                        self.rejected(exported, diagnostic, **facts)
                        self.rejected(
                            exported, diagnostic, entrypoint="upgrade.yml", **facts,
                            ansible_os_family=family, target_profile="local-host", target_connection="local",
                            target_home="/home/fixture", target_source="/home/fixture/source",
                            dotfiles_target_profile="local-host", dotfiles_target_connection="local",
                            dotfiles_target_source="/home/fixture/source", managed_users=[{"name": "fixture"}],
                        )

    def test_headless_docker_uses_the_same_gate_for_install_update_and_activation(self):
        exported = headless_docker_plan()
        updates = dict(ansible_os_family="Debian", target_home="/home/fixture",
                       target_source="/home/fixture/source", dotfiles_target_profile="remote-host",
                       dotfiles_target_connection="ssh", dotfiles_target_source="/home/fixture/source",
                       managed_users=[{"name": "fixture"}])
        activation = dict(packages_manifest_plan=exported,
                          packages_manifest_resolved_groups=exported["requested_groups"],
                          resolved_package_list_apt=exported["ansible_install"]["apt"],
                          resolved_package_list_pacman=[])
        services = [("service", dict(name="docker.socket", enabled=True)),
                    ("service", dict(name="docker.service", enabled=True, state="started"))]
        for entrypoint, overrides, first_mutation in (
            ("main.yml", {}, ("ansible.builtin.apt", exported["ansible_install"]["apt"])),
            ("upgrade.yml", updates, ("command", ["apt-get", "update"])),
            ("system_services/main.yml", activation, services[0]),
        ):
            with self.subTest(entrypoint=entrypoint):
                facts = copy.deepcopy(HEADLESS_DOCKER | overrides)
                self.run_tasks(exported, entrypoint=entrypoint, service_runtime={
                    "installed": {"docker.io": [], "docker-compose-v2": [], "docker-buildx": []}}, **facts)
                self.assertEqual([a for a in self.actions if a[0] == "inspect-unit"], DOCKER_UNITS)
                self.assertLess(self.actions.index(DOCKER_UNITS[-1]), self.actions.index(first_mutation))
                self.assertEqual([a for a in self.actions if a[0] == "service"],
                                 services if entrypoint == "system_services/main.yml" else [])
                for runtime, diagnostic in (
                    ({"--container": {"rc": 0, "stdout": "lxc", "stderr": ""}}, "container or chroot"),
                    ({"--container": {"rc": 1, "stdout": "", "stderr": "failed"}}, "container or chroot"),
                    ({"--chroot": {"rc": 0, "stdout": "", "stderr": ""}}, "container or chroot"),
                    ({"installed": {"docker-compose-plugin": []}}, "Conflicting Docker"),
                    ({"drop-in": "DropInPaths=/etc/systemd/system/docker.service.d/custom.conf"},
                     "unit owners|owner conflict"),
                ):
                    with self.subTest(runtime=runtime), self.assertRaisesRegex(AssertionError, diagnostic):
                        self.run_tasks(exported, entrypoint=entrypoint, service_runtime=runtime, **facts)
                    self.assertNotIn(first_mutation, self.actions)

    def test_headless_docker_refuses_unsupported_runtime_facts(self):
        for settings, diagnostic in (
            ({"ansible_service_mgr": "openrc"}, "native systemd"),
            ({"ansible_distribution": "Debian", "ansible_distribution_major_version": "13"}, "Ubuntu 26.04"),
            ({"ansible_distribution_version": "24.04"}, "Ubuntu 26.04"),
        ):
            with self.subTest(settings=settings), self.assertRaisesRegex(AssertionError, diagnostic):
                self.run_tasks(headless_docker_plan(), service_runtime={}, **(HEADLESS_DOCKER | settings))
            self.assertNotIn("package-facts", self.actions)

    def test_arch_desktop_docker_still_converges_only_when_opted_in(self):
        for enrolled in (False, True):
            exported = plan()
            exported["feature_csv"] = "hyprland"
            if enrolled:
                exported["feature_csv"] += ",docker"
                exported["requested_groups"].append("native_docker")
                triplet = ["docker", "docker-buildx", "docker-compose"]
                exported["groups"].append(dict(group="native_docker", manager="pacman", tier="repo",
                                               packages=triplet))
                exported["ansible_install"]["pacman"] = [*triplet, "git"]
            self.run_tasks(
                exported, entrypoint="system_services/main.yml", service_runtime={},
                host_role="desktop", host_desktop_stack="hyprland", host_capabilities=["docker"] if enrolled else [],
                ansible_service_mgr="systemd", ansible_distribution="Archlinux",
                ansible_facts=dict(system="Linux", os_family="Archlinux"),
                packages_manifest_plan=exported, packages_manifest_resolved_groups=exported["requested_groups"],
                resolved_package_list_apt=[], resolved_package_list_pacman=exported["ansible_install"]["pacman"],
            )
            if enrolled:
                self.assertEqual([a for a in self.actions if a[0] == "inspect-unit"], DOCKER_UNITS)
                self.assertEqual([a[1]["name"] for a in self.actions if a[0] == "service"],
                                 ["docker.socket", "docker.service"])
            else:
                self.assertEqual(self.actions, [])

    def test_site_gates_base_then_converges_services_without_a_desktop_condition(self):
        playbooks = ROLE.parents[1] / "playbooks"
        tranche = LOADER.load_from_file(str(playbooks / "hot-path-tranche-1.yml"))[1]
        self.assertIn("base", [role["role"] for role in tranche["roles"]])
        gate, = [task for task in tranche["pre_tasks"] if
                 task.get("ansible.builtin.import_role", {}).get("name") == "system_services"]
        self.assertEqual(gate["ansible.builtin.import_role"]["tasks_from"], "preflight")
        templar = Templar(loader=LOADER, variables=HEADLESS_DOCKER | {
            "resolved_package_list_pacman": [], "resolved_package_list_apt": ["docker.io"]})
        expr = gate["when"]
        if hasattr(templar, "evaluate_conditional"):
            self.assertTrue(templar.evaluate_conditional(trust_as_template(expr)))
        else:
            self.assertTrue(templar.template("{{ " + expr + " }}"))
        site = LOADER.load_from_file(str(playbooks / "site.yml"))
        self.assertEqual(site[0]["import_playbook"], "hot-path-tranche-5.yml")
        self.assertIn({"role": "system_services"}, site[1]["roles"])
        self.assertIn({"role": "keyboard", "when": "host_desktop_stack == 'hyprland'"}, site[1]["roles"])

    def test_native_action_order_and_platform(self):
        for platform, manager in (("arch", "pacman"), ("debian", "apt")):
            with self.subTest(platform=platform):
                self.run_tasks(plan(platform, manager))
                preflights = [("preflight", "thermal_control"), ("preflight", "nfs_client")]
                if platform == "arch":
                    expected = ["resolve", *preflights,
                                ("command", ["pacman", "-Syu", "--noconfirm"]),
                                ("community.general.pacman", ["git"])]
                else:
                    expected = ["resolve", "resolve", *preflights,
                                ("ansible.builtin.apt", ["git"])]
                self.assertEqual(self.actions, expected)

    def test_malformed_plans_stop_before_install(self):
        paths = [(key,) for key in plan()]
        paths += [("ansible_install", key) for key in ("pacman", "apt")]
        paths += [("pending", key) for key in ("paru", "script")]
        paths += [("by_manager", key) for key in ("pacman", "apt", "paru", "script")]
        paths += [("groups", 0, key) for key in ("manager", "group", "tier", "packages")]
        for path in paths:
            for replacement in ("missing", None, 42, {}):
                with self.subTest(path=path, replacement=replacement):
                    exported = plan()
                    parent = exported
                    for key in path[:-1]:
                        parent = parent[key]
                    if replacement == "missing":
                        del parent[path[-1]]
                    else:
                        parent[path[-1]] = replacement
                    self.rejected(exported, "closure-host", "core_cli",
                                  host_platform_family="arch")

    def test_inconsistent_or_invalid_content_is_rejected(self):
        changes = [(("platform",), "debian"), (("host",), "other"),
                   (("requested_groups",), []), (("requested_groups",), ["other"]),
                   (("groups",), []), (("groups", 0, "manager"), "apt"),
                   (("groups", 0, "manager"), "unknown"), (("groups", 0, "tier"), "aur"),
                   (("groups", 0, "group"), "other"), (("groups", 0, "packages"), [""]),
                   (("groups", 0, "packages"), [1]), (("groups", 0, "packages"), ["   "]),
                   (("ansible_install", "pacman"), []),
                   (("by_manager", "pacman"), ["other"]), (("pending", "script"), ["hidden"])]
        for path, replacement in changes:
            with self.subTest(path=path, replacement=replacement):
                exported = copy.deepcopy(plan())
                parent = exported
                for key in path[:-1]:
                    parent = parent[key]
                parent[path[-1]] = replacement
                self.rejected(exported, "closure-host", "core_cli", host_platform_family="arch")

    def test_selected_group_without_packages_is_rejected(self):
        exported = plan()
        exported["groups"][0]["packages"] = []
        exported["by_manager"]["pacman"] = []
        exported["ansible_install"]["pacman"] = []
        self.rejected(exported, "closure-host", "core_cli")

    def test_empty_manager_entry_is_allowed_when_group_has_packages(self):
        exported = plan(platform="debian", manager="apt")
        exported["requested_groups"] = ["core_cli", "dev"]
        exported["groups"] += [
            dict(manager="script", group="core_cli", tier="script", packages=[]),
            dict(manager="apt", group="dev", tier="repo", packages=["ansible"]),
            dict(manager="script", group="dev", tier="script", packages=[]),
        ]
        exported["by_manager"]["apt"] = ["ansible", "git"]
        exported["ansible_install"]["apt"] = ["ansible", "git"]
        self.run_tasks(exported, host_profile_packages=["core_cli", "dev"])
        self.assertEqual(self.actions, ["resolve", "resolve",
                                        ("preflight", "thermal_control"), ("preflight", "nfs_client"),
                                        ("ansible.builtin.apt", ["ansible", "git"])])

    def test_unqualified_or_partial_guest_toolchain_stops_before_native_actions(self):
        facts = dict(host_profile_packages=["core_cli", "dev", "dev_vm_toolchain"],
                     inventory_hostname="dev-vm", target_profile="remote-host",
                     target_connection="ssh", ansible_connection="ssh",
                     ansible_facts=dict(system="Linux", architecture="x86_64", os_family="Debian",
                                        distribution="Ubuntu", distribution_version="26.04"))
        cases = [(f"missing {tool}", [p for p in DEV_VM_TOOLS if p != tool], {})
                 for tool in DEV_VM_TOOLS]
        cases += [
            ("wrong architecture", DEV_VM_TOOLS,
             {"ansible_facts": dict(facts["ansible_facts"], architecture="aarch64")}),
            ("wrong Ubuntu release", DEV_VM_TOOLS,
             {"ansible_facts": dict(facts["ansible_facts"], distribution_version="24.04")}),
            ("wrong transport", DEV_VM_TOOLS, {"ansible_connection": "local"}),
        ]
        for case, tools, overrides in cases:
            with self.subTest(case=case):
                exported = plan(platform="debian", manager="apt")
                exported.update(host="dev-vm", requested_groups=facts["host_profile_packages"])
                exported["groups"][0]["packages"] = ["curl", "git"]
                exported["groups"] += [
                    dict(manager="apt", group="dev", tier="repo",
                         packages=["build-essential", "cargo", "golang-go", "rustc"]),
                    dict(manager="apt", group="dev_vm_toolchain", tier="repo",
                         packages=["ccache", "openjdk-17-jdk-headless"]),
                    dict(manager="script", group="dev_vm_toolchain", tier="script", packages=tools),
                ]
                exported["by_manager"]["apt"] = exported["ansible_install"]["apt"] = [
                    "build-essential", "cargo", "ccache", "curl", "git", "golang-go", "openjdk-17-jdk-headless", "rustc"]
                exported["by_manager"]["script"] = exported["pending"]["script"] = tools
                self.rejected(exported, "complete dev_vm_toolchain", **dict(facts, **overrides))

    def test_guest_script_leak_without_guest_group_stops_before_native_actions(self):
        for tool in DEV_VM_TOOLS:
            with self.subTest(tool=tool):
                exported = plan(platform="debian", manager="apt")
                exported["groups"].append(dict(manager="script", group="core_cli",
                                               tier="script", packages=[tool]))
                exported["by_manager"]["script"] = exported["pending"]["script"] = [tool]
                self.rejected(exported, "complete dev_vm_toolchain")

    def test_only_complete_guest_set_dispatches_pinned_roles_outside_check_mode(self):
        admitted = dict(inventory_hostname="dev-vm",
                        packages_manifest_resolved_groups=["core_cli", "dev", "dev_vm_toolchain"],
                        packages_pending_script=DEV_VM_TOOLS)
        for overrides, expected in [
            ({}, [("role", "dev_vm_agent_tools"), ("role", "dev_vm_rust"), ("role", "dev_vm_caches")]),
            ({"inventory_hostname": "microdragon"}, []),
            ({"packages_manifest_resolved_groups": ["core_cli", "dev"]}, []),
            ({"packages_pending_script": [p for p in DEV_VM_TOOLS if p != "git-twig"]}, []),
            ({"ansible_check_mode": True}, []),
        ]:
            with self.subTest(overrides=overrides):
                self.run_tasks(plan(platform="debian", manager="apt"),
                               entrypoint="dev-vm-pinned-tools.yml", **dict(admitted, **overrides))
                self.assertEqual(self.actions, expected)

    def test_agent_release_marker_verifies_the_exact_enrolled_bytes(self):
        role = ROLE.with_name("dev_vm_agent_tools")
        sets = LOADER.load_from_file(str(role / "vars/main.yml"))["dev_vm_agent_tools_release_sets"]
        install = LOADER.load_from_file(str(role / "tasks/install.yml"))[0]["block"]
        copy_marker = next(task["ansible.builtin.copy"]["content"] for task in install
                           if "ansible.builtin.copy" in task)
        verify = LOADER.load_from_file(str(role / "tasks/verify.yml"))[0]["loop"]
        for name, expected in (("opencode", b"dragonarchy-dev-vm-agent-tools-v1\n"),
                               ("git-twig", b"dragonarchy-dev-vm-twig-v1\n"),
                               ("cargo-gc", b"dragonarchy-dev-vm-cargo-gc-v1\n")):
            with self.subTest(name=name):
                release_set, = [entry for entry in sets if entry["releases"][0]["name"] == name]
                templar = Templar(loader=LOADER, variables={"dev_vm_agent_tools_set": release_set})
                written = templar.template(trust_as_template(copy_marker))
                self.assertEqual(written.encode(), expected)
                marker, = [entry for entry in templar.template(trust_as_template(verify))
                           if entry["name"] == ".dragonarchy-owner"]
                self.assertEqual(marker["binary_sha256"], hashlib.sha256(expected).hexdigest())

    def test_resolver_is_controller_local_and_runs_in_check_mode(self):
        task = next(task for task in load("tasks/resolve.yml")
                    if task["name"].startswith("Resolve package plan"))
        self.assertEqual(task.get("delegate_to"), "localhost")
        self.assertIs(task.get("become"), False)
        self.assertIs(task.get("check_mode"), False)
        argv = task["ansible.builtin.command"]["argv"]
        self.assertIn("{{ packages_dotfiles_repo_root }}/scripts/install/export-package-plan.sh", argv)
        self.assertIn("--host", argv)
        self.assertIn("{{ inventory_hostname }}", argv)
        root = ROLE.parents[3]
        exporter = (root / "scripts/install/export-package-plan.sh").read_text()
        manifest_lib = (root / "scripts/lib/manifest-toml.sh").read_text()
        self.assertIn("manifest_yq_resolve_bin", exporter)
        for text in (exporter, manifest_lib):
            self.assertNotRegex(text, r"(?m)^[ \t]*(?:curl|wget|sudo)\s")
            self.assertNotRegex(text, r"(?m)^[ \t]*(?:apt(?:-get)?|pacman)\s+-")


if __name__ == "__main__":
    result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Closure))
    if not result.wasSuccessful():
        raise SystemExit(1)
    print("PACKAGE_CLOSURE_PASSED")
