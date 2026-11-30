"""Offline tests: the storage checker result is mocked, never the live host."""

import argparse
import errno
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[2] / "infra/ansible/roles/dev_vm_caches/files/dragonarchy-cache"
loader = importlib.machinery.SourceFileLoader("dragonarchy_cache", str(SOURCE))
spec = importlib.util.spec_from_loader(loader.name, loader)
cache = importlib.util.module_from_spec(spec)
loader.exec_module(cache)


class NativeCaches(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.home = self.work / "home"
        self.home.mkdir(mode=0o700)
        self.root = self.work / ".dev-cache"
        self.root.mkdir(mode=0o700)
        self.corepack = self.work / "corepack.js"
        self.corepack.touch()
        constants = patch.multiple(cache, HOME=self.home, WORKSPACES=self.work, CACHE=self.root,
                                   UID=os.getuid(), GID=os.getgid(), COREPACK=self.corepack)
        constants.start()
        self.addCleanup(constants.stop)

    def test_mount_failure_or_redirect_refuses_before_dispatch(self):
        account = argparse.Namespace(pw_uid=cache.UID, pw_gid=cache.GID, pw_dir=str(self.home))
        for code, output in [(1, f"{self.root}\n"), (0, str(self.work)), (0, f"{self.root}\nextra\n")]:
            with (self.subTest(code=code, output=output),
                  patch.dict(os.environ, {"HOME": str(self.home)}, clear=True),
                  patch.object(cache.pwd, "getpwnam", return_value=account),
                  patch.object(cache, "identity", return_value="faked-uuid"),
                  patch.object(cache, "protected_file"),
                  patch.object(cache.subprocess, "run", return_value=subprocess.CompletedProcess([], code, output)) as run):
                with self.assertRaisesRegex(ValueError, "no fallback"):
                    cache.cache_root()
                self.assertEqual(run.call_args.args[0],
                                 [str(cache.CHECKER), "cache", "faked-uuid", str(cache.UID), str(cache.GID)])
        self.assertEqual(list(self.root.iterdir()), [])

    def test_storage_identity_ownership_schema_and_types(self):
        path = self.work / "storage.json"
        with self.assertRaises(FileNotFoundError):
            cache.identity(path)
        path.write_text("{}")
        path.chmod(0o666)
        with self.assertRaisesRegex(ValueError, "root-owned"):
            cache.identity(path)
        uuid = "12345678-1234-4321-a123-123456789abc"
        data = {"workspace_uuid": uuid, "uid": cache.UID, "gid": cache.GID}
        with patch.object(cache, "protected_file"):
            for field, invalid in (("uid", True), ("gid", str(cache.GID)), ("workspace_uuid", data["uid"])):
                path.write_text(json.dumps(data | {field: invalid}))
                with self.assertRaisesRegex(ValueError, "invalid storage identity"):
                    cache.identity(path)
            path.write_text(json.dumps(data))
            self.assertEqual(cache.identity(path), uuid)

    def test_native_environment_reuses_directories_and_preserves_overrides(self):
        expected = {"go": {"GOMODCACHE": "go-mod", "GOCACHE": "go-build"},
                    "bun": {"BUN_INSTALL_CACHE_DIR": "bun"}, "uv": {"UV_CACHE_DIR": "uv"}}
        for mode, settings in expected.items():
            for _ in range(2):
                env = {"GOBIN": "/custom/bin", "NPM_TOKEN": "fake-token"}
                self.assertEqual(cache.command(argparse.Namespace(mode=mode, argv=["--version"]), self.root, env),
                                 [mode, "--version"])
                self.assertEqual(env["GOBIN"], "/custom/bin")
                self.assertEqual(env["NPM_TOKEN"], "fake-token")
                for name, leaf in settings.items():
                    self.assertEqual(Path(env[name]), self.root / leaf)
                    self.assertEqual(Path(env[name]).stat().st_mode & 0o777, 0o700)

    def test_ccache_delegates_the_real_command_and_unmodified_environment(self):
        env = {"CCACHE_DIR": "/explicit", "CCACHE_MAXSIZE": "2GiB", "CCACHE_CONFIGPATH": "/config",
               "NPM_TOKEN": "fake"}
        for mode, args, command in (("ccache", ["--show-stats"], ["ccache", "--show-stats"]),
                                    ("ccache-run", ["cmake", "--build", "out"], ["cmake", "--build", "out"])):
            with (patch.dict(os.environ, env, clear=True),
                  patch.object(cache, "storage_guard", return_value=[str(cache.CHECKER), "ccache"]) as guard,
                  patch.object(cache.os, "execve") as execve):
                cache.exec_ccache(argparse.Namespace(mode=mode, argv=args))
                guard.assert_called_once_with("ccache")
                execve.assert_called_once_with(cache.CHECKER, [str(cache.CHECKER), "ccache", "--", *command], env)
        self.assertEqual(list(self.root.iterdir()), [])
        with self.assertRaisesRegex(ValueError, "requires a command"):
            cache.exec_ccache(argparse.Namespace(mode="ccache-run", argv=[]))

    def test_foreign_cache_is_not_adopted(self):
        needle = self.root / "bun"
        needle.symlink_to(self.home, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "unsafe cache path"):
            cache.command(argparse.Namespace(mode="bun", argv=["install"]), self.root, {})
        self.assertTrue(needle.is_symlink())
        self.assertEqual(list(self.home.iterdir()), [])
        needle.unlink()
        needle.mkdir()
        needle.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "unsafe cache path"):
            cache.command(argparse.Namespace(mode="bun", argv=["install"]), self.root, {})

    def test_fresh_cargo_uses_separate_namespaces_without_changing_env_or_state(self):
        normal = cache.cargo_home({})
        isolated = self.home / "isolated" / "cargo"
        isolated.mkdir(mode=0o700, parents=True)
        for home in (normal, isolated):
            (home / "credentials.toml").write_text("fake credentials")
            (home / "config.toml").write_text("fake config")
            (home / "bin").mkdir()
            (home / ".package-cache").touch()
            env = {"CARGO_HOME": str(home), "CARGO_TARGET_DIR": "job-local"}
            for _ in range(2):
                self.assertEqual(cache.command(argparse.Namespace(mode="cargo", argv=["build"]), self.root, env),
                                 ["cargo", "build"])
            self.assertEqual(env, {"CARGO_HOME": str(home), "CARGO_TARGET_DIR": "job-local"})
            self.assertEqual((home / "credentials.toml").read_text(), "fake credentials")
            self.assertEqual((home / "config.toml").read_text(), "fake config")
            self.assertEqual(set(os.listdir(home)), {"credentials.toml", "config.toml", "bin",
                                                    ".package-cache", "registry", "git"})
        self.assertNotEqual((normal / "registry").resolve(), (isolated / "registry").resolve())
        self.assertNotEqual((normal / "git").resolve(), (isolated / "git").resolve())

    def test_cargo_legacy_refusal_and_backup_are_repeatable_and_no_clobber(self):
        home = cache.cargo_home({})
        (home / "registry").mkdir()
        (home / "registry" / "sentinel").write_bytes(b"registry data")
        (home / "git").symlink_to(self.work)
        with self.assertRaisesRegex(ValueError, "unknown Cargo link"):
            cache.cargo_links(self.root, home, migrate=True)
        self.assertEqual(list(home.glob(".dragonarchy-cache-backup-*")), [])
        (home / "git").unlink()
        (home / "git").mkdir()
        (home / "git" / "sentinel").write_bytes(b"git data")
        with self.assertRaisesRegex(ValueError, "cargo-adopt --cargo-idle"):
            cache.cargo_links(self.root, home)
        self.assertEqual(list(self.root.iterdir()), [])
        cache.cargo_links(self.root, home, migrate=True)
        cache.cargo_links(self.root, home, migrate=True)
        [backup] = home.glob(".dragonarchy-cache-backup-*")
        self.assertEqual(backup.stat().st_mode & 0o777, 0o700)
        for directory in ("registry", "git"):
            self.assertEqual((backup / directory / "sentinel").read_text(), directory + " data")
            self.assertTrue((home / directory).is_symlink())
            self.assertEqual(list((home / directory).iterdir()), [])

    def test_pnpm_pin_and_local_outputs_are_preserved(self):
        project = self.work / "checkout"
        project.mkdir()
        manifest = project / "package.json"
        (project / "pnpm-lock.yaml").touch()
        args = argparse.Namespace(offline=True, ignore_scripts=True)
        for version in ("pnpm@9.0.0", "pnpm@10.30.0+sha512." + "a" * 128):
            manifest.write_text(json.dumps({"packageManager": version}))
            with patch.object(cache.Path, "cwd", return_value=project), patch.object(cache, "check_reflink") as probe:
                env = {"NPM_CONFIG_USERCONFIG": "/fake-auth"}
                command = cache.pnpm_command(self.root, env, args)
                self.assertEqual(command[:4], ["node", str(self.corepack), version, "install"])
                self.assertIn("--package-import-method=clone", command)
                self.assertIn("--virtual-store-dir=node_modules/.pnpm", command)
                self.assertIn("--frozen-lockfile", command)
                self.assertEqual("--config.enable-global-virtual-store=false" in command,
                                 not version.startswith("pnpm@9."))
                self.assertIn("--no-use-store-server", command)
                self.assertEqual(env["NPM_CONFIG_USERCONFIG"], "/fake-auth")
                self.assertEqual(env["COREPACK_ENABLE_NETWORK"], "0")
                probe.assert_called_once_with(self.root / "pnpm-store", project)
        with patch.object(cache.Path, "cwd", return_value=project):
            for pin in ("pnpm@latest", "pnpm@11.29.0", "pnpm@12.23.0"):
                manifest.write_text(json.dumps({"packageManager": pin}))
                with self.assertRaisesRegex(ValueError, "exact pnpm"):
                    cache.pnpm_command(self.root, {}, args)
            manifest.write_text('{"packageManager":"pnpm@10.30.0"}')
            (project / "node_modules").symlink_to(self.home)
            with self.assertRaisesRegex(ValueError, "redirected project output"):
                cache.pnpm_command(self.root, {}, args)

    def test_pnpm_clone_probe_refuses_fallback(self):
        with patch.object(cache.fcntl, "ioctl", side_effect=OSError(errno.EXDEV, "cross-device clone")):
            with self.assertRaisesRegex(ValueError, "strict pnpm clone .* unavailable"):
                cache.check_reflink(self.root, self.home)
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertEqual(list(self.home.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
