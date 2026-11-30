"""Test theme file admission without running publication or rollback."""

import ast
from contextlib import ExitStack
import hashlib
import os
from pathlib import Path
import runpy
import stat
import tempfile
import unittest
from unittest.mock import patch


ENGINE = Path(__file__).resolve().parents[2] / 'packages/theme-runtime/.local/bin/theme-bootstrap'
LIVE = ENGINE.parents[4] / 'scripts/theme-manager/lib/live.py'
ADMIT = runpy.run_path(str(ENGINE))['file_rollback_admission']


def function(path, name):
    return next(node for node in ast.parse(path.read_text()).body
                if isinstance(node, ast.FunctionDef) and node.name == name)


def snapshot(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(info.st_mode):
        content = os.readlink(path)
    elif stat.S_ISREG(info.st_mode):
        content = path.read_bytes()
    else:
        content = None
    # Reading can update atime; compare identity, write metadata and contents.
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns, content)


class RollbackAdmissionCases:
    root = '.config'

    def setUp(self):
        home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.target = home / self.root / self.leaf
        self.target.parent.mkdir(parents=True)
        self.stage = self.target.parent / '.theme-recovery-fixture'
        self.stage.mkdir(mode=0o700)
        self.backup = self.stage / 'old'
        self.target.write_bytes(self.new)
        self.published = self.target.lstat()
        self.prior_sha256 = hashlib.sha256(self.old).hexdigest()
        self.backup.write_bytes(self.old)
        self.saved = self.backup.lstat()

    def admit(self, expected):
        paths = (self.target.parent, self.stage, self.target, self.backup)
        before = [snapshot(path) for path in paths]
        open_file = os.open

        def read_only_open(path, flags, *args, **kwargs):
            forbidden = os.O_ACCMODE | os.O_CREAT | os.O_TRUNC | os.O_APPEND
            self.assertFalse(flags & forbidden, f'write open at admission: {path}')
            return open_file(path, flags, *args, **kwargs)

        with ExitStack() as guards:
            for mutator in ('replace', 'rename', 'link', 'unlink', 'symlink', 'mkdir', 'rmdir',
                            'chmod', 'chown', 'utime', 'write', 'fsync'):
                guards.enter_context(patch.object(os, mutator, side_effect=AssertionError(mutator)))
            for mutator in ('write_bytes', 'write_text', 'open'):
                guards.enter_context(patch.object(Path, mutator, side_effect=AssertionError(mutator)))
            guards.enter_context(patch.object(os, 'open', side_effect=read_only_open))
            guards.enter_context(patch('subprocess.Popen', side_effect=AssertionError('child dispatch')))
            guards.enter_context(patch('shutil.rmtree', side_effect=AssertionError('cleanup')))
            actual = ADMIT(self.target, self.published, self.new, self.backup, self.saved, self.prior_sha256)
        self.assertEqual([snapshot(path) for path in paths], before)
        self.assertIs(actual, expected)

    def test_valid_saved_file_passes_admission(self):
        self.admit(True)

    def test_missing_saved_file_refuses(self):
        self.backup.unlink()
        self.admit(False)

    def test_same_saved_bytes_at_wrong_inode_refuse(self):
        replacement = self.stage / 'replacement'
        replacement.write_bytes(self.old)
        os.utime(replacement, ns=(self.saved.st_atime_ns, self.saved.st_mtime_ns))
        replacement.replace(self.backup)
        self.assertNotEqual(self.backup.lstat().st_ino, self.saved.st_ino)
        self.admit(False)

    def test_wrong_saved_bytes_at_witnessed_inode_refuse(self):
        # Model an incorrect staged copy already present when its stat was
        # captured. The digest comes from the original, not the staged copy.
        self.backup.write_bytes(b'!' + self.old[1:])
        self.saved = self.backup.lstat()
        self.admit(False)

    def test_stale_published_bytes_at_same_inode_refuse(self):
        self.target.write_bytes(b'!' + self.new[1:])
        os.utime(self.target, ns=(self.published.st_atime_ns, self.published.st_mtime_ns))
        self.assertEqual(self.target.lstat().st_ino, self.published.st_ino)
        self.admit(False)

    def test_same_published_bytes_at_wrong_inode_refuse(self):
        replacement = self.stage / 'replacement'
        replacement.write_bytes(self.new)
        os.utime(replacement, ns=(self.published.st_atime_ns, self.published.st_mtime_ns))
        replacement.replace(self.target)
        self.assertNotEqual(self.target.lstat().st_ino, self.published.st_ino)
        self.admit(False)

    def test_missing_published_file_refuses(self):
        self.target.unlink()
        self.admit(False)

    def test_recorded_absence_passes_only_without_backup(self):
        self.backup.unlink()
        self.saved = None
        self.admit(False)
        self.prior_sha256 = None
        self.admit(True)
        self.backup.write_bytes(self.old)
        self.admit(False)

    def test_saved_link_verifies_link_text_not_referent(self):
        self.backup.unlink()
        self.backup.symlink_to('missing-referent')
        self.saved = self.backup.lstat()
        self.prior_sha256 = hashlib.sha256(b'missing-referent').hexdigest()
        self.admit(True)
        self.prior_sha256 = hashlib.sha256(b'wrong-original-link').hexdigest()
        self.admit(False)


