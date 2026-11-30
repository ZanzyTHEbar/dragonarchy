"""Read-only conflict diagnostic for the core .zshrc; not an apply preflight."""

import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import stat
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).absolute().parent))
from fastfetch_publish import ZSHRC
from sync_engine import pin_directory, stat_signature
from sync_manifest import (direct, normalized, parse_manifest_records, regular_or_directory_prefix,
                           require, require_checkout_attrs, safe_entry)


MANIFEST = Path('infra/chezmoi/manifests/session-zsh.manifest')
PAYLOAD = Path('packages/zsh/.zshrc')
DESTINATION = ZSHRC.source


@contextmanager
def pinned_directory(path):
    fd = pin_directory(path)
    try:
        yield fd
        current = pin_directory(path)
        try:
            first, last = os.fstat(fd), os.fstat(current)
            require(os.path.samestat(first, last), 'Directory changed during inspection')
        finally:
            os.close(current)
    finally:
        os.close(fd)


def signature(info):
    return stat_signature(info) + (info.st_atime_ns,)


def lookup(parent, name):
    try:
        return os.stat(name, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return None


@contextmanager
def observed_leaf(path):
    with pinned_directory(path.parent) as parent:
        before = lookup(parent, path.name)
        yield parent, before
        after = lookup(parent, path.name)
        require((before is None and after is None) or
                (before is not None and after is not None and signature(before) == signature(after)),
                'Leaf changed during inspection')


def plain_file(info):
    return info is not None and stat.S_ISREG(info.st_mode) and info.st_nlink == 1


def read_regular(parent, name, before, *, limit=-1, checkout=False):
    require(plain_file(before), 'Not a single-link regular file')
    # Pin the inode without opening it for I/O. In particular, a raced FIFO,
    # device, or symlink must never be opened for reading.
    fd = os.open(name, os.O_PATH | os.O_NOFOLLOW, dir_fd=parent)
    try:
        require(signature(os.fstat(fd)) == signature(before), 'Leaf changed before read')
        # This kernel descriptor reference is not a link from either tree.
        # Never retry without O_NOATIME if the filesystem or credentials refuse it.
        with os.fdopen(os.open(f'/proc/self/fd/{fd}', os.O_RDONLY | os.O_NOATIME), 'rb') as stream:
            require(signature(os.fstat(stream.fileno())) == signature(before), 'Read inode changed')
            if checkout:
                require_checkout_attrs(stream.fileno(), 'regular', name)
            data = stream.read(limit)
            require(signature(os.fstat(stream.fileno())) == signature(before), 'Read inode changed')
        return data
    finally:
        os.close(fd)


def inspect(repo, home):
    with (pinned_directory(repo), pinned_directory(home) as home_fd,
          observed_leaf(repo / MANIFEST) as (manifest_dir, manifest_info)):
        require(os.fstat(home_fd).st_uid == os.geteuid(), 'Home is not owned by the effective user')
        manifest = read_regular(manifest_dir, MANIFEST.name, manifest_info)
        # session-zsh is selected on every profile. Host substitutions affect
        # overlays only; require the one unqualified core leaf, not a plan scan.
        records = parse_manifest_records(manifest, MANIFEST, 'zshrc-check')
        related = [record for record in records if record[1] == str(PAYLOAD)
                   or normalized(record[2]).split('/')[0] in (DESTINATION, 'dot_zshrc')]
        require(related == [('required', str(PAYLOAD), DESTINATION)], 'Core mapping changed')

        with observed_leaf(repo / PAYLOAD) as (payload_dir, payload_info):
            require(plain_file(payload_info) and
                    regular_or_directory_prefix(payload_info, 'regular') + direct(DESTINATION) == DESTINATION,
                    'Core mapping does not produce a plain source file')
            expected = read_regular(payload_dir, PAYLOAD.name, payload_info, checkout=True)
            safe_entry(PAYLOAD, 'regular', DESTINATION, repo, content=expected)

            with observed_leaf(home / ZSHRC.default) as (target_dir, target):
                require(os.path.samestat(os.fstat(home_fd), os.fstat(target_dir)), 'Home changed')
                if target is None:
                    return 'absent', 0
                if stat.S_ISLNK(target.st_mode) and target.st_nlink == 2:
                    # A managed default has two links. That shape is not proof
                    # of publication; don't follow it or inspect its receipt.
                    return 'symlink-unverified', 2
                if not plain_file(target):
                    return 'unsafe-type', 2
                actual = read_regular(target_dir, ZSHRC.default, target, limit=len(expected) + 1)
                return ('unknown-equal' if actual == expected else 'unknown-differing'), 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--home', required=True, help='absolute existing home, exactly matching HOME')
    args = parser.parse_args()
    try:
        require(args.home.startswith('/') and args.home == os.environ.get('HOME') and
                all(part not in ('', '.', '..') for part in args.home[1:].split('/')),
                'Wrong home')
        result, status = inspect(Path(__file__).absolute().parents[3], Path(args.home))
    except (OSError, ValueError):
        print('zshrc: refused (wrong, unsafe, unreadable, or changed source/home)', file=sys.stderr)
        return 2
    print(f'zshrc: {result}')
    return status


if __name__ == '__main__':
    sys.exit(main())
