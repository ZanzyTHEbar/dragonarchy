"""Offline source withdrawal and no-apply preview of two desktop mappings."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
CHEZMOI = ROOT / 'infra/chezmoi'
sys.path.insert(0, str(CHEZMOI / 'lib'))
from guarded_apply import check_withdrawn_mappings
from sync_engine import Transaction
from sync_manifest import plan

FONT = 'dot_config/fontconfig/fonts.conf'
NVIM = 'dot_local/share/applications/nvim.desktop'
IMV = 'dot_local/share/applications/imv.desktop'
FONT_PAYLOAD = ROOT / 'packages/fonts/.config/fontconfig/fonts.conf'
NVIM_PAYLOAD = ROOT / 'packages/applications/.local/share/applications/nvim.desktop'


class WithdrawnMappings(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        self.source = self.root / 'source'
        self.home = self.root / 'home'
        self.font = self.home / '.config/fontconfig/fonts.conf'
        self.nvim = self.home / '.local/share/applications/nvim.desktop'
        legacy = self.root / 'legacy/fonts.conf'
        legacy.parent.mkdir()
        shutil.copyfile(FONT_PAYLOAD, legacy)
        self.font.parent.mkdir(parents=True)
        self.font.symlink_to(legacy)
        self.nvim.parent.mkdir(parents=True)
        self.nvim.write_text('[Desktop Entry]\nName=Personal Neovim\n')
        self.assertTrue(NVIM_PAYLOAD.is_file())

    def selected(self):
        entries, excludes = plan(ROOT, [CHEZMOI / 'manifests/session-core.manifest'],
                                 'firedragon', self.source)
        self.assertTrue({FONT, NVIM} <= excludes)
        self.assertFalse(any(rel == 'dot_config/fontconfig' or
                             rel.startswith('dot_config/fontconfig/') or rel == NVIM
                             for rel in entries))
        return {IMV: entries[IMV]}

    def sync(self, entries):
        # Exercise the source transaction in isolation, without any apply caller.
        tx = Transaction(self.source)
        tx.read()
        tx.sync(entries)
        tx.read()
        self.assertEqual(tx.status, 'complete')
        return tx

    def seed_old_source(self):
        self.sync({FONT: (FONT_PAYLOAD, 'regular'), NVIM: (NVIM_PAYLOAD, 'regular')})

    def diff(self):
        env = {'HOME': str(self.home), 'PATH': os.environ['PATH'], 'TMPDIR': str(self.root)}
        result = subprocess.run(
            ['chezmoi', '--config', '/dev/null', '--config-format', 'toml',
             '--source', str(self.source), '--destination', str(self.home),
             '--persistent-state', str(self.root / 'state.boltdb'),
             '--cache', str(self.root / 'cache'), '--refresh-externals=never',
             '--no-pager', 'diff'],
            cwd=self.root, env=env, check=True, text=True, capture_output=True)
        return result.stdout

    @unittest.skipUnless(shutil.which('chezmoi'), 'native chezmoi diff not available')
    def test_fresh_manifest_has_no_target_action_for_either_leaf(self):
        self.sync(self.selected())
        check_withdrawn_mappings(self.source, self.home)
        diff = self.diff()
        self.assertIn('applications/imv.desktop', diff)
        self.assertNotIn('fontconfig', diff)
        self.assertNotIn('nvim.desktop', diff)

    @unittest.skipUnless(shutil.which('chezmoi'), 'native chezmoi diff not available')
    def test_matching_journal_prunes_only_leaves_folded_link_still_needs_review(self):
        self.seed_old_source()
        self.assertIn('fontconfig/fonts.conf', self.diff())
        self.assertIn('applications/nvim.desktop', self.diff())
        tx = self.sync(self.selected())
        self.assertEqual(set(tx.old), {IMV})
        self.assertFalse((self.source / FONT).exists())
        self.assertFalse((self.source / NVIM).exists())
        self.assertTrue(self.font.is_symlink())
        self.assertIn('Personal Neovim', self.nvim.read_text())

        # Simulate Stow folding fontconfig as a symlink to the whole directory.
        legacy = self.font.readlink().parent
        self.font.unlink()
        self.font.parent.rmdir()
        self.font.parent.symlink_to(legacy, target_is_directory=True)
        self.assertIn('diff --git a/.config/fontconfig b/.config/fontconfig', self.diff())
        with self.assertRaisesRegex(ValueError, 'Withdrawn mapping.*dot_config/fontconfig'):
            check_withdrawn_mappings(self.source, self.home)

    def test_edited_owned_leaf_blocks_withdrawal_without_removing_source_or_journal(self):
        self.seed_old_source()
        edit = self.source / NVIM
        edit.write_text('Personal source edit\n')
        tx = Transaction(self.source)
        before = tx.state.read_bytes()
        tx.read()
        with self.assertRaisesRegex(ValueError, 'Owned source differs from recorded evidence'):
            tx.sync(self.selected())
        self.assertEqual(tx.state.read_bytes(), before)
        self.assertEqual(edit.read_text(), 'Personal source edit\n')
        self.assertTrue((self.source / FONT).is_file())
        self.assertFalse(tx.stage.exists())

    def test_unowned_launcher_is_preserved_but_not_applied_by_wrapper(self):
        self.sync(self.selected())
        path = self.source / NVIM
        path.write_text('Personal unowned source\n')
        tx = self.sync(self.selected())
        self.assertNotIn(NVIM, tx.old)
        self.assertEqual(path.read_text(), 'Personal unowned source\n')
        with self.assertRaisesRegex(ValueError, 'Withdrawn mapping.*nvim.desktop'):
            check_withdrawn_mappings(self.source, self.home)

    def test_redirected_applications_parent_is_not_authorized_by_retained_launcher(self):
        self.sync(self.selected())
        applications = self.nvim.parent
        personal = self.root / 'personal-applications'
        applications.rename(personal)
        applications.symlink_to(personal, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'Non-directory ancestor.*applications'):
            check_withdrawn_mappings(self.source, self.home)


if __name__ == '__main__':
    unittest.main()
