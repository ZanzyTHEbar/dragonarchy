"""Explicit single-leaf publication of a regular file, with retained recovery."""

import argparse
import binascii
from contextlib import contextmanager
import ctypes
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from types import SimpleNamespace

from cutover_plan import identity as plan_identity, inventory_tuple, make_plan, observe, read_regular, unique_json
from cutover_review import byte_path, report, select_decisions
from source_recovery import (READ, bound, canonical, evidence, fresh, mount_id, open_dir,
                             outside, packed, proc, read_file, regular, scan, sha, snapshot_locked,
                             stable, supported, verify as verify_source, write_file)
from sync_engine import Transaction, require_no_lock_intent, target_absence_barrier
from sync_manifest import require
from target_recovery import snapshot as snapshot_target, target_path, verify as verify_backup


SCHEMA = 'dragonarchy-target-exchange-v1'
MARKERS = ('COMMIT-INTENT', 'COMMITTED', 'ROLLBACK-INTENT', 'ROLLED-BACK')


def signature(info):
    return {name: getattr(info, 'st_' + name) for name in
            ('dev', 'ino', 'mode', 'uid', 'gid', 'nlink', 'size', 'mtime_ns')}


def exchange(parent, target, transaction):
    libc = ctypes.CDLL(None, use_errno=True)
    try:
        call = libc.renameat2
    except AttributeError as error:
        raise ValueError('renameat2 unavailable; no fallback') from error
    call.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
    call.restype = ctypes.c_int
    if call(parent, os.fsencode(target), transaction, b'stage', 2) != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))


def move_noreplace(source, name, destination, new_name):
    libc = ctypes.CDLL(None, use_errno=True)
    try:
        call = libc.renameat2
    except AttributeError as error:
        raise ValueError('renameat2 unavailable; no fallback') from error
    call.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
    call.restype = ctypes.c_int
    if call(source, os.fsencode(name), destination, os.fsencode(new_name), 1) != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))


@contextmanager
def source_lock(identity, *, target_absence=None, allow_ownership=False, allow_source_transition=False):
    path = Transaction(Path(identity['source'])).lock

    def lock_parent():
        # O_PATH pins each directory without reading it or requiring ownership
        # for O_NOATIME. Actual snapshot/exchange operations keep their stronger
        # no-atime and metadata checks.
        directory = canonical(str(path.parent))
        flags = os.O_PATH | os.O_NOFOLLOW | os.O_DIRECTORY
        current = os.open('/', flags)
        try:
            for part in directory.parts[1:]:
                child = os.open(part, flags, dir_fd=current)
                os.close(current)
                current = child
            return current
        except BaseException:
            os.close(current)
            raise

    def check_parent(parent):
        current = lock_parent()
        try:
            require(os.path.samestat(os.fstat(parent), os.fstat(current))
                    and mount_id(parent) == mount_id(current),
                    'Source lock parent path or mount changed')
        finally:
            os.close(current)

    parent = lock_parent()
    fd = None
    try:
        fd = os.open(path.name, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_uid == identity['uid']
                and info.st_nlink == 1 and info.st_size == 0 and stat.S_IMODE(info.st_mode) == 0o600,
                'Existing source sync lock must be an owned empty single-link 0600 file')
        require(os.path.samestat(info, os.stat(path.name, dir_fd=parent, follow_symlinks=False)),
                'Source lock path changed')
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        check_parent(parent)
        require(signature(os.fstat(fd)) == signature(info)
                and os.path.samestat(info, os.stat(path.name, dir_fd=parent, follow_symlinks=False)),
                'Source lock replaced')
        require_no_lock_intent(Path(identity['source']), parent)
        require(target_absence in (None, 'required', 'owner'), 'Invalid target absence mode')
        if target_absence is not None:
            target_absence_barrier(Path(identity['source']), fd, allow_pending=target_absence == 'owner',
                                   allow_ownership=allow_ownership,
                                   allow_source_transition=allow_source_transition)
        yield signature(info)
        check_parent(parent)
        require(signature(os.fstat(fd)) == signature(info)
                and os.path.samestat(info, os.stat(path.name, dir_fd=parent, follow_symlinks=False)),
                'Source lock replaced while held')
        require_no_lock_intent(Path(identity['source']), parent)
    finally:
        if fd is not None:
            os.close(fd)
        os.close(parent)


@contextmanager
def exchange_source_parent(identity, lock):
    """Pin the source-marker parent and same-mount held lock for one exchange."""
    root = Path(identity['source'])
    parent = open_dir(root.parent)
    lock_fd = None
    try:
        lock_name = Transaction(root).lock.name
        lock_fd = os.open(lock_name, os.O_PATH | os.O_NOFOLLOW, dir_fd=parent)
        parent_info = signature(os.fstat(parent))
        parent_mount = mount_id(parent)

        def check():
            now = signature(os.fstat(parent))
            require(all(now[field] == parent_info[field] for field in ('dev', 'ino', 'mode', 'uid', 'gid'))
                    and mount_id(parent) == parent_mount,
                    'Source marker parent or mount changed')
            bound(parent, root.parent)
            named_lock = os.open(lock_name, os.O_PATH | os.O_NOFOLLOW, dir_fd=parent)
            try:
                require(signature(os.fstat(lock_fd)) == signature(os.fstat(named_lock)) == lock
                        and mount_id(lock_fd) == mount_id(named_lock) == parent_mount
                        and signature(os.stat(lock_name, dir_fd=parent, follow_symlinks=False)) == lock,
                        'Source marker parent must contain the held lock on the same mount')
            finally:
                os.close(named_lock)

        check()
        yield check
        check()
    finally:
        if lock_fd is not None:
            os.close(lock_fd)
        os.close(parent)


def load_backup(path, identity, plan_hash, key, expected):
    location = outside(path, identity)
    fd = open_dir(location)
    try:
        data = verify_backup(fd, identity)
        bound(fd, location)
        record = data['record']
        old = record['evidence']
        observed = expected['identity']
        kind = expected['kind']
        require(kind in ('regular', 'symlink') and record['kind'] == kind,
                'Backup target type does not match the review')
        if kind == 'regular':
            require(stat.S_ISREG(old['mode']) and record['sha256'] == expected['sha256'],
                    'Backup regular-file content does not match the review')
        else:
            link_bytes = byte_path(expected['link_target']['bytes_base64'])
            require(stat.S_ISLNK(old['mode'])
                    and old['size'] > 0 and len(link_bytes) == old['size']
                    and byte_path(record['link']) == link_bytes,
                    'Backup symlink bytes do not match the review')
        require(data['target_base64'] == key and data['plan_sha256'] == plan_hash
                and old['nlink'] == 1
                and all(old[field] == observed[field] for field in
                        ('dev', 'ino', 'uid', 'gid', 'nlink', 'size', 'mtime_ns', 'ctime_ns'))
                and format(stat.S_IMODE(old['mode']), '04o') == observed['mode'],
                'Independent backup does not match the reviewed target')
        return data['record_sha256']
    finally:
        os.close(fd)


def known_file(parent, name, expected, proof):
    if stat.S_ISLNK(expected['mode']):
        # O_PATH|O_NOFOLLOW pins the symlink itself. Empty-path readlinkat
        # reads that inode's raw link bytes; it never opens the referent.
        link = os.open(name, os.O_PATH | os.O_NOFOLLOW, dir_fd=parent)
        try:
            before = os.fstat(link)
            require(stat.S_ISLNK(before.st_mode) and before.st_nlink == 1
                    and signature(before) == expected, 'Known symlink identity changed')
            require(mount_id(link) == mount_id(parent), 'Known symlink crosses a mount boundary')
            supported(None, proc(parent, name))
            raw = os.readlink(b'', dir_fd=link)
            # CPython may use a bounded readlink buffer. Never accept an
            # apparently truncated value or a filesystem without a link size.
            require(before.st_size > 0 and len(raw) == before.st_size and raw == byte_path(proof)
                    and evidence(os.fstat(link)) == evidence(before)
                    and evidence(os.stat(name, dir_fd=parent, follow_symlinks=False)) == evidence(before),
                    'Known symlink changed during inspection')
        finally:
            os.close(link)
        return
    fd = os.open(name, READ, dir_fd=parent)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and signature(before) == expected,
                'Known file identity changed')
        require(mount_id(fd) == mount_id(parent), 'Known file crosses a mount boundary')
        supported(fd)
        require(regular(fd) == proof and evidence(os.fstat(fd)) == evidence(before)
                and evidence(os.stat(name, dir_fd=parent, follow_symlinks=False)) == evidence(before),
                'Known file changed during inspection')
    finally:
        os.close(fd)


def entry(parent, name):
    try:
        info = os.stat(name, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return {'kind': 'absent'}
    kind = ('regular' if stat.S_ISREG(info.st_mode) else
            'directory' if stat.S_ISDIR(info.st_mode) else
            'symlink' if stat.S_ISLNK(info.st_mode) else 'special')
    return {'kind': kind, 'identity': signature(info), 'ctime_ns': info.st_ctime_ns}


def topology(parent, name, transaction, intent):
    target = entry(parent, name)
    stage = entry(transaction, 'stage')
    result = {'target': target, 'stage': stage, 'state': 'conflict'}
    if intent.get('operation', 'replace') == 'create':
        if target['kind'] == 'absent' and stage.get('identity') == intent['new']:
            orientation = 'original-at-target'
            current = (transaction, 'stage')
        elif stage['kind'] == 'absent' and target.get('identity') == intent['new']:
            orientation = 'replacement-at-target'
            current = (parent, name)
        else:
            return result
        try:
            known_file(*current, intent['new'], intent['new_sha256'])
        except (OSError, ValueError) as error:
            result['reason'] = str(error)
            return result
        result['state'] = orientation
        return result
    old_proof = (intent['old_link_base64'] if stat.S_ISLNK(intent['old']['mode'])
                 else intent['old_sha256'])
    if target.get('identity') == intent['old'] and stage.get('identity') == intent['new']:
        orientation = 'original-at-target'
        first = (parent, name, intent['old'], old_proof)
        second = (transaction, 'stage', intent['new'], intent['new_sha256'])
    elif target.get('identity') == intent['new'] and stage.get('identity') == intent['old']:
        orientation = 'replacement-at-target'
        first = (parent, name, intent['new'], intent['new_sha256'])
        second = (transaction, 'stage', intent['old'], old_proof)
    else:
        return result
    try:
        known_file(*first)
        known_file(*second)
    except (OSError, ValueError) as error:
        result['reason'] = str(error)
        return result
    result['state'] = orientation
    if stat.S_ISLNK(intent['old']['mode']):
        result['reviewed_old_link_base64'] = intent['old_link_base64']
    return result


def marker(transaction, name, intent_hash, create):
    data = (json.dumps({'schema': SCHEMA, 'intent_sha256': intent_hash,
                        'marker': name}, sort_keys=True) + '\n').encode()
    if name in os.listdir(transaction):
        require(read_file(transaction, name) == data, f'Invalid {name} marker')
    elif create:
        mask = os.umask(0o077)
        try:
            write_file(transaction, name, data)
        finally:
            os.umask(mask)
        os.fsync(transaction)
    else:
        raise ValueError(f'Missing {name} marker')


def open_control(parent, name, data):
    """Pin a recognized control inode, including its name, while it is used."""
    fd = os.open(name, READ, dir_fd=parent)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid == os.geteuid() and stat.S_IMODE(before.st_mode) == 0o600,
                'Control must be caller-owned single-link 0600 regular file')
        with os.fdopen(os.dup(fd), 'rb') as stream:
            require(stream.read() == data, 'Control contents changed')
        require(evidence(before) == evidence(os.fstat(fd))
                == evidence(os.stat(name, dir_fd=parent, follow_symlinks=False)),
                'Control inode or name changed')
        return fd, before
    except BaseException:
        os.close(fd)
        raise


def check_control(parent, name, fd, before, data, renamed=False):
    current = os.fstat(fd)
    require(signature(current) == signature(before)
            and (renamed or evidence(current) == evidence(before))
            and evidence(current) == evidence(os.stat(name, dir_fd=parent, follow_symlinks=False))
            and read_file(parent, name) == data
            and evidence(current) == evidence(os.fstat(fd))
            == evidence(os.stat(name, dir_fd=parent, follow_symlinks=False)),
            'Control inode, contents or name changed')


def sync_marker(transaction, name, intent_hash):
    data = (json.dumps({'schema': SCHEMA, 'intent_sha256': intent_hash,
                        'marker': name}, sort_keys=True) + '\n').encode()
    fd, before = open_control(transaction, name, data)
    try:
        os.fsync(fd)
        check_control(transaction, name, fd, before, data)
        os.fsync(transaction)
        check_control(transaction, name, fd, before, data)
    finally:
        os.close(fd)


def pending_data(identity, transaction_path, intent_hash):
    return (json.dumps({'schema': SCHEMA, 'identity': identity,
                        'transaction': str(transaction_path),
                        'intent_sha256': intent_hash}, sort_keys=True) + '\n').encode()


