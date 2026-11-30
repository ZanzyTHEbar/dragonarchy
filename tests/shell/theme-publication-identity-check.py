#!/usr/bin/env python3
"""Offline publication-race fixtures; no real renderers or session effects."""

import errno
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / 'packages/theme-runtime/.local/bin/theme-bootstrap'
PREPARE = runpy.run_path(str(ENGINE))['prepare']


class PublicationIdentity(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.config = self.home / 'config'
        self.state = self.home / 'state'
        self.current = self.config / 'current/theme'
        self.snapshots = self.current.parent / '.theme-snapshots'
        self.kitty = self.config / 'kitty/colors.conf'
        self.gtk = self.config / 'gtk-3.0/gtk.css'
        engine = PREPARE.__globals__
        self.expect_entry = engine['expect_entry']
        self.replace = os.replace
        self.link = os.link
        self.on_render = lambda: None
        self.base = self.home / 'walker-base.css'
        self.base.write_text('walker structure')
        self.enterContext(patch.dict(os.environ, HOME=str(self.home),
                                     XDG_STATE_HOME=str(self.state), WALKER_BASE=str(self.base)))
        # Retain real identity calculation, using inert stand-ins for the
        # installed renderer files (which aren't adjacent in the source tree).
        renderer_bin = self.home / 'bin'
        renderer_bin.mkdir()
        renderers = self.home / 'libexec/dragon/theme-manager'
        for name in ('generate-kitty-themes', 'generate-gtk-themes', 'generate-btop-themes',
                     'generate-clipse-themes', 'generate-walker-themes',
                     'generate-pleamar-themes', 'lib/theme-utils.sh'):
            self.put(renderers / name, 'fixture renderer')
        self.put(renderer_bin / ENGINE.name, ENGINE.read_text())
        self.enterContext(patch.dict(engine, __file__=str(renderer_bin / ENGINE.name)))
        self.enterContext(patch('subprocess.run', side_effect=self.render))
        for config_name in ('wallpaper.defaults.conf', 'kitty-font.defaults.conf',
                            'btop.defaults.conf', 'gtk-3.0.defaults.ini', 'gtk-4.0.defaults.ini',
                            'clipse.defaults.json', 'elephant-websearch.defaults.toml',
                            'elephant-clipboard.defaults.toml'):
            self.put(self.config / 'dragon' / config_name, 'default')
        for name in ('monitor', 'keyboard', 'cursor', 'user', 'host'):
            self.put(self.config / f'hypr/defaults/{name}.lua', 'default')
        for slug, accent in (('tokyo-night', '111111ff'), ('nord', '222222ff')):
            colors = ('background', 'foreground', 'accent', 'green', 'comment', 'yellow')
            self.put(self.config / f'dragon/theme-inputs/{slug}/hyprland-palette.conf',
                     ''.join(f'${color} = rgba({accent})\n' for color in colors))
        self.original = PREPARE(self.config, 'bootstrap', None)

    @staticmethod
    def put(path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def render(self, argv, *, env, **kwargs):
        theme, = Path(env['THEMES_DIR']).iterdir()
        name = Path(argv[0]).name
        if name == 'generate-kitty-themes':
            self.on_render()
            self.put(theme / 'kitty.conf', theme.name)
        elif name == 'generate-gtk-themes':
            for version in ('3.0', '4.0'):
                self.put(theme / f'gtk-{version}/gtk.css', theme.name)
        elif name == 'generate-clipse-themes':
            keys = ('TitleFore', 'TitleBack', 'NormalTitle', 'SelectedTitle', 'PreviewBorder')
            self.put(theme / 'clipse.json', json.dumps(dict.fromkeys(keys, '#112233') | {'useCustom': True}))
        else:
            self.put(theme / {
                'generate-btop-themes': 'btop.theme',
                'generate-walker-themes': 'walker.css',
                'generate-pleamar-themes': 'quiet-orbit-palette.plm',
            }[name], theme.name)

    def records(self):
        return list(self.snapshots.glob('.recovery-*/manifest.json'))

    def during_publication(self, destination, act):
        def check(path, previous):
            if path == destination and self.records():
                act()
            self.expect_entry(path, previous)
        return patch.dict(PREPARE.__globals__, expect_entry=check)

    def test_stable_generated_link_and_set_undo(self):
        target = self.home / 'personal-css'
        target.write_text('keep me')
        self.kitty.unlink()
        self.kitty.symlink_to(target)
        nord = PREPARE(self.config, 'set', 'nord')
        self.assertEqual(self.current.readlink(), nord)
        self.assertFalse(self.kitty.is_symlink())
        self.assertEqual(self.kitty.read_text(), 'nord')
        self.assertEqual(PREPARE(self.config, 'undo', None), self.original)
        self.assertEqual(self.current.readlink(), self.original)
        self.assertEqual(self.kitty.read_text(), 'tokyo-night')
        self.assertEqual(target.read_text(), 'keep me')
        self.assertFalse(self.records())

    def test_terminal_preferences_only_seed_kitty(self):
        alacritty = self.config / 'alacritty'
        self.assertFalse(alacritty.exists())
        personal_font = self.config / 'kitty/font.conf'
        self.assertEqual(personal_font.read_text(), 'default')
        personal_font.write_text('font_family Personal Kitty')
        self.put(alacritty / 'font.toml', 'personal Alacritty settings')

        PREPARE(self.config, 'set', 'nord')

        self.assertEqual(personal_font.read_text(), 'font_family Personal Kitty')
        self.assertEqual((alacritty / 'font.toml').read_text(), 'personal Alacritty settings')

    def test_same_bytes_replacement_during_render_is_not_incumbent(self):
        incoming = self.kitty.with_name('incoming')
        incoming.write_bytes(self.kitty.read_bytes())
        inode = incoming.stat().st_ino
        self.on_render = lambda: incoming.replace(self.kitty)
        with self.assertRaisesRegex(ValueError, str(self.kitty)):
            PREPARE(self.config, 'set', 'nord')
        self.assertEqual(self.kitty.stat().st_ino, inode)
        self.assertEqual(self.current.readlink(), self.original)

    def test_same_target_new_selection_link_after_manifest(self):
        incoming = self.current.with_name('incoming')
        incoming.symlink_to(self.original)
        inode = incoming.lstat().st_ino
        with self.during_publication(self.current, lambda: incoming.replace(self.current)):
            with self.assertRaisesRegex(RuntimeError, str(self.current)):
                PREPARE(self.config, 'set', 'nord')
        self.assertEqual(self.current.lstat().st_ino, inode)
        self.assertEqual(self.kitty.read_text(), 'tokyo-night')
        record, = self.records()
        self.assertEqual(json.loads(record.read_text())['status'], 'rollback-incomplete')

    def test_present_output_rechecked_after_manifest_and_prior_writes_rolled_back(self):
        target = self.home / 'personal-css'
        target.write_text('keep me')
        incoming = self.gtk.with_name('incoming')
        incoming.symlink_to(target)
        with self.during_publication(self.gtk, lambda: incoming.replace(self.gtk)):
            with self.assertRaisesRegex(RuntimeError, str(self.gtk)):
                PREPARE(self.config, 'set', 'nord')
        self.assertEqual(self.gtk.readlink(), target)
        self.assertEqual(target.read_text(), 'keep me')
        self.assertEqual(self.kitty.read_text(), 'tokyo-night')
        self.assertEqual(self.current.readlink(), self.original)
        record, = self.records()
        manifest = json.loads(record.read_text())
        self.assertEqual(manifest['status'], 'rollback-incomplete')
        output, = (item for item in manifest['outputs'] if item['destination'] == str(self.gtk))
        self.assertEqual(Path(output['backup']).read_text(), 'tokyo-night')

    def test_noop_output_still_checks_identity_before_commit(self):
        clipse = self.config / 'clipse/custom_theme.json'
        incoming = clipse.with_name('incoming')
        incoming.write_bytes(clipse.read_bytes())
        inode = incoming.stat().st_ino
        with self.during_publication(clipse, lambda: incoming.replace(clipse)):
            with self.assertRaisesRegex(RuntimeError, str(clipse)):
                PREPARE(self.config, 'set', 'nord')
        self.assertEqual(clipse.stat().st_ino, inode)
        self.assertEqual(self.current.readlink(), self.original)

    def test_absent_output_in_existing_generation_is_no_replace(self):
        self.gtk.unlink()

        def link(src, dst, **kwargs):
            if dst == self.gtk:
                dst.write_text('outside')
            return self.link(src, dst, **kwargs)

        with patch('os.link', side_effect=link):
            with self.assertRaises(FileExistsError):
                PREPARE(self.config, 'set', 'nord')
        self.assertEqual(self.gtk.read_text(), 'outside')
        self.assertEqual(self.kitty.read_text(), 'tokyo-night')
        self.assertEqual(self.current.readlink(), self.original)

    def test_missing_backup_does_not_turn_restore_into_unlink(self):
        def replace(src, dst):
            if dst == self.gtk:
                backup, = self.kitty.parent.glob('.theme-recovery-*/old')
                backup.unlink()
                raise OSError(errno.EIO, 'fixture publication failure')
            return self.replace(src, dst)

        with patch('os.replace', side_effect=replace):
            with self.assertRaisesRegex(RuntimeError, str(self.kitty)):
                PREPARE(self.config, 'set', 'nord')
        self.assertEqual(self.kitty.read_text(), 'nord')
        record, = self.records()
        self.assertEqual(json.loads(record.read_text())['status'], 'rollback-incomplete')
        with self.assertRaisesRegex(ValueError, 'Unresolved theme recovery'):
            PREPARE(self.config, 'undo', None)

    def test_interrupt_after_mutation_leaves_prepared_manifest(self):
        def replace(src, dst):
            self.replace(src, dst)
            if dst == self.kitty:
                raise KeyboardInterrupt()

        with patch('os.replace', side_effect=replace):
            with self.assertRaises(KeyboardInterrupt):
                PREPARE(self.config, 'set', 'nord')
        self.assertEqual(self.current.readlink().name, 'nord')
        self.assertEqual(self.kitty.read_text(), 'nord')
        record, = self.records()
        manifest = json.loads(record.read_text())
        self.assertEqual(manifest['status'], 'prepared')
        output, = (item for item in manifest['outputs'] if item['destination'] == str(self.kitty))
        self.assertEqual(Path(output['backup']).read_text(), 'tokyo-night')


if __name__ == '__main__':
    unittest.main()
