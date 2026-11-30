"""Synthetic completed-source handoff; no child, recovery or live helper runs."""

import hashlib
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'infra/chezmoi/lib'))
import guarded_apply
from fastfetch_publish import signature
from sync_engine import Transaction, completed_generation, evidence, source_lock


class RuntimeApplyConflict(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o022))
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.home = Path(fixture.name) / 'home'
        self.source = self.home / '.local/share/chezmoi'
        self.tx = Transaction(self.source)
        activation = b'dragonarchy-opencode-disabled-v1\n'
        self.write(self.source / guarded_apply.ACTIVATION, activation)
        self.tx.lock.touch(mode=0o600)
        journal = {guarded_apply.ACTIVATION: ('f', '644', hashlib.sha256(activation).hexdigest())}
        for layout in guarded_apply.CORE_PUBLICATIONS:
            data = f'# synthetic {layout.default}\n'.encode()
            staged = self.write(self.source / layout.source, data)
            journal[staged.name] = evidence(staged)
            guarded_apply.Publisher(self.home, data, layout).publish()
        self.tx.write('complete', journal)

    @staticmethod
    def write(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(value)
        return path

    def snapshot(self):
        # The intended managed .zshrc and its witness are hardlinked symlinks;
        # the source-specific scanner deliberately rejects hardlinked entries.
        return {path: (signature(path.lstat()), path.readlink() if path.is_symlink()
                       else path.read_bytes() if path.is_file() else None)
                for path in (self.home, *self.home.rglob('*'))}

    def guard(self, error=None, *, zoom=False, stack='hyprland'):
        uid = os.geteuid()
        with source_lock(self.source, uid) as lock:
            generation = completed_generation(self.tx, lock, stack, zoom)
        identity = {'uid': uid, 'source': str(self.source)}
        argv = ['guarded_apply.py', '--user', 'fixture', '--home', str(self.home),
                '--source', str(self.source), '--desktop-stack', stack,
                '--source-generation', generation, *(['--zoom-external'] if zoom else [])]
        # Compare paths, inode/metadata identities, regular-file digests and
        # exact symlink text across both the source and synthetic destination.
        before = self.snapshot()
        with (patch.object(sys, 'argv', argv),
              patch.object(guarded_apply, 'validate_identity', return_value=identity),
              patch.object(guarded_apply.subprocess, 'Popen',
                           side_effect=AssertionError('no child process may execute')),
              patch.object(guarded_apply.subprocess, 'run') as child):
            if error:
                child.side_effect = AssertionError('refusal reached a subprocess')
                with self.assertRaisesRegex(ValueError, error):
                    guarded_apply.main()
                child.assert_not_called()
            else:
                guarded_apply.main()
                expected = ['chezmoi']
                if stack == 'hyprland':
                    if zoom:
                        expected.append('zoom-configure')
                    expected += ['mime-defaults', 'user-icon-cache', 'theme-bootstrap']
                self.assertEqual([Path(call.args[0][0]).name for call in child.call_args_list], expected)
        self.assertEqual(self.snapshot(), before)

    def test_fastfetch_rejects_retained_leaf_actions_on_every_profile(self):
        default = self.write(self.home / guarded_apply.FASTFETCH_DEFAULT, b'personal\n')
        (default.parent / 'personal-link').symlink_to(default.name)
        for name, kind in (
                ('config.jsonc', 'file'), ('config.jsonc', 'dir'), ('config.jsonc', 'link'),
                ('private_readonly_config.jsonc', 'file'), ('config.jsonc.tmpl', 'file'),
                ('config.jsonc.literal', 'file'), ('literal_config.jsonc.literal.tmpl', 'file'),
                ('encrypted_config.jsonc', 'file'), ('create_empty_config.jsonc', 'file'),
                ('modify_private_executable_config.jsonc.tmpl', 'file'),
                ('symlink_config.jsonc.tmpl', 'file'), ('remove_literal_config.jsonc', 'file'),
                ('remove_config.jsonc', 'dir'), ('exact_config.jsonc', 'dir')):
            with self.subTest(name=name, kind=kind):
                entry = self.source / 'dot_config/fastfetch' / name
                entry.parent.mkdir(exist_ok=True)
                if kind == 'dir':
                    entry.mkdir()
                elif kind == 'link':
                    entry.symlink_to('missing')
                else:
                    entry.write_bytes(default.read_bytes())
                self.guard('Static source maps a runtime Fastfetch path', stack='none')
                self.guard('Static source maps a runtime Fastfetch path', zoom=True)
                entry.rmdir() if kind == 'dir' else entry.unlink()

    def test_fastfetch_rejects_unsafe_source_ancestors(self):
        self.write(self.home / guarded_apply.FASTFETCH_DEFAULT, b'personal\n')
        for rel, kind in (
                ('exact_private_dot_config', 'dir'), ('remove_dot_config', 'dir'),
                ('external_exact_dot_config', 'dir'), ('symlink_dot_config.literal', 'file'),
                ('dot_config/exact_private_fastfetch', 'dir'),
                ('dot_config/external_fastfetch', 'dir'), ('dot_config/remove_fastfetch', 'file'),
                ('dot_config/symlink_fastfetch', 'file'), ('dot_config/fastfetch', 'link'),
                ('literal_./dot_config/fastfetch/config.jsonc', 'file'),
                ('dot_config/literal_./fastfetch/config.jsonc', 'file')):
            with self.subTest(rel=rel, kind=kind):
                entry = self.source / rel
                entry.parent.mkdir(parents=True, exist_ok=True)
                if kind == 'dir':
                    entry.mkdir()
                elif kind == 'link':
                    entry.symlink_to(self.home / '.config/fastfetch')
                else:
                    entry.touch()
                self.guard('Unsafe source ancestor of runtime Fastfetch paths', stack='none')
                self.guard('Unsafe source ancestor of runtime Fastfetch paths')
                entry.rmdir() if kind == 'dir' else entry.unlink()
                for parent in entry.parents:
                    if parent in (self.source, self.source / 'dot_config'):
                        break
                    parent.rmdir()

        alternate = self.write(self.source / 'readonly_dot_config/private_fastfetch/config.jsonc',
                               b'personal\n')
        self.guard('Static source maps a runtime Fastfetch path', stack='none')
        self.assertEqual(alternate.read_bytes(), b'personal\n')

    def test_fastfetch_only_checks_mapped_target_ancestors(self):
        personal = self.write(self.home / 'redirected/config.jsonc', b'personal\n')
        self.write(self.home / 'redirected/sibling', b'untouched\n')
        config = self.home / '.config'
        parked = config.rename(self.home / 'parked-config')
        config.symlink_to(personal.parent)
        self.guard('Non-directory target ancestor of runtime Fastfetch paths', stack='none')
        config.unlink()
        parked.rename(config)
        ancestor = config / 'fastfetch'
        ancestor.symlink_to(personal.parent)
        self.guard(stack='none')  # No source maps this directory.
        self.write(self.source / 'dot_config/fastfetch/other.jsonc', b'a separate static leaf\n')
        self.guard('Non-directory target ancestor of runtime Fastfetch paths', stack='none')
        ancestor.unlink()
        ancestor.write_bytes(b'not a directory\n')
        self.guard('Non-directory target ancestor of runtime Fastfetch paths')

    def test_fastfetch_fences_publisher_state_and_former_input_but_allows_siblings(self):
        for rel in ('dot_config/dragon/defaults/fastfetch.jsonc', 'dot_config/fastfetch/remove_dot_dragonarchy'):
            with self.subTest(rel=rel):
                source = self.write(self.source / rel, b'fixture\n')
                self.guard('Static source maps a runtime Fastfetch path', stack='none')
                source.unlink()
        self.write(self.source / 'dot_config/fastfetch/other.jsonc', b'personal source\n')
        self.write(self.source / 'dot_config/fastfetch/config.jsonc.tmpl/note', b'fixture directory\n')
        self.write(self.source / 'dot_config/fastfetch/config.jsonc.literal.literal', b'not the default\n')
        self.guard()
        default = self.write(self.home / guarded_apply.FASTFETCH_DEFAULT, b'personal\n')
        self.write(default.with_name('keep.jsonc'), b'personal sibling\n')
        self.guard()
        default.unlink()
        default.symlink_to('missing')
        self.guard()
        default.unlink()
        self.write(default / 'note', b'personal directory\n')
        self.guard()

    def test_source_controls_refuse_before_any_child_dispatch(self):
        self.write(self.home / '.config/gtk-3.0/settings.base.ini', b'personal GTK\n')
        self.write(self.home / 'personal', b'personal data\n')
        for rel, kind in (
                ('.chezmoiroot', 'file'),
                ('.chezmoiignore', 'file'),
                ('personal/.chezmoiignore.tmpl', 'file'),
                ('personal/.chezmoiremove', 'file'),
                ('personal/.chezmoiremove.tmpl', 'link'),
                ('.chezmoiexternal.json', 'file'),
                ('personal/.chezmoiexternal.toml.tmpl', 'file'),
                ('personal/.chezmoiexternal.yaml', 'file'),
                ('.chezmoiexternals', 'directory'),
                ('personal/.chezmoiexternals', 'link'),
                ('personal/.chezmoiscripts', 'directory')):
            with self.subTest(rel=rel, kind=kind):
                entry = self.source / rel
                entry.parent.mkdir(parents=True, exist_ok=True)
                if kind == 'directory':
                    entry.mkdir()
                elif kind == 'link':
                    entry.symlink_to('missing')
                else:
                    entry.touch()
                error = f'Unsupported chezmoi source control: .*{re.escape(rel)}'
                self.guard(error, stack='none')
                self.guard(error, zoom=True)
                entry.rmdir() if kind == 'directory' else entry.unlink()

    def test_ordinary_and_ignored_source_names_still_reach_mocked_apply(self):
        for rel in ('dot_personal', 'personal/.chezmoiroot', 'personal/.chezmoiignore.notes',
                    '.git/.chezmoiremove', 'personal/dot_chezmoiignore',
                    '.chezmoitemplates/README', '.git/run_ignored',
                    'literal_run_note', 'private_literal_run_template.tmpl',
                    'personal/dot_run_note', 'personal/private_run_data',
                    'personal/once_note', 'personal/before_note',
                    'personal/executable_tool', 'personal/notes_run_before',
                    'personal/run_directory/note'):
            self.write(self.source / rel, b'fixture\n')
        self.write(self.home / 'dot-personal', b'personal destination\n')
        self.guard(stack='none')
        self.guard(zoom=True)

    def test_source_scripts_refuse_before_any_child_dispatch(self):
        personal = self.write(self.home / 'personal', b'personal destination bytes\n')
        (self.home / 'personal-link').symlink_to(personal.name)
        for rel, link in (
                ('run_note', None),
                ('run_before_note', None),
                ('personal/run_once_before_note.tmpl', None),
                ('personal/run_directory/run_onchange_after_note.tmpl', None),
                ('personal/run_after_literal_note', None),
                ('run_literal_note.literal.tmpl', None),
                ('personal/run_once_note', 'missing'),
                ('personal/run_after_note.tmpl', str(personal)),
                ('run_onchange_note', str(self.home))):
            with self.subTest(rel=rel, link=link):
                entry = self.source / rel
                entry.parent.mkdir(parents=True, exist_ok=True)
                if link is None:
                    entry.touch()
                else:
                    entry.symlink_to(link)
                error = f'Unsupported chezmoi source script: .*{re.escape(rel)}'
                self.guard(error, stack='none')
                self.guard(error, zoom=True)
                entry.unlink()

    def test_zoom_rejects_even_matching_preferences_and_either_launcher(self):
        config = b'[General]\npersonal=true\n'
        apps = self.home / '.local/share/applications'
        self.write(self.home / '.config/zoomus.conf', config)
        self.write(apps / 'Zoom.desktop', b'[Desktop Entry]\nName=Personal\n')
        (apps / 'zoom.desktop').symlink_to('missing-personal-launcher')
        for rel, content in (
                ('dot_config/zoomus.conf', config),
                ('dot_config/modify_private_zoomus.conf.tmpl', b'{{ .chezmoi.homeDir }}'),
                ('dot_local/share/applications/symlink_Zoom.desktop', b'/personal/launcher'),
                ('dot_local/share/applications/remove_literal_zoom.desktop', b''),
                ('dot_config/dragon/zoom-configure.lock', b'')):
            with self.subTest(rel=rel):
                source = self.write(self.source / rel, content)
                self.guard(r'Static source maps a runtime Zoom path', zoom=True)
                source.unlink()

    def test_theme_rejects_source_mappings_before_reading_preferences(self):
        personal = self.write(self.home / 'personal-gtk', b'[Settings]\ngtk-theme-name=Mine\n')
        base = self.home / '.config/gtk-3.0/settings.base.ini'
        base.parent.mkdir(parents=True)
        base.symlink_to(personal)
        current = self.home / '.config/current'
        current.mkdir()
        (current / 'theme').symlink_to('../themes/mine')
        for rel, content in (
                ('dot_config/gtk-3.0/private_readonly_settings.base.ini', personal.read_bytes()),
                ('dot_config/gtk-4.0/literal_settings.base.ini.tmpl', b''),
                ('dot_config/kitty/create_font.conf', b'font_family Mine\n'),
                ('dot_config/btop/btop.conf', b''),
                ('dot_config/clipse/config.json', b'{}'),
                ('dot_config/elephant/websearch.toml', b''),
                ('dot_config/theme-manager/wallpaper.conf', b''),
                ('dot_config/hypr/local/user.lua', b'return {}'),
                ('dot_config/hypr/config/remove_monitor.local.conf', b''),
                ('dot_config/current/symlink_theme.tmpl', b''),
                ('dot_config/current/remove_dot_published-palette', b''),
                ('dot_config/walker/themes/current/style.css', b'')):
            with self.subTest(rel=rel):
                source = self.write(self.source / rel, content)
                self.guard(r'Static source maps a runtime theme path')
                source.unlink()

    def test_destructive_and_non_directory_source_ancestors_are_rejected(self):
        self.write(self.home / '.config/kitty/font.conf', b'personal font\n')
        for entry, kind in (
                ('exact_private_kitty', 'dir'), ('remove_kitty', 'dir'), ('remove_kitty', 'file'),
                ('symlink_kitty.tmpl', 'file'), ('kitty', 'link'), ('kitty', 'file')):
            with self.subTest(entry=entry, kind=kind):
                path = self.source / 'dot_config' / entry
                if kind == 'dir':
                    path.mkdir()
                elif kind == 'link':
                    path.symlink_to(self.home / '.config/kitty')
                else:
                    path.touch()
                self.guard(r'Unsafe source ancestor of runtime theme paths')
                path.rmdir() if kind == 'dir' else path.unlink()

    def test_ordinary_source_dir_cannot_replace_redirected_runtime_ancestor(self):
        preference = self.write(self.home / 'personal-gtk/settings.base.ini', b'personal GTK\n')
        (self.home / '.config/gtk-3.0').symlink_to(preference.parent)
        self.write(self.source / 'dot_config/gtk-3.0/other.ini', b'a separate static leaf')
        self.guard(r'Non-directory target ancestor of runtime theme paths')

    def test_selected_named_inputs_and_unrelated_source_allow_repeat(self):
        for rel in (
                'dot_config/dragon/zoom.defaults.ini', 'dot_config/dragon/zoom.desktop',
                'dot_local/libexec/dragon/executable_zoom-configure',
                'dot_config/dragon/gtk-3.0.defaults.ini',
                'dot_config/dragon/theme-inputs/tokyo-night/hyprland-palette.conf',
                'dot_local/bin/executable_theme-bootstrap',
                'dot_config/hypr/defaults/user.lua', 'dot_config/hypr/local/extra.lua',
                'dot_config/themes/personal/hyprland-palette.conf',
                'dot_config/private_kitty/kitty.conf', 'dot_config/kitty.tmpl/font.conf',
                'dot_config/exact_kitty', 'dot_config/literal_dot_config/zoomus.conf',
                'dot_config/walker/themes/current/layout.xml',
                'dot_config/current/personal-note', 'dot_zoom/personal'):
            self.write(self.source / rel, b'fixture\n')
        self.guard(zoom=True)
        self.write(self.home / '.config/zoomus.conf', b'kept from previous run')
        self.write(self.home / '.config/kitty/font.conf', b'kept font from previous run')
        retained = self.write(self.home / '.config/current/.theme-snapshots/retained/mine/hyprland-palette.conf',
                              b'retained palette\n')
        (self.home / '.config/current/theme').symlink_to(retained.parent)
        self.guard(zoom=True)

    def test_zoom_is_opt_in_and_theme_requires_hyprland(self):
        self.write(self.source / 'dot_config/zoomus.conf', b'[General]\n')
        self.write(self.source / 'dot_local/share/applications/remove_zoom.desktop', b'')
        self.guard()
        self.write(self.source / 'dot_config/kitty/font.conf', b'headless personal config')
        self.guard(stack='none')


if __name__ == '__main__':
    unittest.main()
