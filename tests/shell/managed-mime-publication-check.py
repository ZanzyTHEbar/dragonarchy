"""Exercise the installed MIME helper up to a mocked target rename."""
from hashlib import sha256
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


source = (Path(__file__).resolve().parents[2]
          / 'packages/theme-runtime/.local/libexec/dragon/mime-defaults')
loader = importlib.machinery.SourceFileLoader('mime_defaults', str(source))
spec = importlib.util.spec_from_loader(loader.name, loader)
mime = importlib.util.module_from_spec(spec)
loader.exec_module(mime)

PRIOR = b'# Keep exact bytes\n[Default Applications]\ntext/html=personal.desktop;\n'
ADDITION = b'image/png=imv.desktop;\n'


class MockPublication(Exception):
    """Stop at the target-write boundary even for admissible transactions."""


class ManagedMimePublication(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.home = Path(fixture.name)
        self.config = self.home / '.config'
        self.target = self.config / 'mimeapps.list'
        self.data = self.home / '.local/share'
        self.state = self.home / '.local/state'
        self.root = self.state / 'dragon/mime-defaults'
        (self.config / 'dragon').mkdir(parents=True)
        (self.config / 'dragon/mime-defaults.json').write_text(json.dumps({
            'image': {'types': ['image/png'], 'desktop_ids': ['imv.desktop']},
        }))
        (self.data / 'applications').mkdir(parents=True)
        (self.data / 'applications/imv.desktop').write_text(
            '[Desktop Entry]\nType=Application\nExec=fixture-viewer %f\nMimeType=image/png;\n')
        viewer = self.home / 'fixture-viewer'
        viewer.write_text('#!/bin/sh\nexit 99\n')
        viewer.chmod(0o700)
        self.target.write_bytes(PRIOR)
        self.target.chmod(0o640)
        env = patch.dict(os.environ, HOME=str(self.home), PATH=str(self.home), XDG_DATA_DIRS='')
        env.start()
        self.addCleanup(env.stop)

    def snapshot(self):
        try:
            fd = os.open(self.target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME)
        except FileNotFoundError:
            return None
        with os.fdopen(fd, 'rb') as stream:
            info = os.fstat(stream.fileno())
            return info, info.st_mtime_ns, info.st_ctime_ns, stream.read()

    def exercise(self, tamper=None, error=None):
        before = self.snapshot()
        sync_dir = mime.sync_dir
        tx = None

        def after_sync(path):
            nonlocal tx, before
            sync_dir(path)
            if path == self.root and (self.root / 'pending').exists():
                self.assertIsNone(tx)
                tx, = self.root.glob('tx-*')
                self.assertEqual(self.snapshot(), before)
                if tamper:
                    tamper(tx, self.root / 'pending')
                    # A fixture-only edit may model a writer after staging.
                    before = self.snapshot()

        with (patch.object(mime, 'sync_dir', side_effect=after_sync),
              patch.object(mime, 'rename', side_effect=MockPublication) as dispatch):
            if error:
                kind, message = error
                with self.assertRaisesRegex(kind, message):
                    mime.initialize(self.config, self.data, self.state)
                dispatch.assert_not_called()
            else:
                with self.assertRaises(MockPublication):
                    mime.initialize(self.config, self.data, self.state)
                dispatch.assert_called_once_with(tx / 'stage', self.target, 1 if before is None else 2)
                self.check_baseline(tx, before)
        self.assertIsNotNone(tx, 'must reach the pending receipt before injection')
        self.assertEqual(self.snapshot(), before)

    def check_baseline(self, tx, before):
        raw = (tx / 'intent.json').read_bytes()
        record = json.loads(raw)
        self.assertEqual(json.loads((self.root / 'pending').read_bytes()), {
            'transaction': tx.name, 'intent_sha256': sha256(raw).hexdigest(), 'phase': 'publish',
        })
        self.assertEqual(record['transaction'], tx.name)
        self.assertEqual(record['transaction_inode'], [tx.stat().st_dev, tx.stat().st_ino])
        config = self.config.stat()
        self.assertEqual(record['config_directory'],
                         [config.st_dev, config.st_ino, config.st_mode, config.st_uid, config.st_gid])
        if before is None:
            self.assertIsNone(record['old'])
            result = b'[Default Applications]\n' + ADDITION
        else:
            info, mtime, _, prior = before
            self.assertEqual(record['old'], {
                'identity': {'dev': info.st_dev, 'ino': info.st_ino, 'mode': info.st_mode,
                             'uid': info.st_uid, 'gid': info.st_gid, 'nlink': info.st_nlink,
                             'size': info.st_size, 'mtime_ns': mtime},
                'sha256': sha256(prior).hexdigest(),
            })
            result = prior + ADDITION
        self.assertEqual((tx / 'stage').read_bytes(), result)
        self.assertEqual(record['new']['sha256'], sha256(result).hexdigest())

    def test_valid_existing_baseline_is_admitted_only_to_mock_exchange(self):
        self.exercise()

    def test_valid_absence_is_admitted_only_to_mock_no_replace(self):
        self.target.unlink()
        self.exercise()

    def test_missing_intent_refuses(self):
        self.exercise(lambda tx, _: (tx / 'intent.json').unlink(),
                      (FileNotFoundError, r'intent\.json'))

    def test_missing_pending_refuses(self):
        self.exercise(lambda _, pending: pending.unlink(), (FileNotFoundError, '/pending'))

    def test_stale_pending_from_another_transaction_refuses(self):
        def stale(_, pending):
            pending.write_text(json.dumps({'transaction': 'tx-' + '0' * 32,
                                           'intent_sha256': '1' * 64, 'phase': 'publish'}))
        self.exercise(stale, (ValueError, 'Unexpected MIME publication artifacts'))

    def test_stale_baseline_after_preference_edit_refuses(self):
        def edit(_tx, _pending):
            self.target.write_bytes(PRIOR.replace(b'personal.desktop', b'new-choice.desktop'))
        self.exercise(edit, (ValueError, 'Preferences changed before publication'))

    def test_same_bytes_at_replacement_inode_refuse(self):
        def replace(_tx, _pending):
            replacement = self.target.with_suffix('.fixture')
            replacement.write_bytes(PRIOR)
            replacement.chmod(0o640)
            os.replace(replacement, self.target)
        self.exercise(replace, (ValueError, 'Preferences changed before publication'))

    def test_mismatched_on_disk_intent_with_original_pending_refuses(self):
        def mismatch(tx, _pending):
            intent = tx / 'intent.json'
            record = json.loads(intent.read_bytes())
            record['old']['sha256'] = sha256(b'not the prior preference').hexdigest()
            intent.write_text(json.dumps(record))
        self.exercise(mismatch, (ValueError, 'Unexpected MIME publication artifacts'))

    def test_mismatched_staged_result_refuses_even_with_matching_receipt(self):
        self.exercise(lambda tx, _: (tx / 'stage').write_bytes(b'changed'),
                      (ValueError, 'MIME transaction topology changed'))


if __name__ == '__main__':
    unittest.main()
