"""Offline fixture checks for desktop shutdown, cursor initialization and retired flags."""
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


desktop = load('desktop_session', ROOT / 'packages/hyprland/.local/bin/dragon-desktop-session')
cursor = load('cursor_menu', ROOT / 'scripts/theme-manager/cursors/cursor-menu')


class SafetyChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='session-cursor-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_retired_secrets_mode_precedes_library_and_reset_side_effects(self):
        home = self.root / 'home'
        home.mkdir()
        state = self.root / 'state'
        state.mkdir()
        marker = state / 'keep'
        marker.write_text('personal')
        env = dict(os.environ, HOME=str(home), STATE_DIR=str(state), DOTFILES_LEGACY_INSTALL='1')
        result = subprocess.run(['bash', str(ROOT / 'install.sh'), '--reset', '--secrets-only'],
                                env=env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('--secrets-only is obsolete', result.stderr)
        self.assertEqual(marker.read_text(), 'personal')
        self.assertEqual(list(home.iterdir()), [])
        self.assertEqual(list(state.iterdir()), [marker])

    def test_cursor_initializes_missing_gtk_and_preserves_existing_preferences(self):
        config = self.root / 'config'
        (config / 'current').mkdir(parents=True)
        (config / 'hypr/local').mkdir(parents=True)
        (config / 'hypr/local/cursor.lua').write_text(cursor.EMPTY)
        (config / 'dragon').mkdir()
        for version in ('3.0', '4.0'):
            (config / f'dragon/gtk-{version}.defaults.ini').write_text(
                '[Settings]\ngtk-font-name=Default 10\n')
        (config / 'gtk-3.0').mkdir()
        (config / 'gtk-3.0/settings.base.ini').write_text(
            '# personal\n[Settings]\ngtk-font-name=Personal 13\n')
        (config / 'gtk-3.0/settings.ini').write_text(
            '# live\n[Settings]\ngtk-font-name=Live 12\n')
        values = {'cursor-theme': "'New'", 'cursor-size': '24'}

        def gsettings(action, schema, key, *args):
            if action == 'writable':
                return 'true'
            if action == 'get':
                return values[key]
            values[key] = args[0]
            return ''

        with mock.patch.object(cursor, 'CONFIG', config), \
             mock.patch.object(cursor, 'LUA', config / 'hypr/local/cursor.lua'), \
             mock.patch.object(cursor, 'installed', return_value={'New': self.root}), \
             mock.patch.object(cursor, 'gsettings', side_effect=gsettings), \
             mock.patch.dict(os.environ, {'HYPRLAND_INSTANCE_SIGNATURE': ''}):
            cursor.set_cursor(None, 'New', 24)
        for version in ('3.0', '4.0'):
            for filename in ('settings.base.ini', 'settings.ini'):
                text = (config / f'gtk-{version}' / filename).read_text()
                self.assertIn('gtk-cursor-theme-name=New\n', text)
                self.assertIn('gtk-cursor-theme-size=24\n', text)
        self.assertIn('# personal\n', (config / 'gtk-3.0/settings.base.ini').read_text())
        self.assertIn('gtk-font-name=Personal 13', (config / 'gtk-3.0/settings.base.ini').read_text())
        self.assertIn('gtk-font-name=Live 12', (config / 'gtk-3.0/settings.ini').read_text())
        self.assertIn('gtk-font-name=Default 10', (config / 'gtk-4.0/settings.ini').read_text())

    def test_cursor_refuses_symlink_before_publishing(self):
        config = self.root / 'config'
        (config / 'current').mkdir(parents=True)
        (config / 'hypr/local').mkdir(parents=True)
        lua = config / 'hypr/local/cursor.lua'
        lua.write_text(cursor.EMPTY)
        (config / 'dragon').mkdir()
        for version in ('3.0', '4.0'):
            (config / f'dragon/gtk-{version}.defaults.ini').write_text('[Settings]\n')
        (config / 'gtk-3.0').mkdir()
        target = self.root / 'personal'
        target.write_text('preserve')
        (config / 'gtk-3.0/settings.ini').symlink_to(target)
        with mock.patch.object(cursor, 'CONFIG', config), mock.patch.object(cursor, 'LUA', lua), \
             mock.patch.object(cursor, 'installed', return_value={'New': self.root}):
            with self.assertRaises(ValueError):
                cursor.set_cursor(None, 'New', 24)
        self.assertEqual(target.read_text(), 'preserve')
        self.assertEqual(lua.read_text(), cursor.EMPTY)
        self.assertFalse((config / 'gtk-3.0/settings.base.ini').exists())

    def test_new_cursor_preference_does_not_replace_a_racing_file(self):
        target = self.root / 'settings.ini'
        original_link = os.link

        def race(source, destination):
            target.write_text('new personal preference')
            return original_link(source, destination)

        with mock.patch.object(cursor.os, 'link', side_effect=race):
            with self.assertRaises(FileExistsError):
                cursor.publish(target, 'picker output', expected=None)
        self.assertEqual(target.read_text(), 'new personal preference')

    def test_shutdown_refuses_unproven_ownership_without_unit_requests(self):
        runtime = self.root / 'runtime'
        runtime.mkdir(mode=0o700)
        env = {'XDG_RUNTIME_DIR': str(runtime), 'WAYLAND_DISPLAY': 'wayland-1',
               'HYPRLAND_INSTANCE_SIGNATURE': 'a', 'XDG_SESSION_ID': 's'}
        with mock.patch.dict(os.environ, env), mock.patch.object(sys, 'argv', ['desktop', 'stop']), \
             mock.patch.object(Path, 'read_bytes', return_value=b'{"battery":{"enabled":true}}'), \
             mock.patch.object(desktop.subprocess, 'run') as run:
            with self.assertRaisesRegex(RuntimeError, 'no units were stopped'):
                desktop.main()
            run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
