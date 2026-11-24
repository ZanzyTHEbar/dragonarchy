"""Explicit, retained-name source and journal exchange; never applies targets."""

import argparse
import ctypes
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

from cutover_plan import inventory_tuple
from source_recovery import (READ, bound, canonical, evidence, mount_id,
                             open_dir, outside, read_file, scan, sha, stable,
                             supported, verify)
from sync_engine import Transaction
from sync_manifest import require
from target_exchange import source_lock


SCHEMA = 'dragonarchy-source-transition-v1'
INTENT = 'TRANSITION.json'
FLAGS = {'COMMITTED', 'ROLLBACK-INTENT', 'ROLLED-BACK',
         'RELEASED-COMMIT', 'RELEASED-ROLLBACK',
         'RELEASE-GATE-COMMIT', 'RELEASE-GATE-ROLLBACK'}
BASE = {'source', 'source.chezmoi-sync-state', 'STAGED.json', INTENT}


def rename_flags(a, name_a, b, name_b, flags):
    libc = ctypes.CDLL(None, use_errno=True)
    try:
        call = libc.renameat2
    except AttributeError as error:
        raise ValueError('renameat2 unavailable; no fallback') from error
    call.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
    call.restype = ctypes.c_int
    if call(a, os.fsencode(name_a), b, os.fsencode(name_b), flags):
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))


def normalized(records):
    # Renaming an inode can update its ctime; its children must still match.
    result = stable(records)
    return [{**item, 'evidence': {k: v for k, v in item['evidence'].items()
                                  if k != 'ctime_ns'}}
            if not item['parts'] and item['kind'] != 'absent' else item
            for item in result]


def observed(parent, source, state):
    return normalized(scan(parent, {'source': source, 'state': state}))


def read_intent(stage):
    fd = os.open(INTENT, READ, dir_fd=stage)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid()
                    and stat.S_IMODE(before.st_mode) == 0o600, 'Invalid transition intent')
        require(mount_id(fd) == mount_id(stage), 'Transition intent mount changed')
        supported(fd)
        with os.fdopen(os.dup(fd), 'rb') as stream:
            raw = stream.read()
        require(evidence(os.fstat(fd)) == evidence(before)
                and evidence(os.stat(INTENT, dir_fd=stage, follow_symlinks=False)) == evidence(before),
                'Transition intent changed')
        return json.loads(raw), before
    finally:
        os.close(fd)


def link_flag(stage, name, parent=None, destination=None):
    os.link(INTENT, destination or name, src_dir_fd=stage,
            dst_dir_fd=stage if parent is None else parent, follow_symlinks=False)
    os.fsync(stage if parent is None else parent)


def snapshot_data(path, identity, expected=None):
    path = outside(path, identity)
    fd = open_dir(path)
    try:
        # verify() reads snapshot link objects. This transition does not support
        # them, so refuse before a readlink could alter an object's atime.
        preview = json.loads(read_file(fd, 'manifest.json'))
        require(all(item['kind'] != 'symlink' for item in preview['records']),
                'Source snapshot symlinks are unsupported for this transition')
        data = verify(fd, identity)
        digest = sha(read_file(fd, 'manifest.json'))
        require(expected is None or digest == expected, 'Independent snapshot changed')
        bound(fd, path)
        return data, digest
    finally:
        os.close(fd)


def paths(identity, stage_path):
    root = Path(identity['source'])
    stage_path = canonical(stage_path)
    require(stage_path.parent == root.parent and
            re.fullmatch(r'\.dragonarchy-source-stage-[a-zA-Z0-9_-]{8,64}', stage_path.name),
            'Stage must be the reviewed direct child of the source parent')
    return root, stage_path, Transaction(root), root.name + '.chezmoi-sync-cutover'


