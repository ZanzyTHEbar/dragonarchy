"""Check managed desktop source ownership without applying home files."""

from pathlib import Path
import struct
import sys
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'infra/chezmoi/lib'))
from host_selection import manifest_paths
from sync_manifest import normalized, plan


DESKTOP_PACKAGE_CONFIGS = {
    'firedragon': ['fastfetch', 'lazygit', 'yazi'],
    'ubuntu-mobile-dev': ['fastfetch', 'yazi'],
}
FASTFETCH_TREE = 'dot_config/fastfetch'
FASTFETCH_INPUT = '.dragonarchy-fastfetch.jsonc'
YAZI_KEYMAP_INPUT = '.dragonarchy-yazi-keymap.toml'
YAZI_CONFIG_INPUT = '.dragonarchy-yazi.toml'


class ManagedDesktopSource(unittest.TestCase):
    def test_desktop_source_has_static_configs_but_not_user_theme_state(self):
        for host, platform in (('firedragon', 'arch'), ('ubuntu-mobile-dev', 'debian')):
            with self.subTest(host=host), tempfile.TemporaryDirectory() as stage:
                manifests = manifest_paths(ROOT, {
                    'host_desktop_stack': 'hyprland',
                    'host_platform_family': platform,
                    'hyprlock_fingerprint': False,
                    'host_capabilities': [],
                    'host_zoom_external': False,
                    'host_config_opt_ins': [],
                    'package_config_selection': DESKTOP_PACKAGE_CONFIGS[host],
                })
                entries, _ = plan(ROOT, manifests, host, Path(stage))
                paths = {normalized(path): (source, kind) for path, (source, kind) in entries.items()}
                self.assertEqual(paths[FASTFETCH_INPUT], (
                    ROOT / 'packages/fastfetch/.config/fastfetch/config.jsonc', 'regular'))
                self.assertEqual(paths['dot_config/dragon/about.json'][1], 'regular')
                self.assertEqual(paths[YAZI_KEYMAP_INPUT], (
                    ROOT / 'packages/yazi/.config/yazi/keymap.toml', 'regular'))
                self.assertEqual(paths[YAZI_CONFIG_INPUT], (
                    ROOT / 'packages/yazi/.config/yazi/yazi.toml', 'regular'))
                self.assertFalse(any(path == 'dot_config/yazi' or path.startswith('dot_config/yazi/')
                                     for path in paths))
                self.assertEqual('dot_config/lazygit/config.yml' in paths, host == 'firedragon')
                self.assertFalse(any(path == FASTFETCH_TREE or path.startswith(FASTFETCH_TREE + '/')
                                     for path in paths))
                for path in ('dot_config/kitty/kitty.conf', 'dot_config/walker/config.toml',
                              'dot_local/libexec/dragon/user-icon-cache'):
                    self.assertEqual(paths[path][1], 'regular', path)
                self.assertTrue(paths['dot_local/libexec/dragon/user-icon-cache'][0].stat().st_mode & 0o111)
                icons = 'dot_local/share/icons'
                sizes = (16, 24, 32, 48, 64, 96, 128, 192, 256, 512)
                expected_icons = {
                    f'{icons}/hicolor/{size}x{size}/apps/dragon-control.png': size for size in sizes
                }
                self.assertEqual(
                    {path for path, (_, kind) in paths.items() if path.startswith(icons + '/')
                     and kind != 'directory'},
                    expected_icons.keys(),
                )
                for path, size in expected_icons.items():
                    source, kind = paths[path]
                    self.assertEqual(kind, 'regular', path)
                    header = source.read_bytes()[:24]
                    self.assertEqual(header[:16], b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR', path)
                    self.assertEqual(struct.unpack('>II', header[16:]), (size, size), path)
                for name in ('dragon-control', 'dragon', 'About'):
                    source, kind = paths[f'dot_local/share/applications/{name}.desktop']
                    self.assertEqual(kind, 'regular')
                    self.assertIn('Icon=dragon-control', source.read_text().splitlines())
                menu, kind = paths['dot_config/elephant/menus/dragon.toml']
                self.assertEqual(kind, 'regular')
                self.assertEqual(tomllib.loads(menu.read_text())['icon'], 'dragon-control')
                for path in ('dot_config/kitty/colors.conf', 'dot_config/kitty/font.conf',
                              'dot_config/walker/themes/current',
                              'dot_config/walker/config.toml.backup'):
                    self.assertNotIn(path, paths)
                self.assertEqual(list(Path(stage).iterdir()), [])

    def test_desktop_autostart_retains_masks_and_scopes_arch_tray(self):
        autostart = 'dot_config/autostart'
        for host, platform in (('firedragon', 'arch'), ('ubuntu-mobile-dev', 'debian')):
            with self.subTest(host=host), tempfile.TemporaryDirectory() as stage:
                manifests = manifest_paths(ROOT, {
                    'host_desktop_stack': 'hyprland',
                    'host_platform_family': platform,
                    'hyprlock_fingerprint': False,
                    'host_capabilities': [],
                    'host_zoom_external': False,
                    'host_config_opt_ins': [],
                    'package_config_selection': DESKTOP_PACKAGE_CONFIGS[host],
                })
                entries, _ = plan(ROOT, manifests, host, Path(stage))
                paths = {normalized(path): entry for path, entry in entries.items()}
                for name in ('blueberry-tray.desktop', 'nm-applet.desktop', 'org.fcitx.Fcitx5.desktop'):
                    source, kind = paths[f'{autostart}/{name}']
                    self.assertEqual(kind, 'regular')
                    self.assertIn('Hidden=true', source.read_text().splitlines())
                tray = f'{autostart}/arch-update-tray.desktop'
                if platform == 'arch':
                    source, kind = paths[tray]
                    self.assertEqual(kind, 'regular')
                    self.assertIn('Exec=arch-update --tray', source.read_text().splitlines())
                else:
                    self.assertNotIn(tray, paths)
                self.assertEqual(list(Path(stage).iterdir()), [])

    def test_headless_source_has_no_desktop_icon_fastfetch_or_yazi_outputs(self):
        for host, configs, apps in (('microdragon', [], []), ('dev-vm', ['lazygit'], ['opencode'])):
            manifests = manifest_paths(ROOT, {
                'host_desktop_stack': 'none',
                'host_config_opt_ins': apps,
                'package_config_selection': configs,
            })
            with self.subTest(host=host), tempfile.TemporaryDirectory() as stage:
                entries, _ = plan(ROOT, manifests, host, Path(stage))
                for path in map(normalized, entries):
                    self.assertFalse(path.startswith(('dot_local/share/icons/',
                                                      'dot_local/share/applications/',
                                                      'dot_config/autostart/', FASTFETCH_TREE + '/',
                                                      'dot_config/yazi/')), path)
                    self.assertNotIn(path, ('dot_local/libexec/dragon/user-icon-cache',
                                            FASTFETCH_TREE, FASTFETCH_INPUT,
                                            'dot_config/yazi', YAZI_KEYMAP_INPUT, YAZI_CONFIG_INPUT))
                self.assertEqual(list(Path(stage).iterdir()), [])


if __name__ == '__main__':
    unittest.main()
