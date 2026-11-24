"""Preserve one explicitly reviewed target leaf; never publish or adopt it."""

import argparse
import binascii
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

from cutover_plan import inventory_tuple, observe, read_regular
from source_recovery import (READ, bound, canonical, fresh, mount_id, open_dir,
                             outside, packed, read_file, regular, scan, sha,
                             stable, unpacked, write_file)
from sync_manifest import require


SCHEMA = 'dragonarchy-target-leaf-snapshot-v1'


def target_path(value, identity):
    raw = unpacked(value)
    path = canonical(raw)
    home = canonical(identity['home'])
    require(path != home and path.is_relative_to(home), 'Target must be a leaf below the selected home')
    return path


def validate_record(data, identity):
    require(data['schema'] == SCHEMA and data['identity'] == identity, 'Snapshot identity mismatch')
    path = target_path(data['target_base64'], identity)
    require(isinstance(data['plan_sha256'], str) and len(data['plan_sha256']) == 64
            and all(c in '0123456789abcdef' for c in data['plan_sha256']), 'Invalid plan digest')
    record = data['record']
    require(record['slot'] == 'target' and record['parts'] == []
            and record['kind'] in ('regular', 'symlink'), 'Invalid target record')
    meta = record['metadata']
    require(meta['uid'] == identity['uid'] and meta['gid'] in os.getgroups() + [os.getegid()],
            'Cannot restore target ownership')
    mode = meta['mode']
    expected = stat.S_IFREG if record['kind'] == 'regular' else stat.S_IFLNK
    require(stat.S_IFMT(mode) == expected and not mode & 0o7000, 'Invalid target mode')
    if record['kind'] == 'regular':
        require(mode & stat.S_IRUSR and len(record['sha256']) == 64
                and all(c in '0123456789abcdef' for c in record['sha256']), 'Invalid target content')
    else:
        require(unpacked(record['link']) != '', 'Invalid target link')
    require(sha(json.dumps(record, sort_keys=True).encode()) == data['record_sha256'],
            'Snapshot record fingerprint mismatch')
    return path, record


def verify(fd, identity, complete=True):
    info = os.fstat(fd)
    require(info.st_uid == os.geteuid() and stat.S_IMODE(info.st_mode) == 0o700,
            'Snapshot root must be private and caller-owned')
    raw = read_file(fd, 'manifest.json')
    if complete:
        require(read_file(fd, 'COMPLETE') == (sha(raw) + '\n').encode(), 'Incomplete/changed snapshot')
    data = json.loads(raw)
    _, record = validate_record(data, identity)
    objects = os.open('objects', READ | os.O_DIRECTORY, dir_fd=fd)
    try:
        info = os.fstat(objects)
        require(info.st_uid == os.geteuid() and stat.S_IMODE(info.st_mode) == 0o700
                and mount_id(objects) == mount_id(fd), 'Invalid object store')
        require(set(os.listdir(objects)) == {'0'}, 'Unknown/missing snapshot objects')
        # scan rejects unsupported metadata, hardlinks, mount crossings and
        # changed objects; backup envelope metadata is intentionally private.
        actual = scan(objects, {'target': '0'}, recurse=False)[0]
        require(actual['kind'] == record['kind'], 'Changed snapshot object type')
        if record['kind'] == 'regular':
            require(stat.S_IMODE(actual['metadata']['mode']) == 0o600
                    and actual['sha256'] == record['sha256'], 'Changed snapshot bytes')
        else:
            require(actual['link'] == record['link'], 'Changed snapshot link')
    finally:
        os.close(objects)
    require(set(os.listdir(fd)) == ({'manifest.json', 'objects', 'COMPLETE'} if complete
                                    else {'manifest.json', 'objects'}), 'Unknown snapshot artifacts')
    return data


def snapshot(args, identity):
    require(args.writers_quiescent, 'Explicit --writers-quiescent assertion required')
    output = outside(args.destination, identity)
    target = target_path(args.target_base64, identity)
    plan_path = canonical(args.plan)
    plan_bytes = read_regular(plan_path)
    plan = json.loads(plan_bytes)
    require(plan['schema'] == 'dragonarchy-cutover-plan-v1' and plan['authorization'] is False
            and plan['apply_supported'] is False and plan['target'] == identity,
            'Plan identity/schema mismatch')
    matches = [item for item in plan['desired']
               if item['target_path']['bytes_base64'] == args.target_base64]
    require(len(matches) == 1, 'Select exactly one unambiguous desired target from the plan')
    expected = matches[0]['existing']
    require(expected['kind'] in ('regular', 'symlink'), 'Only existing regular files or symlinks are supported')
    parent = open_dir(target.parent)
    dest = None
    try:
        require(observe(target) == expected, 'Target differs from the reviewed plan')
        before = scan(parent, {'target': target.name}, recurse=False)
        require(before[0]['kind'] == expected['kind'], 'Target type changed')
        dest = fresh(str(output))
        os.mkdir('objects', 0o700, dir_fd=dest)
        objects = os.open('objects', READ | os.O_DIRECTORY, dir_fd=dest)
        try:
            copied = scan(parent, {'target': target.name}, objects, recurse=False)
            os.fsync(objects)
        finally:
            os.close(objects)
        require(stable(before) == stable(copied) == stable(scan(parent, {'target': target.name}, recurse=False))
                and observe(target) == expected, 'Target changed during snapshot; artifacts retained')
        data = {'schema': SCHEMA, 'identity': identity, 'target_base64': args.target_base64,
                'plan_sha256': sha(plan_bytes), 'record': before[0],
                'record_sha256': sha(json.dumps(before[0], sort_keys=True).encode()),
                'writers_quiescent_asserted': True, 'adoption_authorized': False}
        raw = (json.dumps(data, sort_keys=True, indent=2) + '\n').encode()
        write_file(dest, 'manifest.json', raw)
        verify(dest, identity, complete=False)
        require(stable(before) == stable(scan(parent, {'target': target.name}, recurse=False))
                and observe(target) == expected, 'Target changed before completion')
        bound(parent, target.parent)
        bound(dest, output)
        os.fsync(dest)
        write_file(dest, 'COMPLETE.pending', (sha(raw) + '\n').encode())
        os.link('COMPLETE.pending', 'COMPLETE', src_dir_fd=dest, dst_dir_fd=dest, follow_symlinks=False)
        os.unlink('COMPLETE.pending', dir_fd=dest)
        os.fsync(dest)
    finally:
        if dest is not None:
            os.close(dest)
        os.close(parent)


