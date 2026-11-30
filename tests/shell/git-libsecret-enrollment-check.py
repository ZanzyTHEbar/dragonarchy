#!/usr/bin/env python3
"""Offline checks for guarded dpkg configuration and fresh Git helper admission."""

from contextlib import ExitStack
import importlib.util
from io import StringIO
from pathlib import Path
import stat
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch


source = (Path(__file__).resolve().parents[2] /
          "infra/ansible/roles/packages/files/git-libsecret-apt-upgrade.py")
spec = importlib.util.spec_from_file_location("git_libsecret", source)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


class DpkgLogPolicy(unittest.TestCase):
    stock = "/var/log/dpkg.log"
    alternate_dir = "/var/lib/dragonarchy-dpkg-log"
    alternate = alternate_dir + "/dpkg.log"

    def setUp(self):
        directory = SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_uid=0)
        self.log_file = SimpleNamespace(st_mode=stat.S_IFREG | 0o600, st_uid=0, st_nlink=1)
        self.metadata = dict.fromkeys((
            "/", "/var", "/var/lib", self.alternate_dir, "/var/lib/another-service",
            "/etc", "/etc/dpkg", "/etc/dpkg/dpkg.cfg.d",
        ), directory)
        self.metadata["/var/log"] = SimpleNamespace(st_mode=stat.S_IFDIR | 0o775, st_uid=0)
        self.metadata[self.stock] = self.metadata[self.alternate] = self.log_file
        self.enterContext(patch.object(guard.os, "lstat", side_effect=self.lstat))

    def lstat(self, path):
        if path not in self.metadata:
            raise FileNotFoundError(path)
        return self.metadata[path]

    def check_config(self, *, main, fragment=None):
        main_path = "/etc/dpkg/dpkg.cfg"
        fragment_name = "99-local"
        configs = {main_path: main}
        names = []
        if fragment is not None:
            configs["/etc/dpkg/dpkg.cfg.d/" + fragment_name] = fragment
            names.append(fragment_name)
        self.metadata.update(dict.fromkeys(configs, self.log_file))

        def open_config(path, mode, encoding):
            config = StringIO(configs[path])
            config.fileno = lambda: 10
            return config

        with (
            patch.object(guard.os, "environ", {}),
            patch.object(guard.os, "listdir", return_value=names),
            patch.object(guard.os, "open", side_effect=lambda path, flags: path),
            patch.object(guard.os, "fdopen", side_effect=open_config),
            patch.object(guard.os, "fstat", return_value=self.log_file),
        ):
            guard.require_simple_dpkg_config()

    def test_stock_log_requires_protected_parent(self):
        with self.assertRaisesRegex(ValueError, "unsafe default dpkg log"):
            self.check_config(main="# No explicit log\n")
        self.assertFalse(guard.safe_dpkg_log(f"log {self.stock}"))
        self.metadata["/var/log"] = SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_uid=0)
        self.check_config(main="# No explicit log\n")
        self.assertTrue(guard.safe_dpkg_log("log /var/log/local-dpkg.log"))

    def test_accepts_explicit_protected_alternate(self):
        self.check_config(main=f"log {self.alternate}\n")
        self.check_config(main="# No explicit log\n", fragment=f"log {self.alternate}\n")

    def test_alternate_fragment_does_not_hide_unsafe_stock_directive(self):
        with self.assertRaisesRegex(ValueError, "dpkg configuration needs guarded transaction review"):
            self.check_config(main=f"log {self.stock}\n", fragment=f"log {self.alternate}\n")

    def test_only_exact_canonical_alternate_is_admitted(self):
        for path in (
            self.alternate_dir + "/another.log",
            self.alternate_dir + "/./dpkg.log",
            self.alternate_dir + "//dpkg.log",
            self.alternate_dir + "/dpkg-log",
            "/var/lib/another-service/dpkg.log",
        ):
            with self.subTest(path=path):
                self.assertFalse(guard.safe_dpkg_log(f"log {path}"))

    def test_alternate_parent_and_leaf_require_safe_metadata(self):
        for path, mode, uid, links in (
            (self.alternate_dir, stat.S_IFDIR | 0o770, 0, 1),
            (self.alternate_dir, stat.S_IFDIR | 0o707, 0, 1),
            (self.alternate_dir, stat.S_IFDIR | 0o700, 1000, 1),
            (self.alternate_dir, stat.S_IFLNK | 0o777, 0, 1),
            (self.alternate, stat.S_IFREG | 0o620, 0, 1),
            (self.alternate, stat.S_IFREG | 0o600, 1000, 1),
            (self.alternate, stat.S_IFREG | 0o600, 0, 2),
            (self.alternate, stat.S_IFLNK | 0o777, 0, 1),
        ):
            with self.subTest(path=path, mode=oct(mode), uid=uid, links=links):
                metadata = SimpleNamespace(st_mode=mode, st_uid=uid, st_nlink=links)
                with patch.dict(self.metadata, {path: metadata}):
                    self.assertFalse(guard.safe_dpkg_log(f"log {self.alternate}"))


