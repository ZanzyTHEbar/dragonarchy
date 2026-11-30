"""Exercise installed Undo admission without invoking the CLI or publication."""

import ast
from contextlib import ExitStack, contextmanager
import hashlib
import os
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
ENGINE_PATH = ROOT / 'packages/theme-runtime/.local/bin/theme-bootstrap'
ENGINE = runpy.run_path(str(ENGINE_PATH))
LIVE = runpy.run_path(str(ROOT / 'scripts/theme-manager/lib/live.py'))
PALETTE = (b'$background = rgba(112233)\n$foreground = rgba(ffffff)\n'
           b'$accent = rgba(667788)\n$green = rgba(00ff00)\n'
           b'$comment = rgba(888888)\n$yellow = rgba(ffff00)\n')


class AdmissionPassed(Exception):
    pass


class UndoAdmission(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.config = self.home / 'config'
        self.state = self.home / 'state'
        self.history = self.state / 'dragon/theme-manager'
        self.history.mkdir(parents=True)
        self.enterContext(patch.dict(os.environ, {'XDG_STATE_HOME': str(self.state)}))
        self.current = self.config / 'current/theme'
        self.active = self.snapshot('active', PALETTE)
        self.backup = self.snapshot('backup', PALETTE.replace(b'112233', b'334455'))
        self.input = self.backup.parent / 'input'
        self.captured = self.input / 'hyprland-palette.conf'
        self.saved = self.backup / self.captured.name
        self.source = self.config / 'themes/backup' / self.captured.name
        self.current.symlink_to(self.active)
        self.previous = self.history / 'previous-generation'
        self.previous.write_text(str(self.backup))
        self.preview = self.history / 'preview-session.json'
        self.colors = self.config / 'hypr/colors-theme.lua'
        self.colors.parent.mkdir()
        self.colors.write_bytes(ENGINE['lua_palette'](PALETTE))
        self.receipt = self.current.parent / '.published-palette'
        self.receipt.write_text(hashlib.sha256(self.colors.read_bytes()).hexdigest())
        self.api = SimpleNamespace(**ENGINE)

    def snapshot(self, name, palette):
        directory = self.current.parent / '.theme-snapshots' / name
        generation = directory / name
        generation.mkdir(parents=True)
        source = self.config / 'themes' / name
        source.mkdir(parents=True)
        (source / 'hyprland-palette.conf').write_bytes(palette)
        (directory / 'source').write_text(str(source))
        (generation / 'hyprland-palette.conf').write_bytes(palette)
        (directory / 'input').mkdir()
        (directory / 'input/hyprland-palette.conf').write_bytes(palette)
        return generation

    def tree(self):
        result = {}
        for path in self.home.rglob('*'):
            info = path.lstat()
            content = (os.readlink(path) if path.is_symlink() else
                       path.read_bytes() if path.is_file() else None)
            result[path] = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
                            info.st_mtime_ns, info.st_ctime_ns, content)
        return result

    @contextmanager
    def read_only(self):
        before = self.tree()
        real_open = os.open
        path_open = Path.open

        def safe_open(path, flags, *args, **kwargs):
            self.assertFalse(flags & (os.O_ACCMODE | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
            self.assertNotEqual(path, self.source, 'must not read the mutable source palette')
            return real_open(path, flags, *args, **kwargs)

        def safe_path_open(path, mode='r', *args, **kwargs):
            self.assertIn(mode, ('r', 'rb'))
            self.assertNotEqual(path, self.source, 'must not read the mutable source palette')
            return path_open(path, mode, *args, **kwargs)

        try:
            with ExitStack() as stack:
                for name in ('mkdir', 'replace', 'rename', 'link', 'symlink', 'unlink',
                             'rmdir', 'chmod', 'write', 'fsync'):
                    stack.enter_context(patch.object(os, name, side_effect=AssertionError(name)))
                stack.enter_context(patch.object(os, 'open', side_effect=safe_open))
                stack.enter_context(patch.object(Path, 'open', safe_path_open))
                stack.enter_context(patch('fcntl.flock', side_effect=AssertionError('lock')))
                stack.enter_context(patch('subprocess.Popen', side_effect=AssertionError('dispatch')))
                stack.enter_context(patch('tempfile.TemporaryDirectory', side_effect=AssertionError('staging')))
                stack.enter_context(patch('tempfile.mkdtemp', side_effect=AssertionError('staging')))
                yield
        finally:
            self.assertEqual(self.tree(), before)

    def handoff(self):
        with patch.object(self.api, 'prepare', side_effect=AdmissionPassed) as prepare, self.read_only():
            with self.assertRaises(AdmissionPassed):
                LIVE['command'](self.api, self.config, ['undo'])
        return prepare.call_args

    def refuses_live(self, pattern):
        with patch.object(self.api, 'prepare', side_effect=AssertionError('prepare')), self.read_only():
            with self.assertRaisesRegex(ValueError, pattern):
                LIVE['undo_preflight'](self.api, self.config, [])
            with self.assertRaisesRegex(ValueError, pattern):
                LIVE['command'](self.api, self.config, ['undo'])

    def refuses_both_targets(self, pattern):
        self.refuses_live(pattern)
        # Preview Undo must not substitute the otherwise valid normal history.
        self.previous.write_text(str(self.active))
        self.activate_preview()
        self.refuses_live(pattern)

    def activate_preview(self):
        self.preview.write_bytes(LIVE['encode']({
            'version': 1, 'active': True, 'generation': str(self.backup), 'background': None,
        }))

    def replace_equal(self, path):
        replacement = self.home / 'replacement'
        if path.is_symlink():
            replacement.symlink_to(path.readlink())
        else:
            replacement.write_bytes(path.read_bytes())
        replacement.replace(path)

    def test_normal_and_preview_valid_handoffs_use_exact_backup_not_mutable_source(self):
        self.source.write_bytes(b'not a palette anymore\n')
        # The selected generation is live corroboration, not the Undo backup.
        active_input = self.active.parent / 'input'
        (active_input / self.captured.name).unlink()
        active_input.rmdir()
        for preview in (False, True):
            with self.subTest(preview=preview):
                if preview:
                    self.activate_preview()
                with self.read_only():
                    observed = LIVE['undo_preflight'](self.api, self.config, ['--no-gui'])
                call = self.handoff()
                self.assertEqual(call.args, (self.config, 'restore' if preview else 'undo', str(self.backup)))
                handed_off = call.kwargs['undo_entries']
                self.assertEqual(handed_off.keys(), observed.keys())
                for path, info in observed.items():
                    self.assertTrue(ENGINE['same_entry'](info, handed_off[path]), path)
                for path in (self.input, self.captured, self.saved):
                    self.assertIn(path, observed)
                self.assertNotIn(self.source, observed)

    def test_missing_state_does_not_get_created(self):
        self.previous.unlink()
        self.history.rmdir()
        self.refuses_live('No managed previous generation')

    def test_missing_retained_palette_refuses(self):
        (self.backup / 'hyprland-palette.conf').unlink()
        self.refuses_live('Missing or conflicting Undo evidence')

    def test_missing_input_refuses_even_with_matching_mutable_source(self):
        self.captured.unlink()
        self.input.rmdir()
        self.refuses_both_targets('Undo requires a captured input directory')

    def test_symlinked_input_directory_refuses(self):
        self.captured.unlink()
        self.input.rmdir()
        self.input.symlink_to(self.source.parent)
        self.refuses_both_targets('Undo requires a captured input directory')

    def test_missing_captured_palette_refuses(self):
        self.captured.unlink()
        self.refuses_both_targets('Missing or conflicting Undo evidence')

    def test_nonregular_captured_palette_refuses(self):
        self.captured.unlink()
        self.captured.mkdir()
        self.refuses_both_targets('Missing or conflicting Undo evidence')

    def test_symlinked_captured_palette_refuses(self):
        self.captured.unlink()
        self.captured.symlink_to(self.source)
        self.refuses_both_targets('Missing or conflicting Undo evidence')

    def test_hardlinked_captured_palette_is_not_independent(self):
        self.captured.unlink()
        os.link(self.saved, self.captured)
        self.refuses_both_targets('Missing or conflicting Undo evidence')

    def test_identically_malformed_palettes_refuse(self):
        for path in (self.saved, self.captured):
            path.write_bytes(b'$background = rgba(112233)\n')
        self.refuses_both_targets('Missing required compositor colors')

    def test_retained_palette_not_matching_valid_capture_refuses(self):
        self.saved.write_bytes(PALETTE)
        self.refuses_both_targets('differs from its captured input')

    def test_foreign_generation_with_valid_palette_refuses(self):
        alias = self.backup.with_name('alias')
        alias.symlink_to(self.backup)
        self.previous.write_text(str(alias))
        self.refuses_live('Not a retained managed generation')

    def test_stale_live_receipt_refuses(self):
        self.receipt.write_text('0' * 64)
        self.refuses_live('Live palette no longer matches')

    def test_missing_live_receipt_refuses(self):
        self.receipt.unlink()
        self.refuses_live('Missing or conflicting Undo evidence')

    def test_live_palette_and_receipt_from_wrong_generation_refuse(self):
        self.activate_preview()
        changed = ENGINE['lua_palette']((self.backup / 'hyprland-palette.conf').read_bytes())
        self.colors.write_bytes(changed)
        self.receipt.write_text(hashlib.sha256(changed).hexdigest())
        self.refuses_live('Live palette no longer matches')

    def test_normal_history_redirect_invalidates_handoff(self):
        call = self.handoff()
        self.previous.write_text(str(self.active))
        with self.read_only(), self.assertRaisesRegex(ValueError, 'previous-generation'):
            ENGINE['expect_entry'](self.previous, call.kwargs['undo_entries'][self.previous])

    def test_byte_equal_replacements_invalidate_preview_handoff(self):
        self.activate_preview()
        for path in (self.current, self.preview, self.colors, self.saved, self.captured):
            with self.subTest(path=path):
                call = self.handoff()
                self.replace_equal(path)
                with self.read_only(), self.assertRaisesRegex(ValueError, 'changed during preparation'):
                    ENGINE['expect_entry'](path, call.kwargs['undo_entries'][path])

    def test_installed_entry_orders_preflight_and_handoff_checks_before_writes(self):
        engine = ast.parse(ENGINE_PATH.read_text())
        functions = {node.name: node for node in engine.body if isinstance(node, ast.FunctionDef)}

        def line(function, expression):
            return min(node.lineno for node in ast.walk(functions[function])
                       if isinstance(node, ast.Call) and ast.unparse(node.func) == expression)

        preflight = line('main', "live['undo_preflight']")
        for effect in ('directory', 'os.open', 'fcntl.flock', "live['command']"):
            self.assertLess(preflight, line('main', effect))
        self.assertLess(line('main', 'fcntl.flock'), line('main', 'expect_entry'))
        self.assertLess(line('main', 'expect_entry'), line('main', "live['command']"))
        self.assertLess(line('prepare', 'expect_entry'),
                        next(node.lineno for node in ast.walk(functions['prepare'])
                             if isinstance(node, ast.Call) and ast.unparse(node) == 'directory(parent)'))


if __name__ == '__main__':
    unittest.main()
