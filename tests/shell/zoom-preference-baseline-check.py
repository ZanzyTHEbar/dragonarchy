"""Synthetic Zoom intent/receipt checks; no Zoom, target writer or restore runs."""

import base64
import errno
from importlib.machinery import SourceFileLoader
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / 'packages/theme-runtime/.local/libexec/dragon/zoom-configure'
LOADER = SourceFileLoader('zoom_configure', str(HELPER))
zoom = importlib.util.module_from_spec(importlib.util.spec_from_loader(LOADER.name, LOADER))
LOADER.exec_module(zoom)
sys.path.insert(0, str(ROOT / 'infra/chezmoi/lib'))
import guarded_apply


BEFORE = b'[General]\npersonal=true\n'
AFTER = BEFORE + b'enabled=true\n'
FRESH = b'[General]\nenabled=true\n'


class ZoomPreferenceBaseline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / '.config'
        self.data = self.root / '.local/share'
        self.target = self.config / 'zoomus.conf'
        self.state = self.config / zoom.PREFERENCE_STATE
        self.state.mkdir(mode=0o700, parents=True)
        (self.config / 'dragon').mkdir()
        (self.config / 'dragon/zoom.defaults.ini').write_bytes(FRESH)
        (self.config / 'dragon/zoom.desktop').write_bytes(b'fixture launcher')
        (self.data / 'applications').mkdir(parents=True)
        (self.data / 'applications/Zoom.desktop').write_bytes(b'personal launcher')

    @staticmethod
    def file(path, data, mode=0o600):
        path.write_bytes(data)
        path.chmod(mode)
        return zoom.witnessed(path)

    def snapshot(self):
        return {str(path): (zoom.signature(path.lstat()), path.read_bytes() if path.is_file() else None)
                for path in [self.root, *self.root.rglob('*')]}

    def intent(self, candidate, prior):
        plan = {'operation': 'zoom-initialize-missing-v1', 'target': str(self.target),
                'parent': zoom.identity(self.config.stat()), 'state': zoom.identity(self.state.stat()),
                'prior': [prior[0], base64.b64encode(prior[1]).decode('ascii')] if prior else None,
                'candidate': [candidate[0][:-1], zoom.digest(candidate[1])]}
        return self.file(self.state / 'intent', zoom.encode(plan))

    def sealed(self, was_absent=False, prior_content=BEFORE):
        prior = None if was_absent else self.file(self.root / 'prior.fixture', prior_content, 0o640)
        emitted = self.file(self.target, FRESH if was_absent else AFTER, 0o600 if was_absent else 0o640)
        intent = self.intent(emitted, prior)
        self.seal(intent, emitted)
        return None if prior is None else (tuple(prior[0]), prior_content)

    def seal(self, intent, emitted):
        receipt = self.state / 'receipt'
        receipt.touch(mode=0o600)
        receipt.write_bytes(zoom.encode({
            'intent': [intent[0], zoom.digest(intent[1])],
            'emitted': [emitted[0], zoom.digest(emitted[1])],
            'receipt': zoom.identity(receipt.stat()),
        }))

    def read_only(self, expected=None, *, refuse=False, invalid_intent=False):
        before = self.snapshot()
        open_fd = os.open

        def read_fd(path, flags, *args):
            self.assertFalse(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
            return open_fd(path, flags, *args)

        with (patch.object(zoom.os, 'open', side_effect=read_fd),
              patch.object(zoom, 'emit_preferences', side_effect=AssertionError('unexpected emit')),
              patch.object(zoom, 'write_new', side_effect=AssertionError('unexpected write')),
              patch.object(subprocess, 'Popen', side_effect=AssertionError('unexpected child')),
              patch.object(os, 'system', side_effect=AssertionError('unexpected child'))):
            if invalid_intent:
                with self.assertRaises(ValueError) as raised:
                    zoom.admit_preference_restore(self.target)
                self.assertEqual(str(raised.exception),
                                 f'Zoom preference restore not admitted; preserve and inspect: {self.state}')
                self.assertIsNone(raised.exception.__context__)
            elif refuse:
                with self.assertRaises((ValueError, FileNotFoundError)):
                    zoom.admit_preference_restore(self.target)
            else:
                previous = zoom.admit_preference_restore(self.target)
                if expected is None:
                    self.assertIsNone(previous)
                else:
                    self.assertIsInstance(previous, zoom.PriorPreference)
                    self.assertTrue((previous.signature, previous.content) == expected,
                                    'admission changed the exact prior evidence')
        self.assertEqual(before, self.snapshot())

    def test_matching_live_entry_and_retained_prior_admits_read_only(self):
        self.read_only(self.sealed())

    def test_matching_live_entry_and_prior_absence_admits_read_only(self):
        self.read_only(self.sealed(was_absent=True))

    def test_empty_prior_file_is_not_absence(self):
        self.read_only(self.sealed(prior_content=b''))

    def test_changed_well_formed_prior_with_stale_seal_refuses(self):
        self.sealed()
        leaf = self.state / 'intent'
        plan = json.loads(leaf.read_bytes())
        plan['prior'][1] = base64.b64encode(BEFORE.replace(b'true', b'True')).decode('ascii')
        self.file(leaf, zoom.encode(plan))
        self.read_only(invalid_intent=True)

    def test_invalid_prior_refuses_even_with_matching_seal(self):
        self.sealed(prior_content=BEFORE + b'\n')
        leaf = self.state / 'intent'
        raw = leaf.read_bytes()
        emitted = zoom.witnessed(self.target)
        for fault in ('wrong-shape', 'absent-with-wrong-mode', 'short-signature', 'bool-link-count',
                      'non-regular', 'wrong-mode', 'wrong-uid', 'wrong-gid', 'multiple-links',
                      'wrong-size', 'emitted-identity', 'non-string-base64', 'invalid-base64',
                      'noncanonical-pad-bits', 'duplicate-prior', 'malformed-json', 'non-utf8'):
            with self.subTest(fault=fault):
                plan = json.loads(raw)
                metadata, encoded = plan['prior']
                if fault == 'wrong-shape':
                    plan['prior'] = {'private': 'fixture'}
                elif fault == 'absent-with-wrong-mode':
                    plan['prior'] = None
                elif fault == 'short-signature':
                    metadata.pop()
                elif fault == 'bool-link-count':
                    metadata[5] = True
                elif fault == 'non-regular':
                    metadata[2] = 0o040640
                elif fault == 'wrong-mode':
                    metadata[2] = 0o100600
                elif fault == 'wrong-uid':
                    metadata[3] += 1
                elif fault == 'wrong-gid':
                    metadata[4] += 1
                elif fault == 'multiple-links':
                    metadata[5] = 2
                elif fault == 'wrong-size':
                    metadata[6] += 1
                elif fault == 'emitted-identity':
                    metadata[:2] = emitted[0][:2]
                elif fault == 'non-string-base64':
                    plan['prior'][1] = []
                elif fault == 'invalid-base64':
                    plan['prior'][1] = encoded + '!'
                elif fault == 'noncanonical-pad-bits':
                    self.assertTrue(encoded.endswith('Cg=='))
                    plan['prior'][1] = encoded[:-4] + 'Ch=='
                content = zoom.encode(plan)
                if fault == 'duplicate-prior':
                    content = b'{"prior":null,' + content[1:]
                elif fault == 'malformed-json':
                    content = content[:-1]
                elif fault == 'non-utf8':
                    content += b'\xff'
                self.seal(self.file(leaf, content), emitted)
                self.read_only(invalid_intent=True)

    def test_edited_live_entry_refuses_even_when_original_bytes_are_put_back(self):
        self.sealed()
        self.target.write_bytes(AFTER + b'edited=true\n')
        self.target.write_bytes(AFTER)
        self.read_only(refuse=True)

    def test_missing_intent_receipt_or_live_entry_refuses(self):
        for leaf in (self.state / 'intent', self.state / 'receipt', self.target):
            with self.subTest(leaf=leaf):
                (self.state / 'receipt').unlink(missing_ok=True)
                self.sealed()
                leaf.unlink()
                self.read_only(refuse=True)

    def test_equal_bytes_wrong_identity_refuses(self):
        for leaf in (self.target, self.state / 'intent', self.state / 'receipt'):
            with self.subTest(leaf=leaf):
                for fixture in (self.state / 'intent', self.state / 'receipt'):
                    fixture.unlink(missing_ok=True)
                self.sealed()
                saved = self.root / (leaf.name + '.fixture')
                leaf.rename(saved)
                self.file(leaf, saved.read_bytes(), saved.stat().st_mode & 0o777)
                self.read_only(refuse=True)

    def test_missing_or_mismatched_baseline_blocks_hook_write(self):
        for fault in ('missing-intent', 'copied-intent', 'stale-live', 'occupied-absence', 'backend'):
            with self.subTest(fault=fault):
                prior = self.file(self.target, BEFORE, 0o640)
                if fault == 'occupied-absence':
                    prior = None
                candidate = self.file(self.state / 'candidate', AFTER if prior else FRESH,
                                      0o640 if prior else 0o600)
                intent = self.intent(candidate, prior)
                if fault in ('missing-intent', 'copied-intent'):
                    leaf = self.state / 'intent'
                    leaf.rename(self.root / f'{fault}.fixture')
                    if fault == 'copied-intent':
                        self.file(leaf, intent[1])
                if fault == 'stale-live':
                    self.file(self.target, BEFORE + b'extra=true\n', 0o640)
                real_witnessed = zoom.witnessed
                reads = 0

                def read(path, *args, **kwargs):
                    nonlocal reads
                    if path == self.target:
                        reads += 1
                        if reads <= 2:
                            return prior
                    return real_witnessed(path, *args, **kwargs)

                before = self.snapshot()
                backend = fault == 'backend'
                with (patch.object(zoom, 'provided'),
                      patch.object(Path, 'mkdir') as reserve,
                      patch.object(zoom, 'write_new', side_effect=[candidate, intent]) as stage,
                      patch.object(zoom, 'sync_dir') as sync,
                      patch.object(zoom, 'witnessed', side_effect=read),
                      patch.object(zoom, 'emit_preferences',
                                   side_effect=OSError(errno.EIO, 'ambiguous mock backend')) as writer,
                      patch.object(zoom, 'publish') as launcher):
                    with self.assertRaises(OSError if backend else ValueError):
                        zoom.initialize(self.config, self.data)
                    reserve.assert_called_once_with(mode=0o700)
                    self.assertEqual(stage.call_args_list[1].args, (self.state / 'intent', intent[1]))
                    self.assertEqual([call.args for call in sync.call_args_list],
                                     [(self.config,), (self.state,)])
                    if backend:
                        writer.assert_called_once_with(self.target, self.state / 'candidate', True)
                    else:
                        writer.assert_not_called()
                    launcher.assert_not_called()
                self.assertEqual(before, self.snapshot())
                self.assertFalse((self.state / 'receipt').exists())

    def test_incumbent_slot_blocks_new_publication_without_reuse(self):
        self.sealed()
        prior = self.file(self.target, BEFORE, 0o640)
        before = self.snapshot()
        with (patch.object(Path, 'mkdir', side_effect=FileExistsError),
              patch.object(zoom, 'write_new') as stage,
              patch.object(zoom, 'emit_preferences') as writer):
            with self.assertRaisesRegex(ValueError, 'baseline slot already exists'):
                zoom.publish_preferences(self.target, prior, AFTER)
            stage.assert_not_called()
            writer.assert_not_called()
        self.assertEqual(before, self.snapshot())

    def test_changed_staged_mode_blocks_intent_and_publication(self):
        prior = self.file(self.target, BEFORE, 0o640)
        staged = self.state / 'candidate'
        candidate = self.file(staged, AFTER, 0o600)
        before = self.snapshot()
        with (patch.object(Path, 'mkdir'),
              patch.object(zoom, 'sync_dir'),
              patch.object(zoom, 'write_new', return_value=candidate) as stage,
              patch.object(zoom, 'emit_preferences', side_effect=AssertionError('unexpected emit'))):
            with self.assertRaisesRegex(ValueError, 'Cannot preserve Zoom preference metadata'):
                zoom.publish_preferences(self.target, prior, AFTER)
            stage.assert_called_once_with(staged, AFTER, 0o640)
        self.assertEqual(before, self.snapshot())

    def test_source_cannot_map_private_state_even_as_remove_or_exact(self):
        source = self.root / 'source'
        parent = source / 'dot_config'
        parent.mkdir(parents=True)
        self.assertEqual(guarded_apply.ZOOM_PREFERENCE_STATE, '.config/' + self.state.name)
        for name, directory in (('dot_dragon-zoom-preferences', True),
                                ('exact_private_dot_dragon-zoom-preferences', True),
                                ('remove_dot_dragon-zoom-preferences', False)):
            with self.subTest(name=name):
                entry = parent / name
                entry.mkdir() if directory else entry.touch()
                before = self.snapshot()
                with self.assertRaisesRegex(ValueError, 'Static source maps a runtime Zoom preference state'):
                    guarded_apply.check_runtime_mappings(
                        source, self.root, 'Zoom preference state', (guarded_apply.ZOOM_PREFERENCE_STATE,))
                self.assertEqual(before, self.snapshot())
                entry.rmdir() if directory else entry.unlink()


if __name__ == '__main__':
    unittest.main()