class Enrollment(unittest.TestCase):
    def setUp(self):
        self.stack = self.enterContext(ExitStack())
        apt, apt_pkg, debfile = (ModuleType(name) for name in ("apt", "apt_pkg", "apt.debfile"))
        apt.debfile = debfile
        apt_pkg.TagFile = lambda status: []
        self.stack.enter_context(patch.dict(sys.modules, {
            "apt": apt, "apt.debfile": debfile, "apt_pkg": apt_pkg,
        }))
        self.stub(guard, "dpkg_state_file", return_value=StringIO(""))
        self.stub(guard.os, "lstat", return_value=SimpleNamespace(
            st_mode=stat.S_IFDIR | 0o755, st_uid=0))
        self.listdir = self.stub(guard.os, "listdir", side_effect=self.list_state)
        self.updates = []
        self.info = []
        self.run = self.stub(guard.subprocess, "run", side_effect=AssertionError("package tool called"))

    def stub(self, obj, name, **kwargs):
        return self.stack.enter_context(patch.object(obj, name, **kwargs))

    def list_state(self, path):
        return {"/var/lib/dpkg/updates": self.updates, "/var/lib/dpkg/info": self.info}[path]

    def hook(self, actions):
        self.stub(guard.sys, "stdin", new=StringIO("VERSION 2\n\n" + actions))
        self.stack.enter_context(patch.dict(guard.os.environ, {"APT_HOOK_INFO_FD": "0"}))
        guard.check_transaction((3, (1, 2)), ("digest", (4, 5)))

    def test_pre_apt_refuses_interrupted_state(self):
        for name in ("refuse_no_action", "require_matching_state_config",
                     "require_host_dpkg_config", "require_simple_dpkg_config"):
            self.stub(guard, name)
        self.updates = ["0000"]
        with self.assertRaisesRegex(ValueError, "pending administrative updates"):
            guard.install_helper()
        self.updates = []
        self.info = [guard.PACKAGE + ".md5sums"]
        with self.assertRaisesRegex(ValueError, "residual dpkg information"):
            guard.install_helper()
        self.run.assert_not_called()

    def test_hook_rechecks_journal_even_without_dependency_actions(self):
        self.stub(guard, "witness_info")
        self.updates = ["0000"]
        with self.assertRaisesRegex(ValueError, "pending administrative updates"):
            self.hook("")

    def test_hook_refuses_orphaned_helper_metadata_before_unpack(self):
        self.stub(guard, "witness_info")
        archive = self.stub(guard, "verify_helper_file")
        self.info = [guard.PACKAGE + ":amd64.list"]
        with self.assertRaisesRegex(ValueError, "residual dpkg information"):
            self.hook(f"{guard.PACKAGE} - < {guard.VERSION} {guard.HELPER_DEB}\n")
        archive.assert_not_called()

    def test_pristine_helper_unpack_keeps_archive_and_witness_checks(self):
        self.stub(guard, "witness_info", return_value=SimpleNamespace(st_size=0))
        archive = self.stub(guard, "verify_helper_file", return_value=(4, 5))
        self.stub(guard, "check_dependency_paths")
        witness_write = self.stub(guard.os, "pwrite", return_value=1)
        self.hook(f"{guard.PACKAGE} - < {guard.VERSION} {guard.HELPER_DEB}\n")
        self.assertEqual(archive.call_count, 2)
        witness_write.assert_called_once_with(3, b"1", 0)

    def test_later_helper_configuration_does_not_require_absence(self):
        self.stub(guard, "witness_info", return_value=SimpleNamespace(st_size=1))
        self.stub(guard, "check_dependency_paths")
        self.info = [guard.PACKAGE + ".list"]
        self.hook(f"{guard.PACKAGE} {guard.VERSION} = {guard.VERSION} **CONFIGURE**\n")
        self.listdir.assert_called_once_with("/var/lib/dpkg/updates")


if __name__ == "__main__":
    unittest.main()
