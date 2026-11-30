#!/usr/bin/env python3
"""Observe ordinary apply admission without running chezmoi or its hooks."""
import os
from pathlib import Path
import re
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import call, patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'infra/chezmoi/lib'))
import guarded_apply
from fastfetch_publish import NVIM_HEALTH, NVIM_INIT, NVIM_PLUGINS, NVIM_SNACKS, Publisher, signature
from sync_engine import Transaction, completed_generation, evidence, source_lock, source_tree
from sync_manifest import normalized, plan


ZSHRC = guarded_apply.ZSHRC
PREFERENCE = 'dot_config/lazygit/config.yml'


class RegularFileConflict(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o022))
        fixture = tempfile.TemporaryDirectory(dir=os.environ['TMPDIR'])
        self.addCleanup(fixture.cleanup)
        self.home = Path(fixture.name) / 'home'
        self.source = self.home / '.local/share/chezmoi'
        self.tx = Transaction(self.source)
        self.uid = os.geteuid()
        manifests = ROOT / 'infra/chezmoi/manifests'
        selected = [manifests / f'{name}.manifest' for name in
                    ('app-yazi', 'app-lazygit', 'devtools-core', 'session-zsh',
                     'app-opencode-disabled')]
        entries, _ = plan(ROOT, selected, 'firedragon', self.source)
        self.yazi_inputs = [(layout, entries[layout.source][0].read_bytes()) for layout in
                            (guarded_apply.YAZI_KEYMAP, guarded_apply.YAZI_CONFIG)]
        journal = {}
        self.preference_rel, = (rel for rel in entries if normalized(rel) == PREFERENCE)
        for rel in (*(layout.source for layout in guarded_apply.CORE_PUBLICATIONS),
                    self.preference_rel, guarded_apply.ACTIVATION):
            payload, kind = entries[rel]
            self.assertEqual(kind, 'regular')
            path = self.write(self.source / rel, payload.read_bytes())
            journal[rel] = evidence(path)
        # A real completed source receipt, generated before writing any targets.
        self.tx.lock.touch(mode=0o600)
        self.tx.write('complete', journal)
        with source_lock(self.source, self.uid) as lock:
            self.generation = completed_generation(self.tx, lock, 'hyprland', False)
        # Keep the unrelated Neovim slots stable across the bulk-dispatch check.
        for layout in (NVIM_INIT, NVIM_PLUGINS, NVIM_HEALTH, NVIM_SNACKS):
            Publisher(self.home, (self.source / layout.source).read_bytes(), layout).publish()

    @staticmethod
    def write(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def dispatch(self, error=None):
        argv = ['guarded_apply.py', '--user', 'fixture', '--home', str(self.home),
                '--source', str(self.source), '--desktop-stack', 'hyprland',
                '--source-generation', self.generation]
        account = SimpleNamespace(pw_uid=self.uid, pw_dir=str(self.home))
        def snapshot():
            config = self.home / '.config'
            return (source_tree(self.home / '.local'), {
                path: (signature(path.lstat()), path.readlink() if path.is_symlink()
                       else path.read_bytes() if path.is_file() else None)
                for path in (config, *config.rglob('*'))
            })

        before = snapshot()
        env = {'HOME': str(self.home)}
        with (patch.object(sys, 'argv', argv),
              patch.dict(os.environ, env, clear=True),
              patch.object(guarded_apply.pwd, 'getpwnam', return_value=account),
              patch.object(guarded_apply.subprocess, 'Popen',
                           side_effect=AssertionError('no child process may execute')),
              patch.object(guarded_apply.subprocess, 'run') as child):
            if error:
                child.side_effect = AssertionError('refusal reached child dispatch')
                with self.assertRaisesRegex(ValueError, error):
                    guarded_apply.main()
                child.assert_not_called()
            else:
                guarded_apply.main()
                self.assertEqual(child.call_args_list[0], call(
                    ['chezmoi', '--config', '/dev/null', '--config-format', 'toml',
                     '--persistent-state', str(self.home / '.config/chezmoi/chezmoistate.boltdb'),
                     '--source', str(self.source), '--destination', str(self.home), 'apply'],
                    check=True, env=env))
                self.assertEqual([item.args[0] for item in child.call_args_list[1:]], [
                    [str(self.home / '.local/libexec/dragon/mime-defaults')],
                    [str(self.home / '.local/libexec/dragon/user-icon-cache')],
                    [str(self.home / '.local/bin/theme-bootstrap')],
                ])
        self.assertEqual(snapshot(), before)

    def seed_unknown_zshrc(self, *, equal):
        data = (self.source / ZSHRC.source).read_bytes()
        target = self.write(self.home / ZSHRC.default, data if equal else data + b'\n# personal\n')
        self.assertEqual(target.stat().st_uid, self.uid)
        if equal:
            self.assertEqual(evidence(target), self.tx.old[ZSHRC.source])
        self.dispatch(r'Core \.zshrc default already exists without an ownership receipt')
        self.assertEqual(target.read_bytes(), data if equal else data + b'\n# personal\n')
        self.assertFalse((self.home / ZSHRC.state).exists())

    def test_absent_static_targets_reach_mocked_apply(self):
        self.dispatch()
        self.assertTrue((self.home / ZSHRC.default).is_symlink())

    def test_equal_account_owned_zshrc_refused_without_target_provenance(self):
        self.seed_unknown_zshrc(equal=True)

    def test_different_account_owned_zshrc_also_refused_without_target_provenance(self):
        self.seed_unknown_zshrc(equal=False)

    def test_preserved_preference_equality_is_a_gate_not_ownership(self):
        data = (self.source / self.preference_rel).read_bytes()
        target = self.write(self.home / '.config/lazygit/config.yml', data)
        self.assertEqual(target.stat().st_uid, self.uid)
        self.assertEqual(evidence(target), self.tx.old[self.preference_rel])
        self.dispatch()
        target.write_bytes(data + b'\n# personal\n')
        self.dispatch(f'Existing optional target differs from selected content: {re.escape(str(target))}')

    def test_selected_yazi_slots_refuse_unknown_regular_files_even_with_same_bytes(self):
        inputs = {layout.source: evidence(self.write(self.source / layout.source, data))
                  for layout, data in self.yazi_inputs}
        self.tx.write('complete', self.tx.old | inputs)
        with source_lock(self.source, self.uid) as lock:
            self.generation = completed_generation(self.tx, lock, 'hyprland', False)
        note = self.write(self.home / '.config/yazi/personal-note', b'personal note\n')
        for layout, selected in self.yazi_inputs:
            target = self.home / layout.default
            for data in (b'personal settings\n', selected):
                with self.subTest(leaf=target.name, equal=data == selected):
                    self.write(target, data)
                    self.dispatch(f'{layout.name} default already exists without an ownership receipt')
                    self.assertEqual(target.read_bytes(), data)
                    self.assertEqual(note.read_bytes(), b'personal note\n')
                    for other, _ in self.yazi_inputs:
                        self.assertFalse((self.home / other.state).exists())
            target.unlink()


if __name__ == '__main__':
    unittest.main()