class ThemePaletteRollbackAdmission(RollbackAdmissionCases, unittest.TestCase):
    leaf = 'hypr/colors-theme.lua'
    old = b'-- original compositor palette\n'
    new = b'-- published compositor palette\n'


class Gtk3CssRollbackAdmission(RollbackAdmissionCases, unittest.TestCase):
    leaf = 'gtk-3.0/gtk.css'
    old = b'@define-color accent #123456;\n'
    new = b'@define-color accent #654321;\n'


class Gtk4CssRollbackAdmission(RollbackAdmissionCases, unittest.TestCase):
    leaf = 'gtk-4.0/gtk.css'
    old = b'@define-color accent #123456;\n'
    new = b'@define-color accent #654321;\n'

    def test_changed_saved_bytes_after_capture_refuse(self):
        self.backup.write_bytes(b'!' + self.old[1:])
        os.utime(self.backup, ns=(self.saved.st_atime_ns, self.saved.st_mtime_ns))
        self.assertEqual(self.backup.lstat().st_ino, self.saved.st_ino)
        self.admit(False)

    def test_managed_post_apply_selects_bootstrap_mode(self):
        root = ENGINE.parents[4]
        manifest = (root / 'infra/chezmoi/manifests/session-core.manifest').read_text().splitlines()
        self.assertIn('exclude||dot_config/gtk-4.0/gtk.css', manifest)
        self.assertIn('required|packages/theme-runtime/.local/bin/theme-bootstrap|dot_local/bin/theme-bootstrap',
                      manifest)
        guard = ast.parse((root / 'infra/chezmoi/lib/guarded_apply.py').read_text())
        hook = next(node for node in ast.walk(guard) if isinstance(node, ast.If)
                    and ast.unparse(node.test) == "args.desktop_stack == 'hyprland'"
                    and 'theme-bootstrap' in ast.unparse(node))
        self.assertEqual(ast.unparse(hook.body[-1]),
                         "subprocess.run([str(home / '.local/bin/theme-bootstrap')], check=True, "
                         "env={**env, 'XDG_CONFIG_HOME': str(home / '.config')})")
        main = function(ENGINE, 'main')
        self.assertIn("mode, slug = ('bootstrap', None)", [ast.unparse(node) for node in main.body])
        self.assertTrue(any(isinstance(node, ast.If) and ast.unparse(node.test) == 'live_args is None'
                            and ast.unparse(node.body[0]) == 'prepare(config, mode, slug)'
                            for node in ast.walk(main)))


class RenderedConsumerRollbackAdmission(RollbackAdmissionCases, unittest.TestCase):
    leaf = 'kitty/colors.conf'
    old = b'foreground #123456\n'
    new = b'foreground #654321\n'


class LiveSettingsRollbackAdmission(RollbackAdmissionCases, unittest.TestCase):
    leaf = 'gtk-4.0/settings.ini'
    old = b'[Settings]\ngtk-theme-name=Old\n'
    new = b'[Settings]\ngtk-theme-name=New\n'


class PaletteIdentityRollbackAdmission(RollbackAdmissionCases, unittest.TestCase):
    leaf = 'current/.published-palette'
    old = hashlib.sha256(b'old palette').hexdigest().encode()
    new = hashlib.sha256(b'new palette').hexdigest().encode()


class ProtectedHokumRollbackAdmission(RollbackAdmissionCases, unittest.TestCase):
    leaf = 'current/.dragon-hokum-theme.owner'
    old = b'dragonarchy-hokum-theme-v1\n' + b'a' * 64 + b'\n'
    new = b'dragonarchy-hokum-theme-v1\n' + b'b' * 64 + b'\n'


class LiveMetadataRollbackAdmission(RollbackAdmissionCases, unittest.TestCase):
    root = '.local/state'
    leaf = 'dragon/theme-manager/preview-session.json'
    old = b'{"version": 1, "active": false}\n'
    new = b'{"version": 1, "active": true, "generation": "/old", "background": null}\n'


class HistoryRollbackAdmission(RollbackAdmissionCases, unittest.TestCase):
    root = '.local/state'
    leaf = 'dragon/theme-manager/previous-generation'
    old = b'/config/current/.theme-snapshots/previous/theme'
    new = b'/config/current/.theme-snapshots/published/theme'


