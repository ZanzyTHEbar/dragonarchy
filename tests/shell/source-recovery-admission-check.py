#!/usr/bin/env python3
"""Exercise recovery admission with no transaction executor or native inventory."""

from contextlib import ExitStack
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'infra/chezmoi/lib'))
import sync_engine as engine
from host_selection import INVENTORY, SNAPSHOT


SPEC = importlib.util.spec_from_file_location('remote_sync', ROOT / 'scripts/lib/remote-sync.py')
remote = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(remote)
RUN = subprocess.run


class RecoveryAdmission(unittest.TestCase):
    def setUp(self):
        scratch = Path('/workspaces/.ubuntu-disposable-scratch')
        base = Path(os.environ['TMPDIR'])
        self.assertTrue(base.is_absolute() and base.resolve() == base and base.is_relative_to(scratch))
        temp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / 'checkout'
        self.home = self.root / 'account-home'
        self.source = self.home / '.local/share/chezmoi'
        self.source.mkdir(parents=True)
        (self.home / 'personal').write_bytes(b'home\x00personal')
        (self.source / 'personal').write_bytes(b'source\x00personal')
        self.state = self.source.with_name('chezmoi.chezmoi-sync-state')
        self.lock = self.source.with_name('chezmoi.chezmoi-sync-lock')
        self.stage = self.source.with_name('chezmoi.chezmoi-sync-stage')
        self.state.write_bytes(b'chezmoi-sync-state-v2\0finalizing\0')
        self.lock.touch(mode=0o600)
        (self.repo / INVENTORY).parent.mkdir(parents=True)
        (self.repo / INVENTORY).touch()
        for path in ('scripts/lib/target-tuple.py', 'infra/chezmoi/bin/chezmoi-sync',
                     'infra/chezmoi/lib/sync_engine.py', 'infra/chezmoi/lib/sync_manifest.py',
                     'infra/chezmoi/lib/host_selection.py'):
            target = self.repo / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / path, target)
        self.account = SimpleNamespace(pw_uid=42001, pw_name='fixtureuser', pw_dir=str(self.home))
        self.data = {
            'host_desktop_stack': 'none',
            'target_profile': 'local-profile', 'target_connection': 'local',
            'platform_connection_mode': 'local', 'ansible_connection': 'local',
            'target_home': str(self.home), 'target_source': str(self.source),
            'platform_local_connection_policy': 'required', 'platform_container_policy': 'forbidden',
            'platform_remote_connection_policy': 'forbidden', 'platform_container_identity': 'not-applicable',
            'platform_controller_home_policy': 'forbidden', 'platform_unsupported_combination_policy': 'reject',
            'platform_generic_family_fallback': 'forbidden',
            'managed_users': [{'name': 'fixtureuser', 'home': str(self.home), 'chezmoi_source': str(self.source)}],
        }
        self.listing = {'_meta': {'hostvars': {'fixture': {}}}, 'all': {'children': ['workstations']},
                        'workstations': {'hosts': ['fixture']}}
        self.limited = copy.deepcopy(self.listing)
        self.calls = []

    def backend(self, argv, **kwargs):
        if argv[0] == 'ansible-inventory':
            self.assertEqual(argv[1:3], ['-i', str(self.repo / INVENTORY)])
            self.assertNotIn('INVENTORY_JSON', kwargs['env'])
            options = argv[3:]
            self.calls.append(options)
            if options == ['--list']:
                data = self.listing
            elif options == ['--list', '--limit', 'fixture']:
                data = self.limited
            else:
                self.assertEqual(options, ['--host', 'fixture'])
                data = self.data
            return subprocess.CompletedProcess(argv, 0, json.dumps(data), '')
        self.assertEqual(argv[0], sys.executable)
        self.assertTrue(Path(argv[1]).is_relative_to(self.root))
        self.assertEqual(Path(argv[1]).name, 'target-tuple.py')
        self.assertIn(argv[2], ('resolve', 'check-paths'))
        self.calls.append(argv[2:])
        return RUN(argv, **kwargs)

    def snapshot(self):
        return {str(p.relative_to(self.home)): (p.lstat().st_mode, p.lstat().st_ino,
                                                p.lstat().st_mtime_ns,
                                                os.readlink(p) if p.is_symlink()
                                                else p.read_bytes() if p.is_file() else None)
                for p in (self.home, *self.home.rglob('*'))}

    def invoke(self, expected, *, repo=None, host='fixture', user='fixtureuser', home=None, source=None,
               uid=42001, omit=()):
        repo = repo or self.repo
        argv = ['chezmoi-sync', '--recover-only', '--host', host]
        for flag, value in (('--user', user), ('--home', home or self.home),
                            ('--source-dir', source or self.source)):
            if flag not in omit:
                argv.extend([flag, str(value)])
        before = self.snapshot()
        sentinel = 'lock executor sentinel'
        self.calls.clear()

        def backend(argv, **kwargs):
            if argv[0] == 'ansible-inventory':
                self.assertEqual(kwargs['env']['ANSIBLE_CONFIG'], str(self.repo / 'infra/ansible/ansible.cfg'))
            return self.backend(argv, **kwargs)

        with ExitStack() as stack:
            for obj, attr, value in ((engine, '__file__', str(repo / 'infra/chezmoi/lib/sync_engine.py')),
                                     (sys, 'argv', argv), (engine.os, 'geteuid', lambda: uid),
                                     (engine.pwd, 'getpwuid', lambda _: self.account),
                                     (subprocess, 'run', backend)):
                stack.enter_context(patch.object(obj, attr, value))
            stack.enter_context(patch.dict(os.environ, {'HOME': str(self.root / 'forged-HOME'),
                                                        'INVENTORY_JSON': json.dumps(self.data),
                                                        'ANSIBLE_CONFIG': str(self.root / 'forged.cfg'),
                                                        'DOTFILES_INVENTORY': str(self.root / 'forged.yml')}))
            if omit:
                stack.enter_context(patch.object(sys, 'stderr', io.StringIO()))
            lock = stack.enter_context(patch.object(engine, 'open_sync_lock', side_effect=RuntimeError(sentinel)))
            for obj, attrs in ((engine.Transaction, ('recover', 'write', 'sync')),
                               (engine, ('finish_sync_lock', 'plan', 'check_sync_lock'))):
                for attr in attrs:
                    stack.enter_context(patch.object(obj, attr, side_effect=AssertionError(attr)))
            exc = RuntimeError if expected == sentinel else SystemExit if omit else ValueError
            with self.assertRaisesRegex(exc, expected):
                engine.main()
            if expected == sentinel:
                self.assertEqual(lock.call_args.args[0].root, self.source)
                self.assertEqual(lock.call_args.kwargs, {'allow_new': False})
                self.assertEqual(lock.call_count, 1)
            else:
                lock.assert_not_called()
        self.assertEqual(self.snapshot(), before)

    def test_local_exact_tuple_only_reaches_executor_sentinel(self):
        self.invoke('lock executor sentinel')
        self.assertEqual(self.calls, [['--list'], ['--list', '--limit', 'fixture'], ['--host', 'fixture'],
                                      ['resolve', 'fixtureuser'], ['check-paths', str(self.home), str(self.source)]])

    def test_wrong_user_home_source_and_missing_args(self):
        self.invoke('effective account', user='other')
        self.invoke('effective account', home=self.root / 'forged-HOME')
        self.invoke('non-root account', uid=0)
        self.invoke('effective account', uid=42002)
        self.invoke('inventory tuple', source=self.home / 'alternate')
        self.invoke('inventory tuple', source=str(self.source.parent) + '/./chezmoi')
        self.invoke('2', omit=('--user',))
        self.account.pw_name = 'other'
        self.invoke('not unique', user='other')
        self.account.pw_name = 'fixtureuser'
        self.account.pw_dir = str(self.root / 'forged-HOME')
        self.invoke('inventory tuple', home=self.account.pw_dir)

    def test_ambiguous_or_malformed_inventory_and_paths(self):
        self.invoke('exact inventory host', host='workstations')
        self.listing['fixture'] = {}
        self.invoke('exact inventory host')
        del self.listing['fixture']
        self.limited['_meta']['hostvars']['other'] = {}
        self.invoke('limit must select exactly')
        del self.limited['_meta']['hostvars']['other']
        self.data['managed_users'].append(self.data['managed_users'][0])
        self.invoke('not unique')
        self.data['managed_users'].pop()
        self.data['managed_users'][0]['chezmoi_source'] = str(self.home / 'other')
        self.invoke('does not match the inventory target tuple')
        self.data['managed_users'][0]['chezmoi_source'] = str(self.source)
        self.source.rename(self.source.with_name('personal-tree'))
        self.source.write_bytes(b'not a directory')
        self.invoke('target path is not a directory')
        self.source.unlink()
        self.source.symlink_to('personal-tree')
        self.invoke('resolves through a symlink')

    def test_transaction_evidence_refuses_before_executor_with_or_without_lock(self):
        self.state.write_bytes(b'opaque\0broken')
        self.invoke('Only v2 is accepted')
        self.state.write_bytes(b'chezmoi-sync-state-v2\0finalizing\0incomplete\0')
        self.invoke('Incomplete transaction evidence')
        self.state.write_bytes(b'chezmoi-sync-state-v2\0prepared\0\0')
        self.stage.mkdir()
        (self.stage / 'opaque').write_bytes(b'stage personal\x00')
        self.invoke('needs inspection')
        self.lock.unlink()
        self.invoke('needs inspection')
        self.state.unlink()
        self.invoke('Untracked transaction')
        self.source.with_name('chezmoi.chezmoi-sync-source-release').write_bytes(b'unknown\x00opaque')
        self.invoke('Unknown source transaction marker')

    def test_ssh_bundle_freezes_exact_tuple_and_target_rechecks_it(self):
        self.data.update(target_profile='remote-host', target_connection='ssh', ansible_connection='ssh',
                         platform_connection_mode='remote-ssh', platform_local_connection_policy='forbidden',
                         platform_remote_connection_policy='required')
        self.invoke('local inventory tuple')
        extracted = self.root / 'remote'

        def controller(argv, **kwargs):
            if argv[0] != 'ansible-playbook':
                return self.backend(argv, **kwargs)
            self.assertEqual(argv[1:3], ['-i', str(self.repo / INVENTORY)])
            self.assertEqual(argv[4:], ['--limit', 'fixture', '--connection', 'ssh'])
            play, = json.loads(Path(argv[3]).read_text())
            self.assertEqual((play['hosts'], play['become_user']), ('fixture', 'fixtureuser'))
            self.assertEqual(play['pre_tasks'][0]['ansible.builtin.assert']['that'],
                             ['ansible_play_hosts_all == ["fixture"]'])
            extract, _, dispatch = play['tasks'][1]['block']
            with tarfile.open(extract['ansible.builtin.unarchive']['src']) as bundle:
                self.assertEqual({m.name for m in bundle if m.isfile()},
                                 {SNAPSHOT, 'scripts/lib/target-tuple.py', 'infra/chezmoi/bin/chezmoi-sync',
                                  'infra/chezmoi/lib/sync_engine.py', 'infra/chezmoi/lib/sync_manifest.py',
                                  'infra/chezmoi/lib/host_selection.py'})
                bundle.extractall(extracted, filter='data')
            self.assertEqual(dispatch['ansible.builtin.command']['argv'][2:],
                             ['--recover-only', '--host', 'fixture', '--user', 'fixtureuser', '--home',
                              str(self.home), '--source-dir', str(self.source)])
            return subprocess.CompletedProcess(argv, 0)

        args = SimpleNamespace(host='fixture', inventory=str(self.repo / INVENTORY), user='fixtureuser',
                               home=str(self.home), source=str(self.source))
        with patch.object(subprocess, 'run', side_effect=controller):
            with self.assertRaisesRegex(ValueError, 'remote inventory tuple'):
                remote.recover_only(SimpleNamespace(**{**vars(args), 'source': str(self.home)}), self.repo)
            self.assertFalse(extracted.exists())
            self.assertEqual(remote.recover_only(args, self.repo), 0)
        snapshot = extracted / SNAPSHOT
        frozen = json.loads(snapshot.read_text())
        self.assertEqual(frozen['recovery_target'], ['remote-host', 'ssh', args.user, args.home, args.source])
        self.invoke('lock executor sentinel', repo=extracted)
        self.assertEqual(self.calls, [['check-paths', str(self.home), str(self.source)]])
        self.invoke('frozen SSH inventory tuple', repo=extracted, source=self.source.with_name('alternate'))
        self.invoke('effective account', repo=extracted, home=self.root / 'forged-HOME')
        self.invoke('snapshot does not match', repo=extracted, host='other')
        (self.repo / SNAPSHOT).write_text(snapshot.read_text())
        self.invoke('must not have a frozen host selection')
        del frozen['recovery_target']
        snapshot.write_text(json.dumps(frozen))
        self.invoke('frozen SSH inventory tuple', repo=extracted)
        snapshot.write_text('{"inventory_hostname":"other",' + json.dumps(frozen)[1:])
        self.invoke('Duplicate inventory field', repo=extracted)


if __name__ == '__main__':
    unittest.main()
