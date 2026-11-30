"""Offline admission checks; never call the MIME recovery executor."""
import hashlib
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

OLD = b'[Default Applications]\ntext/html=personal.desktop;\n'
NEW = OLD + b'image/png=imv.desktop;\n'
NEW_FROM_ABSENCE = b'[Default Applications]\nimage/png=imv.desktop;\n'


def snapshot(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        return info, info.st_mtime_ns, info.st_ctime_ns, stream.read()


def file_evidence(path):
    info, _, _, content = snapshot(path)
    return {
        'identity': {key: getattr(info, 'st_' + key) for key in
                     ('dev', 'ino', 'mode', 'uid', 'gid', 'nlink', 'size', 'mtime_ns')},
        'sha256': hashlib.sha256(content).hexdigest(),
    }


def directory_evidence(path):
    info = path.lstat()
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid]


def control(path, content):
    path.write_bytes(content)
    path.chmod(0o600)


def encoded(record):
    return (json.dumps(record, sort_keys=True) + '\n').encode()


class ManagedMimeRollbackAdmission(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, HOME=str(self.home)))
        self.config = self.home / '.config'
        self.config.mkdir()
        self.target = self.config / 'mimeapps.list'
        self.data = self.home / '.local/share'
        self.data.mkdir(parents=True)
        self.state = self.home / '.local/state'
        self.root = self.state / 'dragon/mime-defaults'
        self.root.parent.mkdir(mode=0o700, parents=True)
        self.root.mkdir(mode=0o700)
        control(self.root / 'FORMAT', b'dragonarchy-mime-defaults-v1\n')
        self.tx = self.root / ('tx-' + '1' * 32)
        self.stage = self.tx / 'stage'
        self.intent = self.tx / 'intent.json'
        self.published = self.tx / 'published'
        self.pending = self.root / 'pending'

    def published_fixture(self, *, prior_absence=False):
        # Construct the already-published orientation directly; no helper
        # publication, exchange, rollback, or recovery is executed.
        control(self.target, NEW_FROM_ABSENCE if prior_absence else NEW)
        self.tx.mkdir(mode=0o700)
        if not prior_absence:
            control(self.stage, OLD)
        record = {
            'schema': 'dragonarchy-mime-update-v1',
            'transaction': self.tx.name,
            'transaction_inode': directory_evidence(self.tx)[:2],
            'uid': os.geteuid(),
            'home': str(self.home),
            'config': str(self.config),
            'data': str(self.data),
            'state': str(self.state),
            'config_directory': directory_evidence(self.config),
            'state_root': directory_evidence(self.root),
            'old': None if prior_absence else file_evidence(self.stage),
            'new': file_evidence(self.target),
        }
        raw = encoded(record)
        control(self.intent, raw)
        control(self.published, encoded({
            'transaction': self.tx.name,
            'intent_sha256': hashlib.sha256(raw).hexdigest(),
            'phase': 'publish',
        }))
        return record

    def evidence(self):
        return (snapshot(self.target), {str(path.relative_to(self.root)): (
            directory_evidence(path) if path.is_dir() else snapshot(path)
        ) for path in self.root.rglob('*')})

    def admit(self, error=None):
        before = self.evidence()
        with (patch.object(mime, 'rename', side_effect=AssertionError('rename at admission')),
              patch.object(mime, 'write_control', side_effect=AssertionError('write at admission')),
              patch.object(mime, 'sync_dir', side_effect=AssertionError('sync at admission')),
              patch.object(mime, 'sync_file', side_effect=AssertionError('sync at admission')),
              patch.object(mime, 'end_pending', side_effect=AssertionError('finalize at admission'))):
            try:
                args = ('rollback', self.tx.name, self.config, self.data, self.state)
                if error is None:
                    return mime.recovery_admission(*args)
                with self.assertRaisesRegex(ValueError, error):
                    mime.recovery_admission(*args)
            finally:
                self.assertEqual(self.evidence(), before)

    def overwrite_contents_only(self, path):
        before = file_evidence(path)
        info, _, _, content = snapshot(path)
        path.write_bytes(b'!' + content[1:])
        os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns))
        after = file_evidence(path)
        self.assertEqual(after['identity'], before['identity'])
        self.assertNotEqual(after['sha256'], before['sha256'])

    def test_missing_saved_baseline_refuses(self):
        self.published_fixture()
        self.stage.unlink()
        self.admit('preference or retained inode changed')

    def test_stale_live_target_on_same_inode_refuses(self):
        self.published_fixture()
        self.overwrite_contents_only(self.target)
        self.admit('preference or retained inode changed')

    def test_stale_saved_baseline_on_same_inode_refuses(self):
        self.published_fixture()
        self.overwrite_contents_only(self.stage)
        self.admit('preference or retained inode changed')

    def test_same_saved_bytes_at_wrong_inode_refuse(self):
        record = self.published_fixture()
        with self.stage.open('rb'):  # pin the old inode so it cannot be reused
            self.stage.unlink()
            control(self.stage, OLD)
            os.utime(self.stage, ns=(0, record['old']['identity']['mtime_ns']))
            replacement = file_evidence(self.stage)
            self.assertNotEqual(replacement['identity'].pop('ino'),
                                record['old']['identity']['ino'])
            del record['old']['identity']['ino']
            self.assertEqual(replacement, record['old'])
        self.admit('preference or retained inode changed')

    def test_other_transaction_pending_refuses_even_with_correct_saved_inode(self):
        self.published_fixture()
        marker = json.loads(self.published.read_bytes())
        marker['transaction'] = 'tx-' + '2' * 32
        control(self.pending, encoded(marker))
        self.admit('Another or incomplete MIME transaction is pending')

    def test_mismatched_intent_digest_refuses_even_with_correct_saved_inode(self):
        record = self.published_fixture()
        control(self.intent, encoded(record) + b'\n')
        self.admit('No completed unchanged MIME publication')

    def test_wrong_transaction_inode_refuses_even_with_matching_marker(self):
        record = self.published_fixture()
        record['transaction_inode'][1] += 1
        raw = encoded(record)
        control(self.intent, raw)
        marker = json.loads(self.published.read_bytes())
        marker['intent_sha256'] = hashlib.sha256(raw).hexdigest()
        control(self.published, encoded(marker))
        self.admit('MIME transaction identity differs')

    def test_unrelated_retained_history_requires_its_own_backup(self):
        self.published_fixture()
        other = self.root / ('tx-' + '2' * 32)
        other.mkdir(mode=0o700)
        other_stage = other / 'stage'
        control(other_stage, b'# Earlier personal defaults\n')
        record = json.loads(self.intent.read_bytes())
        record['transaction'] = other.name
        record['transaction_inode'] = directory_evidence(other)[:2]
        record['new'] = record['old']
        record['old'] = file_evidence(other_stage)
        raw = encoded(record)
        control(other / 'intent.json', raw)
        control(other / 'published', encoded({
            'transaction': other.name,
            'intent_sha256': hashlib.sha256(raw).hexdigest(),
            'phase': 'publish',
        }))
        other_stage.unlink()
        self.admit('Unknown or changed retained MIME transaction')

    def test_valid_saved_old_inode_admits_read_only(self):
        record = self.published_fixture()
        self.assert_admitted(record)

    def test_valid_recorded_absence_admits_read_only(self):
        record = self.published_fixture(prior_absence=True)
        self.assertIsNone(snapshot(self.stage))
        self.assert_admitted(record)

    def assert_admitted(self, record):
        root, tx, target, admitted, observed, marker, _ = self.admit()
        self.assertEqual((root, tx, target), (self.root, self.tx, self.target))
        self.assertEqual((admitted, observed, marker), (record, 'published', None))
        self.assertIsNone(snapshot(self.pending))


if __name__ == '__main__':
    unittest.main()
