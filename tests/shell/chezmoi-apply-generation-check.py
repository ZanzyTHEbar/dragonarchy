"""Scratch-only checks of the reconciliation handoff; never run target apply."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'infra/chezmoi/lib'))
import guarded_apply
import fastfetch_publish
import sync_engine
from sync_engine import source_lock
from sync_manifest import plan

spec = importlib.util.spec_from_file_location('remote_sync', ROOT / 'scripts/lib/remote-sync.py')
remote_sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(remote_sync)

FASTFETCH_MANIFEST = ROOT / 'infra/chezmoi/manifests/app-fastfetch.manifest'
FASTFETCH_INPUT = '.dragonarchy-fastfetch.jsonc'
OLD_FASTFETCH = 'dot_config/fastfetch/config.jsonc'
FASTFETCH_PAYLOAD = ROOT / 'packages/fastfetch/.config/fastfetch/config.jsonc'
YAZI_MANIFEST = ROOT / 'infra/chezmoi/manifests/app-yazi.manifest'
YAZI_PAYLOAD = ROOT / 'packages/yazi/.config/yazi/keymap.toml'
KEYMAP = fastfetch_publish.YAZI_KEYMAP
YAZI_CONFIG = fastfetch_publish.YAZI_CONFIG
YAZI_CONFIG_PAYLOAD = YAZI_PAYLOAD.with_name('yazi.toml')
OLD_YAZI_CONFIG = 'dot_config/yazi/yazi.toml'
ZSH_MANIFEST = ROOT / 'infra/chezmoi/manifests/session-zsh.manifest'
ZSH_PAYLOAD = ROOT / 'packages/zsh/.zshrc'
ZSHRC = fastfetch_publish.ZSHRC
ZSHENV = fastfetch_publish.ZSHENV
ZSHENV_PAYLOAD = ZSH_PAYLOAD.with_name('.zshenv')
NVIM_MANIFEST = ROOT / 'infra/chezmoi/manifests/devtools-core.manifest'
NVIM_PAYLOAD = ROOT / 'packages/nvim/.config/nvim/init.lua'
NVIM_INIT = fastfetch_publish.NVIM_INIT
OLD_NVIM_INIT = 'dot_config/nvim/init.lua'
NVIM_PLUGINS = fastfetch_publish.NVIM_PLUGINS
NVIM_PLUGINS_PAYLOAD = NVIM_PAYLOAD.parent / 'lua/dragon_plugins.lua'
OLD_NVIM_PLUGINS = 'dot_config/nvim/lua/dragon_plugins.lua'
NVIM_HEALTH = fastfetch_publish.NVIM_HEALTH
NVIM_HEALTH_PAYLOAD = NVIM_PAYLOAD.parent / 'lua/kickstart/health.lua'
OLD_NVIM_HEALTH = 'dot_config/nvim/lua/kickstart/health.lua'
NVIM_SNACKS = fastfetch_publish.NVIM_SNACKS
NVIM_SNACKS_PAYLOAD = NVIM_PAYLOAD.parent / 'lua/custom/plugins/snacks.lua'
OLD_NVIM_SNACKS = 'dot_config/nvim/lua/custom/plugins/snacks.lua'
OLD_NVIM_CUSTOM_INIT = 'dot_config/nvim/lua/custom/plugins/init.lua'
NVIM_CUSTOM_INIT = '.config/nvim/lua/custom/plugins/init.lua'
OPENCODE_V2 = fastfetch_publish.OPENCODE_V2
CORE_INPUTS = ((ZSHRC, ZSH_PAYLOAD), (ZSHENV, ZSHENV_PAYLOAD), (NVIM_INIT, NVIM_PAYLOAD),
               (NVIM_PLUGINS, NVIM_PLUGINS_PAYLOAD), (NVIM_HEALTH, NVIM_HEALTH_PAYLOAD),
               (NVIM_SNACKS, NVIM_SNACKS_PAYLOAD))


def publication_snapshot(root):
    return {p: (fastfetch_publish.signature(p.lstat()),
                os.readlink(p) if p.is_symlink() else p.read_bytes() if p.is_file() else None)
            for p in (root, *root.rglob('*'))}


class ApplyGeneration(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o022))
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / 'home/.local/share/chezmoi'
        self.tx = sync_engine.Transaction(self.source)
        self.payload = self.root / 'fixture'
        self.payload.write_text('managed\n')
        self.entries = {
            'dot_managed': (self.payload, 'regular'),
            guarded_apply.ACTIVATION: (ROOT / 'infra/chezmoi/app-state/opencode-disabled', 'regular'),
            **{layout.source: (payload, 'regular') for layout, payload in CORE_INPUTS},
        }
        self.home = self.source.parents[2]
        self.home.mkdir()
        self.selection = {'host_desktop_stack': 'none'}
        self.host = 'microdragon'

    def reconcile(self, expected_manifest=None, *, after_publish=None):
        def plan(_repo, manifests, host, source):
            self.assertEqual((host, source), (self.host, self.source))
            if expected_manifest is not None:
                self.assertIn(expected_manifest + '.manifest', {path.name for path in manifests})
            return self.entries, set()

        def observe(*args, **kwargs):
            # A separate file description cannot take the source lock at
            # receipt creation, including when reconciliation changed no bytes.
            with self.assertRaises(BlockingIOError), source_lock(self.source, os.geteuid()):
                self.fail('Reconciliation did not hold the source lock')
            if after_publish is not None:
                after_publish()
            return completed_generation(*args, **kwargs)

        completed_generation = sync_engine.completed_generation
        argv = ['chezmoi-sync', '--host', self.host, '--source-dir', str(self.source),
                '--print-apply-generation']
        with patch.object(sys, 'argv', argv), \
                patch.dict(os.environ, {'INVENTORY_JSON': json.dumps(self.selection)}), \
                patch.object(sync_engine, 'plan', side_effect=plan), \
                patch.object(sync_engine.Transaction, 'recover'), \
                patch.object(sync_engine, 'completed_generation', side_effect=observe), \
                contextlib.redirect_stdout(io.StringIO()) as out, \
                contextlib.redirect_stderr(io.StringIO()) as err:
            try:
                sync_engine.main()
            except ValueError:
                self.assertEqual(out.getvalue(), '')
                raise
        self.assertRegex(out.getvalue(), r'\Av1:[0-9a-f]{64}\n\Z')
        self.assertIn('Source sync complete; no home targets applied.', err.getvalue())
        return out.getvalue().rstrip('\n')

    def verify(self, generation, **overrides):
        args = SimpleNamespace(**({'source_generation': generation,
                                   'desktop_stack': self.selection['host_desktop_stack'],
                                   'zoom_external': self.selection.get('host_zoom_external', False)} | overrides))
        with source_lock(self.source, os.geteuid()) as held_lock:
            guarded_apply.verify_generation(args, self.source, held_lock)

    def test_same_desired_bytes_still_identify_the_callers_own_publication(self):
        first = self.reconcile()
        original = self.tx.state.read_bytes()
        self.verify(first)
        second = self.reconcile()
        self.assertEqual(self.tx.state.read_bytes(), original)
        self.verify(second)
        with self.assertRaisesRegex(ValueError, 'generation changed'):
            self.verify(first)

    def test_edited_source_and_replaced_journal_are_rejected(self):
        self.reconcile()
        personal = self.source / 'dot_personal'
        personal.write_text('first\n')
        generation = self.reconcile()
        self.verify(generation)
        personal.write_text('other\n')
        with self.assertRaisesRegex(ValueError, 'generation changed'):
            self.verify(generation)
        generation = self.reconcile()
        replacement = self.root / 'replacement'
        replacement.write_bytes(self.tx.state.read_bytes())
        replacement.replace(self.tx.state)
        with self.assertRaisesRegex(ValueError, 'generation changed'):
            self.verify(generation)

    def test_no_generation_emitted_if_the_published_tree_changes_before_observation(self):
        with self.assertRaisesRegex(ValueError, 'changed after publication'):
            self.reconcile(after_publish=lambda: (self.source / 'dot_managed').write_text('edited\n'))

    def test_missing_or_incomplete_evidence_is_rejected(self):
        generation = self.reconcile()
        self.tx.stage.symlink_to(self.root / 'missing')
        with self.assertRaisesRegex(ValueError, 'Transaction stage path is a symlink'):
            self.verify(generation)
        self.tx.stage.unlink()
        parked = self.source.with_name('parked')
        self.source.rename(parked)
        with self.assertRaisesRegex(ValueError, 'Completed source is missing'):
            self.verify(generation)
        parked.rename(self.source)
        self.tx.write('finalizing', {})
        with self.assertRaisesRegex(ValueError, 'Source transaction is not complete'):
            self.verify(generation)
        self.tx.state.unlink()
        with self.assertRaises(FileNotFoundError):
            self.verify(generation)
        self.tx.lock.unlink()
        with self.assertRaises(FileNotFoundError):
            self.verify(generation)
        self.assertFalse(self.tx.lock.exists())

    def test_all_foreign_markers_block_sync_recovery_preview_and_apply_without_mutation(self):
        from preview_snapshot import snapshot

        generation = self.reconcile()
        state = self.tx.state.read_bytes()
        lock = self.tx.lock.lstat()
        for name in ('cutover', 'source-release', 'target-cutover', 'target-ownership', 'target-release'):
            for dangling in (False, True):
                with self.subTest(name=name, dangling=dangling):
                    marker = self.source.with_name(self.source.name + '.chezmoi-sync-' + name)
                    if dangling:
                        marker.symlink_to('absent')
                    else:
                        marker.write_bytes(b'opaque')
                    for mode in ([], ['--recover-only', '--user', 'fixtureuser', '--home', str(self.root)]):
                        argv = ['chezmoi-sync', '--host', self.host, '--source-dir', str(self.source), *mode]
                        with patch.object(sys, 'argv', argv), \
                                patch.dict(os.environ, {'INVENTORY_JSON': json.dumps(self.selection)}), \
                                patch.object(sync_engine, 'admit_recovery'), \
                                patch.object(sync_engine, 'open_sync_lock') as open_lock:
                            with self.assertRaisesRegex(ValueError, 'Unknown source transaction marker'):
                                sync_engine.main()
                            open_lock.assert_not_called()
                    preview = self.root / 'preview'
                    with self.assertRaisesRegex(ValueError, 'Unknown source transaction marker'):
                        snapshot(str(self.source), str(preview))
                    self.assertFalse(preview.exists())
                    with self.assertRaisesRegex(ValueError, 'Unknown source transaction marker'):
                        self.verify(generation)
                    self.assertEqual(marker.readlink() if dangling else marker.read_bytes(),
                                     Path('absent') if dangling else b'opaque')
                    self.assertEqual(self.tx.state.read_bytes(), state)
                    self.assertEqual(sync_engine.stat_signature(self.tx.lock.lstat()),
                                     sync_engine.stat_signature(lock))
                    self.assertEqual((self.source / 'dot_managed').read_bytes(), b'managed\n')
                    self.assertFalse(self.tx.stage.exists())
                    self.assertFalse(self.tx.backup.exists())
                    marker.unlink()
        self.verify(generation)

    def test_foreign_marker_is_rechecked_after_directory_fsync(self):
        generation = self.reconcile()
        marker = self.source.with_name(self.source.name + '.chezmoi-sync-target-release')
        fsync = os.fsync

        def inject(fd):
            self.assertTrue(stat.S_ISDIR(os.fstat(fd).st_mode))
            fsync(fd)
            marker.symlink_to('absent')

        with patch.object(sync_engine.os, 'fsync', side_effect=inject) as sync:
            with self.assertRaisesRegex(ValueError, 'Unknown source transaction marker'):
                self.verify(generation)
            sync.assert_called_once()
        self.assertEqual(marker.readlink(), Path('absent'))

    def test_guard_holds_existing_lock_during_apply_and_every_post_hook(self):
        self.selection = {'host_desktop_stack': 'hyprland', 'host_platform_family': 'debian',
                          'host_capabilities': [], 'host_zoom_external': True}
        generation = self.reconcile()
        home = self.source.parents[2]
        argv = ['guarded_apply.py', '--user', 'fixture', '--home', str(home),
                '--source', str(self.source), '--desktop-stack', 'hyprland',
                '--zoom-external', '--source-generation', generation]
        identity = {'source': str(self.source), 'uid': os.geteuid()}

        def run(*args, **kwargs):
            with self.assertRaises(BlockingIOError), source_lock(self.source, os.geteuid()):
                self.fail('Guard did not hold the source lock')

        with patch.object(sys, 'argv', argv), patch.object(guarded_apply, 'validate_identity', return_value=identity), \
                patch.object(guarded_apply.subprocess, 'run', side_effect=run) as child:
            guarded_apply.main()
        self.assertEqual([Path(call.args[0][0]).name for call in child.call_args_list],
                         ['chezmoi', 'zoom-configure', 'mime-defaults', 'user-icon-cache', 'theme-bootstrap'])
        self.verify(generation)

    def run_guard(self, generation, error=None, *, argv=None, publisher=False, bulk=None, guard=guarded_apply):
        home = self.source.parents[2]
        stack = self.selection['host_desktop_stack']
        if argv is None:
            argv = ['guarded_apply.py', '--user', 'fixture', '--home', str(home),
                    '--source', str(self.source), '--desktop-stack', stack,
                    '--source-generation', generation]
        identity = {'source': str(self.source), 'uid': os.geteuid()}
        # Successful tests unrelated to publication start with verified core
        # slots so the whole-home no-write assertion remains meaningful.
        if not publisher and error is None:
            for layout, payload in CORE_INPUTS:
                if not (home / layout.default).is_symlink():
                    fastfetch_publish.Publisher(home, payload.read_bytes(), layout).publish()
        before = None if publisher else publication_snapshot(home)
        before_source = sync_engine.source_tree(self.source)
        with patch.object(sys, 'argv', argv), patch.object(guard, 'validate_identity', return_value=identity), \
                 patch.object(guard.subprocess, 'Popen',
                              side_effect=AssertionError('no child process may execute')), \
                 patch.object(guard.subprocess, 'run', side_effect=bulk) as child:
            if error:
                with self.assertRaisesRegex(ValueError, error):
                    guard.main()
                if bulk is None:
                    child.assert_not_called()
                else:
                    self.assertEqual([c.args[0][0] for c in child.call_args_list], ['chezmoi'])
            else:
                guard.main()
                commands = ['chezmoi']
                if stack == 'hyprland':
                    if self.selection.get('host_zoom_external'):
                        commands.append('zoom-configure')
                    commands += ['mime-defaults', 'user-icon-cache', 'theme-bootstrap']
                self.assertEqual([Path(call.args[0][0]).name for call in child.call_args_list], commands)
        if not publisher:
            self.assertEqual(publication_snapshot(home), before)
        self.assertEqual(sync_engine.source_tree(self.source), before_source)

    def test_guard_uses_explicit_defaults_and_refuses_operator_overrides(self):
        self.selection = {'host_desktop_stack': 'hyprland', 'host_platform_family': 'debian',
                          'host_capabilities': [], 'host_zoom_external': True}
        generation = self.reconcile()
        home = self.source.parents[2]
        xdg, xdg_global = self.root / 'xdg', self.root / 'xdg-global'
        override = self.root / 'operator.toml'
        for path, data in (
                (home / '.config/chezmoi/chezmoi.toml', '[data]\nmarker = "home"\n'),
                (xdg / 'chezmoi/chezmoi.yaml', 'data:\n  marker: xdg\n'),
                (xdg_global / 'chezmoi/chezmoi.json', '{"data":{"marker":"global"}}\n'),
                (override, '[data]\nmarker = "explicit"\n'),
                (home / '.managed', 'personal bytes\n')):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(data)
        for layout, payload in CORE_INPUTS:
            fastfetch_publish.Publisher(home, payload.read_bytes(), layout).publish()
        before = publication_snapshot(self.root)
        argv = ['guarded_apply.py', '--user', 'fixture', '--home', str(home),
                '--source', str(self.source), '--desktop-stack', 'hyprland', '--zoom-external']
        account = SimpleNamespace(pw_uid=os.geteuid(), pw_dir=str(home))
        env = {'HOME': str(home), 'XDG_CONFIG_HOME': str(xdg), 'XDG_CONFIG_DIRS': str(xdg_global),
               'PATH': '/fixture/bin'}
        os.umask(0o002)
        with (patch.object(guarded_apply.pwd, 'getpwnam', return_value=account),
              patch.object(guarded_apply.subprocess, 'Popen',
                           side_effect=AssertionError('no child process may execute')),
              patch.object(guarded_apply.subprocess, 'run') as child):
            with (patch.object(sys, 'argv', [*argv, '--source-generation', generation]),
                  patch.dict(os.environ, env | {'CHEZMOI_SOURCE_DIR': str(self.source),
                                               'CHEZMOI_CONFIG_FORMAT': 'yaml'}, clear=True)):
                guarded_apply.main()
                first = child.call_args_list[0]
                self.assertEqual(first.args, ([
                    'chezmoi', '--config', '/dev/null', '--config-format', 'toml',
                    '--persistent-state', str(home / '.config/chezmoi/chezmoistate.boltdb'),
                    '--source', str(self.source), '--destination', str(home), 'apply'],))
                self.assertEqual(first.kwargs, {'check': True, 'env': env, 'umask': 0o022})
                self.assertEqual([Path(call.args[0][0]).name for call in child.call_args_list],
                                 ['chezmoi', 'zoom-configure', 'mime-defaults', 'user-icon-cache',
                                  'theme-bootstrap'])
                for call in child.call_args_list[1:]:
                    self.assertNotIn('umask', call.kwargs)
                self.assertEqual(os.umask(0o002), 0o002)
            self.assertEqual(publication_snapshot(self.root), before)
            child.reset_mock()
            for name, value in (('CHEZMOI_CONFIG_FILE', str(override)),
                                ('CHEZMOI_SOURCE_DIR', str(self.root / 'alternate-source'))):
                for phase in (['--preflight-only'], ['--source-generation', generation]):
                    with (self.subTest(name=name, phase=phase),
                          patch.object(sys, 'argv', argv + phase),
                          patch.dict(os.environ, env | {name: value}, clear=True)):
                        with self.assertRaisesRegex(ValueError, name):
                            guarded_apply.main()
                        child.assert_not_called()
                        self.assertEqual(publication_snapshot(self.root), before)
        self.verify(generation)

    def select_static_apps(self, *, keymap=False, yazi_config=False):
        self.host = 'firedragon'
        self.selection = {'host_desktop_stack': 'hyprland', 'host_platform_family': 'arch',
                          'host_capabilities': [], 'host_profile_packages': ['core_cli', 'hyprland_session']}
        manifests = [FASTFETCH_MANIFEST, YAZI_MANIFEST]
        entries, _ = plan(ROOT, manifests, self.host, self.source)
        if not keymap:
            del entries[KEYMAP.source]
        if not yazi_config:
            del entries[YAZI_CONFIG.source]
        self.entries.update(entries)

    def test_neovim_init_clean_repeat_and_receipt_checked_update(self):
        self.entries.update(plan(ROOT, [NVIM_MANIFEST], self.host, self.source)[0])
        target = self.home / NVIM_INIT.default
        state = self.home / NVIM_INIT.state
        generation = self.reconcile('devtools-core')
        self.assertFalse(os.path.lexists(self.source / OLD_NVIM_INIT))
        self.assertFalse(os.path.lexists(self.source / OLD_NVIM_PLUGINS))
        self.assertEqual((self.source / NVIM_PLUGINS.source).read_bytes(), NVIM_PLUGINS_PAYLOAD.read_bytes())
        self.assertEqual((self.source / NVIM_INIT.source).read_bytes(), NVIM_PAYLOAD.read_bytes())

        def mocked_bulk(argv, **kwargs):
            self.assertEqual(argv[0], 'chezmoi')
            self.assertFalse(os.path.lexists(target))
            self.assertFalse(state.exists())
            target.parent.mkdir(parents=True)
            (target.parent / 'personal.lua').write_bytes(b'-- personal sibling\n')

        self.run_guard(generation, publisher=True, bulk=mocked_bulk)
        self.assertEqual(target.readlink(), Path('.dragonarchy-init/init.lua'))
        self.assertEqual(target.lstat().st_nlink, 2)
        self.assertTrue(os.path.samestat(target.lstat(), (state / 'link').lstat()))
        self.assertEqual(target.read_bytes(), NVIM_PAYLOAD.read_bytes())
        before = publication_snapshot(target.parent)
        self.run_guard(self.reconcile())
        self.assertEqual(publication_snapshot(target.parent), before)

        next_data = NVIM_PAYLOAD.read_bytes() + b'\n-- reviewed update\n'
        self.payload.write_bytes(next_data)
        self.entries[NVIM_INIT.source] = (self.payload, 'regular')
        self.run_guard(self.reconcile(), publisher=True)
        after = publication_snapshot(target.parent)
        for path in (target, state / 'link', target.parent / 'personal.lua'):
            self.assertEqual(after[path], before[path])
        self.assertNotEqual(after[state / 'receipt'], before[state / 'receipt'])
        self.assertEqual(target.read_bytes(), next_data)
        self.run_guard(self.reconcile())

    def test_neovim_init_fences_old_mapping_aliases_and_source_ancestors(self):
        entry = self.entries.pop(NVIM_INIT.source)
        self.entries[OLD_NVIM_INIT] = entry
        error = r'Static source maps a runtime Neovim init\.lua path'
        self.run_guard(self.reconcile(), error)
        self.entries[NVIM_INIT.source] = self.entries.pop(OLD_NVIM_INIT)
        self.reconcile()
        self.assertFalse(os.path.lexists(self.source / OLD_NVIM_INIT))
        self.entries.pop(NVIM_INIT.source)
        for rel, kind, pattern in (
                (OLD_NVIM_INIT, 'file', error),
                ('dot_config/nvim/create_private_init.lua.literal.tmpl', 'file', error),
                ('dot_config/nvim/remove_init.lua', 'file', error),
                ('dot_config/nvim/exact_init.lua', 'dir', error),
                ('dot_config/nvim/symlink_init.lua', 'link', error),
                ('dot_config/nvim/remove_literal_.dragonarchy-init', 'file', error),
                ('dot_config/nvim/exact_dot_dragonarchy-init', 'dir', error),
                ('dot_dragonarchy-nvim-init.lua', 'file', error),
                ('dot_config/exact_nvim', 'dir', 'Unsafe source ancestor of runtime Neovim'),
                ('dot_config/external_nvim', 'dir', 'Unsafe source ancestor of runtime Neovim'),
                ('dot_config/symlink_nvim', 'file', 'Unsafe source ancestor of runtime Neovim'),
                ('dot_config/nvim', 'link', 'Unsafe source ancestor of runtime Neovim')):
            with self.subTest(rel=rel, kind=kind):
                path = self.source / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                if kind == 'dir':
                    path.mkdir()
                elif kind == 'link':
                    path.symlink_to('missing')
                else:
                    path.write_bytes(NVIM_PAYLOAD.read_bytes())
                self.run_guard(self.reconcile(), pattern)
                self.assertTrue(os.path.lexists(path))
                path.rmdir() if kind == 'dir' else path.unlink()
                if path.parent == self.source / 'dot_config/nvim':
                    path.parent.rmdir()
        self.run_guard(self.reconcile(), r'Neovim init\.lua input is missing')
        (self.source / NVIM_INIT.source).write_bytes(NVIM_PAYLOAD.read_bytes())
        self.run_guard(self.reconcile(), r'Neovim init\.lua input is not selected')

    def test_neovim_init_refuses_redirected_ancestor_and_unwitnessed_link(self):
        self.entries.update(plan(ROOT, [NVIM_MANIFEST], self.host, self.source)[0])
        target = self.home / NVIM_INIT.default
        target.parent.parent.mkdir()
        external = self.root / 'personal-nvim'
        external.mkdir()
        (external / target.name).write_bytes(b'-- personal\n')
        before = publication_snapshot(external)
        target.parent.symlink_to(external)
        generation = self.reconcile()
        self.run_guard(generation, r'Non-directory target ancestor of runtime Neovim')
        self.assertEqual(publication_snapshot(external), before)
        target.parent.unlink()
        target.parent.mkdir(mode=0o775)
        target.parent.chmod(0o775)
        self.run_guard(generation, r'Neovim init\.lua directory has unsafe ownership or permissions')
        target.parent.chmod(0o755)
        target.symlink_to('.dragonarchy-init/init.lua')
        self.run_guard(generation, r'Neovim init\.lua default already exists without an ownership receipt')
        target.unlink()
        state = self.home / NVIM_INIT.state
        state.mkdir(mode=0o700)
        self.run_guard(generation, r'Neovim init\.lua publisher state is unknown or interrupted')

    def test_neovim_module_publishes_once_and_updates_only_its_private_payload(self):
        self.entries.update(plan(ROOT, [NVIM_MANIFEST], self.host, self.source)[0])
        target = self.home / NVIM_PLUGINS.default
        state = self.home / NVIM_PLUGINS.state
        generation = self.reconcile('devtools-core')
        target.parent.mkdir(parents=True)
        neighbor = target.with_name('personal.lua')
        neighbor.write_bytes(b'return "personal"\n')
        alias = target.with_name('personal-link.lua')
        alias.symlink_to(neighbor.name)
        before = publication_snapshot(target.parent)
        self.run_guard(generation, publisher=True)
        self.assertEqual(target.readlink(), Path('.dragonarchy-dragon-plugins/dragon_plugins.lua'))
        self.assertTrue(os.path.samestat(target.lstat(), (state / 'link').lstat()))
        self.assertEqual(target.read_bytes(), NVIM_PLUGINS_PAYLOAD.read_bytes())
        published = publication_snapshot(target.parent)
        for path in (neighbor, alias):
            self.assertEqual(published[path], before[path])
        self.run_guard(self.reconcile())
        self.payload.write_bytes(b'return { fixture_update = true }\n')
        self.entries[NVIM_PLUGINS.source] = (self.payload, 'regular')
        init = publication_snapshot(self.home / NVIM_INIT.state)
        self.run_guard(self.reconcile(), publisher=True)
        updated = publication_snapshot(target.parent)
        for path in (target, state / 'link', neighbor, alias):
            self.assertEqual(updated[path], published[path])
        self.assertNotEqual(updated[state / 'receipt'], published[state / 'receipt'])
        self.assertEqual(target.read_bytes(), self.payload.read_bytes())
        self.assertEqual(publication_snapshot(self.home / NVIM_INIT.state), init)
        self.run_guard(self.reconcile(), publisher=True)
        self.assertEqual(publication_snapshot(target.parent), updated)

    def test_neovim_module_fences_remaining_bulk_mappings_and_unsafe_lua_ancestors(self):
        entry = self.entries.pop(NVIM_PLUGINS.source)
        self.entries[OLD_NVIM_PLUGINS] = entry
        error = r'Static source maps a runtime Neovim dragon_plugins\.lua path'
        self.run_guard(self.reconcile(), error)
        self.entries[NVIM_PLUGINS.source] = self.entries.pop(OLD_NVIM_PLUGINS)
        self.reconcile()
        self.assertFalse(os.path.lexists(self.source / OLD_NVIM_PLUGINS))
        for rel, kind, pattern in (
                (OLD_NVIM_PLUGINS, 'file', error),
                ('dot_config/nvim/lua/modify_dragon_plugins.lua.tmpl', 'file', error),
                ('dot_config/nvim/lua/remove_literal_.dragonarchy-dragon-plugins', 'file', error),
                ('dot_dragonarchy-nvim-dragon-plugins.lua', 'file', error),
                ('dot_config/nvim/exact_lua', 'dir', 'Unsafe source ancestor of runtime Neovim dragon_plugins'),
                ('dot_config/nvim/lua', 'link', 'Unsafe source ancestor of runtime Neovim dragon_plugins')):
            with self.subTest(rel=rel):
                path = self.source / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                if kind == 'dir':
                    path.mkdir()
                elif kind == 'link':
                    path.symlink_to('missing')
                else:
                    path.write_bytes(NVIM_PLUGINS_PAYLOAD.read_bytes())
                self.run_guard(self.reconcile(), pattern)
                path.rmdir() if kind == 'dir' else path.unlink()
                if path.parent.name == 'lua':
                    path.parent.rmdir()
        # A real selected source tree paired with a redirected home module directory.
        self.entries.update(plan(ROOT, [NVIM_MANIFEST], self.host, self.source)[0])
        target = self.home / NVIM_PLUGINS.default
        target.parent.parent.mkdir(parents=True)
        personal = self.root / 'personal-lua'
        personal.mkdir()
        (personal / target.name).write_bytes(b'return "personal"\n')
        target.parent.symlink_to(personal)
        before = publication_snapshot(personal)
        self.run_guard(self.reconcile(), 'Non-directory target ancestor of runtime Neovim dragon_plugins')
        self.assertEqual(publication_snapshot(personal), before)
        target.parent.unlink()
        self.entries.pop(NVIM_PLUGINS.source)
        self.run_guard(self.reconcile(), r'Neovim dragon_plugins\.lua input is missing')

    def test_kickstart_health_clean_repeat_and_verified_update(self):
        self.entries.update(plan(ROOT, [NVIM_MANIFEST], self.host, self.source)[0])
        target = self.home / NVIM_HEALTH.default
        state = self.home / NVIM_HEALTH.state
        target.parent.mkdir(parents=True)
        neighbor = target.with_name('personal.lua')
        neighbor.write_text('return "personal"\n')
        before = publication_snapshot(target.parent)
        generation = self.reconcile('devtools-core')
        self.assertFalse(os.path.lexists(self.source / OLD_NVIM_HEALTH))
        self.assertEqual((self.source / NVIM_HEALTH.source).read_bytes(), NVIM_HEALTH_PAYLOAD.read_bytes())

        def bulk(_argv, **_kwargs):
            self.assertEqual(publication_snapshot(target.parent), before)

        self.run_guard(generation, publisher=True, bulk=bulk)
        self.assertEqual(target.readlink(), Path('.dragonarchy-health/kickstart-health.lua'))
        self.assertTrue(os.path.samestat(target.lstat(), (state / 'link').lstat()))
        self.assertEqual(target.read_bytes(), NVIM_HEALTH_PAYLOAD.read_bytes())
        published = publication_snapshot(target.parent)
        self.assertEqual(published[neighbor], before[neighbor])
        self.run_guard(self.reconcile())
        other_states = [publication_snapshot(self.home / layout.state) for layout in (NVIM_INIT, NVIM_PLUGINS)]
        self.payload.write_bytes(b'return { check = function() end }\n')
        self.entries[NVIM_HEALTH.source] = (self.payload, 'regular')
        self.run_guard(self.reconcile(), publisher=True)
        updated = publication_snapshot(target.parent)
        for path in (target, state / 'link', neighbor):
            self.assertEqual(updated[path], published[path])
        self.assertNotEqual(updated[state / 'receipt'], published[state / 'receipt'])
        self.assertEqual(target.read_bytes(), self.payload.read_bytes())
        self.assertEqual([publication_snapshot(self.home / layout.state) for layout in (NVIM_INIT, NVIM_PLUGINS)],
                         other_states)
        self.run_guard(self.reconcile(), publisher=True)
        self.assertEqual(publication_snapshot(target.parent), updated)

    def test_kickstart_health_bulk_aliases_and_unsafe_kickstart_ancestors(self):
        entry = self.entries.pop(NVIM_HEALTH.source)
        self.entries[OLD_NVIM_HEALTH] = entry
        mapping = r'Static source maps a runtime Neovim Kickstart health\.lua path'
        ancestor = r'Unsafe source ancestor of runtime Neovim Kickstart health\.lua'
        self.run_guard(self.reconcile(), mapping)
        self.entries[NVIM_HEALTH.source] = self.entries.pop(OLD_NVIM_HEALTH)
        self.reconcile()
        self.assertFalse(os.path.lexists(self.source / OLD_NVIM_HEALTH))
        for rel, kind, error in (
                (OLD_NVIM_HEALTH, 'file', mapping),
                ('dot_config/nvim/lua/kickstart/modify_health.lua.literal.tmpl', 'file', mapping),
                ('dot_config/nvim/lua/kickstart/remove_literal_.dragonarchy-health', 'file', mapping),
                ('dot_dragonarchy-nvim-kickstart-health.lua', 'file', mapping),
                ('dot_config/nvim/lua/exact_kickstart', 'dir', ancestor),
                ('dot_config/nvim/lua/kickstart', 'link', ancestor)):
            with self.subTest(rel=rel):
                path = self.source / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                if kind == 'dir':
                    path.mkdir()
                elif kind == 'link':
                    path.symlink_to('missing')
                else:
                    path.write_bytes(NVIM_HEALTH_PAYLOAD.read_bytes())
                self.run_guard(self.reconcile(), error)
                path.rmdir() if kind == 'dir' else path.unlink()
                if path.parent.name == 'kickstart':
                    path.parent.rmdir()
        self.entries.update(plan(ROOT, [NVIM_MANIFEST], self.host, self.source)[0])
        target = self.home / NVIM_HEALTH.default
        target.parent.parent.mkdir(parents=True)
        personal = self.root / 'personal-kickstart'
        personal.mkdir()
        (personal / target.name).write_bytes(b'return "personal"\n')
        before = publication_snapshot(personal)
        target.parent.symlink_to(personal)
        generation = self.reconcile()
        self.run_guard(generation, r'Non-directory target ancestor of runtime Neovim Kickstart health\.lua')
        self.assertEqual(publication_snapshot(personal), before)
        target.parent.unlink()
        target.parent.mkdir()
        target.parent.chmod(0o775)
        self.run_guard(generation, r'Neovim Kickstart health\.lua directory has unsafe ownership or permissions')
        target.parent.chmod(0o755)
        self.entries.pop(NVIM_HEALTH.source)
        self.run_guard(self.reconcile(), r'Neovim Kickstart health\.lua input is missing')

    def test_neovim_snacks_publishes_and_updates_only_its_private_slot(self):
        self.entries.update(plan(ROOT, [NVIM_MANIFEST], self.host, self.source)[0])
        target = self.home / NVIM_SNACKS.default
        state = self.home / NVIM_SNACKS.state
        target.parent.mkdir(parents=True)
        sibling = target.with_name('init.lua')
        sibling.write_bytes(b'return "personal"\n')
        previous = (NVIM_INIT, NVIM_PLUGINS, NVIM_HEALTH)
        for layout, payload in CORE_INPUTS:
            if layout in previous:
                fastfetch_publish.Publisher(self.home, payload.read_bytes(), layout).publish()
        previous_states = [publication_snapshot(self.home / layout.state) for layout in previous]
        before = publication_snapshot(target.parent)
        generation = self.reconcile('devtools-core')
        self.assertFalse(os.path.lexists(self.source / OLD_NVIM_SNACKS))
        self.assertEqual((self.source / NVIM_SNACKS.source).read_bytes(), NVIM_SNACKS_PAYLOAD.read_bytes())

        def bulk(_argv, **_kwargs):
            self.assertEqual(publication_snapshot(target.parent), before)

        self.run_guard(generation, publisher=True, bulk=bulk)
        self.assertEqual(target.readlink(), Path('.dragonarchy-snacks/snacks.lua'))
        self.assertTrue(os.path.samestat(target.lstat(), (state / 'link').lstat()))
        self.assertEqual(target.read_bytes(), NVIM_SNACKS_PAYLOAD.read_bytes())
        published = publication_snapshot(target.parent)
        self.assertEqual(published[sibling], before[sibling])
        self.run_guard(self.reconcile())

        self.payload.write_bytes(b'return { "folke/snacks.nvim", priority = 999 }\n')
        self.entries[NVIM_SNACKS.source] = (self.payload, 'regular')
        self.run_guard(self.reconcile(), publisher=True)
        updated = publication_snapshot(target.parent)
        for path in (target, state / 'link', sibling):
            self.assertEqual(updated[path], published[path])
        self.assertNotEqual(updated[state / 'receipt'], published[state / 'receipt'])
        self.assertEqual(target.read_bytes(), self.payload.read_bytes())
        self.assertEqual([publication_snapshot(self.home / layout.state) for layout in previous],
                         previous_states)
        self.run_guard(self.reconcile())
        self.assertEqual(publication_snapshot(target.parent), updated)

    def test_neovim_snacks_fences_bulk_mappings_and_redirected_import_directory(self):
        entry = self.entries.pop(NVIM_SNACKS.source)
        self.entries[OLD_NVIM_SNACKS] = entry
        mapping = r'Static source maps a runtime Neovim Snacks snacks\.lua path'
        self.run_guard(self.reconcile(), mapping)
        self.entries[NVIM_SNACKS.source] = self.entries.pop(OLD_NVIM_SNACKS)
        self.reconcile()
        self.assertFalse(os.path.lexists(self.source / OLD_NVIM_SNACKS))
        for rel in (OLD_NVIM_SNACKS, 'dot_config/nvim/lua/custom/plugins/modify_snacks.lua.literal.tmpl',
                    'dot_config/nvim/lua/custom/plugins/remove_literal_.dragonarchy-snacks',
                    'dot_dragonarchy-nvim-snacks.lua'):
            with self.subTest(rel=rel):
                path = self.source / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(NVIM_SNACKS_PAYLOAD.read_bytes())
                self.run_guard(self.reconcile(), mapping)
                path.unlink()

        target = self.home / NVIM_SNACKS.default
        target.parent.parent.mkdir(parents=True)
        personal = self.root / 'personal-plugins'
        personal.mkdir()
        (personal / target.name).write_bytes(b'return "personal"\n')
        before = publication_snapshot(personal)
        target.parent.symlink_to(personal)
        self.run_guard(self.reconcile(), r'Non-directory target ancestor of runtime Neovim Snacks snacks\.lua')
        self.assertEqual(publication_snapshot(personal), before)

    def test_neovim_snacks_creation_does_not_clobber_a_racing_leaf(self):
        target = self.home / NVIM_SNACKS.default
        generation = self.reconcile()
        link = os.link
        occupied = {}

        def race(src, dst, **kwargs):
            if dst == target.name:
                target.write_bytes(b'return "personal"\n')
                occupied.update(publication_snapshot(target))
            return link(src, dst, **kwargs)

        with patch.object(fastfetch_publish.os, 'link', side_effect=race):
            self.run_guard(generation, 'default appeared during no-clobber publication',
                           publisher=True, bulk=lambda *a, **k: None)
        self.assertEqual(occupied, publication_snapshot(target))
        self.run_guard(generation, 'publisher state is unknown or interrupted')

    def assert_neovim_module_handoff(self, generation, argv, layout, payload, guard=guarded_apply):
        target = self.home / layout.default
        target.parent.mkdir(parents=True, exist_ok=True)
        neighbor = target.with_name('personal.lua')
        neighbor.write_bytes(b'return "personal"\n')
        for kind, data in (('equal', payload.read_bytes()),
                           ('different', b'return "mine"\n'), ('link', None)):
            with self.subTest(kind=kind):
                if data is None:
                    target.symlink_to(neighbor.name)
                else:
                    target.write_bytes(data)
                self.run_guard(generation, re.escape(layout.name) + ' default already exists without an ownership receipt',
                               argv=argv, guard=guard)
                target.unlink()

    def test_neovim_scaffold_prunes_the_matching_journal_owned_source(self):
        self.payload.write_bytes(b'return {}\n')
        self.entries[OLD_NVIM_CUSTOM_INIT] = (self.payload, 'regular')
        self.run_guard(self.reconcile(), r'Static source maps a runtime Neovim personal plugin init\.lua path')
        self.entries.pop(OLD_NVIM_CUSTOM_INIT)
        selected, excluded = plan(ROOT, [NVIM_MANIFEST], self.host, self.source)
        self.assertIn(OLD_NVIM_CUSTOM_INIT, excluded)
        self.assertNotIn(OLD_NVIM_CUSTOM_INIT, selected)
        self.entries.update(selected)
        self.run_guard(self.reconcile())
        self.assertFalse(os.path.lexists(self.source / OLD_NVIM_CUSTOM_INIT))
        self.assertFalse(os.path.lexists(self.home / NVIM_CUSTOM_INIT))

    def assert_neovim_personal_init_handoff(self, generation, argv, guard=guarded_apply):
        target = self.home / NVIM_CUSTOM_INIT
        personal = b'return { "fixture/personal-init" }\n'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(personal)
        path = self.source / OLD_NVIM_CUSTOM_INIT
        self.assertFalse(os.path.lexists(path))
        # The ordinary plan reaches only mocked dispatch, with no writer for
        # the personal file in bulk source or in the publisher list.
        self.run_guard(generation, argv=argv, guard=guard)
        self.assertEqual(target.read_bytes(), personal)

        path.parent.mkdir(parents=True, exist_ok=True)
        mapping = r'Static source maps a runtime Neovim personal plugin init\.lua path'
        ancestor = r'Unsafe source ancestor of runtime Neovim Snacks'
        scaffold = b'return {}\n'
        for stale, kind, existing, error in (
                (path, 'file', personal, mapping),
                (path, 'file', scaffold, mapping),
                (path.with_name('modify_literal_init.lua.literal.tmpl'), 'file', personal, mapping),
                (path.with_name('remove_init.lua'), 'file', personal, mapping),
                (path.parent.with_name('exact_plugins'), 'dir', personal, ancestor),
                (path.parent.with_name('remove_plugins'), 'dir', personal, ancestor),
                (path.parent.with_name('symlink_plugins'), 'link', personal, ancestor)):
            with self.subTest(stale=stale.name, equal=existing == scaffold):
                target.write_bytes(existing)
                if kind == 'dir':
                    stale.mkdir()
                elif kind == 'link':
                    stale.symlink_to('missing')
                else:
                    stale.write_bytes(scaffold)
                current = self.reconcile()
                handoff = [current if item == generation else item for item in argv]
                self.run_guard(current, error, argv=handoff, guard=guard)
                stale.rmdir() if kind == 'dir' else stale.unlink()

    def test_core_zshrc_clean_repeat_and_receipt_checked_update(self):
        self.entries.update(plan(ROOT, [ZSH_MANIFEST], self.host, self.source)[0])
        firedragon, _ = plan(ROOT, [ZSH_MANIFEST], 'firedragon', self.source)
        for overlay in ('hosts/firedragon.env.zsh', 'hosts/firedragon.zsh', 'functions/firedragon.zsh'):
            self.assertIn(f'dot_config/zsh/{overlay}', firedragon)
        target = self.home / ZSHRC.default
        state = self.home / ZSHRC.state
        generation = self.reconcile('session-zsh')
        self.assertFalse((self.source / 'dot_zshrc').exists())
        self.assertTrue((self.source / ZSHENV.source).is_file())
        self.assertFalse(os.path.lexists(self.source / 'dot_zshenv'))
        self.assertTrue((self.source / 'dot_config/zsh/profile.zsh').is_file())
        self.assertFalse(os.path.lexists(target))

        def before_publish(*args, **kwargs):
            self.assertFalse(os.path.lexists(target))
            self.assertFalse(state.exists())

        self.run_guard(generation, publisher=True, bulk=before_publish)
        self.assertEqual(target.readlink(), Path('.dragonarchy-zshrc/zshrc'))
        self.assertEqual(target.lstat().st_nlink, 2)
        self.assertTrue(os.path.samestat(target.lstat(), (state / 'link').lstat()))
        self.assertEqual(stat.S_IMODE(state.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
        self.assertEqual(target.read_bytes(), ZSH_PAYLOAD.read_bytes())
        result = subprocess.run(
            ['/usr/bin/zsh', '-dic', 'print -r -- "$ZSH_THEME"'],
            cwd=self.root, env={'HOME': str(self.home), 'ZDOTDIR': str(self.home),
                                'PATH': os.defpath, 'TMPDIR': str(self.root)},
            text=True, capture_output=True, check=True, timeout=5)
        self.assertEqual(result.stdout, 'powerlevel10k/powerlevel10k\n')
        before = publication_snapshot(state), fastfetch_publish.signature(target.lstat())
        self.run_guard(self.reconcile(), publisher=True)
        self.assertEqual((publication_snapshot(state), fastfetch_publish.signature(target.lstat())), before)

        next_data = ZSH_PAYLOAD.read_bytes() + b'\n# reviewed update\n'
        self.payload.write_bytes(next_data)
        self.entries[ZSHRC.source] = (self.payload, 'regular')
        self.run_guard(self.reconcile(), publisher=True)
        self.assertEqual(fastfetch_publish.signature(target.lstat()), before[1])
        self.assertEqual(target.read_bytes(), next_data)
        self.assertNotEqual(publication_snapshot(state)[state / 'receipt'], before[0][state / 'receipt'])

    def test_core_zshrc_refuses_stale_source_and_noncanonical_aliases(self):
        # Even a journal-owned old mapping is not eligible for bulk apply.
        self.entries['dot_zshrc'] = self.entries.pop(ZSHRC.source)
        self.run_guard(self.reconcile(), r'Static source maps a runtime Core \.zshrc path')
        self.entries[ZSHRC.source] = self.entries.pop('dot_zshrc')
        self.reconcile()
        self.assertFalse((self.source / 'dot_zshrc').exists())
        for rel, kind in (
                ('dot_zshrc', 'file'), ('literal_.zshrc', 'file'),
                ('create_private_dot_zshrc.literal.tmpl', 'file'),
                ('modify_dot_zshrc.tmpl', 'file'), ('symlink_dot_zshrc', 'link'),
                ('remove_dot_zshrc', 'file'), ('exact_dot_zshrc', 'dir'),
                ('dot_dragonarchy-zshrc.zsh', 'file'),
                ('remove_literal_.dragonarchy-zshrc', 'file'),
                ('exact_dot_dragonarchy-zshrc', 'dir'), ('literal_.', 'dir')):
            with self.subTest(rel=rel):
                path = self.source / rel
                if kind == 'dir':
                    path.mkdir()
                elif kind == 'link':
                    path.symlink_to('missing')
                else:
                    path.write_bytes(ZSH_PAYLOAD.read_bytes())
                error = (r'Unsafe source ancestor of runtime Fastfetch paths' if rel == 'literal_.'
                         else r'Static source maps a runtime Core \.zshrc path')
                self.run_guard(self.reconcile(), error)
                self.assertTrue(os.path.lexists(path))
                path.rmdir() if kind == 'dir' else path.unlink()
        self.assertFalse(os.path.lexists(self.home / ZSHRC.default))

    def test_core_zshrc_requires_journal_input_and_safe_home_root(self):
        self.entries.pop(ZSHRC.source)
        self.run_guard(self.reconcile(), 'input is missing from the reconciled generation')
        staged = self.source / ZSHRC.source
        staged.write_bytes(ZSH_PAYLOAD.read_bytes())
        self.run_guard(self.reconcile(), 'input is not selected by the reconciled generation')
        staged.unlink()
        self.entries[ZSHRC.source] = (ZSH_PAYLOAD, 'regular')
        generation = self.reconcile()
        self.home.chmod(0o775)
        self.run_guard(generation, 'directory has unsafe ownership or permissions')

    def test_core_zshrc_blocks_unknown_state_and_equal_replacement_receipt(self):
        target = self.home / ZSHRC.default
        state = self.home / ZSHRC.state
        state.mkdir(mode=0o700)
        generation = self.reconcile()
        self.run_guard(generation, 'publisher state is unknown or interrupted')
        state.rmdir()
        target.symlink_to('.dragonarchy-zshrc/zshrc')
        self.run_guard(generation, 'default already exists without an ownership receipt')
        target.unlink()
        self.run_guard(generation, publisher=True)

        receipt = state / 'receipt'
        # Keep the original inode alive elsewhere while observing the copy.
        original = receipt.rename(self.root / 'original')
        receipt.write_bytes(original.read_bytes())
        receipt.chmod(0o600)
        self.run_guard(generation, 'receipt does not match')

    def test_core_zshrc_refuses_interrupted_update(self):
        state = self.home / ZSHRC.state
        self.run_guard(self.reconcile(), publisher=True)
        self.payload.write_bytes(ZSH_PAYLOAD.read_bytes() + b'\n# interrupted update\n')
        self.entries[ZSHRC.source] = (self.payload, 'regular')
        generation = self.reconcile()
        replace = os.replace

        def interrupt(src, dst, **kwargs):
            if src == 'receipt.next':
                raise OSError('simulated interruption before receipt commit')
            return replace(src, dst, **kwargs)

        with patch.object(guarded_apply.os, 'replace', side_effect=interrupt):
            with self.assertRaisesRegex(OSError, 'simulated interruption'):
                self.run_guard(generation, publisher=True)
        self.assertTrue((state / 'receipt.next').exists())
        self.run_guard(generation, 'publisher state is unknown or interrupted')

    def test_core_zshrc_relative_link_preserves_zsh_startup_and_dot_source(self):
        data = b'print -r -- "file=${(%):-%x}" "cwd=$PWD"\n. ./relative.zsh\n'
        self.payload.write_bytes(data)
        self.entries[ZSHRC.source] = (self.payload, 'regular')
        (self.root / 'relative.zsh').write_text('print -r -- relative\n')
        self.run_guard(self.reconcile(), publisher=True)
        env = {'HOME': str(self.home), 'ZDOTDIR': str(self.home),
               'PATH': os.defpath, 'TMPDIR': str(self.root)}
        for flags, command in (('-dic', ':'), ('-dfc', '. "$HOME/.zshrc"')):
            with self.subTest(flags=flags):
                result = subprocess.run(['/usr/bin/zsh', flags, command], cwd=self.root, env=env,
                                        text=True, capture_output=True, check=True, timeout=5)
                self.assertEqual(result.stdout.splitlines(),
                                 [f'file={self.home / ".zshrc"} cwd={self.root}', 'relative'])

    def test_core_zshrc_kernel_creation_does_not_clobber_occupied_leaf(self):
        target = self.home / ZSHRC.default
        generation = self.reconcile()
        link = os.link

        def occupied(src, dst, **kwargs):
            if dst == target.name:
                target.write_bytes(b'# personal\n')
            return link(src, dst, **kwargs)

        with patch.object(fastfetch_publish.os, 'link', side_effect=occupied):
            self.run_guard(generation, 'default appeared during no-clobber publication',
                           publisher=True, bulk=lambda *a, **k: None)
        self.assertEqual(target.read_bytes(), b'# personal\n')
        self.run_guard(generation, 'publisher state is unknown or interrupted')

    def test_core_zshenv_clean_repeat_and_update_keep_other_receipts(self):
        self.select_static_apps(keymap=True, yazi_config=True)
        self.entries.update(plan(ROOT, [ZSH_MANIFEST], self.host, self.source)[0])
        target = self.home / ZSHENV.default
        state = self.home / ZSHENV.state
        generation = self.reconcile('session-zsh')

        def before_publish(*args, **kwargs):
            if args[0][0] == 'chezmoi':
                self.assertFalse(os.path.lexists(target))
                self.assertFalse(os.path.lexists(state))

        self.run_guard(generation, publisher=True, bulk=before_publish)
        self.assertEqual(target.readlink(), Path('.dragonarchy-zshenv/zshenv'))
        self.assertEqual(target.lstat().st_nlink, 2)
        self.assertTrue(os.path.samestat(target.lstat(), (state / 'link').lstat()))
        self.assertEqual(stat.S_IMODE(state.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
        data = ZSHENV_PAYLOAD.read_bytes()
        self.assertEqual(target.read_bytes(), data)

        env = {'HOME': str(self.home), 'ZDOTDIR': str(self.home),
               'PATH': '/usr/bin:/bin', 'TMPDIR': str(self.root)}
        cargo = self.home / '.cargo'
        cargo.mkdir()
        (cargo / 'env').write_text('export SYNTHETIC_CARGO=present\n')
        # .zshenv must run without -i. Also confirm it does not require a
        # wrapper or change where Zsh runs the command.
        result = subprocess.run(
            ['/usr/bin/zsh', '-dc', 'print -r -- "$PNPM_HOME" "$SYNTHETIC_CARGO" "$PWD"'],
            cwd=self.root, env=env, text=True, capture_output=True, check=True, timeout=5)
        self.assertEqual(result.stdout, f'{self.home}/.local/share/pnpm present {self.root}\n')
        self.assertEqual(result.stderr, '')

        def other_publications():
            return [(fastfetch_publish.signature((self.home / layout.default).lstat()),
                     publication_snapshot(self.home / layout.state))
                    for layout in (ZSHRC, fastfetch_publish.FASTFETCH, KEYMAP, YAZI_CONFIG)]

        others = other_publications()
        link = fastfetch_publish.signature(target.lstat())
        before = publication_snapshot(state)
        self.run_guard(self.reconcile(), publisher=True)
        self.assertEqual(publication_snapshot(state), before)
        self.payload.write_bytes(data + b'\n# reviewed env update\n')
        self.entries[ZSHENV.source] = (self.payload, 'regular')
        self.run_guard(self.reconcile(), publisher=True)
        self.assertEqual(fastfetch_publish.signature(target.lstat()), link)
        self.assertEqual(target.read_bytes(), self.payload.read_bytes())
        self.assertNotEqual(publication_snapshot(state)[state / 'receipt'], before[state / 'receipt'])
        self.assertEqual(other_publications(), others)

    def test_core_zshenv_fences_aliases_without_input_and_preserves_unowned_source(self):
        entry = self.entries.pop(ZSHENV.source)
        self.entries['dot_zshenv'] = entry
        error = r'Static source maps a runtime Core \.zshenv path'
        self.run_guard(self.reconcile(), error)
        self.entries[ZSHENV.source] = self.entries.pop('dot_zshenv')
        self.reconcile()
        self.assertFalse(os.path.lexists(self.source / 'dot_zshenv'))
        self.entries.pop(ZSHENV.source)
        for stack in ('none', 'hyprland'):
            self.selection.update(host_desktop_stack=stack, host_platform_family='debian',
                                  host_capabilities=[])
            for rel, kind in (
                    ('dot_zshenv', 'file'), ('literal_.zshenv', 'file'),
                    ('create_private_dot_zshenv.literal.tmpl', 'file'),
                    ('modify_dot_zshenv.tmpl', 'file'), ('symlink_dot_zshenv', 'link'),
                    ('remove_dot_zshenv', 'file'), ('exact_dot_zshenv', 'dir'),
                    ('dot_dragonarchy-zshenv.zsh', 'file'),
                    ('remove_literal_.dragonarchy-zshenv', 'file'),
                    ('exact_dot_dragonarchy-zshenv', 'dir')):
                with self.subTest(stack=stack, rel=rel):
                    path = self.source / rel
                    if kind == 'dir':
                        path.mkdir()
                    elif kind == 'link':
                        path.symlink_to('missing')
                    else:
                        path.write_bytes(ZSHENV_PAYLOAD.read_bytes())
                    generation = self.reconcile()
                    if kind == 'file':
                        self.assertEqual(path.read_bytes(), ZSHENV_PAYLOAD.read_bytes())
                    elif kind == 'link':
                        self.assertEqual(path.readlink(), Path('missing'))
                    else:
                        self.assertTrue(path.is_dir())
                    self.run_guard(generation, error)
                    path.rmdir() if kind == 'dir' else path.unlink()
        self.run_guard(self.reconcile(), r'Core \.zshenv input is missing')
        (self.source / ZSHENV.source).write_bytes(ZSHENV_PAYLOAD.read_bytes())
        self.run_guard(self.reconcile(), r'Core \.zshenv input is not selected')

    def test_core_zshenv_no_clobber_and_interrupted_creation(self):
        target = self.home / ZSHENV.default
        generation = self.reconcile()
        link = os.link

        def occupied(src, dst, **kwargs):
            if dst == target.name:
                target.symlink_to('personal-missing')
            return link(src, dst, **kwargs)

        with patch.object(fastfetch_publish.os, 'link', side_effect=occupied):
            self.run_guard(generation, r'Core \.zshenv default appeared during no-clobber publication',
                           publisher=True, bulk=lambda *a, **k: None)
        self.assertEqual(target.readlink(), Path('personal-missing'))
        self.run_guard(generation, r'Core \.zshenv publisher state is unknown or interrupted')

    def test_core_zshenv_equal_replacement_receipt_refused(self):
        state = self.home / ZSHENV.state
        generation = self.reconcile()
        self.run_guard(generation, publisher=True)
        receipt = state / 'receipt'
        original = receipt.rename(self.root / 'original-zshenv-receipt')
        receipt.write_bytes(original.read_bytes())
        receipt.chmod(0o600)
        self.run_guard(generation, r'Core \.zshenv receipt does not match')

    def test_core_zshenv_interrupted_update_refused(self):
        state = self.home / ZSHENV.state
        self.run_guard(self.reconcile(), publisher=True)
        self.payload.write_bytes(ZSHENV_PAYLOAD.read_bytes() + b'\n# interrupted env update\n')
        self.entries[ZSHENV.source] = (self.payload, 'regular')
        generation = self.reconcile()
        replace = os.replace

        def interrupt(src, dst, *, src_dir_fd, dst_dir_fd):
            if src == 'receipt.next' and os.path.samestat(os.fstat(src_dir_fd), state.stat()):
                raise OSError('simulated interruption before env receipt commit')
            return replace(src, dst, src_dir_fd=src_dir_fd, dst_dir_fd=dst_dir_fd)

        with patch.object(fastfetch_publish.os, 'replace', side_effect=interrupt):
            with self.assertRaisesRegex(OSError, 'simulated interruption'):
                self.run_guard(generation, publisher=True)
        self.assertTrue((state / 'receipt.next').exists())
        self.run_guard(generation, r'Core \.zshenv publisher state is unknown or interrupted')

    def test_selected_yazi_slots_refuse_symlink_and_directory_leaves_before_apply(self):
        self.select_static_apps(keymap=True, yazi_config=True)
        generation = self.reconcile('app-yazi')
        config = self.source.parents[2] / '.config'
        for leaf, kind, error in (('yazi.toml', 'dangling', 'Yazi config default already exists without an ownership receipt'),
                                  ('keymap.toml', 'directory',
                                   'Yazi keymap default already exists without an ownership receipt')):
            with self.subTest(leaf=leaf, kind=kind):
                target = config / 'yazi' / leaf
                target.parent.mkdir(parents=True, exist_ok=True)
                personal = self.root / leaf
                if kind == 'directory':
                    target.mkdir()
                    personal = target / 'personal'
                    personal.write_bytes(b'personal directory data\n')
                else:
                    target.symlink_to(personal)
                before = target.lstat()
                previous = (personal.stat().st_ino, personal.read_bytes()) if personal.exists() else None
                self.run_guard(generation, error)
                self.assertEqual(target.lstat(), before)
                if target.is_symlink():
                    self.assertEqual(target.readlink(), personal)
                now = (personal.stat().st_ino, personal.read_bytes()) if personal.exists() else None
                self.assertEqual(now, previous)
                # Keep the other cases independent; only synthetic targets are cleaned up.
                if kind == 'directory':
                    personal.unlink()
                    target.rmdir()
                else:
                    target.unlink()
        self.verify(generation)

    def test_yazi_config_publication_keeps_keymap_receipt_and_refuses_interrupted_update(self):
        self.select_static_apps(keymap=True, yazi_config=True)
        del self.entries[FASTFETCH_INPUT]
        config_input = self.entries.pop(YAZI_CONFIG.source)
        home = self.source.parents[2]
        target = home / YAZI_CONFIG.default
        state = home / YAZI_CONFIG.state
        keymap = home / KEYMAP.default
        keymap_state = home / KEYMAP.state
        note = self.root / 'note'
        target.parent.mkdir(parents=True)
        target.with_name('personal-note').symlink_to(note)
        self.run_guard(self.reconcile('app-yazi'), publisher=True)
        keymap_before = publication_snapshot(keymap_state)
        keymap_link = fastfetch_publish.signature(keymap.lstat())
        self.entries[YAZI_CONFIG.source] = config_input
        generation = self.reconcile('app-yazi')

        # Another published slot cannot authorize this name.
        target.symlink_to(keymap.readlink())
        before = publication_snapshot(target.parent)
        self.run_guard(generation, 'Yazi config default already exists without an ownership receipt', publisher=True)
        self.assertEqual(publication_snapshot(target.parent), before)
        target.unlink()
        self.run_guard(generation, publisher=True)
        self.assertEqual(target.readlink(), Path('.dragonarchy-config/yazi.toml'))
        link = fastfetch_publish.signature(target.lstat())
        self.assertEqual(link, fastfetch_publish.signature((state / 'link').lstat()))
        self.assertEqual(target.read_bytes(), YAZI_CONFIG_PAYLOAD.read_bytes())
        before = publication_snapshot(target.parent)
        self.run_guard(generation, publisher=True)
        self.assertEqual(publication_snapshot(target.parent), before)

        updated = self.root / 'updated-config'
        updated.write_bytes(YAZI_CONFIG_PAYLOAD.read_bytes() + b'\n# updated\n')
        self.entries[YAZI_CONFIG.source] = (updated, 'regular')
        self.run_guard(self.reconcile('app-yazi'), publisher=True)
        self.assertEqual(fastfetch_publish.signature(target.lstat()), link)
        self.assertEqual(target.read_bytes(), updated.read_bytes())
        before = publication_snapshot(target.parent)
        config_input = self.entries.pop(YAZI_CONFIG.source)
        self.run_guard(self.reconcile(), publisher=True)
        self.assertEqual(publication_snapshot(target.parent), before)
        self.entries[YAZI_CONFIG.source] = config_input

        updated.write_bytes(YAZI_CONFIG_PAYLOAD.read_bytes() + b'\n# interrupted\n')
        generation = self.reconcile('app-yazi')
        write = fastfetch_publish.write_new

        def interrupt(parent, name, data):
            if name == 'receipt.next':
                raise ValueError('fixture interruption before config receipt')
            return write(parent, name, data)

        with patch.object(fastfetch_publish, 'write_new', side_effect=interrupt):
            self.run_guard(generation, 'fixture interruption before config receipt', publisher=True,
                           bulk=lambda *a, **k: None)
        before = publication_snapshot(target.parent)
        self.run_guard(generation, 'Yazi config receipt does not match', publisher=True)
        self.assertEqual(publication_snapshot(target.parent), before)
        self.assertEqual(fastfetch_publish.signature(target.lstat()), link)
        self.assertEqual(target.read_bytes(), updated.read_bytes())
        self.assertEqual(publication_snapshot(keymap_state), keymap_before)
        self.assertEqual(fastfetch_publish.signature(keymap.lstat()), keymap_link)

        del self.entries[KEYMAP.source], self.entries[YAZI_CONFIG.source]
        self.run_guard(self.reconcile(), publisher=True)
        self.assertEqual(publication_snapshot(target.parent), before)

    def test_yazi_keymap_publishes_updates_and_refuses_interrupted_updates(self):
        self.select_static_apps(keymap=True)
        del self.entries[FASTFETCH_INPUT]
        home = self.source.parents[2]
        target = home / KEYMAP.default
        state = home / KEYMAP.state
        target.parent.mkdir(parents=True)
        sibling = target.with_name('yazi.toml')
        sibling.write_bytes(b'personal config\n')
        note = target.with_name('personal-note')
        note.symlink_to('elsewhere')
        neighbors = {p: p.lstat() for p in (sibling, note)}
        generation = self.reconcile('app-yazi')
        self.run_guard(generation, publisher=True)
        self.assertEqual(target.readlink(), Path('.dragonarchy/keymap.toml'))
        link = fastfetch_publish.signature(target.lstat())
        self.assertEqual(link, fastfetch_publish.signature((state / 'link').lstat()))
        self.assertEqual(tomllib.loads(target.read_text()), tomllib.loads(YAZI_PAYLOAD.read_text()))
        before = publication_snapshot(target.parent)
        self.run_guard(generation, publisher=True)
        self.assertEqual(publication_snapshot(target.parent), before)  # Includes the committed receipt.

        updated = self.root / 'updated-keymap'
        updated.write_bytes(YAZI_PAYLOAD.read_bytes() + b'\n# updated\n')
        self.entries[KEYMAP.source] = (updated, 'regular')
        self.run_guard(self.reconcile('app-yazi'), publisher=True)
        self.assertEqual(fastfetch_publish.signature(target.lstat()), link)
        self.assertTrue(target.read_bytes().endswith(b'# updated\n'))

        updated.write_bytes(YAZI_PAYLOAD.read_bytes() + b'\n# interrupted\n')
        generation = self.reconcile('app-yazi')
        write = fastfetch_publish.write_new

        def interrupt(parent, name, data):
            if name == 'receipt.next':
                raise ValueError('fixture interruption before keymap receipt')
            return write(parent, name, data)

        with patch.object(fastfetch_publish, 'write_new', side_effect=interrupt):
            self.run_guard(generation, 'fixture interruption before keymap receipt', publisher=True,
                           bulk=lambda *a, **k: None)
        before = publication_snapshot(target.parent)
        self.run_guard(generation, 'Yazi keymap receipt does not match', publisher=True)
        self.assertEqual(publication_snapshot(target.parent), before)
        self.assertEqual(fastfetch_publish.signature(target.lstat()), link)
        self.assertTrue(target.read_bytes().endswith(b'# interrupted\n'))
        self.assertEqual({p: p.lstat() for p in neighbors}, neighbors)
        self.assertEqual(sibling.read_bytes(), b'personal config\n')

    def test_yazi_fences_bulk_keymap_and_state_without_owning_neighbors(self):
        self.select_static_apps(keymap=True)
        del self.entries[FASTFETCH_INPUT]
        old_dir = 'dot_config/yazi'
        self.entries[old_dir] = (YAZI_PAYLOAD.parent, 'directory')
        for rel in ('dot_config/yazi/keymap.toml', 'dot_config/yazi/remove_keymap.toml',
                    'dot_config/yazi/symlink_keymap.toml.tmpl', 'dot_config/yazi/remove_dot_dragonarchy'):
            with self.subTest(rel=rel):
                self.entries[rel] = (self.payload, 'regular')
                self.run_guard(self.reconcile('app-yazi'), 'Static source maps a runtime Yazi keymap path')
                del self.entries[rel]
        self.reconcile('app-yazi')
        self.assertFalse((self.source / 'dot_config/yazi/keymap.toml').exists())
        del self.entries[KEYMAP.source], self.entries[old_dir]
        target = self.source.parents[2] / KEYMAP.default
        target.parent.mkdir(parents=True)
        target.write_bytes(YAZI_PAYLOAD.read_bytes())
        neighbor = self.source / 'dot_personal-note'
        neighbor.write_text('unowned sibling\n')
        generation = self.reconcile()
        self.run_guard(generation)
        self.assertEqual(neighbor.read_text(), 'unowned sibling\n')
        for layout, payload in ((KEYMAP, YAZI_PAYLOAD), (YAZI_CONFIG, YAZI_CONFIG_PAYLOAD)):
            staged = self.source / layout.source
            staged.write_bytes(payload.read_bytes())
            self.run_guard(self.reconcile(), f'{layout.name} input is not selected')
            staged.unlink()

    def test_yazi_config_old_mapping_is_pruned_only_if_journal_owned(self):
        self.select_static_apps(keymap=True, yazi_config=True)
        config_input = self.entries.pop(YAZI_CONFIG.source)
        old_dir = str(Path(OLD_YAZI_CONFIG).parent)
        self.entries.update({old_dir: (YAZI_CONFIG_PAYLOAD.parent, 'directory'),
                             OLD_YAZI_CONFIG: config_input})
        old_generation = self.reconcile('app-yazi')
        target = self.source.parents[2] / YAZI_CONFIG.default
        target.parent.mkdir(parents=True)
        target.write_bytes(YAZI_CONFIG_PAYLOAD.read_bytes())
        previous = publication_snapshot(target.parent)
        error = 'Static source maps a runtime Yazi config path'
        self.run_guard(old_generation, error)

        del self.entries[old_dir], self.entries[OLD_YAZI_CONFIG]
        self.entries[YAZI_CONFIG.source] = config_input
        generation = self.reconcile('app-yazi')
        self.assertFalse((self.source / old_dir).exists())
        self.run_guard(generation, 'Yazi config default already exists without an ownership receipt')

        # Unowned source, including the withdrawn leaf with identical bytes,
        # survives reconciliation and cannot map the leaf on a headless plan.
        del self.entries[FASTFETCH_INPUT], self.entries[KEYMAP.source], self.entries[YAZI_CONFIG.source]
        self.selection = {'host_desktop_stack': 'none'}
        self.host = 'microdragon'
        stale = self.source / OLD_YAZI_CONFIG
        stale.parent.mkdir()
        stale.write_bytes(YAZI_CONFIG_PAYLOAD.read_bytes())
        neighbor = stale.with_name('personal-note')
        neighbor.symlink_to('missing')
        self.run_guard(self.reconcile(), error)
        self.assertEqual(stale.read_bytes(), YAZI_CONFIG_PAYLOAD.read_bytes())
        self.assertEqual(neighbor.readlink(), Path('missing'))
        self.assertEqual(publication_snapshot(target.parent), previous)

    def test_yazi_config_fences_retained_mapping_actions_and_ancestors_without_selection(self):
        home = self.source.parents[2]
        self.reconcile()
        for rel, directory, error in (
                ('dot_config/yazi/modify_yazi.toml.literal.tmpl', False, 'Static source maps a runtime Yazi config'),
                ('dot_config/yazi/remove_dot_dragonarchy-config', False, 'Static source maps a runtime Yazi config'),
                ('dot_config/exact_yazi', True, 'Unsafe source ancestor of runtime Yazi'),
                ('dot_config/symlink_yazi', False, 'Unsafe source ancestor of runtime Yazi'),
        ):
            with self.subTest(rel=rel):
                path = self.source / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                if directory:
                    path.mkdir()
                else:
                    path.write_text('unowned\n')
                self.run_guard(self.reconcile(), error)
                if directory:
                    path.rmdir()
                else:
                    path.unlink()

        mapped = self.source / 'dot_config/yazi'
        destination = (home / YAZI_CONFIG.default).parent
        destination.parent.mkdir()
        destination.symlink_to('not-a-directory')
        self.assertTrue(mapped.is_dir())
        self.run_guard(self.reconcile(), 'Non-directory target ancestor of runtime Yazi')

    def test_selected_yazi_config_rejects_unsafe_empty_parent_before_bulk(self):
        self.select_static_apps(yazi_config=True)
        target = self.source.parents[2] / YAZI_CONFIG.default
        target.parent.mkdir(parents=True)
        target.parent.chmod(0o775)
        self.run_guard(self.reconcile('app-yazi'), 'Yazi config directory has unsafe ownership or permissions')

    def test_fastfetch_unknown_default_is_preserved_but_blocks_selected_apply(self):
        target = self.source.parents[2] / guarded_apply.FASTFETCH_DEFAULT
        target.parent.mkdir(parents=True)
        target.symlink_to('personal')
        before = target.lstat()
        self.run_guard(self.reconcile())
        self.select_static_apps()
        generation = self.reconcile('app-fastfetch')
        self.run_guard(generation, 'default already exists without an ownership receipt')
        self.assertEqual(target.lstat(), before)
        self.assertEqual(target.readlink(), Path('personal'))
        target.unlink()
        target.write_bytes(FASTFETCH_PAYLOAD.read_bytes())
        self.run_guard(generation, 'default already exists without an ownership receipt')

    def test_fastfetch_owned_old_mapping_retires_but_unowned_source_blocks(self):
        self.select_static_apps()
        new_input = self.entries.pop(FASTFETCH_INPUT)
        old_dir = str(Path(OLD_FASTFETCH).parent)
        self.entries.update({old_dir: (FASTFETCH_PAYLOAD.parent, 'directory'),
                             OLD_FASTFETCH: (FASTFETCH_PAYLOAD, 'regular')})
        old_generation = self.reconcile('app-fastfetch')
        target = self.source.parents[2] / guarded_apply.FASTFETCH_DEFAULT
        target.parent.mkdir(parents=True)
        target.write_bytes(b'personal config\n')
        previous = sync_engine.source_tree(target.parent)
        error = 'Static source maps a runtime Fastfetch path'
        self.run_guard(old_generation, error)  # Journal ownership cannot bypass the fence.
        del self.entries[old_dir], self.entries[OLD_FASTFETCH]
        self.entries[FASTFETCH_INPUT] = new_input
        generation = self.reconcile('app-fastfetch')
        self.assertFalse((self.source / old_dir).exists())
        self.tx.read()
        self.assertIn(FASTFETCH_INPUT, self.tx.old)
        self.assertNotIn(OLD_FASTFETCH, self.tx.old)
        self.assertEqual((self.source / FASTFETCH_INPUT).read_bytes(), FASTFETCH_PAYLOAD.read_bytes())
        self.run_guard(generation, 'default already exists without an ownership receipt')

        stale = self.source / OLD_FASTFETCH
        stale.parent.mkdir()
        stale.write_bytes(FASTFETCH_PAYLOAD.read_bytes())
        neighbor = stale.with_name('personal-note')
        neighbor.symlink_to('missing')
        generation = self.reconcile('app-fastfetch')
        self.tx.read()
        self.assertNotIn(OLD_FASTFETCH, self.tx.old)
        self.assertEqual(stale.read_bytes(), FASTFETCH_PAYLOAD.read_bytes())
        self.assertEqual(neighbor.readlink(), Path('missing'))
        self.run_guard(generation, error)
        self.assertEqual(sync_engine.source_tree(target.parent), previous)

    def test_fastfetch_creates_once_updates_private_input_and_preserves_it_if_deselected(self):
        self.select_static_apps()
        home = self.source.parents[2]
        target = home / guarded_apply.FASTFETCH_DEFAULT
        state = home / fastfetch_publish.STATE
        generation = self.reconcile('app-fastfetch')
        self.run_guard(generation, publisher=True)
        self.assertEqual(os.readlink(target), '.dragonarchy/fastfetch.jsonc')
        link = fastfetch_publish.signature(target.lstat())
        self.assertEqual(link, fastfetch_publish.signature((state / 'link').lstat()))
        self.assertEqual(target.read_bytes(), FASTFETCH_PAYLOAD.read_bytes())
        receipt = (state / 'receipt').stat()
        self.run_guard(generation, publisher=True)
        self.assertEqual((state / 'receipt').stat(), receipt)
        self.entries[FASTFETCH_INPUT] = (self.payload, 'regular')

        def bulk(argv, **_kwargs):
            if argv[0] == 'chezmoi':
                self.assertEqual(target.read_bytes(), FASTFETCH_PAYLOAD.read_bytes())

        self.run_guard(self.reconcile('app-fastfetch'), publisher=True, bulk=bulk)
        self.assertEqual(fastfetch_publish.signature(target.lstat()), link)
        self.assertEqual(target.read_bytes(), b'managed\n')
        del self.entries[FASTFETCH_INPUT]
        self.run_guard(self.reconcile(), publisher=True)
        self.assertEqual(fastfetch_publish.signature(target.lstat()), link)
        self.assertEqual(target.read_bytes(), b'managed\n')

    def test_fastfetch_no_clobber_after_an_occupied_default_races_initial_publish(self):
        self.select_static_apps()
        home = self.source.parents[2]
        target = home / guarded_apply.FASTFETCH_DEFAULT
        state = home / fastfetch_publish.STATE
        generation = self.reconcile('app-fastfetch')
        link = os.link

        def occupied(src, dst, **kwargs):
            # No user setup or child runs: insert an unrelated dangling link at
            # the exact publication boundary on the disposable fixture home.
            if dst == target.name:
                target.symlink_to('personal')
            return link(src, dst, **kwargs)

        with patch.object(fastfetch_publish.os, 'link', side_effect=occupied):
            self.run_guard(generation, 'default appeared during no-clobber publication',
                           publisher=True, bulk=lambda *a, **k: None)
        self.assertEqual(os.readlink(target), 'personal')
        self.assertFalse((state / 'receipt').exists())
        self.run_guard(generation, 'publisher state is unknown or interrupted', publisher=True)

    def test_fastfetch_refuses_equal_replacement_and_incomplete_update_before_bulk(self):
        self.select_static_apps()
        home = self.source.parents[2]
        target = home / guarded_apply.FASTFETCH_DEFAULT
        state = home / fastfetch_publish.STATE
        self.run_guard(self.reconcile('app-fastfetch'), publisher=True)
        self.entries[FASTFETCH_INPUT] = (self.payload, 'regular')
        generation = self.reconcile('app-fastfetch')
        receipt = state / 'receipt'
        write = fastfetch_publish.write_new

        def interrupt(parent, name, data):
            if name == 'receipt.next':
                raise ValueError('fixture interruption before receipt')
            return write(parent, name, data)

        with patch.object(fastfetch_publish, 'write_new', side_effect=interrupt):
            self.run_guard(generation, 'fixture interruption before receipt', publisher=True,
                           bulk=lambda *a, **k: None)
        self.assertEqual(target.read_bytes(), b'managed\n')
        old_receipt = receipt.read_bytes()
        self.run_guard(generation, 'receipt does not match', publisher=True)
        self.assertEqual(receipt.read_bytes(), old_receipt)
        target.rename(target.with_name('original'))
        target.symlink_to('.dragonarchy/fastfetch.jsonc')
        self.assertEqual(target.read_bytes(), b'managed\n')
        self.run_guard(generation, 'default is missing or differs', publisher=True)

    def test_fastfetch_refuses_unowned_input_and_equal_receipt_copy(self):
        source_input = self.source / FASTFETCH_INPUT
        self.reconcile()
        source_input.write_bytes(FASTFETCH_PAYLOAD.read_bytes())
        self.run_guard(self.reconcile(), 'input is not selected by the reconciled generation')
        source_input.unlink()

        self.select_static_apps()
        generation = self.reconcile('app-fastfetch')
        self.run_guard(generation, publisher=True)
        home = self.source.parents[2]
        receipt = home / fastfetch_publish.STATE / 'receipt'
        moved = self.root / 'original-receipt'
        receipt.rename(moved)
        receipt.write_bytes(moved.read_bytes())
        receipt.chmod(0o600)
        self.run_guard(generation, 'receipt does not match', publisher=True)
        self.assertEqual(receipt.read_bytes(), moved.read_bytes())

    def test_disabled_app_does_not_authorize_unowned_source_or_touch_existing_target(self):
        self.reconcile()
        home = self.source.parents[2]
        existing = home / '.config/opencode/opencode.json'
        existing.parent.mkdir(parents=True)
        existing.write_text('personal target\n')
        self.run_guard(self.reconcile())
        for rel in ('dot_config/opencode/opencode.json', 'dot_config/exact_opencode',
                    'dot_config/zed/settings.json.tmpl',
                    'dot_config/nvim/lua/custom/plugins/opencode.lua'):
            with self.subTest(rel=rel):
                stale = self.source / rel
                stale.parent.mkdir(parents=True, exist_ok=True)
                stale.write_text('unowned source\n')
                generation = self.reconcile()
                journal = self.tx.state.read_bytes()
                self.run_guard(generation, 'Unowned or alternate optional-app source mapping')
                self.assertEqual(stale.read_text(), 'unowned source\n')
                self.assertEqual(existing.read_text(), 'personal target\n')
                self.assertEqual(self.tx.state.read_bytes(), journal)
                stale.unlink()
                while stale.parent != self.source / 'dot_config' and not any(stale.parent.iterdir()):
                    stale = stale.parent
                    stale.rmdir()

    def test_existing_external_preference_conflict_is_no_apply(self):
        self.entries['dot_config/opencode/opencode.json'] = (self.payload, 'regular')
        self.entries[guarded_apply.ACTIVATION] = (ROOT / 'infra/chezmoi/app-state/opencode-enabled', 'regular')
        generation = self.reconcile()
        existing = self.source.parents[2] / '.config/opencode/opencode.json'
        existing.parent.mkdir(parents=True)
        existing.write_text('personal target\n')
        existing.chmod(0o644)
        self.run_guard(generation, 'Existing optional target differs from selected content')
        self.assertEqual(existing.read_text(), 'personal target\n')
        existing.write_bytes(self.payload.read_bytes())
        existing.chmod(0o644)
        self.run_guard(generation)

    def select_opencode_v2(self):
        self.host = 'dev-vm'
        self.selection = {'host_desktop_stack': 'none', 'host_platform_family': 'debian', 'host_role': 'server',
                          'host_config_opt_ins': ['opencode-v2']}
        manifest = ROOT / 'infra/chezmoi/manifests/app-opencode-v2.manifest'
        entries, _ = plan(ROOT, [manifest], self.host, self.source)
        self.entries.update(entries)

    def test_opencode_v2_publishes_once_and_updates_only_verified_private_config(self):
        self.select_opencode_v2()
        target = self.home / OPENCODE_V2.default
        slot = self.home / OPENCODE_V2.state
        generation = self.reconcile('app-opencode-v2')
        before = (self.source / OPENCODE_V2.source).read_bytes()

        def bulk(_argv, **_kwargs):
            self.assertFalse(os.path.lexists(target))

        self.run_guard(generation, publisher=True, bulk=bulk)
        self.assertEqual(target.readlink(), Path('.dragonarchy-opencode-v2/opencode.json'))
        self.assertEqual(target.read_bytes(), before)
        self.assertTrue(os.path.samestat(target.lstat(), (slot / 'link').lstat()))
        link = fastfetch_publish.signature(target.lstat())
        receipt = (slot / 'receipt').stat()

        self.run_guard(self.reconcile('app-opencode-v2'), publisher=True)
        self.assertEqual((slot / 'receipt').stat(), receipt)
        update = self.root / 'updated-opencode.json'
        update.write_bytes(before + b'\n')
        self.entries[OPENCODE_V2.source] = (update, 'regular')
        generation = self.reconcile('app-opencode-v2')
        self.run_guard(generation, publisher=True)
        self.assertEqual(fastfetch_publish.signature(target.lstat()), link)
        self.assertEqual(target.read_bytes(), update.read_bytes())

        replacement = target.readlink()
        target.rename(target.with_name('parked'))
        target.symlink_to(replacement)
        self.run_guard(generation, 'default is missing or differs from the published link')

    def test_opencode_v2_preserves_existing_configs_and_helpers_before_bulk(self):
        self.select_opencode_v2()
        generation = self.reconcile('app-opencode-v2')
        server = self.home / OPENCODE_V2.default
        server.parent.mkdir(parents=True)
        payload = (self.source / OPENCODE_V2.source).read_bytes()
        for target, error in ((server, 'default already exists without an ownership receipt'),
                              (server.with_suffix('.jsonc'), 'conflicts with .*opencode.jsonc')):
            with self.subTest(target=target):
                target.write_bytes(payload)
                self.run_guard(generation, error)
                target.unlink()
                target.symlink_to('missing')
                self.run_guard(generation, error)
                target.unlink()
        helper = self.home / '.opencode/bin/oc2-worker'
        helper.parent.mkdir(parents=True)
        helper.write_text('personal helper\n')
        helper.chmod(0o755)
        self.run_guard(generation, 'Existing optional target differs from selected content: .*oc2-worker')
        self.assertFalse((self.home / OPENCODE_V2.state).exists())

    def test_opencode_v2_refuses_alternate_source_mappings_before_bulk(self):
        self.select_opencode_v2()
        self.reconcile('app-opencode-v2')
        for rel, error in (
                ('dot_config/opencode/modify_opencode.jsonc.literal', 'Unowned or alternate optional-app source mapping'),
                ('dot_dragonarchy-opencode-v2.json', 'Static source maps a runtime OpenCode V2 config path'),
                ('dot_config/dragon/activation/modify_opencode.literal', 'Static source maps a runtime OpenCode V2 config path'),
                ('dot_opencode/bin/modify_oc2-mcp.literal', 'Static source maps a runtime OpenCode V2 config path')):
            with self.subTest(rel=rel):
                alias = self.source / rel
                alias.write_text('alternate mapping\n')
                self.run_guard(self.reconcile('app-opencode-v2'), error)
                alias.unlink()
        del self.entries[OPENCODE_V2.source]
        self.run_guard(self.reconcile('app-opencode-v2'), 'activation record and published input selection disagree')

    def test_inventory_activation_can_change_without_adopting_other_home_contents(self):
        generation = self.reconcile()
        marker = self.source.parents[2] / '.config/dragon/activation/opencode'
        marker.parent.mkdir(parents=True)
        marker.write_text('dragonarchy-opencode-enabled-v1\n')
        marker.chmod(0o644)
        self.run_guard(generation)
        os.umask(0o002)
        marker.chmod(0o664)
        self.run_guard(generation, 'Existing optional target has different mode')
        marker.chmod(0o644)
        self.run_guard(generation)
        os.umask(0o077)
        self.run_guard(generation, 'Existing optional target has different mode')
        marker.chmod(0o600)
        self.run_guard(generation)
        marker.write_text('personal\n')
        self.run_guard(generation, 'Existing optional target differs from selected content')
        self.assertEqual(marker.read_text(), 'personal\n')

    def test_private_checkout_activation_still_resolves_to_the_same_target(self):
        checkout_marker, kind = self.entries.pop(guarded_apply.ACTIVATION)
        private = self.root / 'private-marker'
        private.write_bytes(checkout_marker.read_bytes())
        private.chmod(0o600)
        self.entries['dot_config/dragon/activation/private_opencode'] = (private, kind)
        self.run_guard(self.reconcile())

    def test_apply_refuses_lock_init_intent_even_if_dangling(self):
        generation = self.reconcile()
        intent = sync_engine.lock_intent_path(self.source)
        intent.symlink_to('absent')
        with self.assertRaisesRegex(ValueError, 'Unexpected source lock intent'):
            self.verify(generation)
        self.assertEqual(intent.readlink(), Path('absent'))

    def test_apply_refuses_nonempty_wide_mode_and_hardlinked_locks(self):
        generation = self.reconcile()
        lock = self.tx.lock
        lock.write_bytes(b'opaque')
        with self.assertRaisesRegex(ValueError, 'owned empty single-link 0600'):
            self.verify(generation)
        self.assertEqual(lock.read_bytes(), b'opaque')
        lock.write_bytes(b'')
        lock.chmod(0o644)
        with self.assertRaisesRegex(ValueError, 'owned empty single-link 0600'):
            self.verify(generation)
        self.assertEqual(stat.S_IMODE(lock.stat().st_mode), 0o644)
        lock.chmod(0o600)
        alias = self.root / 'lock-alias'
        os.link(lock, alias)
        with self.assertRaisesRegex(ValueError, 'owned empty single-link 0600'):
            self.verify(generation)
        self.assertTrue(alias.samefile(lock))

    def test_all_four_host_selections_and_guard_flag_mismatch(self):
        for host, stack, platform, capabilities, manifest in (
                ('firedragon', 'hyprland', 'arch', ['battery'], 'session-polkit-arch'),
                ('ubuntu-mobile-dev', 'hyprland', 'debian', [], 'session-polkit-debian'),
                ('microdragon', 'none', 'debian', [], 'devtools-core')):
            with self.subTest(host=host):
                self.host = host
                self.selection = dict(host_desktop_stack=stack, host_platform_family=platform,
                                      host_capabilities=capabilities)
                generation = self.reconcile(manifest)
                self.verify(generation)
                with self.assertRaisesRegex(ValueError, 'generation changed'):
                    self.verify(generation, zoom_external=True)

    def test_guard_rejects_absent_empty_or_mixed_stdout_before_identity_or_apply(self):
        argv = ['guarded_apply.py', '--user', 'fixture', '--home', '/fixture',
                '--source', '/fixture/.local/share/chezmoi', '--desktop-stack', 'none']
        for args in ([], ['--source-generation', ''], ['--source-generation', 'v1:' + 'a'*64 + '\nprogress']):
            with self.subTest(args=args), patch.object(sys, 'argv', argv + args), \
                    patch.object(guarded_apply, 'validate_identity') as identity, \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit):
                    guarded_apply.main()
                self.assertIn('requires an exact --source-generation', err.getvalue())
                identity.assert_not_called()

    def test_local_caller_passes_stdout_verbatim_and_stops_on_sync_failure(self):
        # Run only the local caller function and capture its guard handoff.
        self.select_static_apps(keymap=True, yazi_config=True)
        self.entries.update(plan(ROOT, [NVIM_MANIFEST], self.host, self.source)[0])
        generation = self.reconcile('app-yazi')
        home = self.source.parents[2]
        (home / KEYMAP.default).parent.mkdir(parents=True)
        (home / NVIM_INIT.default).parent.mkdir(parents=True)
        body = (ROOT / 'install').read_text().split('\napply_user_state() {\n', 1)[1].split('\n}\n', 1)[0]
        script = r'''
set -euo pipefail
REPO_ROOT=/fixture
TARGET_CONNECTION=local TARGET_USER=fixture TARGET_HOME="$FIXTURE_HOME"
TARGET_SOURCE="$TARGET_HOME/.local/share/chezmoi" HOST_NAME=fixture
INVENTORY_JSON='{"host_desktop_stack":"hyprland"}' DRY_RUN=false CHEZMOI_SYNC_COMMAND=sync_fixture
log_step() { :; }
log_info() { :; }
log_success() { :; }
sync_fixture() {
    [[ "$*" == "--host fixture --source-dir $TARGET_SOURCE --print-apply-generation" ]] || exit 98
    printf 'sync\n' >&2
    (( SYNC_STATUS == 0 )) || exit "$SYNC_STATUS"
    printf '%s\n' "$GENERATION"
}
python3() {
    if [[ "$1" == -c ]]; then
        /usr/bin/python3 "$@"
    elif [[ "${@: -1}" == --preflight-only ]]; then
        printf 'preflight\n' >&2
    else
        [[ "${@: -2:1}" == --source-generation ]] || exit 99
        printf 'handed-off:%s\n' "${@: -1}" >&2
        printf '%s\0' "${@:2}"
    fi
}
''' + '\napply_user_state() {\n' + body + '\n}\napply_user_state\n'
        for status, expected in ((0, f'preflight\nsync\nhanded-off:{generation}\n'),
                                 (42, 'preflight\nsync\n')):
            with self.subTest(status=status):
                result = subprocess.run(['bash', '--noprofile', '--norc', '-s'], input=script,
                                        text=True, capture_output=True, cwd=self.root,
                                        env={'PATH': os.defpath, 'TMPDIR': str(self.root),
                                             'FIXTURE_HOME': str(home),
                                             'SYNC_STATUS': str(status), 'GENERATION': generation})
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertEqual(result.stderr, expected)
                if status:
                    self.assertEqual(result.stdout, '')
                else:
                    handoff = result.stdout.removesuffix('\0').split('\0')
                    for layout, data in ((KEYMAP, YAZI_PAYLOAD.read_bytes()),
                                          (YAZI_CONFIG, YAZI_CONFIG_PAYLOAD.read_bytes()),
                                          (ZSHRC, ZSH_PAYLOAD.read_bytes()), (ZSHRC, b'# personal\n'),
                                           (ZSHENV, ZSHENV_PAYLOAD.read_bytes()), (ZSHENV, b'# personal\n'),
                                           (NVIM_INIT, NVIM_PAYLOAD.read_bytes()), (NVIM_INIT, b'-- personal\n')):
                        target = home / layout.default
                        target.write_bytes(data)
                        self.run_guard(generation, f'{layout.name} default already exists without an ownership receipt',
                                       argv=handoff)
                        target.unlink()
                    self.assert_neovim_module_handoff(generation, handoff, NVIM_PLUGINS, NVIM_PLUGINS_PAYLOAD)
                    self.assert_neovim_module_handoff(generation, handoff, NVIM_HEALTH, NVIM_HEALTH_PAYLOAD)
                    self.assert_neovim_module_handoff(generation, handoff, NVIM_SNACKS, NVIM_SNACKS_PAYLOAD)
                    self.run_guard(generation, argv=handoff, publisher=True)
                    self.assertEqual((home / ZSHRC.default).read_bytes(), ZSH_PAYLOAD.read_bytes())
                    self.assertEqual((home / ZSHENV.default).read_bytes(), ZSHENV_PAYLOAD.read_bytes())
                    self.assertEqual((home / NVIM_INIT.default).read_bytes(), NVIM_PAYLOAD.read_bytes())
                    self.assertEqual((home / NVIM_PLUGINS.default).read_bytes(), NVIM_PLUGINS_PAYLOAD.read_bytes())
                    self.assertEqual((home / NVIM_HEALTH.default).read_bytes(), NVIM_HEALTH_PAYLOAD.read_bytes())
                    self.assertEqual((home / NVIM_SNACKS.default).read_bytes(), NVIM_SNACKS_PAYLOAD.read_bytes())
                    self.assert_neovim_personal_init_handoff(generation, handoff)

    def test_generated_remote_tasks_pass_only_the_reconciliation_result(self):
        self.select_static_apps(keymap=True, yazi_config=True)
        self.entries.update(plan(ROOT, [NVIM_MANIFEST], self.host, self.source)[0])
        self.selection['host_zoom_external'] = True
        generation = self.reconcile('app-yazi')
        home = self.source.parents[2]
        (home / KEYMAP.default).parent.mkdir(parents=True)
        (home / NVIM_INIT.default).parent.mkdir(parents=True)

        def run(argv):
            if argv[0] == 'ansible-playbook':
                playbook = Path(argv[3])
                publisher_path = 'infra/chezmoi/lib/fastfetch_publish.py'
                guard_path = 'infra/chezmoi/lib/guarded_apply.py'
                with tarfile.open(playbook.with_name('payload.tar')) as archive:
                    archived = {}
                    for path in (publisher_path, guard_path, *(str(p.relative_to(ROOT)) for p in
                                      (FASTFETCH_PAYLOAD, YAZI_MANIFEST, YAZI_PAYLOAD, YAZI_CONFIG_PAYLOAD,
                                       ZSH_MANIFEST, ZSH_PAYLOAD, ZSHENV_PAYLOAD, NVIM_MANIFEST, NVIM_PAYLOAD,
                                        NVIM_PLUGINS_PAYLOAD, NVIM_HEALTH_PAYLOAD, NVIM_SNACKS_PAYLOAD))):
                        with archive.extractfile(path) as stream:
                            archived[path] = stream.read()
                        self.assertEqual(archived[path], (ROOT / path).read_bytes())
                play, = json.loads(playbook.read_text())
                _, transaction = play['tasks']
                _, _, preflight, reconcile, apply = transaction['block']
                self.assertNotIn('--source-generation', preflight['ansible.builtin.command']['argv'])
                self.assertEqual(reconcile['ansible.builtin.command']['argv'][-1], '--print-apply-generation')
                apply_argv = apply['ansible.builtin.command']['argv']
                self.assertEqual(apply_argv[2], '{{ dotfiles_remote_stage.path }}/' + guard_path)
                index = apply_argv.index('--source-generation')
                self.assertEqual(apply_argv[index + 1], '{{ ' + reconcile['register'] + '.stdout }}')
                self.assertIn('--zoom-external', apply_argv)
                # Execute the archive's guard and publisher in-process, with
                # only the fixture receipt substituted for Ansible templating.
                publisher = ModuleType('fastfetch_publish')
                guard = ModuleType('bundled_guard')
                with patch.dict(sys.modules, {'fastfetch_publish': publisher}):
                    exec(compile(archived[publisher_path], publisher_path, 'exec'), publisher.__dict__)
                    exec(compile(archived[guard_path], guard_path, 'exec'), guard.__dict__)
                    handoff = [*apply_argv[2:index + 1], generation, *apply_argv[index + 2:]]
                    for layout, data in ((KEYMAP, YAZI_PAYLOAD.read_bytes()), (YAZI_CONFIG, b'personal config\n'),
                                         (ZSHRC, ZSH_PAYLOAD.read_bytes()), (ZSHRC, b'# personal\n'),
                                          (ZSHENV, ZSHENV_PAYLOAD.read_bytes()), (ZSHENV, b'# personal\n'),
                                          (NVIM_INIT, NVIM_PAYLOAD.read_bytes()), (NVIM_INIT, b'-- personal\n')):
                        target = home / layout.default
                        target.write_bytes(data)
                        self.run_guard(generation, f'{layout.name} default already exists without an ownership receipt',
                                       argv=handoff, guard=guard)
                        target.unlink()
                    self.assert_neovim_module_handoff(generation, handoff, NVIM_PLUGINS, NVIM_PLUGINS_PAYLOAD, guard)
                    self.assert_neovim_module_handoff(generation, handoff, NVIM_HEALTH, NVIM_HEALTH_PAYLOAD, guard)
                    self.assert_neovim_module_handoff(generation, handoff, NVIM_SNACKS, NVIM_SNACKS_PAYLOAD, guard)
                    self.run_guard(generation, argv=handoff, guard=guard, publisher=True)
                    self.assertEqual((home / ZSHRC.default).read_bytes(), ZSH_PAYLOAD.read_bytes())
                    self.assertEqual((home / ZSHENV.default).read_bytes(), ZSHENV_PAYLOAD.read_bytes())
                    self.assertEqual((home / NVIM_INIT.default).read_bytes(), NVIM_PAYLOAD.read_bytes())
                    self.assertEqual((home / NVIM_PLUGINS.default).read_bytes(), NVIM_PLUGINS_PAYLOAD.read_bytes())
                    self.assertEqual((home / NVIM_HEALTH.default).read_bytes(), NVIM_HEALTH_PAYLOAD.read_bytes())
                    self.assertEqual((home / NVIM_SNACKS.default).read_bytes(), NVIM_SNACKS_PAYLOAD.read_bytes())
                    self.assert_neovim_personal_init_handoff(generation, handoff, guard)
            return subprocess.CompletedProcess(argv, 0)

        argv = ['remote-sync.py', '--host', 'fixture', '--inventory', 'fixture.yml', '--user', 'fixture',
                '--home', str(home), '--source', str(self.source)]
        temporary = tempfile.TemporaryDirectory
        with patch.object(sys, 'argv', argv), \
                patch.object(remote_sync, 'inventory_selection',
                             return_value=([FASTFETCH_MANIFEST, YAZI_MANIFEST, ZSH_MANIFEST, NVIM_MANIFEST],
                                           self.selection)), \
                patch.object(remote_sync.subprocess, 'Popen',
                             side_effect=AssertionError('no child process may execute')), \
                patch.object(remote_sync.subprocess, 'run', side_effect=run) as dispatch, \
                patch.object(remote_sync.tempfile, 'TemporaryDirectory',
                             side_effect=lambda **kwargs: temporary(dir=self.root)):
            with self.assertRaises(SystemExit) as result:
                remote_sync.main()
            self.assertEqual(result.exception.code, 0)
            self.assertEqual(dispatch.call_count, 2)


if __name__ == '__main__':
    unittest.main()
