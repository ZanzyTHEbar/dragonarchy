#!/usr/bin/env python3
"""Run the actual diagnostic against synthetic homes and the canonical payload."""

import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
LIB = Path('infra/chezmoi/lib')
CHECK = LIB / 'check-zshrc-conflict.py'
MANIFEST = Path('infra/chezmoi/manifests/session-zsh.manifest')
PAYLOAD = Path('packages/zsh/.zshrc')
PROGRAM = (CHECK, LIB / 'fastfetch_publish.py', LIB / 'sync_engine.py', LIB / 'sync_manifest.py',
           LIB / 'host_selection.py')
READ = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME
OLD = 1_000_000_000
REFUSED = (2, '', 'zshrc: refused (wrong, unsafe, unreadable, or changed source/home)\n')


def read(path):
    with os.fdopen(os.open(path, READ), 'rb') as stream:
        return stream.read()


def snapshot(path, program_paths):
    """Do not let the witness itself refresh the fixture's stale atime."""
    info = path.lstat()
    metadata = tuple(getattr(info, 'st_' + field) for field in
                     ('dev', 'ino', 'mode', 'uid', 'gid', 'nlink', 'size', 'mtime_ns', 'ctime_ns'))
    if path not in program_paths:
        metadata += (info.st_atime_ns,)
    if stat.S_ISDIR(info.st_mode):
        fd = os.open(path, READ | os.O_DIRECTORY)
        try:
            data = {name: snapshot(path / name, program_paths) for name in os.listdir(fd)}
        finally:
            os.close(fd)
    else:
        # Don't read symlink text (readlink itself can update atime); inode
        # identity and times witness the link without touching its referent.
        data = read(path) if stat.S_ISREG(info.st_mode) else None
    return metadata, data


class ZshrcConflict(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory(dir=os.environ['TMPDIR'])
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        self.repo = self.root / 'checkout'
        self.home = self.root / 'home'
        self.home.mkdir()
        self.target = self.home / '.zshrc'
        for rel in (*PROGRAM, MANIFEST, PAYLOAD):
            self.write(self.repo / rel, read(ROOT / rel))
        self.payload = read(self.repo / PAYLOAD)
        # Representative unrelated files: no account or chezmoi state is needed.
        self.write(self.home / '.config/private-note', b'unrelated private note\n')
        self.write(self.root / 'outside', b'never read through a redirected leaf\n')

    @staticmethod
    def write(path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        path.chmod(0o644)
        os.utime(path, (OLD, OLD + 1))

    def check_command(self, expected, *, home=None, env_home=None, checkout=None):
        manifest = self.repo / MANIFEST
        payload = self.repo / PAYLOAD
        for directory in (self.home, self.home / '.config', manifest.parent, payload.parent):
            if not directory.is_symlink():
                os.utime(directory, (OLD, OLD + 1))
        # Python itself loads the script and modules; their access times are
        # outside the diagnostic's manifest, payload and target read contract.
        program_paths = {self.repo / rel for rel in (*PROGRAM, LIB)}
        before = snapshot(self.root, program_paths)
        checkout_inputs = [checkout / rel for rel in (MANIFEST, PAYLOAD)] if checkout else []
        inputs_before = [snapshot(path, ()) for path in checkout_inputs]
        result = subprocess.run(
            [sys.executable, '-IB', str((checkout or self.repo) / CHECK), '--home', str(home or self.home)],
            env={'HOME': str(env_home or self.home)}, cwd=self.root,
            capture_output=True, text=True, timeout=5)
        self.assertEqual((result.returncode, result.stdout, result.stderr), expected)
        self.assertEqual(snapshot(self.root, program_paths), before)
        self.assertEqual([snapshot(path, ()) for path in checkout_inputs], inputs_before)

    def test_absent(self):
        self.check_command((0, 'zshrc: absent\n', ''))

    def test_unknown_equal(self):
        self.write(self.target, self.payload)
        self.check_command((1, 'zshrc: unknown-equal\n', ''), checkout=ROOT)

    def test_unknown_differing_same_size(self):
        self.write(self.target, bytes([self.payload[0] ^ 1]) + self.payload[1:])
        self.check_command((1, 'zshrc: unknown-differing\n', ''), checkout=ROOT)

    def test_unsafe_target_types_are_not_opened(self):
        unsafe = (2, 'zshrc: unsafe-type\n', '')
        for referent in (self.root / 'outside', self.root / 'missing'):
            with self.subTest(link=referent.name):
                self.target.symlink_to(referent)
                self.check_command(unsafe)
                self.target.unlink()
        self.target.mkdir()
        self.check_command(unsafe)
        self.target.rmdir()
        os.mkfifo(self.target)
        self.check_command(unsafe)
        self.target.unlink()
        os.link(self.root / 'outside', self.target)
        self.check_command(unsafe)

    def test_published_link_shape_is_not_attestation(self):
        self.target.symlink_to('.dragonarchy-zshrc/zshrc')
        state = self.home / '.dragonarchy-zshrc'
        self.write(state / 'zshrc', self.payload)
        os.link(self.target, state / 'link', follow_symlinks=False)
        self.check_command((2, 'zshrc: symlink-unverified\n', ''))

    def test_wrong_home_is_refused(self):
        other = self.root / 'other-home'
        other.mkdir()
        self.check_command(REFUSED, home=other)
        self.check_command(REFUSED, home=f'{self.home}/../home', env_home=f'{self.home}/../home')
        self.check_command(REFUSED, home=other / 'missing', env_home=other / 'missing')
        redirected = self.root / 'redirected-home'
        redirected.symlink_to(self.home)
        self.check_command(REFUSED, home=redirected, env_home=redirected)
        self.check_command(REFUSED, home=redirected / '.config', env_home=redirected / '.config')

    def test_wrong_manifest_mapping_is_refused(self):
        manifest = self.repo / MANIFEST
        original = read(manifest)
        self.write(manifest, original.replace(b'packages/zsh/.zshrc|', b'packages/zsh/.zshenv|'))
        self.check_command(REFUSED)
        self.write(manifest, original + b'exclude||dot_zshrc\n')
        self.check_command(REFUSED)
        self.write(manifest, original.replace(b'|.dragonarchy-zshrc.zsh', b'|dot_zshrc'))
        self.check_command(REFUSED)
        manifest.unlink()
        manifest.symlink_to(self.root / 'outside')
        self.check_command(REFUSED)

    def test_wrong_source_kind_is_refused(self):
        source = self.repo / PAYLOAD
        source.chmod(0o755)
        self.check_command(REFUSED)
        source.unlink()
        self.check_command(REFUSED)
        source.symlink_to(self.root / 'outside')
        self.check_command(REFUSED)
        source.unlink()
        source.parent.rmdir()
        source.parent.symlink_to(self.home)
        self.check_command(REFUSED)


if __name__ == '__main__':
    unittest.main()
