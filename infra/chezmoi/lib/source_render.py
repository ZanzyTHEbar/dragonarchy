"""Render selected desired source into a fresh private offline directory."""

import argparse
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

from cutover_plan import inventory_tuple, reviewed_manifests
from source_recovery import READ, bound, evidence, fresh, outside, write_file
from sync_manifest import plan, require, require_checkout_attrs


def materialize(envelope, entries):
    """Only create new entries below pinned directories; never replace or clean up."""
    os.mkdir('source', 0o777, dir_fd=envelope)
    source_fd = os.open('source', READ | os.O_DIRECTORY, dir_fd=envelope)
    directories = {(): source_fd}
    modes = {}

    def directory(parts):
        prefix = ()
        for part in parts:
            parent = directories[prefix]
            prefix += (part,)
            if prefix not in directories:
                os.mkdir(part, 0o777, dir_fd=parent)
                directories[prefix] = os.open(part, READ | os.O_DIRECTORY, dir_fd=parent)
        return directories[prefix]

    try:
        for rel, (payload, kind) in entries.items():
            parts = tuple(rel.split('/'))
            require(parts and all(part not in ('', '.', '..') for part in parts),
                    'Invalid rendered source path')
            parent = directory(parts[:-1])
            name = parts[-1]
            before = payload.lstat()
            require_checkout_attrs(payload, kind, payload)
            if kind == 'directory':
                require(stat.S_ISDIR(before.st_mode), 'Desired directory changed type')
                directory(parts)
                modes[parts] = stat.S_IMODE(before.st_mode)
                require(evidence(before) == evidence(payload.lstat()), 'Desired directory changed')
                continue
            if kind == 'symlink':
                require(stat.S_ISLNK(before.st_mode), 'Desired symlink changed type')
                content = os.fsencode(os.readlink(payload))
                require(evidence(before) == evidence(payload.lstat()), 'Desired symlink changed')
                out = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                              0o600, dir_fd=parent)
                with os.fdopen(out, 'wb') as stream:
                    stream.write(content)
                    stream.flush()
                    os.fchmod(stream.fileno(), 0o644)
                    os.fsync(stream.fileno())
            else:
                require(kind == 'regular' and stat.S_ISREG(before.st_mode),
                        'Desired file changed type')
                src = os.open(payload, READ)
                try:
                    require(evidence(os.fstat(src)) == evidence(before), 'Desired file changed before open')
                    out = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                  0o600, dir_fd=parent)
                    with os.fdopen(out, 'wb') as stream:
                        while block := os.read(src, 1024 * 1024):
                            stream.write(block)
                        stream.flush()
                        require_checkout_attrs(src, 'regular', payload)
                        os.fchmod(stream.fileno(), stat.S_IMODE(before.st_mode))
                        os.utime(stream.fileno(), ns=(before.st_atime_ns, before.st_mtime_ns))
                        os.fsync(stream.fileno())
                    require(evidence(os.fstat(src)) == evidence(before) == evidence(payload.lstat()),
                            'Desired file changed during render')
                finally:
                    os.close(src)
        # A mapped directory may be read-only; set its mode only after writing.
        for parts, mode in reversed(list(modes.items())):
            os.fchmod(directories[parts], mode)
        for fd in reversed(list(directories.values())):
            os.fsync(fd)
    finally:
        for fd in reversed(list(directories.values())):
            os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True)
    parser.add_argument('--user', required=True)
    parser.add_argument('--inventory-json', required=True)
    parser.add_argument('--offline-local-inspection', action='store_true')
    parser.add_argument('--destination', required=True,
                        help='Fresh absolute directory under an existing private parent')
    args = parser.parse_args()
    for name in ('target', 'connection', 'home', 'source_dir'):
        setattr(args, name, None)
    repo = Path(__file__).resolve().parents[3]
    inventory, identity = inventory_tuple(args, repo)
    output = outside(args.destination, identity)
    require(not output.is_relative_to(repo) and not repo.is_relative_to(output),
            'Render destination must not overlap the repository')

    manifests, selection = reviewed_manifests(
        repo, args.host, inventory, output / 'source', identity['inventory_snapshot']['sha256'])

    # Keep the envelope private while retaining the caller's umask for the
    # source entries, as in the normal source engine.
    mask = os.umask(0o077)
    try:
        envelope = fresh(str(output))
    finally:
        os.umask(mask)
    try:
        bound(envelope, output)
        root = output / 'source'
        entries, _ = plan(repo, manifests, args.host, root)
        materialize(envelope, entries)
        bound(envelope, output)
        write_file(envelope, 'RENDERED.json', (json.dumps({
            'schema': 'dragonarchy-isolated-source-render-v1',
            'identity': identity, 'selection': selection,
            'source': str(root), 'repository': str(repo),
            'adoption_authorized': False, 'target_applied': False,
            'repository_snapshot_consistent': False, 'source_journal_created': False
        }, sort_keys=True) + '\n').encode())
        os.fsync(envelope)
    finally:
        os.close(envelope)
    print(json.dumps({'status': 'rendered', 'source': str(output / 'source'),
                      'adoption_authorized': False, 'target_applied': False}))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(f'Refused: {error}. Any created artifacts are retained; no automatic cleanup/retry.',
              file=sys.stderr)
        sys.exit(2)