class PublicationWiring(unittest.TestCase):
    def test_prepare_guards_every_published_file_before_either_mutation(self):
        prepare = function(ENGINE, 'prepare')
        statements = list(ast.walk(prepare))
        assignments = [ast.unparse(node) for node in statements if isinstance(node, ast.Assign)]
        for version in ('3', '4'):
            with self.subTest(gtk=version):
                leaf = f'gtk-{version}.0/gtk.css'
                self.assertIn(f'gtk{version}_css = config / {leaf!r}', assignments)
                self.assertTrue(any(line.startswith('outputs = ') and f'gtk{version}_css: {leaf!r}' in line
                                    for line in assignments))
        preparation = next(node for node in statements if isinstance(node, ast.For)
                           and ast.unparse(node.iter) == 'publications.items()')
        witnesses = next(node for node in preparation.body if isinstance(node, ast.Assign)
                         and ast.unparse(node.targets[0]) == 'witnessed[path]')
        index = preparation.body.index(witnesses)
        before, after = preparation.body[:index], preparation.body[index + 1:]
        self.assertIn('previous, previous_content = protected[path] or (None, None)',
                      ast.unparse(ast.Module(body=before)))
        self.assertIn('previous_content = read_entry(path, previous)', ast.unparse(ast.Module(body=before)))
        self.assertIn('backup.write_bytes(previous_content)', ast.unparse(ast.Module(body=after)))
        self.assertIn('backup.symlink_to(previous_content)', ast.unparse(ast.Module(body=after)))
        self.assertEqual(ast.unparse(after[-1]), 'pending[path] = (new, backup, previous)')
        self.assertEqual(ast.unparse(witnesses),
                         'witnessed[path] = hashlib.sha256(os.fsencode(previous_content)).hexdigest() '
                         'if previous is not None else None')
        records = next(node for node in statements if isinstance(node, ast.For)
                       and ast.unparse(node.iter) == 'pending.items()'
                       and ast.unparse(node.target) == '(path, (_, backup, previous))')
        self.assertIn("info = backup.lstat() if kind != 'absent' else None",
                      [ast.unparse(node) for node in records.body])
        self.assertIn('backup_entries[path] = info', [ast.unparse(node) for node in records.body])
        self.assertIn("'prior_sha256': witnessed[path]", ast.unparse(records.body[-1]))
        self.assertIn("'backup_identity':", ast.unparse(records.body[-1]))
        self.assertTrue(any(line.startswith('manifest = ') and "'outputs': records" in line
                            for line in assignments))
        publication = next(node for node in statements if isinstance(node, ast.For)
                           and ast.unparse(node.iter) == 'pending.items()'
                           and ast.unparse(node.target) == '(path, (new, _, previous))')
        self.assertEqual(ast.unparse(publication.body[0]), 'new_stat = new.lstat()')
        self.assertEqual(ast.unparse(publication.body[-1]),
                         'published.append((path, new_stat, publications[path]))')

        handler = next(node for node in statements if isinstance(node, ast.ExceptHandler)
                       and isinstance(node.type, ast.Name) and node.type.id == 'Exception')
        loop = next(node for node in handler.body if isinstance(node, ast.For)
                    and ast.unparse(node.iter) == 'reversed(published)')
        admission = loop.body[0].body
        expected = ast.parse('''
backup = pending[path][1]
saved = backup_entries[path]
if not file_rollback_admission(path, expected, content, backup, saved, witnessed[path]):
    conflicts.append(path)
    continue
if saved is not None:
    os.replace(backup, path)
else:
    path.unlink()
''').body
        self.assertEqual([ast.dump(node) for node in admission], [ast.dump(node) for node in expected])
        conflict = next(node for node in handler.body if isinstance(node, ast.If)
                        and ast.unparse(node.test) == 'conflicts')
        self.assertIn("mark_recovery('rollback-incomplete')", ast.unparse(conflict))
        self.assertFalse(any(ast.unparse(node) == 'retain_recovery = False' for node in ast.walk(conflict)))
        self.assertIsInstance(conflict.body[-1], ast.Raise)

    def test_file_producers_and_live_callers_feed_the_same_handler(self):
        prepare = function(ENGINE, 'prepare')
        nodes = list(ast.walk(prepare))
        rendered = next(node for node in nodes if isinstance(node, ast.For)
                        and ast.unparse(node.iter) == 'outputs.items()')
        self.assertIn('publications[path] = asset.read_bytes()', ast.unparse(rendered))
        self.assertIn('publications[path] = gtk_settings', ast.unparse(rendered))
        wlogout = next(node for node in rendered.body if isinstance(node, ast.If)
                       and ast.unparse(node.test) == "relative == 'wlogout.live'")
        self.assertEqual(ast.unparse(wlogout.body[1]), 'if not asset.exists():\n    continue')
        base = next(node for node in prepare.body if isinstance(node, ast.Assign)
                    and ast.unparse(node.targets[0]) == 'outputs')
        for leaf in ('kitty/colors.conf', 'btop/themes/current.theme', 'clipse/custom_theme.json',
                     'walker/themes/current/style.css', 'quiet-orbit/palette.plm'):
            self.assertIn(f'config / {leaf!r}', ast.unparse(base))
        source = ast.unparse(prepare)
        for write in ('publications[published_palette]', 'publications[hokum_output]',
                      'publications[hokum_owner]', 'publications.update(metadata or {})',
                      'publications[history[0]]', 'publications[history[1]]', 'publications[history[2]]'):
            self.assertIn(write, source)
        live = next(node for node in prepare.body if isinstance(node, ast.If)
                    and ast.unparse(node.test) == 'live_settings')
        for leaf in ("f'gtk-{version}/settings.ini'", "'zsh/autosuggest-theme.zsh'", "'wlogout/wlogout.css'"):
            self.assertIn(f'outputs[config / {leaf}]', ast.unparse(live))
        history = next(node for node in prepare.body if isinstance(node, ast.If)
                       and ast.unparse(node.test) == "mode != 'bootstrap'")
        self.assertIn("state = state / 'dragon/theme-manager'", ast.unparse(history))
        self.assertIn("('prev-theme', 'recent-themes', 'previous-generation')", ast.unparse(history))
        self.assertIn("root /= 'dragon/theme-manager'", ast.unparse(function(LIVE, 'state')))
        self.assertIn("live['command'](sys.modules[__name__], config, live_args)",
                      ast.unparse(function(ENGINE, 'main')))
        plan = ast.unparse(function(LIVE, 'selection_plan'))
        for mode in ("mode, target = ('set', identifier)", "mode = 'preview'", "mode = 'restore'",
                     "mode = 'undo'", "target = str(previous)"):
            self.assertIn(mode, plan)
        select = ast.unparse(function(LIVE, 'select'))
        self.assertIn('undo_entries, plan = selection_plan(api, config, root, action, identifier)', select)
        self.assertIn('mode, target, metadata, history_from, preview, old, old_bg, records = plan', select)
        self.assertIn("action in ('set', 'apply', 'preview', 'undo', 'revert')",
                      ast.unparse(function(LIVE, 'command')))
        self.assertIn('theme-bootstrap" live undo "$@"', (LIVE.parent.parent / 'theme-undo').read_text())
        for name, mode in (('select', 'mode'), ('command', "'commit'")):
            fn = function(LIVE, name)
            calls = [node for node in ast.walk(fn) if isinstance(node, ast.Call)
                     and ast.unparse(node.func) == 'api.prepare']
            self.assertEqual(len(calls), 1)
            self.assertEqual(ast.unparse(calls[0].args[1]), mode)
            keywords = {kw.arg: ast.unparse(kw.value) for kw in calls[0].keywords}
            self.assertEqual(keywords['live_settings'], 'True')
            self.assertEqual(keywords['metadata'], 'metadata')
            for leaf in ('theme-backgrounds.json', 'preview-session.json', 'prev-background'):
                self.assertIn(f'root / {leaf!r}', plan if name == 'select' else ast.unparse(fn))

    def test_selection_and_initialized_defaults_keep_separate_live_checks(self):
        prepare = function(ENGINE, 'prepare')
        nodes = list(ast.walk(prepare))
        source = ast.unparse(prepare)
        self.assertIn('old = read_entry(current, selection)', source)
        self.assertIn("'previous_selection': old", source)
        self.assertIn("'initialized_defaults': [str(path) for path in default_pending]", source)
        init = next(node for node in nodes if isinstance(node, ast.For)
                    and ast.unparse(node.iter) == 'default_pending.items()')
        self.assertEqual([ast.unparse(node) for node in init.body],
                         ['new_stat = new.lstat()', 'os.link(new, path)',
                          'initialized.append((path, new_stat, defaults[path]))'])
        defaults = next(node for node in nodes if isinstance(node, ast.For)
                        and ast.unparse(node.iter) == 'reversed(initialized)')
        self.assertIn('if still_ours(path, expected, content):\n            path.unlink()', ast.unparse(defaults))
        selection = next(node for node in nodes if isinstance(node, ast.If)
                         and ast.unparse(node.test) == 'selection_published')
        self.assertEqual(ast.unparse(selection.body[0].body[1]),
                         'if old is not None:\n    restore_link.symlink_to(old)')
        guard = selection.body[0].body[-1]
        self.assertEqual(ast.unparse(guard.test), 'not still_ours(current, selection_published_stat, str(ready))')
        self.assertEqual(ast.unparse(guard.orelse[0]),
                         'if old is None:\n    current.unlink()\nelse:\n    os.replace(restore_link, current)')


if __name__ == '__main__':
    unittest.main()