def stage_binding(parent, stage, stage_path, identity):
    info = os.fstat(parent)
    sinfo = os.fstat(stage)
    require(info.st_uid == identity['uid'] and not stat.S_IMODE(info.st_mode) & 0o022
            and sinfo.st_uid == identity['uid'] and stat.S_IMODE(sinfo.st_mode) == 0o700
            and mount_id(parent) == mount_id(stage), 'Unsupported parent or stage')
    supported(parent)
    supported(stage)
    require(hasattr(os, 'ST_NOATIME') and os.fstatvfs(parent).f_flag & os.ST_NOATIME,
            'Transition requires a noatime mount')
    bound(parent, stage_path.parent)
    bound(stage, stage_path)
    return info, sinfo


def begin(args, identity, lock):
    root, stage_path, tx, pending = paths(identity, args.stage)
    tx.check_cutover()
    snapshot, snapshot_hash = snapshot_data(args.snapshot, identity)
    parent = open_dir(root.parent)
    stage = None
    try:
        stage = open_dir(stage_path)
        pinfo, sinfo = stage_binding(parent, stage, stage_path, identity)
        require(set(os.listdir(stage)) == BASE - {INTENT}, 'Stage has unknown or missing artifacts')
        require(not os.path.lexists(root.parent / pending), 'Pending cutover already exists')
        receipt_raw = read_file(stage, 'STAGED.json')
        receipt = json.loads(receipt_raw)
        require(receipt['schema'] == 'dragonarchy-source-stage-v1'
                and receipt['identity'] == identity and receipt['stage_path'] == str(stage_path)
                and receipt['snapshot_manifest_sha256'] == snapshot_hash
                and receipt['publication_authorized'] is False
                and receipt['source_or_journal_exchanged'] is False
                and receipt['lock'] == lock
                and receipt['parent'] == {'dev': pinfo.st_dev, 'ino': pinfo.st_ino,
                    'uid': pinfo.st_uid, 'gid': pinfo.st_gid, 'mode': pinfo.st_mode,
                    'mount_id': mount_id(parent)}
                and receipt['stage'] == {'dev': sinfo.st_dev, 'ino': sinfo.st_ino,
                                         'mount_id': mount_id(stage)},
                'Stage receipt does not bind this source, lock, snapshot and stage')
        require(all(item['kind'] != 'symlink' for item in snapshot['records']),
                'Source snapshot symlinks are unsupported for this transition')
        require(stable(scan(parent, snapshot['roots'])) == stable(snapshot['records']),
                'Live source or transaction companions changed since snapshot')
        roots = {item['slot']: item for item in snapshot['records'] if not item['parts']}
        require(roots['source']['kind'] == 'directory' and roots['state']['kind'] == 'regular'
                and roots['lock']['kind'] == 'regular'
                and roots['stage']['kind'] == roots['backup']['kind'] == 'absent'
                and receipt['live_source'] == roots['source']['evidence']
                and receipt['live_journal'] == roots['state']['evidence'],
                'Snapshot or recorded live identities do not match the reviewed stage')
        staged = scan(stage, {'source': 'source'})
        require(all(item['kind'] != 'symlink' for item in staged)
                and sha(json.dumps(stable(staged), sort_keys=True).encode()) ==
                receipt['staged_observation_sha256']
                and staged[0]['evidence'] == receipt['staged_source'],
                'Staged source changed since review')
        journal = scan(stage, {'state': 'source.chezmoi-sync-state'})
        require(journal[0]['kind'] == 'regular'
                and journal[0]['evidence'] == receipt['staged_journal']
                and journal[0]['sha256'] == receipt['staged_journal_sha256']
                and journal[0]['sha256'] == receipt['merged_journal_sha256'],
                'Staged journal changed since review')
        old = observed(parent, root.name, tx.state.name)
        new = observed(stage, 'source', 'source.chezmoi-sync-state')
        require(old[0]['kind'] == new[0]['kind'] == 'directory'
                and next(r for r in old if r['slot'] == 'state')['kind'] == 'regular'
                and old[0]['evidence']['ino'] != new[0]['evidence']['ino'],
                'Unsupported source and journal topology')
        intent = {'schema': SCHEMA, 'identity': identity, 'stage': str(stage_path),
                  'snapshot': str(canonical(args.snapshot)), 'snapshot_hash': snapshot_hash,
                  'receipt_hash': sha(receipt_raw), 'lock': lock,
                  'parent': [pinfo.st_dev, pinfo.st_ino, pinfo.st_uid, pinfo.st_gid, pinfo.st_mode],
                  'stage_identity': [sinfo.st_dev, sinfo.st_ino], 'mount': mount_id(parent),
                  'old': old, 'new': new, 'readers_writers_quiescent_asserted': True,
                  'trusted_uid_stable_mount_asserted': True}
        raw = (json.dumps(intent, sort_keys=True) + '\n').encode()
        fd = os.open(INTENT, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=stage)
        with os.fdopen(fd, 'wb') as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
            info = os.fstat(stream.fileno())
            require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
                    and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == 0o600,
                    'Invalid newly created transition intent')
        require(read_file(stage, INTENT) == raw, 'Transition intent bytes differ')
        checked, checked_info = read_intent(stage)
        require(checked == intent and checked_info.st_nlink == 1
                and evidence(checked_info) == evidence(info),
                'Transition intent changed before pending marker')
        os.fsync(stage)
        # The existing durable intent itself is the exclusive pending marker.
        link_flag(stage, None, parent, pending)
        print(json.dumps({'state': 'pending', 'stage': str(stage_path)}))
    finally:
        if stage is not None:
            os.close(stage)
        os.close(parent)