def check_pending_target(identity, transaction_path, intent_hash, action):
    """Read-only check before writing any local commit/rollback intent."""
    root = Path(identity['source'])
    parent = open_dir(root.parent)
    name = root.name + '.chezmoi-sync-target-cutover'
    data = pending_data(identity, transaction_path, intent_hash)
    try:
        finished = root.name + '.chezmoi-sync-target-done-' + intent_hash + '-finished-' + action
        try:
            os.stat(finished, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise ValueError(f'This target {action} was already finished; retain its marker')
        try:
            before = os.stat(name, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            require(read_file(parent, name) == data
                    and evidence(os.stat(name, dir_fd=parent, follow_symlinks=False)) == evidence(before),
                    'Pending target marker belongs to another or incomplete transaction')
        bound(parent, root.parent)
    finally:
        os.close(parent)


def pending_target(identity, transaction_path, intent_hash, action, lock):
    """Pin this exchange at the source lock's sibling until explicit finish."""
    root = Path(identity['source'])
    parent = open_dir(root.parent)
    name = root.name + '.chezmoi-sync-target-cutover'
    data = pending_data(identity, transaction_path, intent_hash)
    try:
        parent_info = signature(os.fstat(parent))
        parent_mount = mount_id(parent)

        def check_parent():
            now = signature(os.fstat(parent))
            require(all(now[field] == parent_info[field] for field in ('dev', 'ino', 'mode', 'uid', 'gid'))
                    and mount_id(parent) == parent_mount, 'Source marker parent or mount changed')
            bound(parent, root.parent)
            lock_fd = os.open(Transaction(root).lock.name, os.O_PATH | os.O_NOFOLLOW, dir_fd=parent)
            try:
                require(signature(os.fstat(lock_fd)) == lock and mount_id(lock_fd) == parent_mount
                        and signature(os.stat(Transaction(root).lock.name, dir_fd=parent,
                                              follow_symlinks=False)) == lock,
                        'Source marker parent no longer contains the held lock')
            finally:
                os.close(lock_fd)

        def absent(control):
            try:
                os.stat(control, dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                return True
            return False

        check_parent()
        done = root.name + '.chezmoi-sync-target-done-' + intent_hash + '-' + action
        if action in ('commit', 'rollback'):
            finished = root.name + '.chezmoi-sync-target-done-' + intent_hash + '-finished-' + action
            try:
                os.stat(finished, dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                raise ValueError(f'This target {action} was already finished; retain its marker')
            try:
                fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                             0o600, dir_fd=parent)
            except FileExistsError:
                pass
            else:
                with os.fdopen(fd, 'wb') as stream:
                    os.fchmod(stream.fileno(), 0o600)
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
            fd, observed = open_control(parent, name, data)
            try:
                check_parent()
                os.fsync(fd)
                check_control(parent, name, fd, observed, data)
                require(absent(finished), 'Finished marker appeared; retain both names')
                os.fsync(parent)
                check_parent()
                check_control(parent, name, fd, observed, data)
                require(absent(finished), 'Finished marker appeared; retain both names')
            finally:
                os.close(fd)
        else:
            # Release only the exact pending inode, without replacing any name.
            if absent(name):
                fd, observed = open_control(parent, done, data)
                archived = True
            else:
                fd, observed = open_control(parent, name, data)
                archived = False
            try:
                check_parent()
                require(absent(name if archived else done),
                        'Conflicting pending or archived marker; retain both names')
                os.fsync(fd)
                check_control(parent, done if archived else name, fd, observed, data)
                check_parent()
                require(absent(name if archived else done),
                        'Conflicting pending or archived marker; retain both names')
                if not archived:
                    move_noreplace(parent, name, parent, done)
                    check_parent()
                    require(absent(name), 'Pending marker reappeared after archive')
                    check_control(parent, done, fd, observed, data, renamed=True)
                    observed = os.fstat(fd)
                os.fsync(parent)
                check_parent()
                require(absent(name), 'Pending marker exists after archive; retain both names')
                check_control(parent, done, fd, observed, data)
            finally:
                os.close(fd)
        check_parent()
    finally:
        os.close(parent)


def require_safe_plan(plan):
    journal = plan['source_journal']
    require(not journal['blockers'] and
            (journal['status'] == 'absent' or
             (journal['status'] == 'complete' and journal['version'] == 'v2')),
            'Opaque, interrupted or otherwise blocked source journal requires separate review')
    blockers = sorted(set(plan['blockers']) - {'existing-home-target-review-required'})
    require(not blockers, f'Unresolved cutover blockers require separate review: {blockers}')


def json_equal(left, right):
    """Compare the JSON contract, including tuples serialized as arrays."""
    return json.dumps(left, sort_keys=True, ensure_ascii=True) == json.dumps(right, sort_keys=True, ensure_ascii=True)


def current_review(args, repo, plan, selected):
    current = make_plan(args, repo)
    require_safe_plan(plan)
    require_safe_plan(current)
    fields = ('target', 'selection', 'semantics', 'manifest_inputs', 'umask',
              'configuration', 'desired_semantics_resolved', 'unresolved',
              'existing_source_aliases', 'unselected_source_targets',
              'excluded', 'source_tree', 'source_journal')
    for field in fields:
        require(json_equal(current[field], plan[field]), f'Reviewed {field} changed')
    matches = [item for item in current['desired']
               if item['target_path']['bytes_base64'] == selected['target_path']['bytes_base64']]
    require(len(matches) == 1 and json_equal(matches[0], selected), 'Selected target or desired payload changed')


def prepare(args, repo, identity, lock, check_source_parent):
    plan_path = canonical(args.plan)
    decisions_path = canonical(args.decisions)
    plan_hash, plan, entries = report(str(plan_path))
    decision_bytes = read_regular(decisions_path)
    choices = select_decisions(json.loads(decision_bytes), plan_hash, entries)
    key = args.target_base64
    action = choices.get(key)
    require(plan['target'] == identity and action in ('replace', 'create'),
            'Explicit create or replace decision and selected inventory identity required')
    require(args.authorize_create if action == 'create' else args.authorize_replace,
            f'Explicit authorization for {action} is required')
    require(plan['desired_semantics_resolved'] is True and not plan['unresolved']
            and not plan['existing_source_aliases'] and not plan['unselected_source_targets'],
            'Source aliases, unselected source or unresolved semantics require review')
    require_safe_plan(plan)
    item = entries[key]
    require(item['kind'] == 'regular'
            and item['existing']['kind'] in (('absent',) if action == 'create' else ('regular', 'symlink'))
            and item['payload'] is not None and re.fullmatch(r'0[0-7]{3}', item['mode'])
            and int(item['mode'], 8) & stat.S_IRUSR,
            'Only a readable regular desired file and an absent or replaceable leaf are supported')
    require((args.backup is None) if action == 'create' else (args.backup is not None),
            'Replacement requires an independent backup; creation has no prior leaf to back up')
    target = target_path(key, identity)
    txpath = canonical(args.transaction)
    require(txpath.parent == target.parent and
            re.fullmatch(r'\.dragonarchy-cutover-[a-zA-Z0-9_-]{8,64}', txpath.name),
            'Transaction must be a fresh named direct child of the target parent')
    payload = Path(os.fsdecode(byte_path(item['payload']['bytes_base64'])))
    require(payload.is_relative_to(repo), 'Desired payload is outside the repository')
    plan_bytes = read_regular(plan_path)
    require(sha(plan_bytes) == plan_hash, 'Plan changed')
    backup_hash = (load_backup(args.backup, identity, plan_hash, key, item['existing'])
                   if action == 'replace' else None)
    current_review(args, repo, plan, item)
    content = read_regular(payload)
    require(sha(content) == item['sha256']
            and observe(payload).get('identity') == item['payload_identity'], 'Desired payload changed')
    parent = open_dir(target.parent)
    transaction = None
    try:
        parent_info = os.fstat(parent)
        require(parent_info.st_uid == identity['uid'] and not os.listxattr(parent),
                'Target parent owner/ACL/xattrs unsupported')
        old_kind = item['existing']['kind']
        oldinfo = None
        if action == 'replace':
            oldfd = os.open(target.name, (os.O_PATH | os.O_NOFOLLOW) if old_kind == 'symlink' else READ,
                            dir_fd=parent)
            try:
                oldinfo = os.fstat(oldfd)
                require((stat.S_ISLNK(oldinfo.st_mode) if old_kind == 'symlink'
                         else stat.S_ISREG(oldinfo.st_mode))
                        and oldinfo.st_uid == identity['uid']
                        and oldinfo.st_nlink == 1 and mount_id(oldfd) == mount_id(parent)
                        and plan_identity(oldinfo) == item['existing']['identity'],
                        'Target identity, ownership or hardlink count changed')
                old_proof = (item['existing']['link_target']['bytes_base64'] if old_kind == 'symlink'
                             else item['existing']['sha256'])
                known_file(parent, target.name, signature(oldinfo), old_proof)
                require(evidence(os.fstat(oldfd)) == evidence(oldinfo)
                        and observe(target) == item['existing'], 'Target changed')
            finally:
                os.close(oldfd)
        else:
            require(entry(parent, target.name)['kind'] == 'absent'
                    and observe(target) == item['existing'], 'Reviewed absent target changed')
        bound(parent, target.parent)
        check_source_parent()
        old_mask = os.umask(0o077)
        try:
            os.mkdir(txpath.name, 0o700, dir_fd=parent)
            transaction = os.open(txpath.name, READ | os.O_DIRECTORY, dir_fd=parent)
            os.fsync(parent)
            print(json.dumps({'transaction': str(txpath), 'state': 'initializing',
                              'instruction': 'Retain all artifacts if interrupted.'}), flush=True)
            check_source_parent()
            stage = os.open('stage', os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                            0o600, dir_fd=transaction)
            try:
                with os.fdopen(os.dup(stage), 'wb') as stream:
                    stream.write(content)
                    stream.flush()
                gid = (oldinfo.st_gid if oldinfo is not None else
                       parent_info.st_gid if parent_info.st_mode & stat.S_ISGID else os.getegid())
                os.fchown(stage, -1, gid)
                os.fchmod(stage, int(item['mode'], 8))
                os.fsync(stage)
                newinfo = os.fstat(stage)
                require(newinfo.st_uid == identity['uid'] and newinfo.st_gid == gid
                        and newinfo.st_nlink == 1, 'Replacement ownership or link count unsupported')
                supported(stage)
                os.lseek(stage, 0, os.SEEK_SET)
                require(regular(stage) == item['sha256']
                        and evidence(os.fstat(stage)) == evidence(newinfo), 'Staged file changed')
            finally:
                os.close(stage)
            require(mount_id(parent) == mount_id(transaction), 'Transaction crosses a mount boundary')
            txinfo = os.fstat(transaction)
            require(txinfo.st_uid == identity['uid'] and stat.S_IMODE(txinfo.st_mode) == 0o700
                    and not os.listxattr(transaction), 'Transaction directory is not private')
            require(observe(target) == item['existing'], 'Target changed while preparing')
            if action == 'replace':
                require(load_backup(args.backup, identity, plan_hash, key, item['existing']) == backup_hash,
                        'Backup changed while preparing')
            intent = {'schema': SCHEMA, 'identity': identity, 'target_base64': key,
                      'transaction': str(txpath),
                      'backup': str(canonical(args.backup)) if args.backup else None,
                      'replace_authorized': action == 'replace', 'writers_quiescent_asserted': True,
                      'trusted_uid_stable_mount_asserted': True,
                      'backup_record_sha256': backup_hash, 'plan_sha256': plan_hash,
                      'decisions_sha256': sha(decision_bytes), 'lock': lock,
                      'parent': signature(parent_info), 'parent_mount': mount_id(parent),
                      'transaction_dev': txinfo.st_dev, 'transaction_ino': txinfo.st_ino,
                      'old': signature(oldinfo) if oldinfo is not None else None,
                      'old_sha256': item['existing'].get('sha256'),
                      'new': signature(newinfo), 'new_sha256': item['sha256']}
            if action == 'create':
                intent.update(operation='create', create_authorized=True)
            if old_kind == 'symlink':
                intent['old_link_base64'] = packed(byte_path(old_proof))
            check_source_parent()
            write_file(transaction, 'plan.json', plan_bytes)
            write_file(transaction, 'decisions.json', decision_bytes)
            write_file(transaction, 'intent.json', (json.dumps(intent, sort_keys=True) + '\n').encode())
            os.fsync(transaction)
        finally:
            os.umask(old_mask)
        bound(parent, target.parent)
        bound(transaction, txpath)
    finally:
        if transaction is not None:
            os.close(transaction)
        os.close(parent)
    return {'transaction': str(txpath), 'state': 'prepared', 'target_changed': False}


def reviewed_transaction_provenance(transaction, txpath, intent, identity):
    """Verify reviewed intent and independent original backup, without live topology."""
    action = intent.get('operation', 'replace')
    require(action in ('create', 'replace'), 'Unknown target operation')
    plan_hash, plan, entries = report(str(txpath / 'plan.json'))
    decisions = read_file(transaction, 'decisions.json')
    choices = select_decisions(json.loads(decisions), plan_hash, entries)
    key = intent['target_base64']
    require(plan_hash == intent['plan_sha256'] and sha(decisions) == intent['decisions_sha256']
            and plan['target'] == identity and choices.get(key) == action,
            'Reviewed plan or explicit choice changed')
    item = entries[key]
    old = intent['old']
    old_kind = item['existing']['kind']
    if action == 'create':
        old_matches = (old_kind == 'absent' and old is None and intent['old_sha256'] is None
                       and intent['backup'] is None and intent['backup_record_sha256'] is None
                       and intent['new']['uid'] == identity['uid'])
    else:
        expected = item['existing']['identity']
        if old_kind == 'regular':
            old_matches = (stat.S_ISREG(old['mode'])
                           and intent['old_sha256'] == item['existing']['sha256'])
        elif old_kind == 'symlink':
            old_matches = (stat.S_ISLNK(old['mode']) and intent['old_sha256'] is None
                           and byte_path(intent['old_link_base64'])
                           == byte_path(item['existing']['link_target']['bytes_base64']))
        else:
            old_matches = False
        old_matches = (old_matches
                       and all(old[field] == expected[field] for field in
                               ('dev', 'ino', 'uid', 'gid', 'nlink', 'size', 'mtime_ns'))
                       and format(stat.S_IMODE(old['mode']), '04o') == expected['mode']
                       and old['nlink'] == 1
                       and intent['new']['uid'] == old['uid'] and intent['new']['gid'] == old['gid'])
    require(item['kind'] == 'regular' and old_matches
            and intent['new_sha256'] == item['sha256']
            and stat.S_ISREG(intent['new']['mode'])
            and stat.S_IMODE(intent['new']['mode']) == int(item['mode'], 8)
            and intent['new']['nlink'] == 1, 'Intent does not match reviewed leaf')
    if action == 'replace':
        require(load_backup(intent['backup'], identity, plan_hash, key, item['existing'])
                == intent['backup_record_sha256'], 'Backup changed')
    return plan_hash, plan, item


def run_existing(args, repo, identity, lock, check_source_parent=None):
    txpath = canonical(args.transaction)
    transaction = open_dir(txpath)
    parent = None
    try:
        info = os.fstat(transaction)
        require(info.st_uid == identity['uid'] and stat.S_IMODE(info.st_mode) == 0o700
                and not os.listxattr(transaction), 'Transaction directory is not private')
        require(re.fullmatch(r'\.dragonarchy-cutover-[a-zA-Z0-9_-]{8,64}', txpath.name),
                'Invalid transaction directory name')
        try:
            raw = read_file(transaction, 'intent.json')
            intent = json.loads(raw)
        except (OSError, ValueError, TypeError) as error:
            if args.command != 'inspect':
                raise
            print(json.dumps({'transaction': str(txpath), 'state': 'unverified-incomplete-intent',
                              'stage': entry(transaction, 'stage'),
                              'names': [os.fsencode(name).hex() for name in os.listdir(transaction)],
                              'reason': str(error), 'source_journal_revalidated': False,
                              'instruction': 'Retain all entries; target is unknown.'}))
            return
        action = intent.get('operation', 'replace')
        require(action in ('create', 'replace'), 'Unknown target operation')
        require(intent['schema'] == SCHEMA and intent['identity'] == identity
                and intent['transaction'] == str(txpath)
                and ((action == 'replace' and intent['replace_authorized'] is True)
                     or (action == 'create' and intent.get('create_authorized') is True
                         and intent['replace_authorized'] is False))
                and intent['writers_quiescent_asserted'] is True
                and intent['trusted_uid_stable_mount_asserted'] is True
                and (args.command == 'inspect' or intent['lock'] == lock)
                and intent['transaction_dev'] == info.st_dev and intent['transaction_ino'] == info.st_ino,
                'Transaction identity changed')
        target = target_path(intent['target_base64'], identity)
        require(txpath.parent == target.parent, 'Transaction parent changed')
        parent = open_dir(target.parent)
        parent_info = signature(os.fstat(parent))
        parent_ok = (all(parent_info[field] == intent['parent'][field]
                         for field in ('dev', 'ino', 'uid', 'gid', 'mode'))
                     and mount_id(parent) == intent['parent_mount'] == mount_id(transaction)
                     and not os.listxattr(parent))
        if not parent_ok and args.command == 'inspect':
            print(json.dumps({'transaction': str(txpath), 'target_path_base64': intent['target_base64'],
                              'state': 'parent-or-mount-changed', 'expected_parent': intent['parent'],
                              'observed_parent': parent_info, 'stage': entry(transaction, 'stage'),
                              'target': entry(parent, target.name), 'snapshot_consistent': False,
                              'source_journal_revalidated': False,
                              'instruction': 'Names are untrusted; retain all entries.'}, ensure_ascii=True))
            return
        require(parent_ok, 'Target parent, ACL/xattrs or mount changed')
        bound(parent, target.parent)
        bound(transaction, txpath)

        def check_directories():
            now_parent = signature(os.fstat(parent))
            now_tx = os.fstat(transaction)
            require(all(now_parent[field] == intent['parent'][field]
                        for field in ('dev', 'ino', 'uid', 'gid', 'mode'))
                    and now_tx.st_dev == intent['transaction_dev']
                    and now_tx.st_ino == intent['transaction_ino']
                    and now_tx.st_uid == identity['uid'] and stat.S_IMODE(now_tx.st_mode) == 0o700
                    and not os.listxattr(parent) and not os.listxattr(transaction)
                    and mount_id(parent) == intent['parent_mount'] == mount_id(transaction),
                    'Target parent, transaction, ACL/xattrs or mount changed')
            bound(parent, target.parent)
            bound(transaction, txpath)

        def sync_topology(expected):
            check_directories()
            before = topology(parent, target.name, transaction, intent)
            require(before['state'] == expected, 'Unexpected target topology; retain both names: '
                    + json.dumps(before, ensure_ascii=True, sort_keys=True))
            os.fsync(parent)
            os.fsync(transaction)
            check_directories()
            require(topology(parent, target.name, transaction, intent) == before,
                    'Target topology changed while syncing; retain both names')

        def check_artifacts(orientation):
            required_names = {'intent.json', 'plan.json', 'decisions.json'}
            if action == 'replace' or orientation == 'original-at-target':
                required_names.add('stage')
            observed_names = set(os.listdir(transaction))
            require(required_names <= observed_names and observed_names <= required_names | set(MARKERS),
                    'Unknown or missing transaction artifacts; retain all names')
            return observed_names

        names = set(os.listdir(transaction))
        state = topology(parent, target.name, transaction, intent)
        state['transaction'] = str(txpath)
        state['target_path_base64'] = intent['target_base64']
        state['operation'] = action
        state['markers'] = sorted(names & set(MARKERS))
        state['artifact_names_hex'] = sorted(os.fsencode(name).hex() for name in names)
        if args.command == 'inspect':
            state['snapshot_consistent'] = False
            state['source_journal_revalidated'] = False
            state['pending_marker'] = os.path.lexists(
                str(identity['source']) + '.chezmoi-sync-target-cutover')
            print(json.dumps(state, ensure_ascii=True, sort_keys=True))
            return
        if args.command in ('commit', 'rollback', 'finish'):
            require(args.authorize_create if action == 'create' else args.authorize_replace,
                    f'Explicit authorization for {action} is required')
        required = {'intent.json', 'plan.json', 'decisions.json'}
        if action == 'replace' or state['state'] == 'original-at-target':
            required.add('stage')
        require(required <= names and names <= required | set(MARKERS),
                'Unknown or missing transaction artifacts; retain all names')
        require(state['state'] != 'conflict', 'Unexpected topology; inspect and preserve both names: '
                + json.dumps(state, ensure_ascii=True, sort_keys=True))
        digest = sha(raw)
        for name in names & set(MARKERS):
            marker(transaction, name, digest, False)
        require(('COMMITTED' not in names or 'COMMIT-INTENT' in names)
                and ('ROLLBACK-INTENT' not in names or 'COMMIT-INTENT' in names)
                and ('ROLLED-BACK' not in names or 'ROLLBACK-INTENT' in names),
                'Inconsistent transaction markers')
        plan_hash, plan, item = reviewed_transaction_provenance(transaction, txpath, intent, identity)
        key = intent['target_base64']
        if args.command == 'verify-commit':
            require(names == required | {'COMMIT-INTENT', 'COMMITTED'}
                    and state['state'] == 'replacement-at-target',
                    'Exchange is incomplete, rolled back or no longer has the committed topology')
            # Recheck while holding the cooperative source lock; verification
            # never creates a marker or grants normal apply authority.
            bound(parent, target.parent)
            bound(transaction, txpath)
            require(topology(parent, target.name, transaction, intent)['state'] == 'replacement-at-target',
                    'Target or retained original changed during verification')
            if action == 'replace':
                require(load_backup(intent['backup'], identity, plan_hash, key, item['existing'])
                        == intent['backup_record_sha256'], 'Backup changed during verification')
            return {'transaction': str(txpath), 'state': 'committed-exchange-verified',
                    'target_path_base64': key, 'operation': action, 'backup_retained': action == 'replace',
                    'original_retained': action == 'replace', 'source_journal_revalidated': False,
                    'current_desired_state_revalidated': False,
                     'managed_target_ownership_granted': False,
                     'normal_apply_authorized': False}
        if args.command == 'ownership-status':
            require({'COMMIT-INTENT', 'COMMITTED'} <= names,
                    'Enrolled publication markers are missing')
            return {'transaction': str(txpath), 'intent_sha256': digest,
                    'target_path_base64': key, 'operation': action, 'state': state['state'],
                    'markers': sorted(names & set(MARKERS))}
        if args.command == 'finish':
            check_source_parent()
            rolled_back = 'ROLLED-BACK' in names
            require(('ROLLBACK-INTENT' in names and state['state'] == 'original-at-target')
                    if rolled_back else
                    ('COMMITTED' in names and 'ROLLBACK-INTENT' not in names
                     and state['state'] == 'replacement-at-target'),
                     'Only a complete target exchange or rollback can be finished')
            check_directories()
            for name in sorted(names & set(MARKERS)):
                sync_marker(transaction, name, digest)
                check_directories()
            sync_topology('original-at-target' if rolled_back else 'replacement-at-target')
            if action == 'replace':
                require(load_backup(intent['backup'], identity, plan_hash, key, item['existing'])
                        == intent['backup_record_sha256'], 'Backup changed before finish')
            require(check_artifacts(state['state']) == names,
                    'Transaction artifacts changed before finish')
            check_source_parent()
            pending_target(identity, txpath, digest,
                           'finished-rollback' if rolled_back else 'finished-commit', lock)
            check_directories()
            require(topology(parent, target.name, transaction, intent)['state']
                    == ('original-at-target' if rolled_back else 'replacement-at-target'),
                    'Target topology changed while finishing; retain all names')
            return {'transaction': str(txpath), 'state': 'finished',
                    'original_retained': action == 'replace', 'managed_target_ownership_granted': False}
        check_pending_target(identity, txpath, digest, args.command)
        check_source_parent()
        if args.command == 'commit':
            require('ROLLBACK-INTENT' not in names and 'ROLLED-BACK' not in names,
                    'Rollback already initiated')
            if 'COMMIT-INTENT' in names:
                marker(transaction, 'COMMIT-INTENT', digest, False)
            else:
                require(state['state'] == 'original-at-target', 'No commit intent for current topology')
                current_review(args, repo, plan, item)
                check_source_parent()
                marker(transaction, 'COMMIT-INTENT', digest, True)
            if state['state'] == 'original-at-target':
                require('COMMITTED' not in names, 'Completed marker contradicts topology')
                current_review(args, repo, plan, item)
                wanted = 'replacement-at-target'
            else:
                wanted = None
        else:
            marker(transaction, 'COMMIT-INTENT', digest, False)
            if 'ROLLBACK-INTENT' in names:
                marker(transaction, 'ROLLBACK-INTENT', digest, False)
            else:
                require(state['state'] == 'replacement-at-target', 'No published replacement to roll back')
                check_source_parent()
                marker(transaction, 'ROLLBACK-INTENT', digest, True)
            if state['state'] == 'replacement-at-target':
                require('ROLLED-BACK' not in names, 'Rollback marker contradicts topology')
                wanted = 'original-at-target'
            else:
                wanted = None
        check_directories()
        sync_marker(transaction, 'COMMIT-INTENT', digest)
        if args.command == 'rollback':
            sync_marker(transaction, 'ROLLBACK-INTENT', digest)
        check_directories()
        expected_markers = (names & set(MARKERS)) | {'COMMIT-INTENT'}
        if args.command == 'rollback':
            expected_markers.add('ROLLBACK-INTENT')
        check_source_parent()
        pending_target(identity, txpath, digest, args.command, lock)
        if wanted is not None:
            # Replacement retains a displaced entry; creation/rollback use
            # no-replace moves and refuse a conflicting destination.
            if action == 'replace':
                require(load_backup(intent['backup'], identity, plan_hash, key, item['existing'])
                        == intent['backup_record_sha256'], 'Backup changed before exchange')
            check_source_parent()
            check_directories()
            require(check_artifacts(state['state']) & set(MARKERS) == expected_markers,
                    'Transaction markers changed before exchange')
            fresh_state = topology(parent, target.name, transaction, intent)
            require(fresh_state['state'] == state['state'],
                    'Topology changed before exchange; retain both names: '
                    + json.dumps(fresh_state, ensure_ascii=True, sort_keys=True))
            try:
                if action == 'replace':
                    exchange(parent, target.name, transaction)
                elif wanted == 'replacement-at-target':
                    move_noreplace(transaction, 'stage', parent, target.name)
                else:
                    move_noreplace(parent, target.name, transaction, 'stage')
            except OSError as error:
                after = topology(parent, target.name, transaction, intent)
                raise ValueError(f'Exchange failed or outcome unknown: {error}; retained: '
                                 + json.dumps(after, ensure_ascii=True, sort_keys=True)) from error
            after = topology(parent, target.name, transaction, intent)
            require(after['state'] == wanted, 'Exchange displaced an unexpected entry; retain both names: '
                    + json.dumps(after, ensure_ascii=True, sort_keys=True))
        expected = 'replacement-at-target' if args.command == 'commit' else 'original-at-target'
        # A retry after a successful rename and failed fsync must synchronize
        # both directories again before publishing the completion marker.
        check_source_parent()
        sync_topology(expected)
        require(check_artifacts(expected) & set(MARKERS) == expected_markers,
                'Transaction markers changed before completion')
        if action == 'replace':
            require(load_backup(intent['backup'], identity, plan_hash, key, item['existing'])
                    == intent['backup_record_sha256'], 'Backup changed before completion')
        completion = 'COMMITTED' if args.command == 'commit' else 'ROLLED-BACK'
        check_source_parent()
        marker(transaction, completion, digest, True)
        check_directories()
        sync_marker(transaction, completion, digest)
        check_directories()
        require(topology(parent, target.name, transaction, intent)['state'] == expected,
                'Target topology changed after completion; retain both names')
        return {'transaction': str(txpath), 'state': wanted or state['state'],
                'backup_retained': action == 'replace',
                'stage_retained': action == 'replace' or wanted == 'original-at-target'
                                  or (wanted is None and state['state'] == 'original-at-target'),
                'source_journal_revalidated': (args.command == 'commit'
                                               and state['state'] == 'original-at-target')}
    finally:
        if parent is not None:
            os.close(parent)
        os.close(transaction)


OWNERSHIP_SCHEMA = 'dragonarchy-target-baseline-v1'


def ownership_path(identity):
    return Path(str(identity['source']) + '.chezmoi-sync-target-ownership')


def write_owned_record(directory, name, record):
    fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory)
    try:
        os.fchmod(fd, 0o600)
        info = os.fstat(fd)
        record = {**record, 'control_inode': [info.st_dev, info.st_ino]}
        data = (json.dumps(record, sort_keys=True) + '\n').encode()
        with os.fdopen(os.dup(fd), 'wb') as stream:
            stream.write(data)
            stream.flush()
        os.fsync(fd)
        require(signature(os.fstat(fd)) == signature(os.stat(name, dir_fd=directory, follow_symlinks=False)),
                'Ownership control replaced while writing')
        os.fsync(directory)
        return record
    finally:
        os.close(fd)


def read_owned_record(directory, name):
    before = os.stat(name, dir_fd=directory, follow_symlinks=False)
    raw = read_file(directory, name)
    record = unique_json(raw)
    require(isinstance(record, dict) and record.get('control_inode') == [before.st_dev, before.st_ino]
            and evidence(before) == evidence(os.stat(name, dir_fd=directory, follow_symlinks=False)),
            'Unknown or changed ownership control')
    fd = os.open(name, READ, dir_fd=directory)
    try:
        require(evidence(before) == evidence(os.fstat(fd))
                and mount_id(fd) == mount_id(directory), 'Ownership control replaced or mounted')
        supported(fd)
        require(evidence(before) == evidence(os.fstat(fd))
                == evidence(os.stat(name, dir_fd=directory, follow_symlinks=False)),
                'Ownership control changed during inspection')
    finally:
        os.close(fd)
    return record, raw


def owned_call(args, repo, identity, lock, check_source_parent, command):
    call = SimpleNamespace(**vars(args))
    call.command = command
    call.authorize_create = True
    call.authorize_replace = True
    return run_existing(call, repo, identity, lock, check_source_parent)


def finished_control(identity, txpath, intent_hash, action):
    source = Path(identity['source'])
    parent = open_dir(source.parent)
    try:
        name = source.name + '.chezmoi-sync-target-done-' + intent_hash + '-finished-' + action
        fd, info = open_control(parent, name, pending_data(identity, txpath, intent_hash))
        try:
            require(mount_id(fd) == mount_id(parent), 'Finished marker mount changed')
            check_control(parent, name, fd, info, pending_data(identity, txpath, intent_hash))
            bound(parent, source.parent)
            return evidence(info)
        finally:
            os.close(fd)
    finally:
        os.close(parent)


def require_no_target_pending(identity):
    source = Path(identity['source'])
    parent = open_dir(source.parent)
    try:
        require(entry(parent, source.name + '.chezmoi-sync-target-cutover')['kind'] == 'absent',
                'A pending target exchange exists; retain and inspect it')
        bound(parent, source.parent)
    finally:
        os.close(parent)


def require_no_release_gate(identity):
    source = Path(identity['source'])
    parent = open_dir(source.parent)
    try:
        require(entry(parent, source.name + '.chezmoi-sync-target-release')['kind'] == 'absent',
                'An ownership release gate exists; retain and inspect it')
        bound(parent, source.parent)
    finally:
        os.close(parent)


def check_owned_pending(identity, txpath, intent_hash):
    source = Path(identity['source'])
    parent = open_dir(source.parent)
    try:
        name = source.name + '.chezmoi-sync-target-cutover'
        if entry(parent, name)['kind'] != 'absent':
            data = pending_data(identity, txpath, intent_hash)
            fd, info = open_control(parent, name, data)
            try:
                require(mount_id(fd) == mount_id(parent), 'Pending marker mount changed')
                check_control(parent, name, fd, info, data)
            finally:
                os.close(fd)
        bound(parent, source.parent)
    finally:
        os.close(parent)


def enrollment_current_review(args, repo, identity, txpath, intent):
    plan_hash, plan, entries = report(str(txpath / 'plan.json'))
    require(plan_hash == intent['plan_sha256'], 'Enrollment plan changed')
    current = make_plan(args, repo)
    require_safe_plan(plan)
    require_safe_plan(current)
    require(current['source_journal']['status'] == 'complete'
            and current['source_journal']['version'] == 'v2',
            'Enrollment requires the current complete v2 source journal')
    fields = ('target', 'selection', 'semantics', 'manifest_inputs', 'umask',
              'configuration', 'desired_semantics_resolved', 'unresolved',
              'existing_source_aliases', 'unselected_source_targets',
              'excluded', 'source_tree', 'source_journal')
    for field in fields:
        require(json_equal(current[field], plan[field]), f'Reviewed {field} changed before enrollment')
    key = intent['target_base64']
    selected = entries[key]
    matches = [item for item in current['desired'] if item['target_path']['bytes_base64'] == key]
    require(len(matches) == 1 and json_equal(
            {k: v for k, v in matches[0].items() if k not in ('existing', 'category')},
            {k: v for k, v in selected.items() if k not in ('existing', 'category')}),
            'Selected desired leaf changed before enrollment')
    item = matches[0]
    source = item['current_source']
    recorded = item['source_evidence']
    require(item['origin'] == 'manifest' and item['kind'] == 'regular'
            and item['payload'] is not None and item['payload_identity'] is not None
            and source['kind'] == 'regular' and source['relative'] == item['source_path']
            and recorded.get('source_path') == item['source_path']
            and recorded.get('assessment') == 'matches-source-evidence'
            and recorded.get('recorded_evidence') == [
                'f', format(int(source['identity']['mode'], 8), 'o'), source['sha256']]
            and source['sha256'] == item['sha256']
            and source['identity']['mode'] == item['payload_identity']['mode'],
            'Selected source leaf must be journal-owned and match the reviewed payload')


def enroll_ownership(args, repo, identity, lock, check_source_parent):
    require(args.authorize_enroll, 'Explicit --authorize-enroll is required')
    txpath = canonical(args.transaction)
    status = owned_call(args, repo, identity, lock, check_source_parent, 'verify-commit')
    transaction = open_dir(txpath)
    try:
        intent_raw = read_file(transaction, 'intent.json')
        intent = unique_json(intent_raw)
        digest = sha(intent_raw)
        require(status['target_path_base64'] == intent['target_base64'],
                'Verified target differs from enrollment intent')
        enrollment_current_review(args, repo, identity, txpath, intent)
        archive = finished_control(identity, txpath, digest, 'commit')
        Transaction(Path(identity['source'])).check_target_cutover()
        require(owned_call(args, repo, identity, lock, check_source_parent, 'verify-commit') == status,
                'Committed exchange changed before enrollment')
        parent_path = Path(identity['source']).parent
        parent = open_dir(parent_path)
        root = None
        try:
            info = os.fstat(parent)
            require(info.st_uid == identity['uid'] and not stat.S_IMODE(info.st_mode) & 0o022,
                    'Ownership parent must be user-owned and not group/world writable')
            supported(parent)
            check_source_parent()
            mask = os.umask(0o077)
            try:
                os.mkdir(ownership_path(identity).name, 0o700, dir_fd=parent)
            finally:
                os.umask(mask)
            os.fsync(parent)
            root = os.open(ownership_path(identity).name, READ | os.O_DIRECTORY, dir_fd=parent)
            root_info = os.fstat(root)
            require(root_info.st_uid == identity['uid'] and stat.S_IMODE(root_info.st_mode) == 0o700
                    and mount_id(root) == mount_id(parent), 'Invalid ownership root')
            supported(root)
            bound(parent, parent_path)
            bound(root, ownership_path(identity))
            require(finished_control(identity, txpath, digest, 'commit') == archive
                    and owned_call(args, repo, identity, lock, check_source_parent, 'verify-commit') == status,
                    'Exchange changed while enrolling')
            require_no_target_pending(identity)
            enrollment_current_review(args, repo, identity, txpath, intent)
            check_source_parent()
            write_owned_record(root, 'ENROLLED.json', {
                'schema': OWNERSHIP_SCHEMA, 'identity': identity, 'lock': lock,
                'parent': [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid],
                'mount': mount_id(parent), 'root': [root_info.st_dev, root_info.st_ino],
                'transaction': str(txpath), 'intent_sha256': digest, 'intent': intent,
                'finished_commit': archive, 'enroll_authorized': True,
                'writers_quiescent_asserted': True, 'trusted_uid_stable_mount_asserted': True})
            os.fsync(root)
            os.fsync(parent)
            check_source_parent()
            bound(root, ownership_path(identity))
        finally:
            if root is not None:
                os.close(root)
            os.close(parent)
    finally:
        os.close(transaction)
    return {'state': 'enrolled-baseline', 'successor_updates_supported': False,
            'normal_apply_authorized': False}



def verify_enrollment_history(record, identity, lock, *, frozen):
    """Verify retained enrollment provenance independently of the live target name.

    Frozen baseline history retains the pre-enrollment target in its original
    exchange directory (or the reviewed absence). During explicit restoration,
    the existing topology verifier remains responsible for the moving original.
    This function alone never grants target ownership or authorizes a transition.
    """
    txpath = canonical(record['transaction'])
    require(re.fullmatch(r'\.dragonarchy-cutover-[a-zA-Z0-9_-]{8,64}', txpath.name),
            'Invalid enrolled transaction directory')
    transaction = open_dir(txpath)
    parent = None
    try:
        info = os.fstat(transaction)
        require(info.st_uid == identity['uid'] and stat.S_IMODE(info.st_mode) == 0o700
                and not os.listxattr(transaction), 'Enrolled transaction directory changed')
        raw = read_file(transaction, 'intent.json')
        intent = unique_json(raw)
        action = intent.get('operation', 'replace')
        require(action in ('create', 'replace') and sha(raw) == record['intent_sha256']
                and intent == record['intent'] and intent['schema'] == SCHEMA
                and intent['identity'] == identity and intent['transaction'] == str(txpath)
                and intent['lock'] == lock and intent['transaction_dev'] == info.st_dev
                and intent['transaction_ino'] == info.st_ino
                and intent['writers_quiescent_asserted'] is True
                and intent['trusted_uid_stable_mount_asserted'] is True
                and ((action == 'replace' and intent['replace_authorized'] is True)
                     or (action == 'create' and intent.get('create_authorized') is True
                         and intent['replace_authorized'] is False)),
                'Enrolled transaction intent or identity changed')
        target = target_path(intent['target_base64'], identity)
        require(txpath.parent == target.parent, 'Enrolled transaction parent changed')
        parent = open_dir(target.parent)
        pinfo = signature(os.fstat(parent))
        require(all(pinfo[field] == intent['parent'][field]
                    for field in ('dev', 'ino', 'uid', 'gid', 'mode'))
                and mount_id(parent) == intent['parent_mount'] == mount_id(transaction)
                and not os.listxattr(parent), 'Enrolled target parent or mount changed')
        reviewed_transaction_provenance(transaction, txpath, intent, identity)
        if frozen:
            required = {'intent.json', 'plan.json', 'decisions.json', 'COMMIT-INTENT', 'COMMITTED'}
            if action == 'replace':
                required.add('stage')
                proof = (intent['old_link_base64'] if stat.S_ISLNK(intent['old']['mode'])
                         else intent['old_sha256'])
                known_file(transaction, 'stage', intent['old'], proof)
            require(set(os.listdir(transaction)) == required,
                    'Enrolled historical transaction artifacts changed')
            marker(transaction, 'COMMIT-INTENT', record['intent_sha256'], False)
            marker(transaction, 'COMMITTED', record['intent_sha256'], False)
        require(finished_control(identity, txpath, record['intent_sha256'], 'commit')
                == record['finished_commit'], 'Enrolled finished-commit marker changed')
        bound(parent, target.parent)
        bound(transaction, txpath)
        require(read_file(transaction, 'intent.json') == raw,
                'Enrolled transaction intent changed during history verification')
    finally:
        if parent is not None:
            os.close(parent)
        os.close(transaction)


def load_ownership(args, repo, identity, lock, check_source_parent, *, path=None, releasing=False):
    path = ownership_path(identity) if path is None else path
    directory = open_dir(path)
    try:
        info = os.fstat(directory)
        require(info.st_uid == identity['uid'] and stat.S_IMODE(info.st_mode) == 0o700,
                'Ownership root is not private')
        supported(directory)
        names = set(os.listdir(directory))
        reservation = {'SUCCESSOR-RESERVATION.json'}
        aborted = reservation | {'SUCCESSOR-ABORTED.json'}
        pending = {'SUCCESSOR-PENDING.json'}
        cancelled = pending | {'SUCCESSOR-CANCELLED.json'}
        baseline = {'ENROLLED.json'}
        terminal = (baseline, baseline | aborted, baseline | cancelled,
                    baseline | reservation | cancelled)
        target_reservation = {'SUCCESSOR-TARGET-RESERVATION.json'}
        target_ready = target_reservation | {'SUCCESSOR-TARGET-READY.json'}
        terminal += tuple(base | target for base in terminal if pending <= base
                          for target in (target_reservation, target_ready))
        image_reservation = {'SUCCESSOR-IMAGE-RESERVATION.json'}
        image_ready = image_reservation | {'SUCCESSOR-IMAGE-READY.json'}
        terminal += tuple(base | image for base in terminal if target_ready <= base
                          for image in (image_reservation, image_ready))
        permitted = terminal + (baseline | reservation, baseline | pending,
                                baseline | reservation | pending)
        permitted += tuple(base | target for base in (baseline | pending, baseline | reservation | pending)
                           for target in (target_reservation, target_ready))
        permitted += tuple(base | target_ready | image for base in (baseline | pending, baseline | reservation | pending)
                           for image in (image_reservation, image_ready))
        for base in terminal:
            permitted += (base | {'RESTORE.json'}, base | {'RESTORE.json', 'RESTORED.json'})
            if releasing:
                permitted += (base | {'RESTORE.json', 'RESTORED.json', 'RELEASE.json'},
                              base | {'RESTORE.json', 'RESTORED.json', 'RELEASE.json', 'GATE.json'})
        require(names in permitted,
                'Incomplete or unknown ownership artifacts; retain all names')
        record, raw = read_owned_record(directory, 'ENROLLED.json')
        parent = open_dir(path.parent)
        try:
            pinfo = os.fstat(parent)
            require(record['schema'] == OWNERSHIP_SCHEMA and record['identity'] == identity
                    and record['lock'] == lock and record['transaction'] == str(canonical(args.transaction))
                    and record['parent'] == [pinfo.st_dev, pinfo.st_ino, pinfo.st_mode, pinfo.st_uid, pinfo.st_gid]
                    and record['root'] == [info.st_dev, info.st_ino]
                    and record['mount'] == mount_id(parent) == mount_id(directory)
                    and record['enroll_authorized'] is True
                    and record['writers_quiescent_asserted'] is True
                    and record['trusted_uid_stable_mount_asserted'] is True,
                    'Ownership identity, lock, parent or mount changed')
            supported(parent)
            bound(parent, path.parent)
            bound(directory, path)
        finally:
            os.close(parent)
        reservation_raw = None
        if 'SUCCESSOR-RESERVATION.json' in names:
            reserved, reservation_raw = read_owned_record(directory, 'SUCCESSOR-RESERVATION.json')
            stage_path = canonical(reserved['stage'])
            source = Path(identity['source'])
            require(reserved['schema'] == 'dragonarchy-owned-successor-reservation-v1'
                    and reserved['identity'] == identity and reserved['lock'] == lock
                    and reserved['root'] == record['root'] and reserved['transaction'] == record['transaction']
                    and reserved['enrolled_sha256'] == sha(raw)
                    and reserved['target_base64'] == record['intent']['target_base64']
                    and stage_path.parent == source.parent
                    and re.fullmatch(r'\.dragonarchy-source-stage-[a-zA-Z0-9_-]{8,64}', stage_path.name)
                    and reserved['authorize_stage_asserted'] is True
                    and reserved['writers_quiescent_asserted'] is True
                    and reserved['trusted_uid_stable_mount_asserted'] is True
                    and reserved['publication_authorized'] is False,
                    'Unknown successor reservation; retain all names')
            if 'SUCCESSOR-ABORTED.json' in names:
                aborted_record, aborted_raw = read_owned_record(directory, 'SUCCESSOR-ABORTED.json')
                require(aborted_record['schema'] == reserved['schema']
                        and aborted_record['root'] == record['root']
                        and aborted_record['transaction'] == record['transaction']
                        and aborted_record['reservation_sha256'] == sha(reservation_raw)
                        and aborted_record['stage'] == reserved['stage']
                        and aborted_record['abort_authorized'] is True,
                        'Unknown successor reservation abort; retain all names')
                fd, observed = open_control(directory, 'SUCCESSOR-ABORTED.json', aborted_raw)
                try:
                    os.fsync(fd)
                    check_control(directory, 'SUCCESSOR-ABORTED.json', fd, observed, aborted_raw)
                    os.fsync(directory)
                    check_control(directory, 'SUCCESSOR-ABORTED.json', fd, observed, aborted_raw)
                    require(read_owned_record(directory, 'SUCCESSOR-RESERVATION.json')[1] == reservation_raw,
                            'Successor reservation changed during abort synchronization')
                finally:
                    os.close(fd)
        if 'SUCCESSOR-PENDING.json' in names:
            pending, pending_raw = read_owned_record(directory, 'SUCCESSOR-PENDING.json')
            require(pending['schema'] == 'dragonarchy-owned-successor-preparation-v1'
                    and pending['enrolled_sha256'] == sha(raw)
                    and pending['identity'] == identity and pending['lock'] == lock
                    and pending['transaction'] == record['transaction']
                    and pending['root'] == record['root']
                    and pending['target_base64'] == record['intent']['target_base64']
                    and pending['authorize_stage_asserted'] is True
                    and pending['writers_quiescent_asserted'] is True
                    and pending['trusted_uid_stable_mount_asserted'] is True
                    and pending['publication_authorized'] is False,
                    'Unknown successor preparation; retain all names')
            require((reservation_raw is None and 'reservation_sha256' not in pending)
                     or (reservation_raw is not None and pending.get('reservation_sha256') == sha(reservation_raw)
                         and all(pending[field] == reserved[field] for field in (
                             'stage', 'source_snapshot', 'source_snapshot_sha256',
                             'target_snapshot', 'target_snapshot_record_sha256',
                             'plan', 'plan_sha256', 'target_decisions_sha256',
                             'source_decisions_sha256', 'candidate', 'merged',
                             'merged_receipt_sha256', 'staged_journal_sha256'))),
                    'Successor preparation does not bind its reservation')
            target_raw = ready_raw = None
            if 'SUCCESSOR-TARGET-RESERVATION.json' in names:
                target_record, target_raw = read_owned_record(directory, 'SUCCESSOR-TARGET-RESERVATION.json')
                target_stage_path = canonical(target_record['stage'])
                target_image_path = outside(target_record['image'], identity)
                source = Path(identity['source'])
                require(target_record['schema'] == 'dragonarchy-successor-target-reservation-v1'
                        and target_record['identity'] == identity and target_record['lock'] == lock
                        and target_record['root'] == record['root']
                        and target_record['transaction'] == record['transaction']
                        and target_record['pending_sha256'] == sha(pending_raw)
                        and target_record['enrolled_sha256'] == sha(raw)
                        and target_record['target_base64'] == pending['target_base64']
                        and target_record['plan_sha256'] == pending['plan_sha256']
                        and target_record['target_sha256'] == pending['new_journal_entry'][2]
                        and re.fullmatch(r'0[0-7]{3}', target_record['target_mode'])
                        and isinstance(target_record['target_gid'], int)
                        and target_stage_path.parent == source.parent
                        and re.fullmatch(r'\.dragonarchy-target-stage-[a-zA-Z0-9_-]{8,64}', target_stage_path.name)
                        and not target_stage_path.is_relative_to(repo) and not repo.is_relative_to(target_stage_path)
                        and str(target_image_path) == target_record['image']
                        and target_record['authorize_target_stage_asserted'] is True
                        and target_record['writers_quiescent_asserted'] is True
                        and target_record['trusted_uid_stable_mount_asserted'] is True
                        and target_record['publication_authorized'] is False,
                        'Unknown target reservation; retain all names')
                if 'SUCCESSOR-TARGET-READY.json' in names:
                    ready, ready_raw = read_owned_record(directory, 'SUCCESSOR-TARGET-READY.json')
                    require(ready['schema'] == target_record['schema']
                            and ready['reservation_sha256'] == sha(target_raw)
                            and ready['pending_sha256'] == sha(pending_raw)
                            and ready['stage'] == target_record['stage']
                            and ready['image'] == target_record['image']
                            and ready['publication_authorized'] is False,
                            'Unknown target stage evidence; retain all names')
                for control_name, control_raw in (
                        ('SUCCESSOR-TARGET-RESERVATION.json', target_raw),
                        *([('SUCCESSOR-TARGET-READY.json', ready_raw)] if ready_raw is not None else [])):
                    fd, observed = open_control(directory, control_name, control_raw)
                    try:
                        os.fsync(fd)
                        check_control(directory, control_name, fd, observed, control_raw)
                        os.fsync(directory)
                        check_control(directory, control_name, fd, observed, control_raw)
                        require(read_owned_record(directory, 'SUCCESSOR-PENDING.json')[1] == pending_raw,
                                'Source preparation changed while synchronizing target controls')
                    finally:
                        os.close(fd)
            image_raw = image_ready_raw = None
            if 'SUCCESSOR-IMAGE-RESERVATION.json' in names:
                image_record, image_raw = read_owned_record(directory, 'SUCCESSOR-IMAGE-RESERVATION.json')
                image_path = outside(image_record['image'], identity)
                protected = [repo, outside(pending['source_snapshot'], identity),
                             outside(pending['target_snapshot'], identity),
                             canonical(pending['candidate']), canonical(pending['merged']),
                             outside(target_record['image'], identity)]
                if record['intent']['backup'] is not None:
                    protected.append(outside(record['intent']['backup'], identity))
                require(ready_raw is not None
                        and image_record['schema'] == 'dragonarchy-successor-source-image-reservation-v1'
                        and image_record['identity'] == identity and image_record['lock'] == lock
                        and image_record['root'] == record['root']
                        and image_record['transaction'] == record['transaction']
                        and image_record['enrolled_sha256'] == sha(raw)
                        and image_record['pending_sha256'] == sha(pending_raw)
                        and image_record['target_ready_sha256'] == sha(ready_raw)
                        and image_record['source_stage'] == pending['stage']
                        and image_record['source_stage_inode'] == pending['stage_inode']
                        and str(image_path) == image_record['image']
                        and all(not image_path.is_relative_to(item) and not item.is_relative_to(image_path)
                                for item in protected)
                        and image_record['authorize_source_image_asserted'] is True
                        and image_record['writers_quiescent_asserted'] is True
                        and image_record['trusted_uid_stable_mount_asserted'] is True
                        and image_record['publication_authorized'] is False,
                        'Unknown successor source image reservation; retain all names')
                if 'SUCCESSOR-IMAGE-READY.json' in names:
                    image_ready_record, image_ready_raw = read_owned_record(directory, 'SUCCESSOR-IMAGE-READY.json')
                    require(image_ready_record['schema'] == image_record['schema']
                            and image_ready_record['reservation_sha256'] == sha(image_raw)
                            and image_ready_record['pending_sha256'] == sha(pending_raw)
                            and image_ready_record['target_ready_sha256'] == sha(ready_raw)
                            and image_ready_record['image'] == image_record['image']
                            and image_ready_record['publication_authorized'] is False,
                            'Unknown successor source image evidence; retain all names')
                for control_name, control_raw in (
                        ('SUCCESSOR-IMAGE-RESERVATION.json', image_raw),
                        *([('SUCCESSOR-IMAGE-READY.json', image_ready_raw)] if image_ready_raw is not None else [])):
                    fd, observed = open_control(directory, control_name, control_raw)
                    try:
                        os.fsync(fd)
                        check_control(directory, control_name, fd, observed, control_raw)
                        os.fsync(directory)
                        check_control(directory, control_name, fd, observed, control_raw)
                        require(read_owned_record(directory, 'SUCCESSOR-PENDING.json')[1] == pending_raw
                                and read_owned_record(directory, 'SUCCESSOR-TARGET-READY.json')[1] == ready_raw,
                                'Generation changed while synchronizing source image controls')
                    finally:
                        os.close(fd)
            if 'SUCCESSOR-CANCELLED.json' in names:
                cancelled_record, cancelled_raw = read_owned_record(directory, 'SUCCESSOR-CANCELLED.json')
                require(cancelled_record['schema'] == pending['schema']
                        and cancelled_record['root'] == record['root']
                        and cancelled_record['transaction'] == record['transaction']
                        and cancelled_record['pending_sha256'] == sha(pending_raw)
                        and cancelled_record['stage'] == pending['stage']
                        and cancelled_record['stage_inode'] == pending['stage_inode']
                        and (('target_reservation_sha256' not in cancelled_record
                              and 'target_ready_sha256' not in cancelled_record) if target_raw is None else
                             (cancelled_record.get('target_reservation_sha256') == sha(target_raw)
                              and cancelled_record.get('target_ready_sha256')
                              == (sha(ready_raw) if ready_raw is not None else None)))
                        and (('image_reservation_sha256' not in cancelled_record
                              and 'image_ready_sha256' not in cancelled_record) if image_raw is None else
                             (cancelled_record.get('image_reservation_sha256') == sha(image_raw)
                              and cancelled_record.get('image_ready_sha256')
                              == (sha(image_ready_raw) if image_ready_raw is not None else None)))
                        and cancelled_record['cancel_authorized'] is True,
                        'Unknown successor cancellation; retain all names')
                # A complete cancellation record is the authorization, not
                # absence of a moved pending name. Retry synchronization if a
                # prior cancellation failed after writing it.
                fd, observed = open_control(directory, 'SUCCESSOR-CANCELLED.json', cancelled_raw)
                try:
                    os.fsync(fd)
                    check_control(directory, 'SUCCESSOR-CANCELLED.json', fd, observed, cancelled_raw)
                    os.fsync(directory)
                    check_control(directory, 'SUCCESSOR-CANCELLED.json', fd, observed, cancelled_raw)
                    require(read_owned_record(directory, 'SUCCESSOR-PENDING.json')[1] == pending_raw,
                            'Successor reservation changed during cancellation synchronization')
                finally:
                    os.close(fd)
        check_source_parent()
        verify_enrollment_history(record, identity, lock, frozen='RESTORE.json' not in names)
        status = owned_call(args, repo, identity, lock, check_source_parent, 'ownership-status')
        require(status['intent_sha256'] == record['intent_sha256']
                and status['target_path_base64'] == record['intent']['target_base64'],
                'Enrolled target transaction changed')
        check_owned_pending(identity, canonical(args.transaction), record['intent_sha256'])
        restore = None
        if 'RESTORE.json' in names:
            restore, restore_raw = read_owned_record(directory, 'RESTORE.json')
            require(restore['schema'] == OWNERSHIP_SCHEMA and restore['enrolled_sha256'] == sha(raw)
                    and restore['root'] == record['root'] and restore['transaction'] == record['transaction']
                    and restore['restore_authorized'] is True, 'Unknown restore intent')
        if 'RESTORED.json' in names:
            done, _ = read_owned_record(directory, 'RESTORED.json')
            require(done['schema'] == OWNERSHIP_SCHEMA and done['restore_sha256'] == sha(restore_raw)
                    and done['root'] == record['root']
                    and status['state'] == 'original-at-target' and 'ROLLED-BACK' in status['markers']
                    and done['finished_rollback'] == finished_control(
                        identity, canonical(args.transaction), record['intent_sha256'], 'rollback'),
                    'Restored ownership evidence changed')
            require_no_target_pending(identity)
        if restore is None:
            require(status['state'] == 'replacement-at-target'
                    and 'ROLLBACK-INTENT' not in status['markers'], 'Enrolled head changed')
            require_no_target_pending(identity)
        bound(directory, path)
        return directory, record, raw, names, status
    except BaseException:
        os.close(directory)
        raise


def sync_owned_completion(directory, identity, check_source_parent, *, path=None):
    path = ownership_path(identity) if path is None else path
    done, raw = read_owned_record(directory, 'RESTORED.json')
    enrolled, _ = read_owned_record(directory, 'ENROLLED.json')
    txpath = canonical(enrolled['transaction'])
    require_no_target_pending(identity)
    require(finished_control(identity, txpath, enrolled['intent_sha256'], 'rollback')
            == done['finished_rollback'], 'Finished rollback marker changed')
    pending_target(identity, txpath, enrolled['intent_sha256'], 'finished-rollback', enrolled['lock'])
    require(finished_control(identity, txpath, enrolled['intent_sha256'], 'rollback')
            == done['finished_rollback'], 'Finished rollback marker changed during synchronization')
    fd, info = open_control(directory, 'RESTORED.json', raw)
    try:
        check_source_parent()
        bound(directory, path)
        os.fsync(fd)
        check_control(directory, 'RESTORED.json', fd, info, raw)
        os.fsync(directory)
        bound(directory, path)
        check_control(directory, 'RESTORED.json', fd, info, raw)
        parent = open_dir(path.parent)
        try:
            bound(parent, path.parent)
            os.fsync(parent)
            check_source_parent()
            bound(parent, path.parent)
            bound(directory, path)
            check_control(directory, 'RESTORED.json', fd, info, raw)
            require_no_target_pending(identity)
        finally:
            os.close(parent)
    finally:
        os.close(fd)


def release_control_snapshot(directory):
    result = {}
    names = ['ENROLLED.json', 'RESTORE.json', 'RESTORED.json']
    if entry(directory, 'SUCCESSOR-RESERVATION.json')['kind'] != 'absent':
        names.append('SUCCESSOR-RESERVATION.json')
    if entry(directory, 'SUCCESSOR-ABORTED.json')['kind'] != 'absent':
        names.append('SUCCESSOR-ABORTED.json')
    if entry(directory, 'SUCCESSOR-CANCELLED.json')['kind'] != 'absent':
        names.extend(('SUCCESSOR-PENDING.json', 'SUCCESSOR-CANCELLED.json'))
    for name in ('SUCCESSOR-TARGET-RESERVATION.json', 'SUCCESSOR-TARGET-READY.json',
                 'SUCCESSOR-IMAGE-RESERVATION.json', 'SUCCESSOR-IMAGE-READY.json'):
        if entry(directory, name)['kind'] != 'absent':
            names.append(name)
    for name in names:
        before = os.stat(name, dir_fd=directory, follow_symlinks=False)
        _, raw = read_owned_record(directory, name)
        require(evidence(before) == evidence(os.stat(name, dir_fd=directory, follow_symlinks=False)),
                'Ownership control changed while recording release')
        result[name] = {'sha256': sha(raw), 'evidence': evidence(before)}
    return result


def read_release_gate(parent, name):
    fd = os.open(name, READ, dir_fd=parent)
    try:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
                and info.st_nlink in (1, 2) and stat.S_IMODE(info.st_mode) == 0o600,
                'Unknown release gate inode')
        require(mount_id(fd) == mount_id(parent), 'Release gate mount changed')
        supported(fd)
        with os.fdopen(os.dup(fd), 'rb') as stream:
            raw = stream.read()
        record = unique_json(raw)
        require(isinstance(record, dict) and record.get('control_inode') == [info.st_dev, info.st_ino]
                and evidence(info) == evidence(os.fstat(fd))
                == evidence(os.stat(name, dir_fd=parent, follow_symlinks=False)),
                'Release gate changed')
        return record, raw, info
    finally:
        os.close(fd)


def release_ownership(args, repo, identity, lock, check_source_parent):
    require(args.authorize_release, 'Explicit --authorize-release is required')
    source = Path(identity['source'])
    txpath = canonical(args.transaction)
    transaction = open_dir(txpath)
    try:
        intent_hash = sha(read_file(transaction, 'intent.json'))
        bound(transaction, txpath)
    finally:
        os.close(transaction)
    path = ownership_path(identity)
    archive = source.parent / (source.name + '.chezmoi-sync-target-released-' + intent_hash)
    gate_name = source.name + '.chezmoi-sync-target-release'
    parent = open_dir(source.parent)
    directory = None
    try:
        root_kind = entry(parent, path.name)['kind']
        archive_kind = entry(parent, archive.name)['kind']
        require((root_kind, archive_kind) in (('directory', 'absent'), ('absent', 'directory')),
                'Unknown or conflicting ownership/archive topology; retain all names')
        active = root_kind == 'directory'
        location = path if active else archive
        directory, record, raw, names, status = load_ownership(
            args, repo, identity, lock, check_source_parent, path=location, releasing=True)
        require('RESTORED.json' in names and status['state'] == 'original-at-target',
                'Only a fully restored baseline can be released')
        sync_owned_completion(directory, identity, check_source_parent, path=location)
        controls = release_control_snapshot(directory)
        check_source_parent()
        bound(parent, source.parent)
        bound(directory, location)
        if 'RELEASE.json' not in names:
            require(active and names - {'SUCCESSOR-RESERVATION.json', 'SUCCESSOR-ABORTED.json',
                                      'SUCCESSOR-PENDING.json', 'SUCCESSOR-CANCELLED.json',
                                      'SUCCESSOR-TARGET-RESERVATION.json', 'SUCCESSOR-TARGET-READY.json',
                                      'SUCCESSOR-IMAGE-RESERVATION.json', 'SUCCESSOR-IMAGE-READY.json'}
                    == {'ENROLLED.json', 'RESTORE.json', 'RESTORED.json'},
                    'Release intent is missing from archived ownership')
            require(entry(parent, gate_name)['kind'] == 'absent'
                    and entry(directory, 'GATE.json')['kind'] == 'absent',
                    'Unknown release gate exists; retain it for inspection')
            write_owned_record(directory, 'RELEASE.json', {
                'schema': OWNERSHIP_SCHEMA, 'root': record['root'], 'archive': str(archive),
                'transaction': str(txpath), 'enrolled_sha256': sha(raw),
                'controls': controls, 'release_authorized': True})
        release, release_raw = read_owned_record(directory, 'RELEASE.json')
        require(release['schema'] == OWNERSHIP_SCHEMA and release['root'] == record['root']
                and release['archive'] == str(archive) and release['transaction'] == str(txpath)
                and release['enrolled_sha256'] == sha(raw) and release['controls'] == controls
                and release['release_authorized'] is True, 'Unknown or changed release intent')
        release_fd, release_info = open_control(directory, 'RELEASE.json', release_raw)
        try:
            os.fsync(release_fd)
            check_control(directory, 'RELEASE.json', release_fd, release_info, release_raw)
            os.fsync(directory)
        finally:
            os.close(release_fd)
        gate_expected = {'schema': OWNERSHIP_SCHEMA, 'root': record['root'],
                         'archive': str(archive), 'release_sha256': sha(release_raw)}
        gate_present = entry(parent, gate_name)['kind'] != 'absent'
        archived_gate = entry(directory, 'GATE.json')['kind'] != 'absent'
        if not gate_present and not archived_gate:
            require(active, 'Release gate is missing; retain archived ownership for inspection')
            check_source_parent()
            write_owned_record(parent, gate_name, gate_expected)
            gate_present = True
        if gate_present:
            gate, gate_raw, gate_info = read_release_gate(parent, gate_name)
        else:
            gate, gate_raw, gate_info = read_release_gate(directory, 'GATE.json')
        require({k: v for k, v in gate.items() if k != 'control_inode'} == gate_expected,
                'Release gate does not match the reviewed release')
        gate_parent = parent if gate_present else directory
        gate_path = gate_name if gate_present else 'GATE.json'
        gate_fd = os.open(gate_path, READ, dir_fd=gate_parent)
        try:
            require(evidence(os.fstat(gate_fd)) == evidence(gate_info),
                    'Release gate replaced before synchronization')
            os.fsync(gate_fd)
            require(evidence(os.fstat(gate_fd)) == evidence(gate_info)
                    == evidence(os.stat(gate_path, dir_fd=gate_parent, follow_symlinks=False)),
                    'Release gate changed during synchronization')
            os.fsync(gate_parent)
        finally:
            os.close(gate_fd)
        if archived_gate:
            saved, saved_raw, saved_info = read_release_gate(directory, 'GATE.json')
            require(saved == gate and saved_raw == gate_raw and os.path.samestat(saved_info, gate_info)
                    and saved_info.st_nlink == (2 if gate_present else 1),
                    'Release gate links are inconsistent')
        else:
            require(gate_present and gate_info.st_nlink == 1, 'Unexpected release gate link count')
        check_source_parent()
        bound(parent, source.parent)
        bound(directory, location)
        checked, _, _, checked_names, checked_status = load_ownership(
            args, repo, identity, lock, check_source_parent, path=location, releasing=True)
        try:
            require(os.path.samestat(os.fstat(directory), os.fstat(checked))
                    and 'RESTORED.json' in checked_names
                    and checked_status['state'] == 'original-at-target',
                    'Restored baseline changed before release')
        finally:
            os.close(checked)
        if active:
            require(not archived_gate and entry(parent, archive.name)['kind'] == 'absent',
                    'Unexpected archive before ownership release')
            os.fsync(parent)
            move_noreplace(parent, path.name, parent, archive.name)
            location = archive
            os.fsync(parent)
            check_source_parent()
            bound(directory, archive)
            require(entry(parent, path.name)['kind'] == 'absent',
                    'Ownership root reappeared after archive')
        else:
            os.fsync(parent)
        require(release_control_snapshot(directory) == controls, 'Ownership controls changed during release')
        if gate_present and not archived_gate:
            gate, gate_raw, gate_info = read_release_gate(parent, gate_name)
            require({k: v for k, v in gate.items() if k != 'control_inode'} == gate_expected
                    and gate_info.st_nlink == 1, 'Release gate changed before archival link')
            os.link(gate_name, 'GATE.json', src_dir_fd=parent, dst_dir_fd=directory,
                    follow_symlinks=False)
            os.fsync(directory)
            archived_gate = True
        if gate_present:
            gate, gate_raw, gate_info = read_release_gate(parent, gate_name)
            saved, saved_raw, saved_info = read_release_gate(directory, 'GATE.json')
            require(gate == saved and gate_raw == saved_raw
                    and os.path.samestat(gate_info, saved_info) and gate_info.st_nlink == 2
                    and {k: v for k, v in gate.items() if k != 'control_inode'} == gate_expected,
                    'Release gate changed before unlink')
            os.fsync(directory)
            checked, _, _, checked_names, checked_status = load_ownership(
                args, repo, identity, lock, check_source_parent, path=archive, releasing=True)
            try:
                require(os.path.samestat(os.fstat(directory), os.fstat(checked))
                        and 'RESTORED.json' in checked_names
                        and checked_status['state'] == 'original-at-target'
                        and release_control_snapshot(directory) == controls,
                        'Restored baseline changed before releasing its gate')
            finally:
                os.close(checked)
            check_source_parent()
            bound(directory, archive)
            require(evidence(os.stat(gate_name, dir_fd=parent, follow_symlinks=False))
                    == evidence(gate_info), 'Release gate name changed before unlink')
            os.unlink(gate_name, dir_fd=parent)
        saved, saved_raw, saved_info = read_release_gate(directory, 'GATE.json')
        require({k: v for k, v in saved.items() if k != 'control_inode'} == gate_expected
                and saved_info.st_nlink == 1 and entry(parent, gate_name)['kind'] == 'absent'
                and entry(parent, path.name)['kind'] == 'absent',
                'Release outcome is uncertain; retain all names')
        os.fsync(directory)
        os.fsync(parent)
        check_source_parent()
        bound(directory, archive)
        require(entry(parent, gate_name)['kind'] == entry(parent, path.name)['kind'] == 'absent'
                and read_release_gate(directory, 'GATE.json')[1] == saved_raw
                and release_control_snapshot(directory) == controls,
                'Release evidence changed during synchronization')
        return {'state': 'released', 'archive': str(archive),
                'successor_updates_supported': False, 'target_applied': False}
    finally:
        if directory is not None:
            os.close(directory)
        os.close(parent)


def snapshot_ownership(args, repo, identity, lock, check_source_parent):
    """Preserve the verified baseline without releasing its source-wide gate."""
    require(args.authorize_snapshot, 'Explicit --authorize-snapshot is required')
    source_output = outside(args.source_destination, identity)
    target_output = outside(args.target_destination, identity)
    plan_path = canonical(args.plan)
    require(not source_output.is_relative_to(target_output)
            and not target_output.is_relative_to(source_output), 'Snapshot destinations overlap')
    directory, record, raw, names, status = load_ownership(
        args, repo, identity, lock, check_source_parent)
    parent = None
    lock_fd = None
    try:
        require(names - {'SUCCESSOR-TARGET-RESERVATION.json', 'SUCCESSOR-TARGET-READY.json',
                         'SUCCESSOR-IMAGE-RESERVATION.json', 'SUCCESSOR-IMAGE-READY.json'} in ({'ENROLLED.json'},
                          {'ENROLLED.json', 'SUCCESSOR-RESERVATION.json', 'SUCCESSOR-ABORTED.json'},
                          {'ENROLLED.json', 'SUCCESSOR-PENDING.json', 'SUCCESSOR-CANCELLED.json'},
                          {'ENROLLED.json', 'SUCCESSOR-RESERVATION.json',
                           'SUCCESSOR-PENDING.json', 'SUCCESSOR-CANCELLED.json'})
                and status['state'] == 'replacement-at-target',
                'Only an unchanged enrolled baseline can be snapshotted')
        require_no_release_gate(identity)
        require_no_target_pending(identity)
        protected = [repo]
        if record['intent']['backup'] is not None:
            protected.append(canonical(record['intent']['backup']))
        for output in (source_output, target_output):
            require(all(not output.is_relative_to(path) and not path.is_relative_to(output)
                        for path in protected),
                    'Snapshot destination overlaps the repository or retained target backup')
            output_parent = open_dir(output.parent)
            try:
                info = os.fstat(output_parent)
                require(info.st_uid == identity['uid'] and stat.S_IMODE(info.st_mode) == 0o700
                        and not os.listxattr(output_parent),
                        'Snapshot destination parent must be private and without ACLs/xattrs')
                require(entry(output_parent, output.name)['kind'] == 'absent',
                        'Snapshot destination already exists')
                bound(output_parent, output.parent)
            finally:
                os.close(output_parent)
        _, baseline_plan, baseline_entries = report(str(canonical(args.transaction) / 'plan.json'))
        key = record['intent']['target_base64']
        selected = baseline_entries[key]
        rel = os.fsdecode(byte_path(selected['source_path']['bytes_base64']))
        plan_hash, current_plan, current_entries = report(str(plan_path))
        require(current_plan['target'] == identity and key in current_entries
                and current_entries[key]['source_path'] == selected['source_path'],
                'Snapshot plan does not select the enrolled target and source')
        require(json_equal(make_plan(args, repo), current_plan),
                'Snapshot plan differs from the current observations')
        root = Path(identity['source'])
        tx = Transaction(root)
        tx.validate()
        tx.read()
        expected = tuple(selected['source_evidence']['recorded_evidence'])
        require(len(expected) == 3 and expected[0] == 'f'
                and expected[2] == record['intent']['new_sha256']
                and tx.status == 'complete' and tx.old.get(rel) == expected,
                'Enrolled source leaf is not represented by the complete v2 journal')
        parent = open_dir(root.parent)
        lock_fd = os.open(tx.lock.name, READ, dir_fd=parent)
        lock_info = os.fstat(lock_fd)

        def check_lock():
            check_source_parent()
            require(signature(os.fstat(lock_fd)) == lock
                    and signature(os.stat(tx.lock.name, dir_fd=parent, follow_symlinks=False)) == lock
                    and mount_id(lock_fd) == mount_id(parent), 'Held source lock changed')
            bound(directory, ownership_path(identity))
            require_no_release_gate(identity)
            require_no_target_pending(identity)

        check_lock()
        source_args = SimpleNamespace(destination=str(source_output), writers_quiescent=True)
        records = snapshot_locked(source_args, identity, parent, lock_info, check_lock)
        roots = {item['slot']: item for item in records if not item['parts']}
        require(roots['source']['kind'] == 'directory' and roots['state']['kind'] == 'regular'
                and roots['stage']['kind'] == roots['backup']['kind'] == 'absent',
                'Unsupported source companion topology; retain snapshot')
        def plan_identity_from_record(item):
            info = item['evidence']
            return {key: info[key] for key in
                    ('dev', 'ino', 'uid', 'gid', 'nlink', 'size', 'mtime_ns', 'ctime_ns')} | {
                        'mode': format(stat.S_IMODE(info['mode']), '04o')}

        require(plan_identity_from_record(roots['source']) == baseline_plan['source_tree'][0]['identity']
                and plan_identity_from_record(roots['state'])
                == baseline_plan['source_journal']['paths']['state'][0]['identity'],
                'Enrolled source root or journal inode changed; retain snapshot')
        parts = [packed(part) for part in rel.split('/')]
        matches = [item for item in records if item['slot'] == 'source' and item['parts'] == parts]
        require(len(matches) == 1 and matches[0]['kind'] == 'regular'
                and plan_identity_from_record(matches[0]) == selected['current_source']['identity']
                and matches[0]['sha256'] == expected[2]
                and format(stat.S_IMODE(matches[0]['metadata']['mode']), 'o') == expected[1],
                'Enrolled source leaf changed; retain snapshot')
        tx.read()
        require(tx.status == 'complete' and tx.old.get(rel) == expected,
                'Source journal changed during snapshot')
        target_args = SimpleNamespace(destination=str(target_output), writers_quiescent=True,
                                      target_base64=key, plan=str(plan_path))
        snapshot_target(target_args, identity)
        check_lock()
        root_names = {'source': root.name} | {slot: getattr(tx, slot).name
                                             for slot in ('state', 'lock', 'stage', 'backup')}
        require(stable(scan(parent, root_names)) == stable(records),
                'Source changed during target snapshot; retain both snapshots')
        checked, checked_record, checked_raw, checked_names, checked_status = load_ownership(
            args, repo, identity, lock, check_source_parent)
        try:
            require(os.path.samestat(os.fstat(directory), os.fstat(checked))
                    and checked_record == record and checked_raw == raw
                    and checked_names == names and checked_status == status,
                    'Ownership changed during snapshots; retain both snapshots')
        finally:
            os.close(checked)
        check_lock()
        snapshot = open_dir(source_output)
        try:
            saved = verify_source(snapshot, identity)
            require(stable(saved['records']) == stable(records),
                    'Source snapshot changed; retain both snapshots')
            bound(snapshot, source_output)
        finally:
            os.close(snapshot)
        load_backup(str(target_output), identity, plan_hash, key, current_entries[key]['existing'])
        require(report(str(plan_path))[0] == plan_hash
                and json_equal(make_plan(args, repo), current_plan),
                'Snapshot plan or observations changed; retain both snapshots')
        check_lock()
        return {'state': 'baseline-snapshots-complete',
                'source_snapshot': str(source_output), 'target_snapshot': str(target_output),
                'successor_updates_supported': False, 'normal_apply_authorized': False}
    finally:
        if lock_fd is not None:
            os.close(lock_fd)
        if parent is not None:
            os.close(parent)
        os.close(directory)


def successor_stage(args, repo, identity, lock, check_source_parent):
    """Stage one reviewed successor while retaining the enrolled baseline gate."""
    # Imported only by this reviewed operation: ordinary remote apply does not
    # transport the reviewed merge/candidate modules.
    from source_merge import run as merge_run, stage_source_locked
    from source_candidate import relative_parts

    directory, record, enrolled_raw, names, status = load_ownership(
        args, repo, identity, lock, check_source_parent)
    try:
        require(names == {'ENROLLED.json'} and status['state'] == 'replacement-at-target',
                'An unchanged baseline without a pending successor is required')
        require_no_release_gate(identity)
        require_no_target_pending(identity)
        stage_path = canonical(args.stage)
        require(not stage_path.is_relative_to(repo) and not repo.is_relative_to(stage_path),
                'Successor stage and repository must not overlap')
        _, baseline, baseline_entries = report(str(canonical(args.transaction) / 'plan.json'))
        key = record['intent']['target_base64']
        old_item = baseline_entries[key]
        rel = os.fsdecode(byte_path(old_item['source_path']['bytes_base64']))
        parts = tuple(rel.split('/'))
        plan_hash, current, entries = report(str(canonical(args.plan)))
        require(current['target'] == identity and key in entries, 'Current plan identity or target changed')
        item = entries[key]
        require(item['source_path'] == old_item['source_path'] and item['origin'] == 'manifest'
                and item['kind'] == 'regular' and item['existing']['kind'] == 'regular'
                and item['sha256'] != record['intent']['new_sha256'],
                'Successor requires changed content at the same manifest-selected regular leaf')
        decision_raw = read_regular(canonical(args.target_decisions))
        require(select_decisions(json.loads(decision_raw), plan_hash, entries).get(key) == 'replace',
                'An explicit reviewed replacement decision is required')
        require_safe_plan(current)
        require(json_equal(make_plan(args, repo), current),
                'Successor plan differs from current observations')
        backup_path = canonical(args.target_snapshot)
        backup_hash = load_backup(str(backup_path), identity, plan_hash, key, item['existing'])
        old = Transaction(Path(identity['source']))
        old.validate()
        old.read()
        expected = tuple(old_item['source_evidence']['recorded_evidence'])
        require(old.status == 'complete' and old.old.get(rel) == expected
                and expected[0] == 'f' and expected[2] == record['intent']['new_sha256'],
                'Enrolled leaf is not backed by its complete v2 journal')
        inventory, again = inventory_tuple(args, repo)
        require(again == identity, 'Inventory identity changed')
        merge_args = SimpleNamespace(**vars(args))
        merge_args.snapshot = args.source_snapshot
        merge_args.decisions = args.source_decisions
        merge_args.destination = None
        merge_args.verify_merged = args.merged
        merge_args.stage_at = args.stage

        def stage(snapshot, snapshot_hash, recipes, shared, desired_tx, objects,
                  candidate_source, recheck_inputs, verified):
            before = {relative_parts(r): r for r in snapshot['records'] if r['slot'] == 'source'}
            require(set(before) == set(recipes) and parts in before and parts in recipes,
                    'Successor cannot add or remove source entries')
            roots = {r['slot']: r for r in snapshot['records'] if not r['parts']}

            def plan_identity_from_record(value):
                ev = value['evidence']
                return {k: ev[k] for k in ('dev', 'ino', 'uid', 'gid', 'nlink', 'size',
                                            'mtime_ns', 'ctime_ns')} | {
                    'mode': format(stat.S_IMODE(ev['mode']), '04o')}

            require(plan_identity_from_record(roots['source']) == baseline['source_tree'][0]['identity']
                    and plan_identity_from_record(roots['state'])
                    == baseline['source_journal']['paths']['state'][0]['identity']
                    and plan_identity_from_record(before[parts]) == old_item['current_source']['identity'],
                    'Baseline source or journal inode changed')
            for path, (_, proposed, _) in recipes.items():
                prior = before[path]
                if path == parts:
                    require(recipes[path][0] == 'desired' and prior['kind'] == proposed['kind'] == 'regular'
                            and prior['sha256'] == expected[2] and proposed['sha256'] == item['sha256'],
                            'The selected source change does not match the reviewed payload')
                else:
                    require(prior['kind'] == proposed['kind']
                            and prior.get('sha256') == proposed.get('sha256')
                            and prior.get('link') == proposed.get('link')
                            and prior['metadata'] == proposed['metadata'],
                            'Another source entry or its metadata would change')
            desired = {path: value for path, value in desired_tx.old.items() if path not in shared}
            require(set(desired) == set(old.old) and rel in desired
                    and all(desired[path] == value for path, value in old.old.items() if path != rel)
                    and desired[rel][0] == 'f' and desired[rel][2] == item['sha256']
                    and desired[rel] != old.old[rel], 'Successor changes additional v2 journal entries')

            reservation_raw = None

            def recheck():
                check_source_parent()
                bound(directory, ownership_path(identity))
                wanted = {'ENROLLED.json'} | ({'SUCCESSOR-RESERVATION.json'} if reservation_raw is not None else set())
                require(set(os.listdir(directory)) == wanted, 'Ownership artifacts changed')
                if reservation_raw is not None:
                    require(read_owned_record(directory, 'SUCCESSOR-RESERVATION.json')[1] == reservation_raw,
                            'Successor reservation changed')
                require(read_owned_record(directory, 'ENROLLED.json')[1] == enrolled_raw,
                        'Enrollment changed')
                require_no_release_gate(identity)
                require_no_target_pending(identity)
                require(read_regular(canonical(args.target_decisions)) == decision_raw,
                        'Target decisions changed')
                require(report(str(canonical(args.plan)))[0] == plan_hash,
                        'Target plan changed')
                require(json_equal(make_plan(args, repo), current),
                        'Successor plan differs from current observations')
                require(load_backup(str(backup_path), identity, plan_hash, key, item['existing']) == backup_hash,
                        'Target snapshot changed')
                recheck_inputs()

            recheck()
            stage_path = canonical(args.stage)
            require(stage_path.parent == Path(identity['source']).parent
                    and re.fullmatch(r'\.dragonarchy-source-stage-[a-zA-Z0-9_-]{8,64}', stage_path.name),
                    'Stage must be a named direct child of the source parent')
            parent = open_dir(stage_path.parent)
            try:
                require(entry(parent, stage_path.name)['kind'] == 'absent',
                        'Successor stage name already exists')
                bound(parent, stage_path.parent)
                check_source_parent()
            finally:
                os.close(parent)
            write_owned_record(directory, 'SUCCESSOR-RESERVATION.json', {
                'schema': 'dragonarchy-owned-successor-reservation-v1', 'identity': identity,
                'lock': lock, 'root': record['root'], 'transaction': record['transaction'],
                'enrolled_sha256': sha(enrolled_raw), 'target_base64': key, 'stage': str(stage_path),
                'source_snapshot': str(canonical(args.source_snapshot)), 'source_snapshot_sha256': snapshot_hash,
                'target_snapshot': str(backup_path), 'target_snapshot_record_sha256': backup_hash,
                'plan': str(canonical(args.plan)), 'plan_sha256': plan_hash,
                'target_decisions_sha256': sha(decision_raw),
                'source_decisions_sha256': sha(read_regular(canonical(args.source_decisions))),
                'candidate': str(canonical(args.candidate)), 'merged': str(canonical(args.merged)),
                'merged_receipt_sha256': verified[0], 'staged_journal_sha256': verified[1],
                'authorize_stage_asserted': True, 'writers_quiescent_asserted': True,
                'trusted_uid_stable_mount_asserted': True, 'publication_authorized': False})
            reservation_raw = read_owned_record(directory, 'SUCCESSOR-RESERVATION.json')[1]
            os.fsync(directory)
            bound(directory, ownership_path(identity))
            recheck()
            result = stage_source_locked(args.stage, identity, snapshot, snapshot_hash, recipes, shared,
                                         desired_tx, objects, candidate_source, recheck, verified, lock)
            recheck()
            stage_path = canonical(args.stage)
            stage_fd = open_dir(stage_path)
            try:
                stage_info = os.fstat(stage_fd)
                receipt_raw = read_file(stage_fd, 'STAGED.json')
                receipt = unique_json(receipt_raw)
                require(set(os.listdir(stage_fd)) == {'source', 'source.chezmoi-sync-state', 'STAGED.json'}
                        and receipt['stage_path'] == str(stage_path)
                        and receipt['snapshot_manifest_sha256'] == snapshot_hash
                        and receipt['lock'] == lock
                        and receipt['stage']['dev'] == stage_info.st_dev
                        and receipt['stage']['ino'] == stage_info.st_ino,
                        'Staged source identity changed')
                bound(stage_fd, stage_path)
                check_source_parent()
                require(set(os.listdir(directory)) == {'ENROLLED.json', 'SUCCESSOR-RESERVATION.json'}
                        and read_owned_record(directory, 'SUCCESSOR-RESERVATION.json')[1] == reservation_raw,
                        'Successor reservation changed')
                write_owned_record(directory, 'SUCCESSOR-PENDING.json', {
                    'schema': 'dragonarchy-owned-successor-preparation-v1', 'identity': identity,
                    'lock': lock, 'root': record['root'], 'transaction': record['transaction'],
                    'enrolled_sha256': sha(enrolled_raw), 'target_base64': key,
                    'reservation_sha256': sha(reservation_raw),
                    'source_path_base64': old_item['source_path']['bytes_base64'],
                    'stage': str(stage_path), 'stage_inode': [stage_info.st_dev, stage_info.st_ino],
                    'stage_receipt_sha256': sha(receipt_raw), 'source_snapshot': str(canonical(args.source_snapshot)),
                    'source_snapshot_sha256': snapshot_hash, 'target_snapshot': str(backup_path),
                    'target_snapshot_record_sha256': backup_hash, 'plan': str(canonical(args.plan)),
                    'plan_sha256': plan_hash, 'target_decisions': str(canonical(args.target_decisions)),
                    'target_decisions_sha256': sha(decision_raw),
                    'source_decisions': str(canonical(args.source_decisions)),
                    'source_decisions_sha256': sha(read_regular(canonical(args.source_decisions))),
                    'candidate': str(canonical(args.candidate)), 'merged': str(canonical(args.merged)),
                    'merged_receipt_sha256': verified[0], 'staged_journal_sha256': verified[1],
                    'old_journal_entry': list(old.old[rel]), 'new_journal_entry': list(desired[rel]),
                    'authorize_stage_asserted': True, 'writers_quiescent_asserted': True,
                    'trusted_uid_stable_mount_asserted': True, 'publication_authorized': False})
                os.fsync(stage_fd)
                os.fsync(directory)
                bound(stage_fd, stage_path)
                bound(directory, ownership_path(identity))
                pending, _ = read_owned_record(directory, 'SUCCESSOR-PENDING.json')
                require(pending['stage_inode'] == [stage_info.st_dev, stage_info.st_ino]
                        and pending['stage_receipt_sha256'] == sha(receipt_raw)
                        and sha(read_file(stage_fd, 'STAGED.json')) == sha(receipt_raw)
                        and sha(json.dumps(stable(scan(stage_fd, {'source': 'source'})), sort_keys=True).encode())
                        == receipt['staged_observation_sha256']
                        and sha(read_file(stage_fd, 'source.chezmoi-sync-state')) == verified[1],
                        'Prepared successor changed; retain all artifacts')
                checked, checked_record, checked_raw, checked_names, checked_status = load_ownership(
                    args, repo, identity, lock, check_source_parent)
                try:
                    require(os.path.samestat(os.fstat(directory), os.fstat(checked))
                            and checked_record == record and checked_raw == enrolled_raw
                            and checked_names == {'ENROLLED.json', 'SUCCESSOR-RESERVATION.json',
                                                  'SUCCESSOR-PENDING.json'}
                            and checked_status == status, 'Baseline changed while reserving successor')
                finally:
                    os.close(checked)
                parent = open_dir(Path(identity['source']).parent)
                try:
                    require(stable(scan(parent, snapshot['roots'])) == stable(snapshot['records']),
                            'Live source changed while reserving successor')
                    bound(parent, Path(identity['source']).parent)
                finally:
                    os.close(parent)
                require(read_regular(canonical(args.target_decisions)) == decision_raw
                        and report(str(canonical(args.plan)))[0] == plan_hash,
                        'Target review changed while reserving successor')
                require(json_equal(make_plan(args, repo), current),
                        'Successor plan differs from current observations')
                require(load_backup(str(backup_path), identity, plan_hash, key, item['existing']) == backup_hash,
                        'Target snapshot changed while reserving successor')
                recheck_inputs()
                check_source_parent()
                return {**result, 'status': 'successor-source-prepared',
                        'ownership_root_retained': True, 'successor_updates_supported': False}
            finally:
                os.close(stage_fd)

        return merge_run(merge_args, repo, inventory, identity, owner_stage=stage)
    finally:
        os.close(directory)


def inspect_successor_target(directory, identity, pending_raw, check_source_parent):
    """Inspect only a target stage identified by both retained owner controls."""
    reservation, reservation_raw = read_owned_record(directory, 'SUCCESSOR-TARGET-RESERVATION.json')
    ready, ready_raw = read_owned_record(directory, 'SUCCESSOR-TARGET-READY.json')
    stage_path = canonical(reservation['stage'])
    image_path = outside(reservation['image'], identity)
    require(reservation['identity'] == identity and reservation['pending_sha256'] == sha(pending_raw)
            and ready['reservation_sha256'] == sha(reservation_raw)
            and ready['pending_sha256'] == sha(pending_raw)
            and ready['stage'] == str(stage_path) and ready['image'] == str(image_path)
            and reservation['publication_authorized'] is False and ready['publication_authorized'] is False,
            'Target reservation or ready evidence changed')
    stage = open_dir(stage_path)
    image = None
    target_parent = None
    image_parent = None
    stage_parent = None
    try:
        image = open_dir(image_path)
        target = target_path(reservation['target_base64'], identity)
        target_parent = open_dir(target.parent)
        image_parent = open_dir(image_path.parent)
        stage_parent = open_dir(stage_path.parent)
        stage_info = os.fstat(stage)
        image_info = os.fstat(image)
        def same_parent(fd, expected, expected_mount):
            now = signature(os.fstat(fd))
            return (all(now[field] == expected[field] for field in ('dev', 'ino', 'mode', 'uid', 'gid'))
                    and mount_id(fd) == expected_mount)
        require([stage_info.st_dev, stage_info.st_ino] == ready['stage_inode']
                and [image_info.st_dev, image_info.st_ino] == ready['image_inode']
                and stage_info.st_uid == identity['uid'] and stat.S_IMODE(stage_info.st_mode) == 0o700
                and image_info.st_uid == identity['uid'] and stat.S_IMODE(image_info.st_mode) == 0o700
                and mount_id(stage) == reservation['stage_parent_mount'] == ready['stage_mount']
                and mount_id(image) == ready['image_mount']
                and same_parent(stage_parent, reservation['stage_parent'], reservation['stage_parent_mount'])
                and same_parent(target_parent, reservation['target_parent'], reservation['target_parent_mount'])
                and same_parent(image_parent, reservation['image_parent'], reservation['image_parent_mount']),
                'Target stage, image, parent or mount changed')
        supported(stage)
        supported(image)
        supported(stage_parent)
        supported(target_parent)
        supported(image_parent)
        require(hasattr(os, 'ST_NOATIME') and os.fstatvfs(stage).f_flag & os.ST_NOATIME,
                'Target stage inspection requires a noatime mount')
        require(stat.S_ISREG(os.stat('target', dir_fd=stage, follow_symlinks=False).st_mode),
                'Unknown target stage entry; retain it without following')
        objects = os.open('objects', READ | os.O_DIRECTORY, dir_fd=image)
        try:
            obj = os.open('0', os.O_PATH | os.O_NOFOLLOW, dir_fd=objects)
            try:
                require(stat.S_ISREG(os.fstat(obj).st_mode) and mount_id(obj) == mount_id(image)
                        and mount_id(objects) == mount_id(image),
                        'Unknown or mounted target image object')
            finally:
                os.close(obj)
        finally:
            os.close(objects)
        control, control_raw = read_owned_record(stage, 'TARGET.json')
        require(set(os.listdir(stage)) == {'target', 'TARGET.json'}
                and sha(control_raw) == ready['control_sha256']
                and control['schema'] == 'dragonarchy-successor-target-image-v1'
                and control['identity'] == identity
                and control['pending_sha256'] == sha(pending_raw)
                and control['enrolled_sha256'] == reservation['enrolled_sha256']
                and control['target_base64'] == reservation['target_base64']
                and control['stage'] == str(stage_path) and control['stage_inode'] == ready['stage_inode']
                and control['image'] == str(image_path)
                and control['target_parent'] == reservation['target_parent']
                and control['target_parent_mount'] == reservation['target_parent_mount']
                and control['plan_sha256'] == reservation['plan_sha256']
                and control['target_inode'] == ready['target_inode']
                and control['target_sha256'] == ready['target_sha256'] == reservation['target_sha256']
                and control['image_manifest_sha256'] == ready['image_manifest_sha256']
                and control['image_record_sha256'] == ready['image_record_sha256']
                and control['publication_authorized'] is False,
                'Target stage control changed')
        staged = scan(stage, {'target': 'target'}, recurse=False)
        data = verify_backup(image, identity)
        require(staged[0]['kind'] == 'regular' and staged[0]['evidence'] == ready['target_inode']
                and staged[0]['sha256'] == ready['target_sha256']
                and stat.S_IMODE(staged[0]['metadata']['mode']) == int(reservation['target_mode'], 8)
                and staged[0]['metadata']['gid'] == reservation['target_gid']
                and data['target_base64'] == reservation['target_base64']
                and data['plan_sha256'] == reservation['plan_sha256']
                and stable([data['record']]) == stable(staged)
                and data['record_sha256'] == ready['image_record_sha256']
                and sha(read_file(image, 'manifest.json')) == ready['image_manifest_sha256']
                and stable(scan(stage, {'target': 'target'}, recurse=False)) == stable(staged)
                and read_owned_record(stage, 'TARGET.json')[1] == control_raw
                and read_owned_record(directory, 'SUCCESSOR-TARGET-RESERVATION.json')[1] == reservation_raw
                and read_owned_record(directory, 'SUCCESSOR-TARGET-READY.json')[1] == ready_raw,
                'Target stage or independent image changed')
        bound(stage, stage_path)
        bound(image, image_path)
        bound(stage_parent, stage_path.parent)
        bound(target_parent, target.parent)
        bound(image_parent, image_path.parent)
        check_source_parent()
        return {'target_stage': str(stage_path), 'target_image': str(image_path),
                'target_stage_verified': True, 'preparation_completion_verified': False}
    finally:
        for fd in (stage_parent, image_parent, target_parent, image, stage):
            if fd is not None:
                os.close(fd)


def inspect_or_cancel_successor(args, repo, identity, lock, check_source_parent):
    directory, record, raw, names, status = load_ownership(args, repo, identity, lock, check_source_parent)
    stage = None
    try:
        initializing = {'ENROLLED.json', 'SUCCESSOR-RESERVATION.json'}
        if names in (initializing, initializing | {'SUCCESSOR-ABORTED.json'}):
            require(status['state'] == 'replacement-at-target', 'Enrolled target changed')
            require_no_release_gate(identity)
            require_no_target_pending(identity)
            reserved, reservation_raw = read_owned_record(directory, 'SUCCESSOR-RESERVATION.json')
            path = canonical(reserved['stage'])
            parent = open_dir(path.parent)
            try:
                observed = entry(parent, path.name)
                bound(parent, path.parent)
                bound(directory, ownership_path(identity))
                check_source_parent()
                if args.command == 'cancel-successor':
                    fd, info = open_control(directory, 'SUCCESSOR-RESERVATION.json', reservation_raw)
                    try:
                        os.fsync(fd)
                        check_control(directory, 'SUCCESSOR-RESERVATION.json', fd, info, reservation_raw)
                        os.fsync(directory)
                        if 'SUCCESSOR-ABORTED.json' not in names:
                            write_owned_record(directory, 'SUCCESSOR-ABORTED.json', {
                                'schema': reserved['schema'], 'root': record['root'],
                                'transaction': record['transaction'], 'stage': str(path),
                                'reservation_sha256': sha(reservation_raw), 'abort_authorized': True})
                        aborted, aborted_raw = read_owned_record(directory, 'SUCCESSOR-ABORTED.json')
                        require(aborted['schema'] == reserved['schema'] and aborted['root'] == record['root']
                                and aborted['transaction'] == record['transaction']
                                and aborted['stage'] == str(path)
                                and aborted['reservation_sha256'] == sha(reservation_raw)
                                and aborted['abort_authorized'] is True,
                                'Unknown successor reservation abort')
                        abort_fd, abort_info = open_control(directory, 'SUCCESSOR-ABORTED.json', aborted_raw)
                        try:
                            os.fsync(abort_fd)
                            check_control(directory, 'SUCCESSOR-ABORTED.json', abort_fd, abort_info, aborted_raw)
                            os.fsync(directory)
                            check_control(directory, 'SUCCESSOR-ABORTED.json', abort_fd, abort_info, aborted_raw)
                        finally:
                            os.close(abort_fd)
                        check_control(directory, 'SUCCESSOR-RESERVATION.json', fd, info, reservation_raw)
                        bound(directory, ownership_path(identity))
                        check_source_parent()
                    finally:
                        os.close(fd)
                return {'state': ('successor-reservation-aborted'
                                  if args.command == 'cancel-successor' or 'SUCCESSOR-ABORTED.json' in names
                                  else 'successor-reservation-incomplete'),
                        'stage': str(path), 'stage_name_observed_kind': observed['kind'],
                        'stage_ownership_verified': False, 'live_source_revalidated': False,
                        'publication_authorized': False}
            finally:
                os.close(parent)
        target_names = {'SUCCESSOR-TARGET-RESERVATION.json', 'SUCCESSOR-TARGET-READY.json'}
        image_names = {'SUCCESSOR-IMAGE-RESERVATION.json', 'SUCCESSOR-IMAGE-READY.json'}
        require(names - target_names - image_names in ({'ENROLLED.json', 'SUCCESSOR-PENDING.json'},
                                        {'ENROLLED.json', 'SUCCESSOR-PENDING.json', 'SUCCESSOR-CANCELLED.json'},
                                        {'ENROLLED.json', 'SUCCESSOR-RESERVATION.json', 'SUCCESSOR-PENDING.json'},
                                        {'ENROLLED.json', 'SUCCESSOR-RESERVATION.json', 'SUCCESSOR-PENDING.json',
                                         'SUCCESSOR-CANCELLED.json'})
                and status['state'] == 'replacement-at-target', 'No verified pending successor')
        pending, pending_raw = read_owned_record(directory, 'SUCCESSOR-PENDING.json')
        target_raw = ready_raw = None
        target_state = {}
        if 'SUCCESSOR-TARGET-RESERVATION.json' in names:
            reserved_target, target_raw = read_owned_record(directory, 'SUCCESSOR-TARGET-RESERVATION.json')
            if 'SUCCESSOR-TARGET-READY.json' in names:
                _, ready_raw = read_owned_record(directory, 'SUCCESSOR-TARGET-READY.json')
                target_state = inspect_successor_target(directory, identity, pending_raw, check_source_parent)
            else:
                target_state = {'target_stage': reserved_target['stage'], 'target_image': reserved_target['image'],
                                'target_stage_verified': False}
        require_no_release_gate(identity)
        require_no_target_pending(identity)
        source = Path(identity['source'])
        path = canonical(pending['stage'])
        require(path.parent == source.parent
                and re.fullmatch(r'\.dragonarchy-source-stage-[a-zA-Z0-9_-]{8,64}', path.name),
                'Invalid successor stage path')
        stage = open_dir(path)
        info = os.fstat(stage)
        require([info.st_dev, info.st_ino] == pending['stage_inode']
                and info.st_uid == identity['uid'] and stat.S_IMODE(info.st_mode) == 0o700
                and mount_id(stage) == record['mount'], 'Successor stage identity or mount changed')
        supported(stage)
        require(hasattr(os, 'ST_NOATIME') and os.fstatvfs(stage).f_flag & os.ST_NOATIME,
                'Successor stage inspection requires a noatime mount')
        require(set(os.listdir(stage)) == {'source', 'source.chezmoi-sync-state', 'STAGED.json'}
                and sha(read_file(stage, 'STAGED.json')) == pending['stage_receipt_sha256'],
                'Successor stage artifacts changed')
        receipt_raw = read_file(stage, 'STAGED.json')
        receipt = unique_json(receipt_raw)
        staged = scan(stage, {'source': 'source'})
        require(sha(json.dumps(stable(staged), sort_keys=True).encode())
                == receipt['staged_observation_sha256']
                and sha(read_file(stage, 'source.chezmoi-sync-state')) == pending['staged_journal_sha256'],
                'Successor stage source or journal changed')
        require(stable(scan(stage, {'source': 'source'})) == stable(staged)
                and read_file(stage, 'STAGED.json') == receipt_raw
                and read_owned_record(directory, 'SUCCESSOR-PENDING.json')[1] == pending_raw,
                'Successor stage or reservation changed during inspection')
        image_raw = image_ready_raw = None
        image_state = {}
        if 'SUCCESSOR-IMAGE-RESERVATION.json' in names:
            reserved_image, image_raw = read_owned_record(directory, 'SUCCESSOR-IMAGE-RESERVATION.json')
            if 'SUCCESSOR-IMAGE-READY.json' in names:
                _, image_ready_raw = read_owned_record(directory, 'SUCCESSOR-IMAGE-READY.json')
                records = scan(stage, {'source': 'source', 'state': 'source.chezmoi-sync-state'})
                journal = [item for item in records if item['slot'] == 'state']
                require(stable([item for item in records if item['slot'] == 'source']) == stable(staged)
                        and len(journal) == 1 and journal[0]['kind'] == 'regular'
                        and journal[0]['evidence'] == receipt['staged_journal']
                        and journal[0]['sha256'] == pending['staged_journal_sha256'],
                        'Successor source or journal changed during image inspection')
                image_state = inspect_successor_source_image(
                    directory, identity, pending_raw, ready_raw, stage, path, records, check_source_parent)
            else:
                image_state = {'source_image': reserved_image['image'], 'source_image_verified': False}
        bound(stage, path)
        bound(directory, ownership_path(identity))
        check_source_parent()
        if args.command == 'cancel-successor':
            fd, info = open_control(directory, 'SUCCESSOR-PENDING.json', pending_raw)
            try:
                os.fsync(fd)
                os.fsync(stage)
                os.fsync(directory)
                check_control(directory, 'SUCCESSOR-PENDING.json', fd, info, pending_raw)
                bound(stage, path)
                check_source_parent()
                if 'SUCCESSOR-CANCELLED.json' not in names:
                    cancellation = {
                        'schema': pending['schema'], 'root': record['root'],
                        'transaction': record['transaction'], 'pending_sha256': sha(pending_raw),
                        'stage': str(path), 'stage_inode': pending['stage_inode'],
                        'cancel_authorized': True}
                    if target_raw is not None:
                        cancellation.update(target_reservation_sha256=sha(target_raw),
                                            target_ready_sha256=sha(ready_raw) if ready_raw else None)
                    if image_raw is not None:
                        cancellation.update(image_reservation_sha256=sha(image_raw),
                                            image_ready_sha256=sha(image_ready_raw) if image_ready_raw else None)
                    require(set(os.listdir(directory)) == names, 'Ownership artifacts changed before cancellation')
                    write_owned_record(directory, 'SUCCESSOR-CANCELLED.json', cancellation)
                cancelled, cancelled_raw = read_owned_record(directory, 'SUCCESSOR-CANCELLED.json')
                require(cancelled['schema'] == pending['schema']
                        and cancelled['root'] == record['root']
                        and cancelled['transaction'] == record['transaction']
                        and cancelled['pending_sha256'] == sha(pending_raw)
                        and cancelled['stage'] == str(path)
                        and cancelled['stage_inode'] == pending['stage_inode']
                        and (target_raw is None or
                             (cancelled.get('target_reservation_sha256') == sha(target_raw)
                              and cancelled.get('target_ready_sha256') == (sha(ready_raw) if ready_raw else None)))
                        and (image_raw is None or
                             (cancelled.get('image_reservation_sha256') == sha(image_raw)
                              and cancelled.get('image_ready_sha256')
                              == (sha(image_ready_raw) if image_ready_raw else None)))
                        and cancelled['cancel_authorized'] is True,
                        'Unknown successor cancellation; retain all names')
                cancel_fd, cancel_info = open_control(directory, 'SUCCESSOR-CANCELLED.json', cancelled_raw)
                try:
                    os.fsync(cancel_fd)
                    check_control(directory, 'SUCCESSOR-CANCELLED.json', cancel_fd, cancel_info, cancelled_raw)
                    os.fsync(directory)
                    check_control(directory, 'SUCCESSOR-CANCELLED.json', cancel_fd, cancel_info, cancelled_raw)
                finally:
                    os.close(cancel_fd)
                os.fsync(directory)
                bound(stage, path)
                bound(directory, ownership_path(identity))
                check_source_parent()
                check_control(directory, 'SUCCESSOR-PENDING.json', fd, info, pending_raw)
                if target_raw is not None:
                    require(read_owned_record(directory, 'SUCCESSOR-TARGET-RESERVATION.json')[1] == target_raw
                            and (ready_raw is None or
                                 read_owned_record(directory, 'SUCCESSOR-TARGET-READY.json')[1] == ready_raw),
                            'Target controls changed during cancellation')
                if image_raw is not None:
                    require(read_owned_record(directory, 'SUCCESSOR-IMAGE-RESERVATION.json')[1] == image_raw
                            and (image_ready_raw is None or
                                 read_owned_record(directory, 'SUCCESSOR-IMAGE-READY.json')[1] == image_ready_raw),
                            'Source image controls changed during cancellation')
                    if image_ready_raw is not None:
                        inspect_successor_source_image(
                            directory, identity, pending_raw, ready_raw, stage, path, records, check_source_parent)
            finally:
                os.close(fd)
            return {'state': 'successor-preparation-cancelled', 'stage_retained': str(path),
                    'source_or_target_modified_by_command': False, 'live_source_revalidated': False,
                    **target_state, **image_state}
        return {'state': ('successor-preparation-cancelled' if 'SUCCESSOR-CANCELLED.json' in names
                          else 'successor-stage-verified'), 'stage': str(path),
                'preparation_completion_verified': False,
                'publication_authorized': False, 'live_source_revalidated': False, **target_state, **image_state}
    finally:
        if stage is not None:
            os.close(stage)
        os.close(directory)


def successor_target_image(args, repo, identity, lock, check_source_parent):
    """Materialize a retained target inode and independent image, never publish it."""
    from source_merge import open_relative
    from target_recovery import SCHEMA as TARGET_SNAPSHOT_SCHEMA

    require(args.authorize_target_stage, 'Explicit --authorize-target-stage is required')
    directory, enrolled, enrolled_raw, names, status = load_ownership(
        args, repo, identity, lock, check_source_parent)
    source_parent = source_stage = target_parent = target_stage = image = None
    try:
        require(names in ({'ENROLLED.json', 'SUCCESSOR-PENDING.json'},
                          {'ENROLLED.json', 'SUCCESSOR-RESERVATION.json', 'SUCCESSOR-PENDING.json'})
                and status['state'] == 'replacement-at-target', 'An uncancelled prepared baseline is required')
        require_no_release_gate(identity)
        require_no_target_pending(identity)
        pending, pending_raw = read_owned_record(directory, 'SUCCESSOR-PENDING.json')
        plan_path = canonical(pending['plan'])
        plan_hash, plan, entries = report(str(plan_path))
        key = pending['target_base64']
        require(plan_hash == pending['plan_sha256'] and plan['target'] == identity and key in entries,
                'Prepared target plan changed')
        item = entries[key]
        decision_raw = read_regular(canonical(pending['target_decisions']))
        require(sha(decision_raw) == pending['target_decisions_sha256']
                and select_decisions(unique_json(decision_raw), plan_hash, entries).get(key) == 'replace'
                 and item['origin'] == 'manifest' and item['kind'] == 'regular'
                 and item['existing']['kind'] == 'regular'
                 and item['source_path']['bytes_base64'] == pending['source_path_base64']
                 and re.fullmatch(r'0[0-7]{3}', item['mode'])
                 and int(item['mode'], 8) & stat.S_IRUSR
                 and item['existing']['identity']['gid'] in os.getgroups() + [os.getegid()]
                 and item['sha256'] == pending['new_journal_entry'][2],
                'Prepared target review or desired leaf changed')
        require_safe_plan(plan)
        require(json_equal(make_plan(args, repo), plan), 'Prepared plan differs from current observations')
        require(load_backup(pending['target_snapshot'], identity, plan_hash, key, item['existing'])
                == pending['target_snapshot_record_sha256'], 'Predecessor target backup changed')
        snapshot_path = outside(pending['source_snapshot'], identity)
        snapshot_fd = open_dir(snapshot_path)
        try:
            preview = unique_json(read_file(snapshot_fd, 'manifest.json'))
            require(all(item['kind'] != 'symlink' for item in preview['records']),
                    'Source snapshot symlinks are unsupported for successor preparation')
            saved = verify_source(snapshot_fd, identity)
            require(sha(read_file(snapshot_fd, 'manifest.json')) == pending['source_snapshot_sha256'],
                    'Predecessor source snapshot changed')
            bound(snapshot_fd, snapshot_path)
        finally:
            os.close(snapshot_fd)
        source = Path(identity['source'])
        source_parent = open_dir(source.parent)
        require(hasattr(os, 'ST_NOATIME') and os.fstatvfs(source_parent).f_flag & os.ST_NOATIME,
                'Source parent requires a noatime mount')
        require(stable(scan(source_parent, saved['roots'])) == stable(saved['records']),
                'Live source differs from its independent snapshot')
        path = canonical(pending['stage'])
        require(path.parent == source.parent
                and re.fullmatch(r'\.dragonarchy-source-stage-[a-zA-Z0-9_-]{8,64}', path.name),
                'Invalid prepared source stage')
        source_stage = open_dir(path)
        sinfo = os.fstat(source_stage)
        require([sinfo.st_dev, sinfo.st_ino] == pending['stage_inode']
                and sinfo.st_uid == identity['uid'] and stat.S_IMODE(sinfo.st_mode) == 0o700
                and mount_id(source_stage) == mount_id(source_parent), 'Prepared source stage changed')
        supported(source_stage)
        receipt_raw = read_file(source_stage, 'STAGED.json')
        receipt = unique_json(receipt_raw)
        source_records = scan(source_stage, {'source': 'source'})
        require(set(os.listdir(source_stage)) == {'source', 'source.chezmoi-sync-state', 'STAGED.json'}
                and sha(receipt_raw) == pending['stage_receipt_sha256']
                and sha(json.dumps(stable(source_records), sort_keys=True).encode())
                == receipt['staged_observation_sha256']
                and sha(read_file(source_stage, 'source.chezmoi-sync-state')) == pending['staged_journal_sha256'],
                'Prepared source stage changed')
        rel = os.fsdecode(byte_path(pending['source_path_base64']))
        parts = tuple(rel.split('/'))
        require(parts and all(part not in ('', '.', '..') for part in parts), 'Invalid source leaf path')
        matching = [r for r in source_records if r['parts'] == [packed(part) for part in parts]]
        require(len(matching) == 1 and matching[0]['kind'] == 'regular'
                and matching[0]['sha256'] == item['sha256'], 'Prepared source leaf changed')
        target = target_path(key, identity)
        target_parent = open_dir(target.parent)
        target_info = os.fstat(target_parent)
        require(target_info.st_uid == identity['uid'] and not os.listxattr(target_parent)
                and mount_id(target_parent) == mount_id(source_parent),
                'Target and source-stage parents must be supported and on the same mount')
        supported(target_parent)
        require(observe(target) == item['existing'], 'Enrolled target changed')
        staged_path = canonical(args.target_stage)
        require(staged_path.parent == source.parent
                and re.fullmatch(r'\.dragonarchy-target-stage-[a-zA-Z0-9_-]{8,64}', staged_path.name)
                and not staged_path.is_relative_to(repo) and not repo.is_relative_to(staged_path),
                'Target stage must be a fresh named source-parent child outside the repository')
        image_path = outside(args.target_image, identity)
        protected = [repo, snapshot_path, canonical(pending['target_snapshot']),
                     canonical(pending['candidate']), canonical(pending['merged'])]
        if enrolled['intent']['backup'] is not None:
            protected.append(canonical(enrolled['intent']['backup']))
        require(all(not image_path.is_relative_to(p) and not p.is_relative_to(image_path) for p in protected),
                'New target image overlaps a protected input')
        image_parent = open_dir(image_path.parent)
        try:
            iinfo = os.fstat(image_parent)
            image_parent_mount = mount_id(image_parent)
            require(iinfo.st_uid == identity['uid'] and stat.S_IMODE(iinfo.st_mode) == 0o700
                     and not os.listxattr(image_parent) and entry(image_parent, image_path.name)['kind'] == 'absent',
                     'Target image needs a fresh name under a private parent')
            supported(image_parent)
            bound(image_parent, image_path.parent)
        finally:
            os.close(image_parent)
        require(entry(source_parent, staged_path.name)['kind'] == 'absent', 'Target stage already exists')
        check_source_parent()
        bound(directory, ownership_path(identity))
        bound(source_stage, path)
        bound(target_parent, target.parent)
        write_owned_record(directory, 'SUCCESSOR-TARGET-RESERVATION.json', {
            'schema': 'dragonarchy-successor-target-reservation-v1', 'identity': identity,
            'lock': lock, 'root': enrolled['root'], 'transaction': enrolled['transaction'],
            'pending_sha256': sha(pending_raw), 'enrolled_sha256': sha(enrolled_raw),
            'target_base64': key, 'plan_sha256': plan_hash,
            'target_sha256': item['sha256'], 'target_mode': item['mode'],
            'target_gid': item['existing']['identity']['gid'],
            'stage': str(staged_path), 'stage_parent': signature(os.fstat(source_parent)),
            'stage_parent_mount': mount_id(source_parent),
            'target_parent': signature(target_info), 'target_parent_mount': mount_id(target_parent),
            'image': str(image_path), 'image_parent': signature(iinfo),
            'image_parent_mount': image_parent_mount,
            'authorize_target_stage_asserted': True, 'writers_quiescent_asserted': True,
            'trusted_uid_stable_mount_asserted': True, 'publication_authorized': False})
        _, target_reservation_raw = read_owned_record(directory, 'SUCCESSOR-TARGET-RESERVATION.json')
        reserved_names = names | {'SUCCESSOR-TARGET-RESERVATION.json'}
        require(set(os.listdir(directory)) == reserved_names
                and read_owned_record(directory, 'SUCCESSOR-PENDING.json')[1] == pending_raw,
                'Ownership changed while reserving target artifacts')
        check_source_parent()
        bound(directory, ownership_path(identity))
        os.mkdir(staged_path.name, 0o700, dir_fd=source_parent)
        os.fsync(source_parent)
        target_stage = os.open(staged_path.name, READ | os.O_DIRECTORY, dir_fd=source_parent)
        tinfo = os.fstat(target_stage)
        require(tinfo.st_uid == identity['uid'] and stat.S_IMODE(tinfo.st_mode) == 0o700
                and mount_id(target_stage) == mount_id(target_parent), 'New target stage changed')
        supported(target_stage)
        source_root = os.open('source', READ | os.O_DIRECTORY, dir_fd=source_stage)
        try:
            leaf_parent = open_relative(source_root, parts[:-1])
            try:
                leaf = os.open(parts[-1], READ, dir_fd=leaf_parent)
                try:
                    prior = os.fstat(leaf)
                    require(evidence(prior) == matching[0]['evidence']
                            and mount_id(leaf) == mount_id(source_stage), 'Prepared source leaf replaced')
                    out = os.open('target', os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                  0o600, dir_fd=target_stage)
                    with os.fdopen(out, 'wb') as stream:
                        require(regular(leaf, stream) == item['sha256'], 'Prepared target bytes changed')
                        stream.flush()
                        os.fchown(stream.fileno(), -1, item['existing']['identity']['gid'])
                        os.fchmod(stream.fileno(), int(item['mode'], 8))
                        os.fsync(stream.fileno())
                    require(evidence(os.fstat(leaf)) == evidence(prior)
                            == evidence(os.stat(parts[-1], dir_fd=leaf_parent, follow_symlinks=False)),
                            'Prepared source leaf changed during copy')
                finally:
                    os.close(leaf)
            finally:
                os.close(leaf_parent)
        finally:
            os.close(source_root)
        os.fsync(target_stage)
        before = scan(target_stage, {'target': 'target'}, recurse=False)
        require(before[0]['kind'] == 'regular' and before[0]['sha256'] == item['sha256']
                and stat.S_IMODE(before[0]['metadata']['mode']) == int(item['mode'], 8),
                'Staged target differs from reviewed desired leaf')
        image = fresh(str(image_path))
        os.mkdir('objects', 0o700, dir_fd=image)
        objects = os.open('objects', READ | os.O_DIRECTORY, dir_fd=image)
        try:
            copied = scan(target_stage, {'target': 'target'}, objects, recurse=False)
            os.fsync(objects)
        finally:
            os.close(objects)
        require(stable(before) == stable(copied) == stable(scan(target_stage, {'target': 'target'}, recurse=False)),
                'Staged target changed during independent copy')
        data = {'schema': TARGET_SNAPSHOT_SCHEMA, 'identity': identity, 'target_base64': key,
                'plan_sha256': plan_hash, 'record': before[0],
                'record_sha256': sha(json.dumps(before[0], sort_keys=True).encode()),
                'writers_quiescent_asserted': True, 'adoption_authorized': False}
        image_raw = (json.dumps(data, sort_keys=True, indent=2) + '\n').encode()
        write_file(image, 'manifest.json', image_raw)
        verify_backup(image, identity, complete=False)
        bound(image, image_path)
        os.fsync(image)
        write_file(image, 'COMPLETE.pending', (sha(image_raw) + '\n').encode())
        os.link('COMPLETE.pending', 'COMPLETE', src_dir_fd=image, dst_dir_fd=image, follow_symlinks=False)
        os.unlink('COMPLETE.pending', dir_fd=image)
        os.fsync(image)
        require(verify_backup(image, identity) == data, 'Independent target image changed')
        require(read_owned_record(directory, 'SUCCESSOR-PENDING.json')[1] == pending_raw
                and read_owned_record(directory, 'SUCCESSOR-TARGET-RESERVATION.json')[1] == target_reservation_raw
                and set(os.listdir(directory)) == reserved_names
                and stable(scan(source_parent, saved['roots'])) == stable(saved['records'])
                and stable(scan(source_stage, {'source': 'source'})) == stable(source_records)
                and sha(read_file(source_stage, 'source.chezmoi-sync-state')) == pending['staged_journal_sha256']
                and observe(target) == item['existing']
                and json_equal(make_plan(args, repo), plan), 'Review or source changed during target preparation')
        require(load_backup(pending['target_snapshot'], identity, plan_hash, key, item['existing'])
                == pending['target_snapshot_record_sha256'], 'Predecessor target backup changed')
        check_source_parent()
        bound(directory, ownership_path(identity))
        bound(source_stage, path)
        bound(target_stage, staged_path)
        bound(target_parent, target.parent)
        bound(image, image_path)
        write_owned_record(target_stage, 'TARGET.json', {
            'schema': 'dragonarchy-successor-target-image-v1', 'identity': identity,
            'pending_sha256': sha(pending_raw), 'enrolled_sha256': sha(enrolled_raw),
            'target_base64': key, 'stage': str(staged_path), 'stage_inode': [tinfo.st_dev, tinfo.st_ino],
            'target_parent': signature(target_info), 'target_parent_mount': mount_id(target_parent),
            'target_inode': before[0]['evidence'], 'target_sha256': item['sha256'],
            'plan_sha256': plan_hash, 'image': str(image_path), 'image_manifest_sha256': sha(image_raw),
            'image_record_sha256': data['record_sha256'], 'publication_authorized': False})
        os.fsync(target_stage)
        os.fsync(source_parent)
        control, control_raw = read_owned_record(target_stage, 'TARGET.json')
        require(control['stage_inode'] == [tinfo.st_dev, tinfo.st_ino]
                and control['target_inode'] == before[0]['evidence']
                and control['pending_sha256'] == sha(pending_raw)
                and control['image_manifest_sha256'] == sha(image_raw)
                and set(os.listdir(target_stage)) == {'target', 'TARGET.json'}
                and stable(scan(target_stage, {'target': 'target'}, recurse=False)) == stable(before)
                and verify_backup(image, identity) == data
                and read_file(image, 'manifest.json') == image_raw,
                'Target stage or image changed')
        checked, checked_record, checked_raw, checked_names, checked_status = load_ownership(
            args, repo, identity, lock, check_source_parent)
        try:
            require(os.path.samestat(os.fstat(directory), os.fstat(checked))
                    and checked_record == enrolled and checked_raw == enrolled_raw
                    and checked_names == reserved_names and checked_status == status,
                    'Enrolled target changed while preparing successor target')
        finally:
            os.close(checked)
        snapshot_fd = open_dir(snapshot_path)
        try:
            require(verify_source(snapshot_fd, identity) == saved
                    and sha(read_file(snapshot_fd, 'manifest.json')) == pending['source_snapshot_sha256'],
                    'Predecessor source snapshot changed')
            bound(snapshot_fd, snapshot_path)
        finally:
            os.close(snapshot_fd)
        require(read_owned_record(directory, 'SUCCESSOR-PENDING.json')[1] == pending_raw
                and read_owned_record(target_stage, 'TARGET.json')[1] == control_raw
                and read_regular(canonical(pending['target_decisions'])) == decision_raw
                and report(str(plan_path))[0] == plan_hash
                and json_equal(make_plan(args, repo), plan)
                and stable(scan(source_parent, saved['roots'])) == stable(saved['records'])
                and stable(scan(source_stage, {'source': 'source'})) == stable(source_records)
                and read_file(source_stage, 'STAGED.json') == receipt_raw
                and sha(read_file(source_stage, 'source.chezmoi-sync-state')) == pending['staged_journal_sha256']
                and observe(target) == item['existing']
                and load_backup(pending['target_snapshot'], identity, plan_hash, key, item['existing'])
                == pending['target_snapshot_record_sha256'],
                'Inputs or ownership changed after target preparation')
        require_no_release_gate(identity)
        require_no_target_pending(identity)
        check_source_parent()
        bound(directory, ownership_path(identity))
        bound(source_stage, path)
        bound(target_parent, target.parent)
        bound(target_stage, staged_path)
        bound(image, image_path)
        image_info = os.fstat(image)
        write_owned_record(directory, 'SUCCESSOR-TARGET-READY.json', {
            'schema': 'dragonarchy-successor-target-reservation-v1',
            'reservation_sha256': sha(target_reservation_raw), 'pending_sha256': sha(pending_raw),
            'stage': str(staged_path), 'stage_inode': [tinfo.st_dev, tinfo.st_ino],
            'stage_mount': mount_id(target_stage),
            'image': str(image_path), 'image_inode': [image_info.st_dev, image_info.st_ino],
            'image_mount': mount_id(image), 'control_sha256': sha(control_raw),
            'target_inode': before[0]['evidence'], 'target_sha256': item['sha256'],
            'image_manifest_sha256': sha(image_raw), 'image_record_sha256': data['record_sha256'],
            'publication_authorized': False})
        require(set(os.listdir(directory)) == reserved_names | {'SUCCESSOR-TARGET-READY.json'}
                and read_owned_record(directory, 'SUCCESSOR-PENDING.json')[1] == pending_raw,
                'Ownership changed while recording target evidence')
        inspect_successor_target(directory, identity, pending_raw, check_source_parent)
        checked, checked_record, checked_raw, checked_names, checked_status = load_ownership(
            args, repo, identity, lock, check_source_parent)
        try:
            require(os.path.samestat(os.fstat(directory), os.fstat(checked))
                    and checked_record == enrolled and checked_raw == enrolled_raw
                    and checked_names == reserved_names | {'SUCCESSOR-TARGET-READY.json'}
                    and checked_status == status, 'Ownership changed after recording target evidence')
        finally:
            os.close(checked)
        bound(directory, ownership_path(identity))
        return {'state': 'successor-target-image-prepared', 'target_stage': str(staged_path),
                'target_image': str(image_path), 'publication_authorized': False,
                'live_source_or_target_modified_by_command': False,
                'source_target_atomic_snapshot': False}
    finally:
        for fd in (image, target_stage, target_parent, source_stage, source_parent, directory):
            if fd is not None:
                os.close(fd)


def verify_successor_source_image(image, identity, pending_raw, target_ready_raw, records):
    """Verify a staged-source image against its still-pinned generation."""
    info = os.fstat(image)
    require(info.st_uid == identity['uid'] and stat.S_IMODE(info.st_mode) == 0o700,
            'Source image must be a private caller-owned directory')
    supported(image)
    raw = read_file(image, 'manifest.json')
    data = unique_json(raw)
    require(data['schema'] == 'dragonarchy-successor-source-image-v1'
            and data['identity'] == identity
            and data['pending_sha256'] == sha(pending_raw)
            and data['target_ready_sha256'] == sha(target_ready_raw)
            and stable(data['records']) == stable(records)
            and data['records_sha256'] == sha(json.dumps(data['records'], sort_keys=True).encode())
            and data['publication_authorized'] is False
            and read_file(image, 'COMPLETE') == (sha(raw) + '\n').encode(),
            'Source image manifest or generation changed')
    objects = os.open('objects', READ | os.O_DIRECTORY, dir_fd=image)
    try:
        oinfo = os.fstat(objects)
        require(oinfo.st_uid == identity['uid'] and stat.S_IMODE(oinfo.st_mode) == 0o700
                and mount_id(objects) == mount_id(image), 'Source image object store changed')
        supported(objects)
        expected = set()
        for index, item in enumerate(data['records']):
            require(item['kind'] in ('directory', 'regular'), 'Unsupported source image entry')
            if item['kind'] == 'directory':
                continue
            name = str(index)
            expected.add(name)
            obj = os.open(name, READ, dir_fd=objects)
            try:
                before = os.fstat(obj)
                require(stat.S_ISREG(before.st_mode) and before.st_uid == identity['uid']
                        and before.st_nlink == 1 and stat.S_IMODE(before.st_mode) == 0o600
                        and mount_id(obj) == mount_id(objects), 'Source image object changed')
                supported(obj)
                require(regular(obj) == item['sha256']
                        and evidence(os.fstat(obj)) == evidence(before)
                        == evidence(os.stat(name, dir_fd=objects, follow_symlinks=False)),
                        'Source image object bytes or inode changed')
            finally:
                os.close(obj)
        require(set(os.listdir(objects)) == expected, 'Unknown or missing source image objects')
    finally:
        os.close(objects)
    require(set(os.listdir(image)) == {'manifest.json', 'objects', 'COMPLETE'}
            and read_file(image, 'manifest.json') == raw, 'Source image envelope changed')
    return data


def inspect_successor_source_image(directory, identity, pending_raw, target_ready_raw,
                                   stage, stage_path, records, check_source_parent):
    reservation, reservation_raw = read_owned_record(directory, 'SUCCESSOR-IMAGE-RESERVATION.json')
    ready, ready_raw = read_owned_record(directory, 'SUCCESSOR-IMAGE-READY.json')
    path = outside(reservation['image'], identity)
    require(reservation['identity'] == identity and reservation['pending_sha256'] == sha(pending_raw)
            and reservation['target_ready_sha256'] == sha(target_ready_raw)
            and ready['reservation_sha256'] == sha(reservation_raw)
            and ready['pending_sha256'] == sha(pending_raw)
            and ready['target_ready_sha256'] == sha(target_ready_raw)
            and ready['image'] == str(path) and reservation['source_stage'] == str(stage_path)
            and reservation['publication_authorized'] is False and ready['publication_authorized'] is False,
            'Source image controls changed')
    parent = open_dir(path.parent)
    image = None
    try:
        image = open_dir(path)
        pinfo = signature(os.fstat(parent))
        info = os.fstat(image)
        require(all(pinfo[field] == reservation['image_parent'][field]
                    for field in ('dev', 'ino', 'mode', 'uid', 'gid'))
                and mount_id(parent) == reservation['image_parent_mount']
                and [info.st_dev, info.st_ino] == ready['image_inode']
                and mount_id(image) == ready['image_mount'] == reservation['image_parent_mount']
                and [os.fstat(stage).st_dev, os.fstat(stage).st_ino] == reservation['source_stage_inode'],
                'Source image, parent, mount or stage identity changed')
        supported(parent)
        data = verify_successor_source_image(image, identity, pending_raw, target_ready_raw, records)
        require(data['source_stage'] == str(stage_path)
                and data['source_stage_inode'] == reservation['source_stage_inode']
                and sha(read_file(image, 'manifest.json')) == ready['manifest_sha256']
                and data['records_sha256'] == ready['records_sha256']
                and read_owned_record(directory, 'SUCCESSOR-IMAGE-RESERVATION.json')[1] == reservation_raw
                and read_owned_record(directory, 'SUCCESSOR-IMAGE-READY.json')[1] == ready_raw,
                'Source image or controls changed')
        bound(parent, path.parent)
        bound(image, path)
        bound(stage, stage_path)
        check_source_parent()
        return {'source_image': str(path), 'source_image_verified': True,
                'source_image_command_completion_verified': False}
    finally:
        if image is not None:
            os.close(image)
        os.close(parent)


def successor_source_image(args, repo, identity, lock, check_source_parent):
    """Copy and verify the prepared source and journal without publishing them."""
    directory, enrolled, enrolled_raw, names, status = load_ownership(
        args, repo, identity, lock, check_source_parent)
    source_parent = stage = image = None
    try:
        base = {'ENROLLED.json', 'SUCCESSOR-PENDING.json',
                'SUCCESSOR-TARGET-RESERVATION.json', 'SUCCESSOR-TARGET-READY.json'}
        image_controls = {'SUCCESSOR-IMAGE-RESERVATION.json', 'SUCCESSOR-IMAGE-READY.json'}
        require(names - image_controls in (base, base | {'SUCCESSOR-RESERVATION.json'})
                and status['state'] == 'replacement-at-target',
                'An uncancelled source and target preparation is required')
        if args.command == 'snapshot-successor-source':
            require(args.authorize_source_image and 'SUCCESSOR-IMAGE-READY.json' not in names,
                    'Explicit authorization and an uncompleted image reservation are required')
        else:
            require(image_controls <= names, 'A completed owner-bound source image is required')
        require_no_release_gate(identity)
        require_no_target_pending(identity)
        pending, pending_raw = read_owned_record(directory, 'SUCCESSOR-PENDING.json')
        _, target_ready_raw = read_owned_record(directory, 'SUCCESSOR-TARGET-READY.json')
        target_reservation, target_reservation_raw = read_owned_record(
            directory, 'SUCCESSOR-TARGET-RESERVATION.json')
        inspect_successor_target(directory, identity, pending_raw, check_source_parent)
        source = Path(identity['source'])
        stage_path = canonical(pending['stage'])
        require(stage_path.parent == source.parent
                and re.fullmatch(r'\.dragonarchy-source-stage-[a-zA-Z0-9_-]{8,64}', stage_path.name),
                'Invalid prepared source stage')
        source_parent = open_dir(source.parent)
        stage = open_dir(stage_path)
        sinfo = os.fstat(stage)
        require([sinfo.st_dev, sinfo.st_ino] == pending['stage_inode']
                and sinfo.st_uid == identity['uid'] and stat.S_IMODE(sinfo.st_mode) == 0o700
                and mount_id(stage) == mount_id(source_parent)
                and hasattr(os, 'ST_NOATIME') and os.fstatvfs(stage).f_flag & os.ST_NOATIME,
                'Prepared source stage identity or mount changed')
        supported(stage)
        receipt_raw = read_file(stage, 'STAGED.json')
        receipt = unique_json(receipt_raw)
        roots = {'source': 'source', 'state': 'source.chezmoi-sync-state'}
        before = scan(stage, roots)
        source_records = [item for item in before if item['slot'] == 'source']
        journal_records = [item for item in before if item['slot'] == 'state']
        require(set(os.listdir(stage)) == {'source', 'source.chezmoi-sync-state', 'STAGED.json'}
                and sha(receipt_raw) == pending['stage_receipt_sha256']
                and all(item['kind'] in ('directory', 'regular') for item in before)
                and sha(json.dumps(stable(source_records), sort_keys=True).encode())
                == receipt['staged_observation_sha256']
                and len(journal_records) == 1 and journal_records[0]['kind'] == 'regular'
                and journal_records[0]['evidence'] == receipt['staged_journal']
                and journal_records[0]['sha256'] == pending['staged_journal_sha256'],
                'Prepared source or journal changed')
        plan_hash, plan, entries = report(str(canonical(pending['plan'])))
        key = pending['target_base64']
        require(plan_hash == pending['plan_sha256'] and plan['target'] == identity and key in entries,
                'Prepared plan changed')
        decisions = read_regular(canonical(pending['target_decisions']))
        require(sha(decisions) == pending['target_decisions_sha256']
                and select_decisions(unique_json(decisions), plan_hash, entries).get(key) == 'replace',
                'Target decision changed')
        require_safe_plan(plan)
        old_snapshot = outside(pending['source_snapshot'], identity)
        old_fd = open_dir(old_snapshot)
        try:
            preview = unique_json(read_file(old_fd, 'manifest.json'))
            require(all(item['kind'] != 'symlink' for item in preview['records']),
                    'Predecessor snapshot symlinks are unsupported')
            old_data = verify_source(old_fd, identity)
            require(sha(read_file(old_fd, 'manifest.json')) == pending['source_snapshot_sha256'],
                    'Predecessor source snapshot changed')
            bound(old_fd, old_snapshot)
        finally:
            os.close(old_fd)

        reservation_raw = image_ready_control_raw = None

        def recheck():
            check_source_parent()
            bound(directory, ownership_path(identity))
            bound(source_parent, source.parent)
            bound(stage, stage_path)
            require(set(os.listdir(directory)) == names
                    and read_owned_record(directory, 'ENROLLED.json')[1] == enrolled_raw
                    and read_owned_record(directory, 'SUCCESSOR-PENDING.json')[1] == pending_raw
                    and read_owned_record(directory, 'SUCCESSOR-TARGET-RESERVATION.json')[1] == target_reservation_raw
                    and read_owned_record(directory, 'SUCCESSOR-TARGET-READY.json')[1] == target_ready_raw
                    and stable(scan(source_parent, old_data['roots'])) == stable(old_data['records'])
                    and stable(scan(stage, roots)) == stable(before)
                    and read_file(stage, 'STAGED.json') == receipt_raw
                    and read_regular(canonical(pending['target_decisions'])) == decisions
                    and report(str(canonical(pending['plan'])))[0] == plan_hash
                    and json_equal(make_plan(args, repo), plan)
                    and load_backup(pending['target_snapshot'], identity, plan_hash, key,
                                    entries[key]['existing']) == pending['target_snapshot_record_sha256'],
                    'Ownership, source, review or predecessor backup changed')
            if reservation_raw is not None:
                require(read_owned_record(directory, 'SUCCESSOR-IMAGE-RESERVATION.json')[1] == reservation_raw,
                        'Source image reservation changed')
            if image_ready_control_raw is not None:
                require(read_owned_record(directory, 'SUCCESSOR-IMAGE-READY.json')[1] == image_ready_control_raw,
                        'Source image evidence changed')
            old_fd = open_dir(old_snapshot)
            try:
                require(verify_source(old_fd, identity) == old_data
                        and sha(read_file(old_fd, 'manifest.json')) == pending['source_snapshot_sha256'],
                        'Predecessor source snapshot changed')
                bound(old_fd, old_snapshot)
            finally:
                os.close(old_fd)
            inspect_successor_target(directory, identity, pending_raw, check_source_parent)
            require_no_release_gate(identity)
            require_no_target_pending(identity)

        recheck()
        output = outside(args.snapshot if args.command == 'verify-successor-source' else args.destination, identity)
        protected = [repo, old_snapshot, canonical(pending['target_snapshot']),
                     canonical(pending['candidate']), canonical(pending['merged']),
                     canonical(target_reservation['image'])]
        if enrolled['intent']['backup'] is not None:
            protected.append(canonical(enrolled['intent']['backup']))
        require(all(not output.is_relative_to(path) and not path.is_relative_to(output) for path in protected),
                'Source image overlaps a protected input')
        image_parent = open_dir(output.parent)
        try:
            pinfo = os.fstat(image_parent)
            require(pinfo.st_uid == identity['uid'] and stat.S_IMODE(pinfo.st_mode) == 0o700
                    and not os.listxattr(image_parent), 'Source image parent must be private without ACLs/xattrs')
            supported(image_parent)
            parent_signature = signature(pinfo)
            parent_mount = mount_id(image_parent)
            bound(image_parent, output.parent)
            if 'SUCCESSOR-IMAGE-RESERVATION.json' in names:
                reservation, reservation_raw = read_owned_record(directory, 'SUCCESSOR-IMAGE-RESERVATION.json')
                require(reservation['image'] == str(output)
                        and all(parent_signature[field] == reservation['image_parent'][field]
                                for field in ('dev', 'ino', 'mode', 'uid', 'gid'))
                        and parent_mount == reservation['image_parent_mount'],
                        'Source image reservation or parent differs')
                if 'SUCCESSOR-IMAGE-READY.json' in names:
                    _, image_ready_control_raw = read_owned_record(directory, 'SUCCESSOR-IMAGE-READY.json')
            else:
                require(args.command == 'snapshot-successor-source'
                        and entry(image_parent, output.name)['kind'] == 'absent',
                        'Source image must have a fresh reserved destination')
                check_source_parent()
                bound(directory, ownership_path(identity))
                require(set(os.listdir(directory)) == names, 'Ownership artifacts changed before image reservation')
                write_owned_record(directory, 'SUCCESSOR-IMAGE-RESERVATION.json', {
                    'schema': 'dragonarchy-successor-source-image-reservation-v1',
                    'identity': identity, 'lock': lock, 'root': enrolled['root'],
                    'transaction': enrolled['transaction'], 'enrolled_sha256': sha(enrolled_raw),
                    'pending_sha256': sha(pending_raw), 'target_ready_sha256': sha(target_ready_raw),
                    'source_stage': str(stage_path), 'source_stage_inode': pending['stage_inode'],
                    'image': str(output), 'image_parent': parent_signature, 'image_parent_mount': parent_mount,
                    'authorize_source_image_asserted': True, 'writers_quiescent_asserted': True,
                    'trusted_uid_stable_mount_asserted': True, 'publication_authorized': False})
                _, reservation_raw = read_owned_record(directory, 'SUCCESSOR-IMAGE-RESERVATION.json')
                names = names | {'SUCCESSOR-IMAGE-RESERVATION.json'}
            if args.command == 'snapshot-successor-source':
                require(entry(image_parent, output.name)['kind'] == 'absent',
                        'Reserved source image name exists; retain it for review')
            bound(image_parent, output.parent)
            bound(directory, ownership_path(identity))
            recheck()
        finally:
            os.close(image_parent)
        if args.command == 'snapshot-successor-source':
            image = fresh(str(output))
            require(mount_id(image) == parent_mount, 'New source image crosses its parent mount')
            os.mkdir('objects', 0o700, dir_fd=image)
            objects = os.open('objects', READ | os.O_DIRECTORY, dir_fd=image)
            try:
                copied = scan(stage, roots, objects)
                os.fsync(objects)
            finally:
                os.close(objects)
            require(stable(before) == stable(copied) == stable(scan(stage, roots)),
                    'Prepared source changed during independent copying')
            data = {'schema': 'dragonarchy-successor-source-image-v1', 'identity': identity,
                    'pending_sha256': sha(pending_raw), 'target_ready_sha256': sha(target_ready_raw),
                    'source_stage': str(stage_path), 'source_stage_inode': pending['stage_inode'],
                    'records': before, 'records_sha256': sha(json.dumps(before, sort_keys=True).encode()),
                    'writers_quiescent_asserted': True, 'publication_authorized': False}
            raw = (json.dumps(data, sort_keys=True, indent=2) + '\n').encode()
            write_file(image, 'manifest.json', raw)
            os.fsync(image)
            write_file(image, 'COMPLETE.pending', (sha(raw) + '\n').encode())
            os.link('COMPLETE.pending', 'COMPLETE', src_dir_fd=image, dst_dir_fd=image, follow_symlinks=False)
            os.unlink('COMPLETE.pending', dir_fd=image)
            os.fsync(image)
        else:
            image = open_dir(output)
        verified = verify_successor_source_image(image, identity, pending_raw, target_ready_raw, before)
        require(verified['source_stage'] == str(stage_path)
                and verified['source_stage_inode'] == pending['stage_inode'],
                'Source image stage identity changed')
        bound(image, output)
        recheck()
        verify_successor_source_image(image, identity, pending_raw, target_ready_raw, before)
        bound(image, output)
        if args.command == 'snapshot-successor-source':
            info = os.fstat(image)
            write_owned_record(directory, 'SUCCESSOR-IMAGE-READY.json', {
                'schema': 'dragonarchy-successor-source-image-reservation-v1',
                'reservation_sha256': sha(reservation_raw), 'pending_sha256': sha(pending_raw),
                'target_ready_sha256': sha(target_ready_raw), 'image': str(output),
                'image_inode': [info.st_dev, info.st_ino], 'image_mount': mount_id(image),
                'manifest_sha256': sha(read_file(image, 'manifest.json')),
                'records_sha256': verified['records_sha256'], 'publication_authorized': False})
            _, image_ready_control_raw = read_owned_record(directory, 'SUCCESSOR-IMAGE-READY.json')
            names = names | {'SUCCESSOR-IMAGE-READY.json'}
        inspect_successor_source_image(directory, identity, pending_raw, target_ready_raw,
                                       stage, stage_path, before, check_source_parent)
        recheck()
        return {'state': ('successor-source-image-created' if args.command == 'snapshot-successor-source'
                          else 'successor-source-image-verified'), 'source_image': str(output),
                'publication_authorized': False, 'live_source_or_target_modified_by_command': False}
    finally:
        for fd in (image, stage, source_parent, directory):
            if fd is not None:
                os.close(fd)


def ownership_operation(args, repo, identity, lock, check_source_parent):
    if args.command == 'enroll':
        return enroll_ownership(args, repo, identity, lock, check_source_parent)
    try:
        directory, record, raw, names, status = load_ownership(args, repo, identity, lock, check_source_parent)
    except (OSError, ValueError, KeyError, TypeError) as error:
        if args.command != 'inspect-ownership':
            raise
        path = ownership_path(identity)
        directory = open_dir(path)
        try:
            info = os.fstat(directory)
            require(info.st_uid == identity['uid'] and stat.S_IMODE(info.st_mode) == 0o700,
                    'Unknown ownership path; retain it without inspection')
            bound(directory, path)
            return {'state': 'unverified-or-incomplete',
                    'artifact_names_hex': sorted(os.fsencode(name).hex() for name in os.listdir(directory)),
                    'reason': str(error), 'instruction': 'Retain all names; do not infer ownership.'}
        finally:
            os.close(directory)
    try:
        if args.command == 'inspect-ownership':
            phase = ('restored' if 'RESTORED.json' in names else
                     'restore-pending' if 'RESTORE.json' in names else 'enrolled-baseline')
            if not names & {'RESTORE.json', 'RESTORED.json'}:
                if 'SUCCESSOR-PENDING.json' in names:
                    phase = ('successor-cancelled' if 'SUCCESSOR-CANCELLED.json' in names
                             else 'successor-control-present')
                elif 'SUCCESSOR-RESERVATION.json' in names:
                    phase = ('successor-reservation-aborted' if 'SUCCESSOR-ABORTED.json' in names
                             else 'successor-reservation-incomplete')
            return {'state': phase, 'target_state': status['state'],
                    'transaction_markers': status['markers'],
                    'successor_target_control': ('evidence-present' if 'SUCCESSOR-TARGET-READY.json' in names else
                                                 'reserved' if 'SUCCESSOR-TARGET-RESERVATION.json' in names
                                                 else 'absent'),
                    'successor_target_artifacts_verified': False,
                    'successor_source_image_control': ('evidence-present' if 'SUCCESSOR-IMAGE-READY.json' in names else
                                                       'reserved' if 'SUCCESSOR-IMAGE-RESERVATION.json' in names
                                                       else 'absent'),
                    'successor_source_image_verified': False,
                    'successor_updates_supported': False}
        require('SUCCESSOR-PENDING.json' not in names or 'SUCCESSOR-CANCELLED.json' in names,
                'Cancel the prepared successor before baseline restoration')
        require('SUCCESSOR-RESERVATION.json' not in names
                or 'SUCCESSOR-ABORTED.json' in names or 'SUCCESSOR-CANCELLED.json' in names,
                'Abort or cancel the successor reservation before baseline restoration')
        require(args.authorize_restore, 'Explicit --authorize-restore is required')
        require_no_release_gate(identity)
        if 'RESTORED.json' in names:
            sync_owned_completion(directory, identity, check_source_parent)
            verified, _, _, verified_names, verified_status = load_ownership(
                args, repo, identity, lock, check_source_parent)
            try:
                require(os.path.samestat(os.fstat(directory), os.fstat(verified))
                        and 'RESTORED.json' in verified_names
                        and verified_status['state'] == 'original-at-target',
                        'Restored ownership changed during durability retry')
            finally:
                os.close(verified)
            return {'state': 'already-restored', 'successor_updates_supported': False}
        enrolled_fd, enrolled_info = open_control(directory, 'ENROLLED.json', raw)
        try:
            os.fsync(enrolled_fd)
            check_control(directory, 'ENROLLED.json', enrolled_fd, enrolled_info, raw)
            os.fsync(directory)
            source_parent = open_dir(ownership_path(identity).parent)
            try:
                bound(directory, ownership_path(identity))
                bound(source_parent, ownership_path(identity).parent)
                os.fsync(source_parent)
                check_source_parent()
                bound(directory, ownership_path(identity))
            finally:
                os.close(source_parent)
        finally:
            os.close(enrolled_fd)
        if 'RESTORE.json' not in names:
            require(owned_call(args, repo, identity, lock, check_source_parent, 'verify-commit')['state']
                    == 'committed-exchange-verified', 'Enrolled head changed before restore')
            check_source_parent()
            require(set(os.listdir(directory)) == names,
                    'Ownership artifacts changed before restore')
            write_owned_record(directory, 'RESTORE.json', {
                'schema': OWNERSHIP_SCHEMA, 'enrolled_sha256': sha(raw), 'root': record['root'],
                'transaction': record['transaction'], 'restore_authorized': True})
        restore, restore_raw = read_owned_record(directory, 'RESTORE.json')
        require(restore['schema'] == OWNERSHIP_SCHEMA and restore['enrolled_sha256'] == sha(raw)
                and restore['root'] == record['root'] and restore['transaction'] == record['transaction']
                and restore['restore_authorized'] is True, 'Restore intent changed')
        restore_fd, restore_info = open_control(directory, 'RESTORE.json', restore_raw)
        try:
            os.fsync(restore_fd)
            check_control(directory, 'RESTORE.json', restore_fd, restore_info, restore_raw)
            os.fsync(directory)
            bound(directory, ownership_path(identity))
        finally:
            os.close(restore_fd)
        status = owned_call(args, repo, identity, lock, check_source_parent, 'ownership-status')
        if 'ROLLED-BACK' not in status['markers']:
            owned_call(args, repo, identity, lock, check_source_parent, 'rollback')
        owned_call(args, repo, identity, lock, check_source_parent, 'finish')
        status = owned_call(args, repo, identity, lock, check_source_parent, 'ownership-status')
        require(status['state'] == 'original-at-target' and 'ROLLED-BACK' in status['markers'],
                'Restored target topology is not complete')
        archived = finished_control(identity, canonical(args.transaction), record['intent_sha256'], 'rollback')
        require_no_target_pending(identity)
        check_source_parent()
        bound(directory, ownership_path(identity))
        require(set(os.listdir(directory)) == names | {'RESTORE.json'},
                'Ownership artifacts changed before restoration completion')
        write_owned_record(directory, 'RESTORED.json', {
            'schema': OWNERSHIP_SCHEMA, 'root': record['root'],
            'restore_sha256': sha(restore_raw), 'finished_rollback': archived})
        sync_owned_completion(directory, identity, check_source_parent)
        return {'state': 'restored-baseline', 'successor_updates_supported': False,
                'ownership_root_retained': True}
    finally:
        os.close(directory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for command in ('prepare', 'inspect', 'verify-commit', 'commit', 'rollback', 'finish',
                    'enroll', 'inspect-ownership', 'restore-ownership', 'release-ownership',
                    'snapshot-ownership', 'prepare-successor', 'inspect-successor',
                    'cancel-successor', 'prepare-successor-target',
                    'snapshot-successor-source', 'verify-successor-source'):
        child = sub.add_parser(command)
        for name in ('host', 'user', 'inventory-json', 'transaction'):
            child.add_argument('--' + name, required=True)
        child.add_argument('--offline-local-inspection', action='store_true')
        if command == 'prepare':
            for name in ('plan', 'decisions', 'target-base64'):
                child.add_argument('--' + name, required=True)
            child.add_argument('--backup')
        if command == 'snapshot-ownership':
            for name in ('plan', 'source-destination', 'target-destination'):
                child.add_argument('--' + name, required=True)
            child.add_argument('--authorize-snapshot', action='store_true', required=True)
        if command == 'prepare-successor':
            for name in ('plan', 'target-decisions', 'target-snapshot', 'source-snapshot',
                         'candidate', 'source-decisions', 'merged', 'stage'):
                child.add_argument('--' + name, required=True)
            child.add_argument('--inputs-quiescent', action='store_true', required=True)
            child.add_argument('--authorize-stage', action='store_true', required=True)
        if command == 'prepare-successor-target':
            child.add_argument('--target-stage', required=True)
            child.add_argument('--target-image', required=True)
            child.add_argument('--authorize-target-stage', action='store_true', required=True)
        if command == 'snapshot-successor-source':
            child.add_argument('--destination', required=True)
            child.add_argument('--authorize-source-image', action='store_true', required=True)
        if command == 'verify-successor-source':
            child.add_argument('--snapshot', required=True)
        if command == 'cancel-successor':
            child.add_argument('--authorize-cancel', action='store_true', required=True)
        if command != 'inspect':
            child.add_argument('--writers-quiescent', action='store_true', required=True)
            child.add_argument('--trusted-uid-stable-mount', action='store_true', required=True)
        if command in ('prepare', 'commit', 'rollback', 'finish'):
            child.add_argument('--authorize-replace', action='store_true')
            child.add_argument('--authorize-create', action='store_true')
        if command == 'enroll':
            child.add_argument('--authorize-enroll', action='store_true', required=True)
        if command == 'restore-ownership':
            child.add_argument('--authorize-restore', action='store_true', required=True)
        if command == 'release-ownership':
            child.add_argument('--authorize-release', action='store_true', required=True)
    args = parser.parse_args()
    for name in ('target', 'connection', 'home', 'source_dir'):
        setattr(args, name, None)
    repo = Path(__file__).resolve().parents[3]
    _, identity = inventory_tuple(args, repo)
    if args.command == 'inspect':
        run_existing(args, repo, identity, None)
    else:
        result = None
        absence = ('required' if args.command in ('prepare', 'enroll') else
                   'owner' if args.command in ('commit', 'rollback', 'finish',
                                               'inspect-ownership', 'restore-ownership',
                                               'release-ownership', 'snapshot-ownership',
                                               'prepare-successor', 'inspect-successor',
                                               'cancel-successor', 'prepare-successor-target',
                                               'snapshot-successor-source', 'verify-successor-source') else None)
        ownership_command = args.command in ('inspect-ownership', 'restore-ownership', 'release-ownership',
                                             'snapshot-ownership', 'prepare-successor',
                                             'inspect-successor', 'cancel-successor',
                                             'prepare-successor-target', 'snapshot-successor-source',
                                             'verify-successor-source')
        with source_lock(identity, target_absence=absence, allow_ownership=ownership_command) as lock:
            tx = Transaction(Path(identity['source']))
            tx.check_cutover()
            if args.command in ('prepare', 'enroll'):
                tx.check_target_cutover()
            elif args.command in ('commit', 'rollback', 'finish'):
                tx.check_target_ownership()
            if args.command in ('prepare', 'commit', 'rollback', 'finish',
                                'enroll', 'inspect-ownership', 'restore-ownership', 'release-ownership',
                                'snapshot-ownership', 'prepare-successor',
                                'inspect-successor', 'cancel-successor',
                                'prepare-successor-target', 'snapshot-successor-source',
                                'verify-successor-source'):
                with exchange_source_parent(identity, lock) as check_source_parent:
                    if args.command == 'prepare':
                        result = prepare(args, repo, identity, lock, check_source_parent)
                    elif args.command in ('snapshot-successor-source', 'verify-successor-source'):
                        result = successor_source_image(args, repo, identity, lock, check_source_parent)
                    elif args.command == 'prepare-successor-target':
                        result = successor_target_image(args, repo, identity, lock, check_source_parent)
                    elif args.command == 'prepare-successor':
                        result = successor_stage(args, repo, identity, lock, check_source_parent)
                    elif args.command in ('inspect-successor', 'cancel-successor'):
                        result = inspect_or_cancel_successor(args, repo, identity, lock, check_source_parent)
                    elif args.command == 'snapshot-ownership':
                        result = snapshot_ownership(args, repo, identity, lock, check_source_parent)
                    elif args.command == 'release-ownership':
                        result = release_ownership(args, repo, identity, lock, check_source_parent)
                    elif args.command in ('enroll', 'inspect-ownership', 'restore-ownership'):
                        result = ownership_operation(args, repo, identity, lock, check_source_parent)
                    else:
                        result = run_existing(args, repo, identity, lock, check_source_parent)
            else:
                result = run_existing(args, repo, identity, lock)
        if result is not None:
            print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, IndexError, binascii.Error,
            subprocess.SubprocessError) as error:
        print(f'Refused: {error}. Retain transaction, target and backup; inspect before any retry.',
              file=sys.stderr)
        if len(sys.argv) > 1 and sys.argv[1] in ('prepare-successor', 'inspect-successor', 'cancel-successor', 'prepare-successor-target',
                                                       'snapshot-successor-source', 'verify-successor-source'):
            print('Retain the ownership root, all reservation and pending/cancellation controls, '
                  'source and target stages, target image and all review inputs.',
                  file=sys.stderr)
        if len(sys.argv) > 1 and sys.argv[1] == 'snapshot-ownership':
            print('Retain both complete or partial snapshot destinations and all ownership artifacts.',
                  file=sys.stderr)
        print('An I/O or fsync error can leave the operation outcome or durability uncertain.',
              file=sys.stderr)
        sys.exit(2)
