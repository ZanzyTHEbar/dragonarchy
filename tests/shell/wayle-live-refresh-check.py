"""Mocked live refresh checks for Wayle's explicit palette import."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('live', ROOT / 'scripts/theme-manager/lib/live.py')
live = importlib.util.module_from_spec(spec)
spec.loader.exec_module(live)


class WayleLiveRefresh(unittest.TestCase):
    def test_dispatch_requires_explicit_import(self):
        for config_text, selected in (
            (None, False),
            ('[bar]\nscale = 1.1\n', False),
            ('imports = ["personal.toml"]\n', False),
            ('imports = "palette.toml"\n', False),
            ('imports = [\n', False),
            ('imports = ["personal.toml", "palette.toml"]\n', True),
        ):
            with self.subTest(config=config_text), tempfile.TemporaryDirectory() as tmp:
                self.check_refresh(Path(tmp), config_text, selected)

    def test_selected_helper_failure_does_not_skip_other_owners(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.check_refresh(Path(tmp), 'imports = ["palette.toml"]\n', True, fail=True)

    def test_quiet_orbit_failure_keeps_post_commit_warning(self):
        orbit = Path.home() / '.local/bin/dragon-orbit'
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(live.shutil, 'which', side_effect=lambda cmd: None if cmd == 'gsettings' else cmd), \
             patch.object(live.subprocess, 'run', side_effect=lambda args, **kw:
                          subprocess.CompletedProcess(args, int(args[0] == orbit))) as run:
            with self.assertRaisesRegex(RuntimeError, 'Generation committed; live refresh.*dragon-orbit'):
                live.refresh(Path(tmp), Path(tmp))
            self.assertIn([orbit, 'reload'], [call.args[0] for call in run.call_args_list])

    def check_refresh(self, config, config_text, selected, *, fail=False):
        wayle = config / 'wayle'
        wayle.mkdir()
        main = wayle / 'config.toml'
        if config_text is not None:
            main.write_text(config_text)
        personal = {wayle / 'palette.toml': b'personal palette', wayle / 'runtime.toml': b'personal runtime'}
        for path, data in personal.items():
            path.write_bytes(data)

        current = config / 'selected'
        with (patch.object(live.subprocess, 'run') as run,
              patch.object(live.shutil, 'which', side_effect=lambda cmd: None if cmd == 'gsettings' else cmd)):
            def dispatch(args, **kwargs):
                if fail and Path(args[0]).name == 'wayle-theme-apply':
                    raise subprocess.CalledProcessError(1, args)
                return subprocess.CompletedProcess(args, 0)

            run.side_effect = dispatch
            if fail:
                with self.assertRaisesRegex(RuntimeError, 'live refresh.*wayle-theme-apply'):
                    live.refresh(config, current)
            else:
                live.refresh(config, current)

            calls = [call.args[0] for call in run.call_args_list]
            wayle_calls = [args for args in calls if Path(args[0]).name == 'wayle-theme-apply']
            self.assertEqual(wayle_calls, [[str(live.HELPERS / 'wayle-theme-apply'),
                                            str(current / 'hyprland-palette.conf')]] if selected else [])
            self.assertIn([str(live.HELPERS / 'wallpaper-apply'), '--generation', str(current)], calls)
            self.assertIn(['hyprctl', 'reload'], calls)
            self.assertIn([Path.home() / '.local/bin/dragon-orbit', 'reload'], calls)

        self.assertEqual(main.read_text() if main.exists() else None, config_text)
        for path, data in personal.items():
            self.assertEqual(path.read_bytes(), data)


if __name__ == '__main__':
    unittest.main()
