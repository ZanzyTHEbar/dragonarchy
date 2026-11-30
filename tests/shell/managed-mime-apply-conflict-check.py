"""Offline destination preservation at the desktop guarded-apply boundary."""
from contextlib import nullcontext
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'infra/chezmoi/lib'))
import guarded_apply


class ManagedMimeApplyConflict(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o022))
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.home = Path(fixture.name) / 'home'
        self.home.mkdir(mode=0o700)
        self.source = self.home / '.local/share/chezmoi'
        activation = b'dragonarchy-opencode-disabled-v1\n'
        self.write(self.source / guarded_apply.ACTIVATION, activation)
        self.owned = {guarded_apply.ACTIVATION: ('f', 0o644, hashlib.sha256(activation).hexdigest())}
        for layout in guarded_apply.CORE_PUBLICATIONS:
            data = f'# synthetic {layout.default}\n'.encode()
            staged = self.source / layout.source
            self.write(staged, data)
            staged.chmod(0o644)
            self.owned[staged.name] = ('f', '644', hashlib.sha256(data).hexdigest())
        self.write(self.source / 'dot_local/share/applications/imv.desktop', b'[Desktop Entry]\n')
        self.target = self.home / '.config/mimeapps.list'
        self.write(self.target, b'# Personal file\n[Default Applications]\ntext/html=personal.desktop;\n')
        self.desktop_target = self.home / '.local/share/applications/hyprland-mimeapps.list'
        self.write(self.desktop_target, b'[Removed Associations]\ntext/html=other.desktop;\n')

    @staticmethod
    def write(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(value)

    @staticmethod
    def snapshot(path):
        info = path.lstat()
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME)
        with os.fdopen(fd, 'rb') as stream:
            return info, stream.read()

    def dispatch(self, expected_error=None):
        # Only account, receipt/lock and child execution are substituted.
        # Neither chezmoi nor any installed post-apply helper can execute.
        argv = ['guarded_apply.py', '--user', 'fixture', '--home', str(self.home),
                '--source', str(self.source), '--source-generation', 'v1:' + 'b' * 64,
                '--desktop-stack', 'hyprland']
        identity = {'uid': os.geteuid(), 'source': str(self.source)}
        targets = (self.target, self.desktop_target)
        before = [self.snapshot(path) for path in targets]
        with (patch.object(sys, 'argv', argv),
              patch.object(guarded_apply, 'validate_identity', return_value=identity),
              patch.object(guarded_apply, 'source_lock', return_value=nullcontext()),
              patch.object(guarded_apply, 'verify_generation', return_value=self.owned),
              patch.object(guarded_apply.subprocess, 'run', return_value=None) as child):
            if expected_error:
                with self.assertRaisesRegex(ValueError, expected_error):
                    guarded_apply.main()
                child.assert_not_called()
            else:
                guarded_apply.main()
                self.assertEqual([Path(call.args[0][0]).name for call in child.call_args_list],
                                 ['chezmoi', 'mime-defaults', 'user-icon-cache', 'theme-bootstrap'])
        self.assertEqual([self.snapshot(path) for path in targets], before)

    def test_unjournaled_static_preference_cannot_run_before_mime_backup(self):
        path = self.source / 'dot_config/mimeapps.list'
        self.write(path, b'[Default Applications]\ntext/html=static.desktop;\n')
        before = self.snapshot(path)
        self.dispatch(r'Static source maps a runtime MIME preference: .*dot_config/mimeapps\.list')
        self.assertEqual(self.snapshot(path), before)

    def test_same_bytes_do_not_authorize_static_preference_mapping(self):
        path = self.source / 'dot_config/private_mimeapps.list'
        self.write(path, self.snapshot(self.target)[1])
        self.dispatch(r'Static source maps a runtime MIME preference: .*private_mimeapps\.list')

    def test_removal_template_and_defaults_are_not_runtime_inputs_from_source(self):
        for rel in ('dot_local/share/applications/remove_hyprland-mimeapps.list',
                    'dot_config/defaults.list.tmpl'):
            with self.subTest(rel=rel):
                path = self.source / rel
                self.write(path, b'')
                self.dispatch(r'Static source maps a runtime MIME preference')
                path.unlink()

    def test_exact_ancestor_cannot_remove_unrepresented_preference(self):
        path = self.source / 'dot_local/share/exact_applications'
        path.mkdir()
        self.dispatch(r'Unsafe source ancestor of runtime MIME preferences: .*exact_applications')
        self.assertTrue(path.is_dir())

    def test_unrepresented_personal_preferences_are_left_to_the_runtime_helper(self):
        self.dispatch()


if __name__ == '__main__':
    unittest.main()
