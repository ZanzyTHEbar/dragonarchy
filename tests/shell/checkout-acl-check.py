#!/usr/bin/env python3
"""Checkout ACL normalization and incumbent-source safety, without live targets."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('remote_sync', ROOT / 'scripts/lib/remote-sync.py')
remote = importlib.util.module_from_spec(spec)
spec.loader.exec_module(remote)
from sync_manifest import bundle_paths, capture_bundle_inventory, plan


def acl(group=7):
    # Equivalent to a default ACL with a named additional user and rwx mask.
    entries = ((1, 7, -1), (2, 7, os.geteuid() + 10000), (4, group, -1),
               (16, 7, -1), (32, 5, -1))
    return struct.pack('<I', 2) + b''.join(
        struct.pack('<HHI', tag, perm, ident & 0xffffffff) for tag, perm, ident in entries)


class CheckoutACLTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / 'repo'
        manifests = self.repo / 'infra/chezmoi/manifests'
        manifests.mkdir(parents=True)
        scripts = self.repo / 'scripts/lib'
        scripts.mkdir(parents=True)
        self.payload = self.repo / 'packages/fixture/tree'
        self.payload.mkdir(parents=True)
        # Leaf creation beneath default ACLs models a checkout on a shared tree.
        for directory in (self.payload, manifests, scripts):
            os.setxattr(directory, 'system.posix_acl_access', acl())
            os.setxattr(directory, 'system.posix_acl_default', acl())
        shutil.copytree(ROOT / 'infra/chezmoi/bin', self.repo / 'infra/chezmoi/bin',
                        copy_function=shutil.copy)
        shutil.copy(ROOT / 'scripts/lib/target-tuple.py', scripts)
        shutil.copytree(ROOT / 'infra/chezmoi/lib', self.repo / 'infra/chezmoi/lib',
                        copy_function=shutil.copy, ignore=shutil.ignore_patterns('__pycache__'))
        self.file = self.payload / 'settings'
        self.file.write_text('tracked checkout content\n')
        for name in ('git-ssh', 'session-zsh'):
            (manifests / (name + '.manifest')).touch()
        shutil.copy2(ROOT / 'infra/chezmoi/manifests/app-opencode-disabled.manifest', manifests)
        shutil.copytree(ROOT / 'infra/chezmoi/app-state', manifests.parent / 'app-state')
        (manifests / 'devtools-core.manifest').write_text(
            'required|packages/fixture/tree|dot_config/fixture\n')
        self.selection = {'inventory_hostname': 'fixture', 'host_desktop_stack': 'none',
                          'host_capabilities': [], 'host_zoom_external': False,
                          'host_config_opt_ins': [], 'package_config_selection': []}
        self.assertIn('system.posix_acl_access', os.listxattr(self.file))
        self.assertIn('system.posix_acl_access', os.listxattr(scripts / 'target-tuple.py'))
        self.assertIn('system.posix_acl_default', os.listxattr(self.payload))

    def sync(self, source):
        return subprocess.run(['bash', str(self.repo / 'infra/chezmoi/bin/chezmoi-sync'),
                               '--host', 'fixture', '--source-dir', str(source)],
                              capture_output=True, text=True,
                              env={**os.environ, 'INVENTORY_JSON': json.dumps(self.selection)})

    def bundle(self, name):
        dest = self.root / name
        inventory = self.root / 'fixture.yml'
        response = subprocess.CompletedProcess([], 0, stdout=json.dumps(self.selection))
        with patch.object(remote.subprocess, 'run', return_value=response) as lookup:
            remote.build_bundle(self.repo, dest, 'fixture', inventory)
            lookup.assert_called_once()
            self.assertEqual(lookup.call_args.args[0],
                             ['ansible-inventory', '-i', str(inventory), '--host', 'fixture'])
            self.assertNotIn('INVENTORY_JSON', lookup.call_args.kwargs['env'])
        return dest

    def test_checkout_acl_normalized_in_sync_and_extracted_bundle(self):
        source = self.root / 'managed'
        for _ in range(2):
            result = self.sync(source)
            self.assertEqual(result.returncode, 0, result.stderr)
        output = source / 'dot_config/fixture/settings'
        self.assertEqual(output.read_bytes(), self.file.read_bytes())
        self.assertEqual(os.listxattr(output), [])
        self.assertEqual(output.stat().st_mode & 0o777, self.file.stat().st_mode & 0o777)
        bundle = self.bundle('bundle')
        self.assertEqual(os.listxattr(bundle / 'packages/fixture/tree/settings'), [])
        self.assertEqual(os.listxattr(bundle / 'packages/fixture/tree'), [])
        self.assertEqual(os.listxattr(bundle / 'infra/chezmoi/manifests/devtools-core.manifest'), [])
        self.assertEqual(os.listxattr(bundle / 'scripts/lib/target-tuple.py'), [])
        self.assertEqual(json.loads((bundle / remote.SNAPSHOT).read_text()), self.selection)
        archive = self.root / 'payload.tar'
        remote.create_archive(bundle, archive)
        with tarfile.open(archive) as payload:
            names = set(payload.getnames())
            self.assertEqual({name for name in names if name.startswith(
                ('infra/chezmoi/lib/', 'infra/chezmoi/bin/', 'scripts/lib/'))}, {
                    'infra/chezmoi/bin/chezmoi-sync', 'infra/chezmoi/lib/guarded_apply.py',
                    'infra/chezmoi/lib/fastfetch_publish.py',
                    'infra/chezmoi/lib/host_selection.py', 'infra/chezmoi/lib/sync_engine.py',
                    'infra/chezmoi/lib/sync_manifest.py', 'scripts/lib/target-tuple.py',
                })
            payload.extractall(self.root / 'extracted', filter='tar')
        extracted = self.root / 'extracted'
        transported = self.root / 'transported'
        result = subprocess.run(['bash', str(extracted / 'infra/chezmoi/bin/chezmoi-sync'),
                                 '--host', 'fixture', '--source-dir', str(transported),
                                 '--print-apply-generation'],
                                capture_output=True, text=True, env={**os.environ, 'INVENTORY_JSON': '{}'})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r'\Av1:[0-9a-f]{64}\n\Z')
        transported_output = transported / 'dot_config/fixture/settings'
        self.assertEqual(transported_output.read_bytes(), output.read_bytes())
        self.assertEqual(os.listxattr(transported_output), [])
        result = subprocess.run([sys.executable, '-B', str(extracted / 'infra/chezmoi/lib/guarded_apply.py'),
                                 '--help'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--source-generation', result.stdout)

    def test_removed_review_receipt_is_an_unknown_bundle_artifact(self):
        from host_selection import manifest_paths

        bundle = self.bundle('bundle')
        manifests = manifest_paths(self.repo, self.selection)
        entries, _ = plan(self.repo, manifests, 'fixture', self.root / 'planned')
        (bundle / 'infra/chezmoi/review-bundle.json').touch()
        with self.assertRaisesRegex(ValueError, 'Unknown bundle artifact'):
            capture_bundle_inventory(bundle, bundle_paths(self.repo, manifests, entries))

    def test_other_checkout_xattrs_refused_before_sync_staging_and_bundle(self):
        for index, path in enumerate((self.file, self.payload)):
            with self.subTest(path=path):
                os.setxattr(path, 'user.unsupported', b'keep')
                source = self.root / f'managed-{index}'
                result = self.sync(source)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('Unsupported checkout ACL/xattrs', result.stderr)
                self.assertFalse(Path(str(source) + '.chezmoi-sync-state').exists())
                with self.assertRaisesRegex(ValueError, 'Unsupported checkout ACL/xattrs'):
                    self.bundle(f'bad-bundle-{index}')
                os.removexattr(path, 'user.unsupported')

    def test_incumbent_personal_acl_is_preserved_and_blocks_sync(self):
        source = self.root / 'managed'
        source.mkdir()
        personal = source / 'personal'
        personal.write_text('personal\n')
        os.setxattr(personal, 'system.posix_acl_access', acl())
        before = os.getxattr(personal, 'system.posix_acl_access')
        result = self.sync(source)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Source ACL/xattrs unsupported', result.stderr)
        self.assertEqual(personal.read_text(), 'personal\n')
        self.assertEqual(os.getxattr(personal, 'system.posix_acl_access'), before)
        self.assertFalse(Path(str(source) + '.chezmoi-sync-state').exists())

    def test_redirected_checkout_parent_is_refused(self):
        directory = self.repo / 'packages/fixture'
        directory.rename(self.root / 'redirected')
        directory.symlink_to(self.root / 'redirected')
        result = self.sync(self.root / 'managed')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('symlink', result.stderr)
        with self.assertRaisesRegex(ValueError, 'symlink'):
            self.bundle('redirected-bundle')

    def test_checkout_acl_that_would_widen_group_access_is_refused(self):
        for index, path in enumerate((self.file, self.payload)):
            with self.subTest(path=path):
                original = os.getxattr(path, 'system.posix_acl_access')
                os.setxattr(path, 'system.posix_acl_access', acl(group=4))
                result = self.sync(self.root / f'managed-{index}')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('without widening group access', result.stderr)
                self.assertFalse((self.root / f'managed-{index}.chezmoi-sync-state').exists())
                with self.assertRaisesRegex(ValueError, 'without widening group access'):
                    self.bundle(f'unsafe-group-bundle-{index}')
                os.setxattr(path, 'system.posix_acl_access', original)


class CheckoutFleetACLTest(unittest.TestCase):
    def test_inventory_selections_offline(self):
        inventory = ROOT / 'infra/ansible/inventory/hosts.yml'
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            full_inventory = root / 'inventory.json'
            with full_inventory.open('wb') as output:
                os.fchmod(output.fileno(), 0o600)
                subprocess.run(['ansible-inventory', '-i', str(inventory), '--list'],
                               check=True, stdout=output)
            inventory_data = json.loads(full_inventory.read_text())

            def snapshot(source):
                result = {}
                for path in source.rglob('*'):
                    self.assertEqual(os.listxattr(path, follow_symlinks=False), [], str(path))
                    if path.is_file():
                        result[str(path.relative_to(source))] = (path.stat().st_mode & 0o7777,
                                                                path.read_bytes())
                return result

            for host in ('firedragon', 'microdragon', 'ubuntu-mobile-dev', 'dev-vm'):
                with self.subTest(host=host):
                    local = root / (host + '-local')
                    env = {key: value for key, value in os.environ.items() if key != 'INVENTORY_JSON'}
                    command = ['bash', str(ROOT / 'infra/chezmoi/bin/chezmoi-sync'), '--host', host,
                               '--source-dir', str(local)]
                    local_env = dict(env, INVENTORY_JSON=json.dumps(inventory_data['_meta']['hostvars'][host]))
                    result = subprocess.run(command, env=local_env, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    bundle = root / (host + '-bundle')
                    with patch.dict(os.environ, env, clear=True):
                        remote.build_bundle(ROOT, bundle, host, str(inventory))
                    transported = root / (host + '-transported')
                    result = subprocess.run(['bash', str(bundle / 'infra/chezmoi/bin/chezmoi-sync'),
                                             '--host', host, '--source-dir', str(transported)],
                                            env=env, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(snapshot(local), snapshot(transported))
                    print(f'{host}: local sync and bundle sync match', flush=True)


if __name__ == '__main__':
    unittest.main()