def restore(args, identity):
    snapshot_path = outside(args.snapshot, identity)
    output = outside(args.destination, identity)
    require(not output.is_relative_to(snapshot_path) and not snapshot_path.is_relative_to(output),
            'Restore/snapshot paths overlap')
    source = open_dir(snapshot_path)
    dest = None
    try:
        data = verify(source, identity)
        record = data['record']
        dest = fresh(str(output))
        if record['kind'] == 'symlink':
            os.symlink(unpacked(record['link']), 'target', dir_fd=dest)
        else:
            objects = os.open('objects', READ | os.O_DIRECTORY, dir_fd=source)
            try:
                obj = os.open('0', READ, dir_fd=objects)
                try:
                    out = os.open('target', os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                  0o600, dir_fd=dest)
                    with os.fdopen(out, 'wb') as stream:
                        require(regular(obj, stream) == record['sha256'], 'Snapshot changed during restore')
                        stream.flush()
                        os.fsync(stream.fileno())
                finally:
                    os.close(obj)
            finally:
                os.close(objects)
        meta = record['metadata']
        os.chown('target', meta['uid'], meta['gid'], dir_fd=dest, follow_symlinks=False)
        if record['kind'] == 'regular':
            os.chmod('target', stat.S_IMODE(meta['mode']), dir_fd=dest, follow_symlinks=False)
        os.utime('target', ns=(meta['atime_ns'], meta['mtime_ns']), dir_fd=dest, follow_symlinks=False)
        if record['kind'] == 'regular':
            restored = os.open('target', READ, dir_fd=dest)
            try:
                os.fsync(restored)
            finally:
                os.close(restored)
        actual = scan(dest, {'target': 'target'}, recurse=False)[0]
        def portable(item):
            return {k: v for k, v in stable([item])[0].items() if k != 'evidence'}
        require(portable(actual) == portable(record), 'Restored target mismatch; artifacts retained')
        verify(source, identity)
        bound(source, snapshot_path)
        bound(dest, output)
        write_file(dest, 'RESTORED.json', (json.dumps({
            'schema': SCHEMA, 'target_base64': data['target_base64'],
            'record_sha256': data['record_sha256'], 'published_to_original': False
        }, sort_keys=True) + '\n').encode())
        os.fsync(dest)
    finally:
        if dest is not None:
            os.close(dest)
        os.close(source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for command in ('snapshot', 'verify', 'restore'):
        child = sub.add_parser(command)
        child.add_argument('--host', required=True)
        child.add_argument('--user', required=True)
        child.add_argument('--inventory-json', required=True)
        child.add_argument('--offline-local-inspection', action='store_true')
        if command == 'snapshot':
            child.add_argument('--plan', required=True, help='Previously reviewed cutover-plan JSON')
            child.add_argument('--target-base64', required=True, help='Exact target_path.bytes_base64 from the plan')
            child.add_argument('--writers-quiescent', action='store_true')
        else:
            child.add_argument('--snapshot', required=True)
        if command != 'verify':
            child.add_argument('--destination', required=True, help='Fresh directory under an existing private parent')
    args = parser.parse_args()
    for name in ('target', 'connection', 'home', 'source_dir'):
        setattr(args, name, None)
    _, identity = inventory_tuple(args, Path(__file__).resolve().parents[3])
    os.umask(0o077)
    if args.command == 'snapshot':
        snapshot(args, identity)
    elif args.command == 'restore':
        restore(args, identity)
    else:
        path = outside(args.snapshot, identity)
        fd = open_dir(path)
        try:
            verify(fd, identity)
            bound(fd, path)
        finally:
            os.close(fd)
    print(json.dumps({'operation': args.command, 'status': 'complete',
                      'adoption_authorized': False, 'published_to_original': False}))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, IndexError, binascii.Error,
            subprocess.SubprocessError) as error:
        print(f'Refused: {error}. Any created artifacts are retained; no automatic cleanup/retry.', file=sys.stderr)
        sys.exit(2)