def topology(parent, stage, root, tx, intent):
    live = observed(parent, root.name, tx.state.name)
    held = observed(stage, 'source', 'source.chezmoi-sync-state')
    def part(records, slot):
        return [item for item in records if item['slot'] == slot]
    result = []
    for slot in ('source', 'state'):
        old, new = part(intent['old'], slot), part(intent['new'], slot)
        current, other = part(live, slot), part(held, slot)
        if current == old and other == new:
            result.append('old')
        elif current == new and other == old:
            result.append('new')
        else:
            raise ValueError(f'Unknown {slot} topology or changed data; retain all names')
    require(tuple(result) in (('old', 'old'), ('new', 'old'), ('new', 'new')),
            'Unexpected mixed source/journal orientation; retain all names')
    return tuple(result)


def operate(args, identity, lock):
    root, stage_path, tx, pending = paths(identity, args.stage)
    release_gate = root.name + '.chezmoi-sync-source-release'
    parent = open_dir(root.parent)
    stage = None
    try:
        stage = open_dir(stage_path)
        pinfo, sinfo = stage_binding(parent, stage, stage_path, identity)
        intent, iinfo = read_intent(stage)
        require(intent['schema'] == SCHEMA and intent['identity'] == identity
                and intent['stage'] == str(stage_path) and intent['lock'] == lock
                and intent['parent'] == [pinfo.st_dev, pinfo.st_ino, pinfo.st_uid,
                                         pinfo.st_gid, pinfo.st_mode]
                and intent['stage_identity'] == [sinfo.st_dev, sinfo.st_ino]
                and intent['mount'] == mount_id(parent)
                and intent['readers_writers_quiescent_asserted'] is True
                and intent['trusted_uid_stable_mount_asserted'] is True,
                'Transition identity, lock or parent changed')
        snapshot_data(intent['snapshot'], identity, intent['snapshot_hash'])
        require(sha(read_file(stage, 'STAGED.json')) == intent['receipt_hash'], 'Stage receipt changed')
        names = set(os.listdir(stage))
        require(BASE <= names and names <= BASE | FLAGS, 'Unknown or missing stage artifacts')
        for name in names & FLAGS:
            require(os.path.samestat(iinfo, os.stat(name, dir_fd=stage, follow_symlinks=False)),
                    f'Unknown transition marker: {name}')
        try:
            marker = os.stat(pending, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            marker = None
        require(marker is None or os.path.samestat(iinfo, marker), 'Unknown pending marker')
        try:
            release = os.stat(release_gate, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            release = None
        require(release is None or os.path.samestat(iinfo, release), 'Unknown source release gate')
        require(iinfo.st_nlink == 1 + len(names & FLAGS) + (marker is not None) + (release is not None),
                'Unknown intent links; retain and inspect')
        try:
            state = topology(parent, stage, root, tx, intent)
        except (OSError, ValueError) as error:
            if args.command != 'inspect':
                raise
            def entry(fd, name):
                try:
                    return evidence(os.stat(name, dir_fd=fd, follow_symlinks=False))
                except FileNotFoundError:
                    return None
            print(json.dumps({'state': 'unknown', 'reason': str(error),
                              'pending': marker is not None, 'release_gate': release is not None,
                              'markers': sorted(names & FLAGS),
                              'live_source': entry(parent, root.name),
                              'live_journal': entry(parent, tx.state.name),
                              'stage_source': entry(stage, 'source'),
                              'stage_journal': entry(stage, 'source.chezmoi-sync-state'),
                              'instruction': 'Retain all names; no automatic recovery.'}))
            return
        require(('RELEASED-COMMIT' not in names or 'COMMITTED' in names)
                and ('ROLLED-BACK' not in names or 'ROLLBACK-INTENT' in names)
                and ('RELEASED-ROLLBACK' not in names or 'ROLLED-BACK' in names)
                and ('RELEASE-GATE-COMMIT' not in names or 'RELEASED-COMMIT' in names)
                and ('RELEASE-GATE-ROLLBACK' not in names or 'RELEASED-ROLLBACK' in names)
                and ('ROLLED-BACK' not in names or state == ('old', 'old'))
                and ('COMMITTED' not in names or 'ROLLBACK-INTENT' in names
                     or state == ('new', 'new')),
                'Transition markers contradict topology; retain all names')

        def verify_and_sync(expected, pending_expected, release_expected):
            """Rebind and sync even when a prior rename/link already happened."""
            def verify():
                current_parent, current_stage = stage_binding(parent, stage, stage_path, identity)
                current_intent, current_info = read_intent(stage)
                require(current_intent == intent and os.path.samestat(current_info, iinfo)
                        and intent['parent'] == [current_parent.st_dev, current_parent.st_ino,
                                                 current_parent.st_uid, current_parent.st_gid,
                                                 current_parent.st_mode]
                        and intent['stage_identity'] == [current_stage.st_dev, current_stage.st_ino]
                        and intent['mount'] == mount_id(parent),
                        'Transition identity changed during synchronization')
                current_names = set(os.listdir(stage))
                require(BASE <= current_names and current_names <= BASE | FLAGS,
                        'Unknown or missing transition artifacts')
                for name in current_names & FLAGS:
                    linked = os.open(name, os.O_PATH | os.O_NOFOLLOW, dir_fd=stage)
                    try:
                        require(os.path.samestat(current_info, os.fstat(linked))
                                and os.path.samestat(current_info, os.stat(name, dir_fd=stage, follow_symlinks=False))
                                and mount_id(linked) == mount_id(stage),
                                f'Unknown transition marker or mount: {name}')
                    finally:
                        os.close(linked)
                try:
                    current_marker = os.stat(pending, dir_fd=parent, follow_symlinks=False)
                except FileNotFoundError:
                    current_marker = None
                try:
                    current_release = os.stat(release_gate, dir_fd=parent, follow_symlinks=False)
                except FileNotFoundError:
                    current_release = None
                require((current_marker is not None) == pending_expected
                        and (current_marker is None or os.path.samestat(current_info, current_marker))
                        and (current_release is not None) == release_expected
                        and (current_release is None or os.path.samestat(current_info, current_release))
                        and current_info.st_nlink == 1 + len(current_names & FLAGS)
                        + (current_marker is not None) + (current_release is not None),
                        'Pending marker, release gate or intent links changed')
                for name, observed_info in ((pending, current_marker), (release_gate, current_release)):
                    if observed_info is not None:
                        linked = os.open(name, os.O_PATH | os.O_NOFOLLOW, dir_fd=parent)
                        try:
                            require(os.path.samestat(observed_info, os.fstat(linked))
                                    and mount_id(linked) == mount_id(parent),
                                    'Source marker path or mount changed')
                        finally:
                            os.close(linked)
                require(topology(parent, stage, root, tx, intent) == expected,
                        'Transition topology changed during synchronization')
                return current_info, current_names

            before, before_names = verify()
            fd = os.open(INTENT, READ, dir_fd=stage)
            try:
                require(evidence(os.fstat(fd)) == evidence(before), 'Transition intent replaced before fsync')
                os.fsync(fd)
                require(evidence(os.fstat(fd)) == evidence(before), 'Transition intent changed during fsync')
            finally:
                os.close(fd)
            os.fsync(parent)
            os.fsync(stage)
            after, after_names = verify()
            require(evidence(after) == evidence(before) and after_names == before_names,
                    'Transition intent or markers changed during fsync')

        def finish_release(expected, released_flag, archived_gate):
            verify_and_sync(expected, False, True)
            current_names = set(os.listdir(stage))
            require(released_flag in current_names, 'Released transition marker is missing')
            if archived_gate not in current_names:
                link_flag(stage, archived_gate)
            verify_and_sync(expected, False, True)
            gate_info = os.stat(release_gate, dir_fd=parent, follow_symlinks=False)
            intent_info = os.stat(INTENT, dir_fd=stage, follow_symlinks=False)
            archived_info = os.stat(archived_gate, dir_fd=stage, follow_symlinks=False)
            require(os.path.samestat(gate_info, intent_info)
                    and os.path.samestat(archived_info, intent_info)
                    and evidence(os.stat(release_gate, dir_fd=parent, follow_symlinks=False))
                    == evidence(gate_info), 'Release gate changed before unlink')
            os.unlink(release_gate, dir_fd=parent)
            verify_and_sync(expected, False, False)

        if args.command == 'inspect':
            print(json.dumps({'state': state, 'pending': marker is not None,
                              'release_gate': release is not None,
                              'markers': sorted(names & FLAGS), 'stage': str(stage_path)}))
            return
        if args.command != 'finish':
            require(release is None, 'Source release is in progress; finish it before another action')
        if (marker is None and args.command in ('commit', 'rollback')
                and not names & FLAGS and state == ('old', 'old')):
            # Begin may have stopped after the durable intent but before linking
            # the pending name. No namespace switch can precede that link.
            verify_and_sync(state, False, False)
            link_flag(stage, None, parent, pending)
            marker = os.stat(pending, dir_fd=parent, follow_symlinks=False)
        if args.command == 'rollback' and marker is None:
            require('RELEASED-COMMIT' in names and 'ROLLED-BACK' not in names
                    and state == ('new', 'new'), 'No released committed transition to roll back')
            verify_and_sync(state, False, False)
            link_flag(stage, None, parent, pending)
            marker = os.stat(pending, dir_fd=parent, follow_symlinks=False)
        if args.command == 'finish' and marker is None:
            if ('RELEASED-ROLLBACK' in names and 'ROLLED-BACK' in names
                    and state == ('old', 'old')):
                if release is not None:
                    finish_release(state, 'RELEASED-ROLLBACK', 'RELEASE-GATE-ROLLBACK')
                else:
                    verify_and_sync(state, False, False)
                print(json.dumps({'state': state, 'operation': 'already-released-rollback'}))
                return
            if ('RELEASED-COMMIT' in names and 'ROLLBACK-INTENT' not in names
                    and 'COMMITTED' in names and state == ('new', 'new')):
                if release is not None:
                    finish_release(state, 'RELEASED-COMMIT', 'RELEASE-GATE-COMMIT')
                else:
                    verify_and_sync(state, False, False)
                print(json.dumps({'state': state, 'operation': 'already-released-commit'}))
                return
        require(marker is not None, 'No pending transition; retain and inspect')
        verify_and_sync(state, True, release is not None)
        if args.command == 'commit':
            require('ROLLBACK-INTENT' not in names and 'RELEASED-COMMIT' not in names,
                    'Rollback or release already initiated')
            steps = [('source', ('old', 'old')), ('state', ('new', 'old'))]
        elif args.command == 'rollback':
            if 'ROLLBACK-INTENT' not in names:
                link_flag(stage, 'ROLLBACK-INTENT')
                names.add('ROLLBACK-INTENT')
            steps = [('state', ('new', 'new')), ('source', ('new', 'old'))]
        else:
            steps = []
        for slot, before in steps:
            if state == before:
                require(topology(parent, stage, root, tx, intent) == state, 'Topology changed')
                name = root.name if slot == 'source' else tx.state.name
                staged_name = 'source' if slot == 'source' else 'source.chezmoi-sync-state'
                rename_flags(parent, name, stage, staged_name, 2)  # RENAME_EXCHANGE
                os.fsync(parent)
                os.fsync(stage)
                state = topology(parent, stage, root, tx, intent)
        if args.command in ('commit', 'rollback'):
            wanted = ('new', 'new') if args.command == 'commit' else ('old', 'old')
            require(state == wanted, 'Unexpected exchange result; retain all names')
            verify_and_sync(wanted, True, False)
            flag = 'COMMITTED' if args.command == 'commit' else 'ROLLED-BACK'
            if flag not in names:
                link_flag(stage, flag)
            verify_and_sync(wanted, True, False)
        else:
            flag = 'RELEASED-ROLLBACK' if 'ROLLED-BACK' in names else 'RELEASED-COMMIT'
            wanted = ('old', 'old') if flag == 'RELEASED-ROLLBACK' else ('new', 'new')
            require(state == wanted and ('ROLLED-BACK' if flag == 'RELEASED-ROLLBACK'
                                         else 'COMMITTED') in names
                    and (flag != 'RELEASED-COMMIT' or 'ROLLBACK-INTENT' not in names)
                    and flag not in names, 'Cannot release an incomplete transition')
            require(topology(parent, stage, root, tx, intent) == wanted, 'Topology changed before release')
            if release is None:
                verify_and_sync(wanted, True, False)
                link_flag(stage, None, parent, release_gate)
            verify_and_sync(wanted, True, True)
            rename_flags(parent, pending, stage, flag, 1)  # RENAME_NOREPLACE
            finish_release(wanted, flag,
                           'RELEASE-GATE-ROLLBACK' if flag == 'RELEASED-ROLLBACK'
                           else 'RELEASE-GATE-COMMIT')
        print(json.dumps({'state': state, 'operation': args.command, 'stage': str(stage_path),
                          'source_and_journals_retained': True, 'target_applied': False}))
    finally:
        if stage is not None:
            os.close(stage)
        os.close(parent)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for command in ('begin', 'inspect', 'commit', 'rollback', 'finish'):
        child = sub.add_parser(command)
        for name in ('host', 'user', 'inventory-json', 'stage'):
            child.add_argument('--' + name, required=True)
        child.add_argument('--offline-local-inspection', action='store_true')
        if command == 'begin':
            child.add_argument('--snapshot', required=True)
        for name in ('authorize-transition', 'readers-writers-quiescent', 'trusted-uid-stable-mount'):
            child.add_argument('--' + name, action='store_true', required=True)
    args = parser.parse_args()
    for name in ('target', 'connection', 'home', 'source_dir'):
        setattr(args, name, None)
    _, identity = inventory_tuple(args, Path(__file__).resolve().parents[3])
    with source_lock(identity, target_absence='required' if args.command != 'inspect' else None,
                     allow_source_transition=True) as lock:
        Transaction(Path(identity['source'])).check_target_cutover()
        if args.command == 'begin':
            begin(args, identity, lock)
        else:
            operate(args, identity, lock)


if __name__ == '__main__':
    try:
        main()
    except subprocess.SubprocessError:
        print('Refused: external identity resolution failed. '
              'Retain source, journal, marker, stage and snapshot; inspect.', file=sys.stderr)
        sys.exit(2)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        print(f'Refused: {error}. Retain source, journal, marker, stage and snapshot; inspect.',
              file=sys.stderr)
        sys.exit(2)
