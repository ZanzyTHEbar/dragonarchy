"""Transactional manifest sync with v2 source ownership evidence."""

import argparse
from contextlib import contextmanager
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile

from sync_manifest import destination, plan, relative, require, require_checkout_attrs, source_root
from host_selection import (INVENTORY, frozen_selection, recovery_inventory, recovery_tuple,
                            require_literal_host, selection_from_data, select_manifests, validate_manifests)


FOREIGN_STATE_SUFFIXES = (
    '.chezmoi-sync-cutover', '.chezmoi-sync-source-release',
    '.chezmoi-sync-target-cutover', '.chezmoi-sync-target-ownership',
    '.chezmoi-sync-target-release',
)


def failpoint(name):
    require(os.environ.get('CHEZMOI_SYNC_FAILPOINT') != name,
            f'Injected chezmoi-sync failure: {name}')


def stat_signature(info):
    return tuple(getattr(info, 'st_' + key) for key in
                 ('dev', 'ino', 'mode', 'uid', 'gid', 'nlink', 'size', 'mtime_ns', 'ctime_ns'))


def mount_id(fd):
    with open(f'/proc/self/fdinfo/{fd}', encoding='ascii') as stream:
        for line in stream:
            if line.startswith('mnt_id:'):
                return int(line.split()[1])
    raise ValueError('Cannot establish source mount identity')


def pin_directory(path):
    """Pin every component of a canonical absolute directory without following links."""
    require(path.anchor == '/' and '..' not in path.parts,
            'Require normalized absolute source parent')
    flags = os.O_PATH | os.O_NOFOLLOW | os.O_DIRECTORY
    fd = os.open('/', flags)
    try:
        for part in path.parts[1:]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        raise


def writable(path):
    path.chmod(stat.S_IMODE(path.stat().st_mode) | 0o700)


def reject_hardlinks(root):
    source_tree(root)


def copy_checkout_file(source, target):
    """Copy checkout bytes and mode, not its access-control metadata."""
    before = source.lstat()
    signature = lambda info: tuple(getattr(info, 'st_' + key) for key in
                                   ('dev', 'ino', 'mode', 'uid', 'gid', 'nlink',
                                    'size', 'mtime_ns', 'ctime_ns'))
    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        require(stat.S_ISREG(before.st_mode) and signature(before) == signature(os.fstat(fd)),
                f'Desired file changed before copy: {source!r}')
        require_checkout_attrs(fd, 'regular', source)
        out = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(out, 'wb') as stream, os.fdopen(os.dup(fd), 'rb') as incoming:
            shutil.copyfileobj(incoming, stream)
            stream.flush()
            os.fchmod(stream.fileno(), stat.S_IMODE(before.st_mode))
            os.utime(stream.fileno(), ns=(before.st_atime_ns, before.st_mtime_ns))
        require(signature(before) == signature(os.fstat(fd)) == signature(source.lstat()),
                f'Desired file changed during copy: {source!r}')
    finally:
        os.close(fd)


def supported_inode_flags(fd):
    # _IOR('f', 1, long), asm-generic encoding on the supported 64-bit ABIs.
    require(sys.platform == 'linux' and os.uname().machine in ('x86_64', 'aarch64')
            and struct.calcsize('l') == 8,
            'Source metadata inspection requires 64-bit Linux x86_64 or aarch64')
    info = os.fstat(fd)
    flags = struct.unpack('I', fcntl.ioctl(fd, 0x80086601, bytes(4)))[0]
    allowed = 0x80000 | (0x1000 if stat.S_ISDIR(info.st_mode) else 0)
    require(flags & ~allowed == 0, 'Inode flags unsupported; preserve externally')
    # FS_IOC_FSGETXATTR uses struct fsxattr (five u32s and eight pad bytes).
    # nextents is layout information, not an attribute to reproduce.
    xflags, extsize, _, projid, cowextsize, _ = struct.unpack(
        '=IIIII8s', fcntl.ioctl(fd, 0x801c581f, bytes(28)))
    require(not (xflags or extsize or projid or cowextsize),
            'Filesystem extended inode attributes unsupported; preserve externally')


def source_tree(root, require_restorable_groups=True):
    """Observe source identity and copyable metadata without following links."""
    # Linux UAPI uses _IOR('f', 1, long); this constant is the asm-generic
    # encoding for 64-bit x86 and arm64, not a portable 32-bit ioctl number.
    require(sys.platform == 'linux' and os.uname().machine in ('x86_64', 'aarch64')
            and struct.calcsize('l') == 8,
            'Source metadata inspection requires 64-bit Linux x86_64 or aarch64')
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_NOATIME
    try:
        parent = os.open(root.parent, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return None
    records = {}
    groups = set(os.getgroups()) | {os.getegid()}

    def walk(parent_fd, name, parts, boundary):
        display = str(root.joinpath(*parts))
        before = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        mode = before.st_mode
        is_dir, is_file, is_link = stat.S_ISDIR(mode), stat.S_ISREG(mode), stat.S_ISLNK(mode)
        require(is_dir or is_file or is_link, f'Unsupported source inode: {display!r}')
        require(is_dir or before.st_nlink == 1, f'Source contains a hardlinked entry: {display!r}')
        require(before.st_uid == os.geteuid(), f'Foreign-owned source entry: {display!r}')
        require(not require_restorable_groups or before.st_gid in groups,
                f'Source group {before.st_gid} cannot be restored: {display!r}')
        try:
            fd = os.open(name, (os.O_PATH | os.O_NOFOLLOW) if is_link else
                         (flags | (os.O_DIRECTORY if is_dir else 0)), dir_fd=parent_fd)
        except OSError as error:
            raise ValueError(f'Cannot open source entry {display!r}: {error}') from error
        try:
            require(stat_signature(os.fstat(fd)) == stat_signature(before) and mount_id(fd) == boundary,
                    f'Source identity or mount changed: {display!r}')
            link_path = f'/proc/self/fd/{parent_fd}/{name}' if is_link else None
            try:
                attrs = os.listxattr(link_path, follow_symlinks=False) if is_link else os.listxattr(fd)
                if not is_link:
                    supported_inode_flags(fd)
            except OSError as error:
                raise ValueError(f'Cannot inspect source metadata {display!r}: {error}') from error
            require(not attrs, f'Source ACL/xattrs unsupported: {display!r}')
            content = None
            if is_link:
                content = os.readlink(b'', dir_fd=fd)
                require(before.st_size > 0 and len(content) == before.st_size,
                        f'Cannot verify complete symlink target: {display!r}')
            elif is_file:
                digest = hashlib.sha256()
                while block := os.read(fd, 1024 * 1024):
                    digest.update(block)
                content = digest.hexdigest()
            else:
                with os.scandir(fd) as children:
                    names = sorted((entry.name for entry in children), key=os.fsencode)
                for child in names:
                    walk(fd, child, parts + (child,), boundary)
            require(stat_signature(os.fstat(fd)) == stat_signature(before)
                    and stat_signature(os.stat(name, dir_fd=parent_fd, follow_symlinks=False)) == stat_signature(before),
                    f'Source entry changed during observation: {display!r}')
            records[parts] = {'identity': stat_signature(before),
                              'metadata': (mode, before.st_uid, before.st_gid),
                              'mtime_ns': before.st_mtime_ns,
                              'content': content}
        finally:
            os.close(fd)

    try:
        try:
            root_info = os.stat(root.name, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            return None
        require(stat.S_ISDIR(root_info.st_mode), f'Invalid source directory: {str(root)!r}')
        walk(parent, root.name, (), mount_id(parent))
        return records
    finally:
        os.close(parent)


def restore_stage_ownership(stage, original, copied):
    """Correct copytree ownership, including links, then recheck separately."""
    require(copied is not None and set(original) == set(copied),
            'Staged copy has missing or unexpected source entries')
    for parts, item in original.items():
        actual = copied[parts]
        require(stat.S_IFMT(item['metadata'][0]) == stat.S_IFMT(actual['metadata'][0])
                and item['content'] == actual['content'],
                f'Staged source type or content differs: {str(stage.joinpath(*parts))!r}')
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_NOATIME
    def signature(info):
        return tuple(getattr(info, 'st_' + key) for key in
                     ('dev', 'ino', 'mode', 'uid', 'gid', 'nlink', 'size', 'mtime_ns', 'ctime_ns'))

    root_fd = os.open(stage, flags | os.O_DIRECTORY)
    try:
        for parts in sorted(original, key=len, reverse=True):
            item = original[parts]
            mode, uid, gid = item['metadata']
            parent = os.dup(root_fd)
            fd = None
            try:
                for part in parts[:-1]:
                    child = os.open(part, flags | os.O_DIRECTORY, dir_fd=parent)
                    os.close(parent)
                    parent = child
                if not parts:
                    fd = os.dup(root_fd)
                elif stat.S_ISLNK(mode):
                    info = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
                    require(stat.S_ISLNK(info.st_mode) and info.st_uid == uid
                            and signature(info) == copied[parts]['identity'],
                            f'Staged symlink identity changed: {str(stage.joinpath(*parts))!r}')
                    if info.st_gid != gid:
                        os.chown(parts[-1], uid, gid, dir_fd=parent, follow_symlinks=False)
                    continue
                else:
                    fd = os.open(parts[-1], flags | (os.O_DIRECTORY if stat.S_ISDIR(mode) else 0),
                                 dir_fd=parent)
                info = os.fstat(fd)
                require(stat.S_IFMT(info.st_mode) == stat.S_IFMT(mode) and info.st_uid == uid
                        and signature(info) == copied[parts]['identity'],
                        f'Staged entry identity changed: {str(stage.joinpath(*parts))!r}')
                if info.st_gid != gid:
                    os.fchown(fd, -1, gid)
                if stat.S_IMODE(os.fstat(fd).st_mode) != stat.S_IMODE(mode):
                    os.fchmod(fd, stat.S_IMODE(mode))
            except OSError as error:
                raise ValueError(f'Cannot restore staged ownership or mode '
                                 f'{str(stage.joinpath(*parts))!r}: {error}') from error
            finally:
                if fd is not None:
                    os.close(fd)
                os.close(parent)
    finally:
        os.close(root_fd)


def retained_directory(parts, item, staged, old, entries):
    rel = '/'.join(parts)
    return (stat.S_ISDIR(item['metadata'][0]) and
            (not parts or rel not in old or (rel not in entries and parts in staged)))


def restore_retained_directory_mtimes(stage, original, staged, old, entries):
    """Restore directory mtimes only on the staged inodes just observed."""
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY | os.O_NOATIME
    root_fd = os.open(stage, flags)
    try:
        for parts, item in original.items():
            if not retained_directory(parts, item, staged, old, entries):
                continue
            fd = os.dup(root_fd)
            try:
                for part in parts:
                    child = os.open(part, flags, dir_fd=fd)
                    os.close(fd)
                    fd = child
                info = os.fstat(fd)
                identity = tuple(getattr(info, 'st_' + key) for key in
                                 ('dev', 'ino', 'mode', 'uid', 'gid', 'nlink',
                                  'size', 'mtime_ns', 'ctime_ns'))
                require(identity == staged[parts]['identity'],
                        f'Staged directory changed: {str(stage.joinpath(*parts))!r}')
                if info.st_mtime_ns != item['mtime_ns']:
                    os.utime(fd, ns=(info.st_atime_ns, item['mtime_ns']))
                require(os.fstat(fd).st_mtime_ns == item['mtime_ns'],
                        f'Cannot preserve directory mtime: {str(stage.joinpath(*parts))!r}')
            finally:
                os.close(fd)
    finally:
        os.close(root_fd)


def verify_retained_source(original, staged, old, entries, check_mtime=True):
    """Check personal leaves and every still-unowned/shared directory."""
    require(staged is not None, 'Staged source disappeared')
    allowed = set(original)
    for rel in entries:
        parts = tuple(rel.split('/'))
        allowed.update(parts[:i] for i in range(len(parts) + 1))
    require(set(staged) <= allowed, 'Unexpected staged source entries; retain and inspect')
    for parts, item in original.items():
        rel = '/'.join(parts)
        if parts and rel in old:
            if stat.S_ISDIR(item['metadata'][0]) and rel in entries:
                require(parts in staged and stat.S_ISDIR(staged[parts]['metadata'][0])
                        and staged[parts]['metadata'][1:] == item['metadata'][1:],
                        f'Retained managed directory ownership differs: {rel!r}')
                continue
            if not stat.S_ISDIR(item['metadata'][0]) or parts not in staged:
                continue
        require(parts in staged and staged[parts]['metadata'] == item['metadata']
                and staged[parts]['content'] == item['content'],
                f'Retained source metadata or content differs: {rel!r}')
        if check_mtime and retained_directory(parts, item, staged, old, entries):
            require(staged[parts]['mtime_ns'] == item['mtime_ns'],
                    f'Retained directory mtime differs: {rel!r}')


def remove_tree(path):
    require(path.is_dir() and not path.is_symlink(), f'Invalid transaction cleanup path: {path}')
    writable(path)
    for child in path.iterdir():
        if not child.is_symlink() and child.is_dir():
            remove_tree(child)
        else:
            child.unlink()
    path.rmdir()


def evidence(path):
    info = path.lstat()
    mode = format(stat.S_IMODE(info.st_mode), 'o')
    if stat.S_ISDIR(info.st_mode):
        return ('d', mode, '-')
    require(stat.S_ISREG(info.st_mode), f'Unsupported owned source type: {path}')
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return ('f', mode, digest.hexdigest())


def encode_v2(status, old, new=None):
    def records(items):
        return [field for path, attributes in items.items() for field in (path, *attributes)]
    fields = ['chezmoi-sync-state-v2', status, *records(old)]
    if status not in ('complete', 'finalizing'):
        fields.extend(['', *records(new if new is not None else {})])
    return b'\0'.join(os.fsencode(field) for field in fields) + b'\0'


def lock_intent_path(root):
    return Path(str(root) + '.chezmoi-sync-lock-intent')


def require_no_lock_intent(root, parent=None):
    intent = lock_intent_path(root)
    try:
        os.stat(intent if parent is None else intent.name,
                dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return
    raise ValueError(f'Unexpected source lock intent; retain and inspect: {intent}')


def require_no_foreign_state(root, parent=None):
    for suffix in FOREIGN_STATE_SUFFIXES:
        marker = root.with_name(root.name + suffix)
        try:
            os.stat(marker if parent is None else marker.name,
                    dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            continue
        raise ValueError(f'Unknown source transaction marker: {marker}; preserve and inspect all transaction paths')


def foreign_state_barrier(root, lock_fd):
    """Sync a checked absence while the caller holds the source sync lock."""
    lock_name = root.name + '.chezmoi-sync-lock'
    parent = pin_directory(root.parent)
    directory = None
    try:
        directory = os.open('.', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NONBLOCK,
                            dir_fd=parent)
        parent_info = os.fstat(parent)
        lock_info = os.fstat(lock_fd)
        parent_mount = mount_id(parent)
        lock_mount = mount_id(lock_fd)
        require(stat.S_ISDIR(parent_info.st_mode)
                and stat.S_ISREG(lock_info.st_mode) and lock_info.st_uid == os.geteuid()
                and lock_info.st_nlink in (1, 2)
                and os.path.samestat(parent_info, os.fstat(directory))
                and mount_id(directory) == parent_mount,
                'Source marker parent, mount or held lock is unsupported')

        def check_binding():
            current = pin_directory(root.parent)
            named_lock = None
            try:
                now_parent = os.fstat(parent)
                named_lock = os.open(lock_name, os.O_PATH | os.O_NOFOLLOW, dir_fd=directory)
                require(os.path.samestat(parent_info, now_parent)
                        and (now_parent.st_mode, now_parent.st_uid, now_parent.st_gid)
                        == (parent_info.st_mode, parent_info.st_uid, parent_info.st_gid)
                        and os.path.samestat(parent_info, os.fstat(directory))
                        and os.path.samestat(parent_info, os.fstat(current))
                        and mount_id(parent) == mount_id(directory) == mount_id(current) == parent_mount
                        and mount_id(lock_fd) == mount_id(named_lock) == lock_mount
                        and stat_signature(os.fstat(lock_fd)) == stat_signature(lock_info)
                        == stat_signature(os.fstat(named_lock))
                        == stat_signature(os.stat(lock_name, dir_fd=directory, follow_symlinks=False)),
                        'Source marker parent, mount or held lock changed')
            finally:
                if named_lock is not None:
                    os.close(named_lock)
                os.close(current)

        check_binding()
        require_no_foreign_state(root, directory)
        os.fsync(directory)
        check_binding()
        require_no_foreign_state(root, directory)
    finally:
        if directory is not None:
            os.close(directory)
        os.close(parent)


@contextmanager
def source_lock(root, uid):
    """Hold an already completed sync lock across apply and its post-hooks."""
    path = Transaction(root).lock
    parent = pin_directory(root.parent)
    fd = None
    try:
        require_no_foreign_state(root, parent)
        fd = os.open(path.name, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_uid == uid and info.st_nlink == 1
                and info.st_size == 0 and stat.S_IMODE(info.st_mode) == 0o600,
                'Existing source sync lock must be an owned empty single-link 0600 file')
        require(os.path.samestat(info, os.stat(path.name, dir_fd=parent, follow_symlinks=False)),
                'Source lock path changed')
        lock = stat_signature(info)
        parent_mount, lock_mount = mount_id(parent), mount_id(fd)

        def check():
            current = pin_directory(root.parent)
            named = None
            try:
                require(os.path.samestat(os.fstat(parent), os.fstat(current))
                        and mount_id(parent) == mount_id(current) == parent_mount,
                        'Source lock parent path or mount changed')
                named = os.open(path.name, os.O_PATH | os.O_NOFOLLOW, dir_fd=current)
                require(mount_id(named) == lock_mount
                        and stat_signature(os.fstat(fd)) == lock == stat_signature(os.fstat(named))
                        == stat_signature(os.stat(path.name, dir_fd=current, follow_symlinks=False)),
                        'Source lock replaced while held')
                require_no_lock_intent(root, current)
            finally:
                if named is not None:
                    os.close(named)
                os.close(current)

        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        check()
        foreign_state_barrier(root, fd)
        yield lock
        check()
    finally:
        if fd is not None:
            os.close(fd)
        os.close(parent)


def lock_token(fd, root):
    """Recognize only a self-bound initialization record, not matching bytes."""
    info = os.fstat(fd)
    require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
            and stat.S_IMODE(info.st_mode) == 0o600 and info.st_size <= 4096,
            'Invalid fresh-lock initialization inode')
    os.lseek(fd, 0, os.SEEK_SET)
    raw = os.read(fd, 4097)
    try:
        record = json.loads(raw)
        require(isinstance(record, dict) and set(record) == {'schema', 'source', 'uid', 'dev', 'ino', 'nonce'}
                and record['schema'] == 'chezmoi-sync-lock-init-v1'
                and record['source'] == str(root) and record['uid'] == info.st_uid
                and record['dev'] == info.st_dev and record['ino'] == info.st_ino
                and isinstance(record['nonce'], str) and re.fullmatch(r'[0-9a-f]{32}', record['nonce'])
                and raw == (json.dumps(record, sort_keys=True) + '\n').encode(),
                'Unknown fresh-lock initialization record')
    except (ValueError, UnicodeError) as error:
        raise ValueError('Unknown or incomplete fresh-lock initialization; retain and inspect') from error
    require(os.path.samestat(info, os.fstat(fd)), 'Fresh-lock initialization inode changed')
    return info


def open_sync_lock(tx, *, allow_new=True):
    """Publish a self-bound, exclusive initial lock; retain partial evidence."""
    intent = lock_intent_path(tx.root)
    if os.path.lexists(tx.lock):
        fd = os.open(tx.lock, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
    else:
        fd = None
        if allow_new:
            try:
                fd = os.open(intent, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            except FileExistsError:
                pass
        if fd is None:
            fd = os.open(intent, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
        else:
            try:
                os.fchmod(fd, 0o600)
                info = os.fstat(fd)
                record = {'schema': 'chezmoi-sync-lock-init-v1', 'source': str(tx.root),
                          'uid': os.geteuid(), 'dev': info.st_dev, 'ino': info.st_ino,
                          'nonce': os.urandom(16).hex()}
                with os.fdopen(os.dup(fd), 'wb') as stream:
                    stream.write((json.dumps(record, sort_keys=True) + '\n').encode())
                    stream.flush()
                    os.fsync(stream.fileno())
            except BaseException:
                os.close(fd)
                raise
        try:
            if not allow_new:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            info = lock_token(fd, tx.root)
            require(info.st_nlink in (1, 2)
                    and os.path.samestat(info, os.stat(intent, follow_symlinks=False)),
                    'Unknown fresh-lock intent; retain and inspect')
            # A competing initializer may have written the full record but
            # not yet reached its own fsync.
            os.fsync(fd)
            if info.st_nlink == 2:
                require(os.path.samestat(info, os.stat(tx.lock, follow_symlinks=False)),
                        'Unknown fresh-lock hardlink; retain and inspect')
            else:
                try:
                    os.link(intent, tx.lock, follow_symlinks=False)
                except FileExistsError:
                    require(os.path.samestat(info, os.stat(tx.lock, follow_symlinks=False)),
                            'Unrelated source lock exists; retain and inspect')
        except BaseException:
            os.close(fd)
            raise
    return fd


def check_sync_lock(tx, fd):
    """Classify lock topology only with a freshly read journal under flock."""
    info = os.fstat(fd)
    require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
            and stat.S_IMODE(info.st_mode) == 0o600 and info.st_nlink in (1, 2)
            and os.path.samestat(info, os.stat(tx.lock, follow_symlinks=False)),
            f'Invalid or replaced source sync lock; retain and inspect: {tx.lock}')
    if info.st_size:
        lock_token(fd, tx.root)
    if info.st_nlink == 2:
        require(info.st_size and os.path.samestat(
            info, os.stat(lock_intent_path(tx.root), follow_symlinks=False)),
            'Unknown lock hardlink; retain and inspect')
    else:
        require_no_lock_intent(tx.root)
        require(tx.status != 'absent',
                f'Untracked source sync lock; retain and inspect: {tx.lock}')


def finish_sync_lock(tx, fd):
    """After a completed journal, drop only our proved auxiliary link."""
    info = os.fstat(fd)
    if not info.st_size:
        return
    lock_token(fd, tx.root)
    intent = lock_intent_path(tx.root)
    if info.st_nlink == 2:
        require(os.path.samestat(info, os.stat(intent, follow_symlinks=False))
                and os.path.samestat(info, os.stat(tx.lock, follow_symlinks=False)),
                'Fresh-lock links changed; retain and inspect')
        os.unlink(intent)
    info = os.fstat(fd)
    require(info.st_nlink == 1
            and os.path.samestat(info, os.stat(tx.lock, follow_symlinks=False)),
            'Fresh-lock identity changed; retain and inspect')
    os.ftruncate(fd, 0)
    os.fsync(fd)


class Transaction:
    def __init__(self, root):
        self.root = root
        for name in ('state', 'stage', 'backup', 'lock'):
            setattr(self, name, Path(str(root) + '.chezmoi-sync-' + name))
        self.status, self.old = 'absent', {}
        self.version = 'v2'

    def validate(self):
        for name in ('state', 'stage', 'backup', 'lock'):
            path = getattr(self, name)
            require(not path.is_symlink(), f'Transaction {name} path is a symlink: {path}')
            require(not path.exists() or (path.is_file() if name in ('state', 'lock') else path.is_dir()),
                    f'Invalid transaction {name} path: {path}')

    def read(self):
        require_no_foreign_state(self.root)
        if not self.state.exists():
            return
        self.parse_journal(self.state.read_bytes())

    def parse_journal(self, raw):
        fields = raw.split(b'\0')
        require(fields[0] == b'chezmoi-sync-state-v2',
                f'Unsupported source journal format: {self.state}. Only v2 is accepted; '
                f'preserve and review the existing source {str(self.root)!r}, '
                f'journal {str(self.state)!r}, lock {str(self.lock)!r}, '
                f'stage {str(self.stage)!r} and backup {str(self.backup)!r}. '
                'No adoption or upgrade is performed. Do not delete transaction paths '
                'or retry with an older engine.')
        require(len(fields) >= 3 and fields.pop() == b'',
                f'Invalid transaction state file: {self.state}')
        status = os.fsdecode(fields[1])
        require(status in ('complete', 'finalizing', 'staging', 'staging-new', 'prepared', 'prepared-new'),
                'Invalid transaction state status')
        paths = [os.fsdecode(value) for value in fields[2:]]
        # NUL separates raw filesystem paths and fixed-width evidence
        # fields; an empty path separates old and proposed records.
        sections = [{}]
        index = 0
        while index < len(paths):
            if paths[index] == '':
                require(status not in ('complete', 'finalizing') and len(sections) == 1,
                        'Invalid transaction state separator')
                sections.append({})
                index += 1
                continue
            require(index + 4 <= len(paths), 'Incomplete transaction evidence')
            path, kind, mode, digest = paths[index:index + 4]
            relative(path, 'state')
            require(path not in sections[-1], 'Duplicate state path')
            require(kind in ('f', 'd') and re.fullmatch(r'(0|[1-7][0-7]{0,3})', mode) and
                    int(mode, 8) <= 0o7777 and
                    (re.fullmatch(r'[0-9a-f]{64}', digest) if kind == 'f' else digest == '-'),
                    'Invalid transaction evidence')
            sections[-1][path] = (kind, mode, digest)
            index += 4
        require(len(sections) == (1 if status in ('complete', 'finalizing') else 2),
                'Invalid transaction state separator')
        require(status not in ('staging-new', 'prepared-new') or not sections[0],
                'Invalid new transaction state')
        self.status, self.old = status, sections[0]

    def write(self, status, old, new=None):
        fd, name = tempfile.mkstemp(prefix=self.state.name + '.tmp.', dir=self.state.parent)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(encode_v2(status, old, new))
                stream.flush()
                os.fsync(stream.fileno())
                os.replace(name, self.state)
                return stat_signature(os.fstat(stream.fileno()))
        finally:
            if os.path.exists(name):
                os.unlink(name)

    def classify_recovery(self):
        require_no_foreign_state(self.root)
        root, stage, backup = self.root.exists(), self.stage.exists(), self.backup.exists()
        # Recorded evidence does not authenticate a transaction tree. A stage,
        # backup or promoted root may contain intervening edits or unowned data.
        # Refuse ambiguous recovery before changing any tree or the journal.
        ambiguous = (self.status in ('prepared', 'prepared-new') or
                     (self.status in ('staging', 'staging-new') and stage) or
                     (self.status == 'finalizing' and backup))
        require(not ambiguous,
                f'Interrupted {self.version} source transaction needs inspection; no recovery changes made. '
                f'Status: {self.status!r}; source: {str(self.root)!r}; '
                f'journal: {str(self.state)!r}; stage: {str(self.stage)!r}; '
                f'backup: {str(self.backup)!r}. Stop other writers, preserve copies of all '
                'existing paths, and compare the trees and journal before deciding how to '
                'recover. Do not remove transaction paths or retry with an older engine.')
        if self.status == 'absent':
            require(not stage and not backup, 'Untracked transaction lifecycle paths exist')
        elif self.status == 'complete':
            require(root and not stage and not backup, 'Unknown transaction recovery topology')
        elif self.status == 'finalizing':
            require(root and not stage, 'Unknown transaction recovery topology')
        elif self.status in ('staging', 'staging-new'):
            require(not backup and (self.status == 'staging-new' or root),
                     'Unknown transaction recovery topology')
        return self.status

    def recovery_needs_lock(self):
        """Refuse ambiguous or missing evidence before publishing any lock."""
        status = self.classify_recovery()
        lock_evidence = os.path.lexists(self.lock) or os.path.lexists(lock_intent_path(self.root))
        require(lock_evidence or status == 'absent',
                'Source transaction lock and intent are missing; retain and inspect')
        return lock_evidence

    def recover(self):
        status = self.classify_recovery()
        if status in ('finalizing', 'staging'):
            self.write('complete', self.old)
            self.status = 'complete'
        elif status == 'staging-new':
            self.state.unlink()
            self.status, self.old = 'absent', {}

    def parent(self, path):
        rel = str(path.relative_to(self.stage))
        destination(self.stage, rel)
        current = self.stage
        self.parent_modes.setdefault(current, stat.S_IMODE(current.stat().st_mode))
        writable(current)
        for part in path.relative_to(self.stage).parts[:-1]:
            current /= part
            if current.exists():
                self.parent_modes.setdefault(current, stat.S_IMODE(current.stat().st_mode))
            current.mkdir(exist_ok=True)
            writable(current)

    def remove(self, path, stale=False):
        destination(self.stage, str(path.relative_to(self.stage)))
        try:
            mode = path.lstat().st_mode
        except FileNotFoundError:
            return
        self.parent(path)
        if stat.S_ISDIR(mode):
            try:
                path.rmdir()
            except OSError as error:
                if not stale or error.errno not in (errno.ENOTEMPTY, errno.EEXIST):
                    raise
        else:
            path.unlink()

    def sync(self, entries):
        self.staging_started = False
        try:
            return self._sync(entries)
        except (ValueError, OSError, shutil.Error) as error:
            if self.staging_started or os.path.lexists(self.stage) or os.path.lexists(self.backup):
                raise ValueError(f'{error}. Retain source {str(self.root)!r}, journal {str(self.state)!r}, '
                                 f'stage {str(self.stage)!r} and backup {str(self.backup)!r}; '
                                 'inspect before any retry or cleanup.') from error
            raise

    def _sync(self, entries):
        self.parent_modes = {}
        owned = set(self.old)
        shared_dirs = set()
        # These two source directory names both denote ~/.config in chezmoi.
        # Do not adopt or move the existing alias; a general attribute decoder
        # would need to match chezmoi's complete, version-specific semantics.
        config_alias = self.root / 'private_dot_config'
        if any(rel == 'dot_config' or rel.startswith('dot_config/') for rel in entries):
            try:
                alias_mode = config_alias.lstat().st_mode
            except FileNotFoundError:
                pass
            else:
                require(not stat.S_ISDIR(alias_mode),
                        f'Source directory alias conflicts with managed dot_config: {config_alias}')
        # A manifest declares desired source entries, not ownership of an
        # existing user's source file. Refuse exact-path takeover before staging.
        for rel, (_, entry_kind) in entries.items():
            path = self.root / rel
            if rel not in owned and (path.exists() or path.is_symlink()):
                require(entry_kind == 'directory' and not path.is_symlink() and path.is_dir(),
                         f'Unowned source path conflicts with manifest: {path}')
                shared_dirs.add(rel)
        # copytree duplicates regular files and would break even unowned links.
        # Refuse before writing a staging journal or making the copy.
        original = source_tree(self.root)
        # Checkout ACLs govern access to repository inputs, not the managed
        # source. Reject other metadata before staging; never copy these ACLs.
        for source, entry_kind in entries.values():
            require_checkout_attrs(source, entry_kind, source)
        for rel in self.old:
            path = destination(self.root, rel)
            try:
                current = evidence(path)
            except FileNotFoundError:
                raise ValueError(f'Owned source path is missing: {path!r}; preserve and inspect the journal.') from None
            require(current == self.old[rel],
                    'Owned source differs from recorded evidence: '
                    f'{path!r}; preserve and inspect it before reconciliation.')
            require(not (current[0] == 'd' and rel in entries and entries[rel][1] != 'directory'),
                     f'Owned source directory cannot be replaced by a file: {path!r}; '
                     'preserve and inspect the directory and its contents before reconciliation.')
        root_mode = stat.S_IMODE(self.root.stat().st_mode) if self.root.exists() else None
        # Record ownership before creating staging; an unrelated pre-existing
        # stage without this journal must never be removed during recovery.
        self.write('staging-new' if self.status == 'absent' else 'staging', self.old, {})
        self.staging_started = True
        if original is not None:
            shutil.copytree(self.root, self.stage, symlinks=True)
            copied = source_tree(self.stage, require_restorable_groups=False)
            restore_stage_ownership(self.stage, original, copied)
            verify_retained_source(original, source_tree(self.stage), set(), {})
        else:
            self.stage.mkdir()
        # Staging preserves unowned data, including symlinks; only journal-owned
        # stale entries are pruned. Exclusions stop new ownership; they never
        # authorize removing an unjournaled runtime/user file.
        modes = {}
        for index, (rel, (source, entry_kind)) in enumerate(entries.items()):
            path = self.stage / rel
            self.parent(path)
            if entry_kind == 'directory':
                if path.is_symlink() or (path.exists() and not path.is_dir()):
                    self.remove(path)
                shared = rel in shared_dirs
                path.mkdir(exist_ok=True)
                if shared:
                    self.parent_modes.setdefault(path, stat.S_IMODE(path.stat().st_mode))
                writable(path)
                if not shared:
                    modes[path] = stat.S_IMODE(source.stat().st_mode)
            else:
                self.remove(path)
                if entry_kind == 'symlink':
                    path.write_bytes(os.fsencode(os.readlink(source)))
                    path.chmod(0o644)
                else:
                    copy_checkout_file(source, path)
            if index == 0:
                failpoint('copy:1')
        stale = [rel for rel in self.old if rel not in entries]
        for index, rel in enumerate(sorted(stale, key=lambda p: p.count('/'), reverse=True)):
            self.remove(self.stage / rel, stale=True)
            if index == 0:
                failpoint('stale-cleanup:1')
        for path, mode in reversed(list(self.parent_modes.items())):
            if path.is_dir() and not path.is_symlink():
                path.chmod(mode)
        for path, mode in reversed(list(modes.items())):
            path.chmod(mode)
        if root_mode is not None:
            self.stage.chmod(root_mode)
        staged = source_tree(self.stage)
        require(staged is not None, 'Staged source disappeared')
        if original is not None:
            require(source_tree(self.root) == original,
                    'Original source changed during staging; retain and inspect both trees')
            verify_retained_source(original, staged, owned, entries, check_mtime=False)
            restore_retained_directory_mtimes(self.stage, original, staged, owned, entries)
            staged = source_tree(self.stage)
            verify_retained_source(original, staged, owned, entries)
        managed_entries = [rel for rel in entries if rel not in shared_dirs]
        new = {rel: evidence(self.stage / rel) for rel in managed_entries}
        self.write('prepared-new' if self.status == 'absent' else 'prepared', self.old, new)
        failpoint('promote:after-prepare')
        if self.root.exists():
            self.root.rename(self.backup)
            failpoint('promote:after-park')
        self.stage.rename(self.root)
        failpoint('promote:after-root')
        self.write('finalizing', new)
        failpoint('finalize:before-backup-delete')
        if self.backup.exists():
            remove_tree(self.backup)
        journal = self.write('complete', new)
        return staged, journal


def check_complete_topology(tx, lock):
    require_no_foreign_state(tx.root)
    tx.validate()
    require_no_lock_intent(tx.root)
    require(not os.path.lexists(tx.stage) and not os.path.lexists(tx.backup),
            'Source transaction is not complete; retain and inspect before apply')
    require(stat_signature(tx.lock.lstat()) == lock, 'Source sync lock changed')


def completed_generation(tx, lock, desktop_stack, zoom_external, *, published=None):
    """Fingerprint a completed source while the caller holds the source lock.

    This is evidence for the split-lock handoff, not target authorization or
    protection against writers that disregard the source lock during apply.
    """
    check_complete_topology(tx, lock)
    fd = os.open(tx.state, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_NOATIME)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(fd)
        journal = stat_signature(info)
        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_nlink == 1
                and journal == stat_signature(tx.state.lstat()),
                'Invalid or replaced source journal')
        raw = stream.read()
        tx.parse_journal(raw)
        require(tx.status == 'complete', 'Source transaction is not complete; retain and inspect before apply')
        tree = source_tree(tx.root)
        require(tree is not None, 'Completed source is missing; retain and inspect')
        if published is not None:
            staged_tree, written_journal = published
            # Renaming stage to source changes only the root inode's ctime.
            root = staged_tree[()]
            staged_tree = {**staged_tree, (): {
                **root, 'identity': (*root['identity'][:-1], tree[()]['identity'][-1])}}
            require(tree == staged_tree and journal == written_journal,
                    'Source or journal changed after publication; no apply generation emitted')
        require(journal == stat_signature(os.fstat(fd)) == stat_signature(tx.state.lstat()),
                'Source journal changed during observation')
    check_complete_topology(tx, lock)

    # Cover retained personal entries and all directory identities, not just
    # owned leaves in the journal. Reading files may change atime, not evidence.
    records = [(parts, item['identity'],
                item['content'].hex() if isinstance(item['content'], bytes) else item['content'])
               for parts, item in sorted(tree.items())]
    payload = json.dumps(['chezmoi-apply-generation-v1', str(tx.root), desktop_stack, zoom_external,
                          lock, journal, hashlib.sha256(raw).hexdigest(), records], ensure_ascii=True)
    return 'v1:' + hashlib.sha256(payload.encode('ascii')).hexdigest()


def admit_recovery(repo, args):
    require_literal_host(args.host)
    uid = os.geteuid()
    require(uid != 0 and args.user != 'root', 'Source recovery requires the selected non-root account')
    try:
        account = pwd.getpwuid(uid)
    except KeyError as error:
        raise ValueError('Source recovery requires a known effective account') from error
    require((account.pw_uid, account.pw_name, account.pw_dir) == (uid, args.user, args.home),
            'Recovery user/home does not match the effective account')

    inventory = repo / INVENTORY
    data = frozen_selection(repo, args.host)
    requested = [args.user, args.home, args.source_dir]
    if data is None:
        # A standalone recovery cannot inherit a normal sync's selection override.
        require(inventory.is_file() and not inventory.is_symlink(), 'Missing or unsafe recovery inventory')
        data = recovery_inventory(inventory, args.host, config=repo / 'infra/ansible/ansible.cfg')
        target = recovery_tuple(repo, data, args.user)
        require(len(target) == 5 and target[0] in ('local-profile', 'container')
                and target[1:] == ['local', *requested],
                'Recovery user/home/source does not match the local inventory tuple')
        selection_from_data(data, args.host)
    else:
        # Only the isolated SSH recovery bundle carries a resolved recovery tuple.
        require(not os.path.lexists(inventory), 'Recovery checkout must not have a frozen host selection')
        require(data.get('recovery_target') == ['remote-host', 'ssh', *requested],
                'Recovery user/home/source does not match the frozen SSH inventory tuple')
        selection_from_data(data, args.host, frozen=True)

    result = subprocess.run([sys.executable, str(repo / 'scripts/lib/target-tuple.py'),
                             'check-paths', args.home, args.source_dir], capture_output=True, text=True)
    require(result.returncode == 0, f'Unsafe recovery target paths: {result.stderr.strip()}')


def main():
    parser = argparse.ArgumentParser(description='Sync manifest-declared dotfiles into chezmoi source.')
    parser.add_argument('--host', required=True)
    parser.add_argument('--user', help='Explicit inventory user for source recovery')
    parser.add_argument('--home', help='Explicit inventory home for source recovery')
    parser.add_argument('--profile')
    parser.add_argument('--source-dir')
    parser.add_argument('--recover-only', action='store_true')
    parser.add_argument('--print-apply-generation', action='store_true',
                        help='Emit only the completed apply generation on stdout; progress goes to stderr')
    args = parser.parse_args()
    if not args.host:
        parser.error('--host is required')
    if args.recover_only and args.host == 'poco-x3-pro':
        parser.error('--recover-only does not support the isolated mobile host')
    if args.recover_only and (args.profile is not None or not (args.user and args.home and args.source_dir)):
        parser.error('--recover-only requires explicit --user, --home and --source-dir, and no profile')
    if not args.recover_only and (args.user is not None or args.home is not None):
        parser.error('--user and --home are only for --recover-only')
    if args.print_apply_generation and (args.recover_only or args.profile is not None or args.source_dir is None):
        parser.error('--print-apply-generation requires normal fleet sync and an explicit --source-dir')
    if args.source_dir is None:
        args.source_dir = os.path.expanduser('~/.local/share/chezmoi')
    repo = Path(__file__).resolve().parents[3]
    manifests = repo / 'infra/chezmoi/manifests'
    if args.recover_only:
        admit_recovery(repo, args)
    elif args.profile is not None:
        if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]*', args.profile):
            parser.error(f'Invalid profile name: {args.profile}')
        if args.profile != 'mobile' or args.host != 'poco-x3-pro':
            parser.error('Only --host poco-x3-pro --profile mobile is supported')
        if args.source_dir == os.path.expanduser('~/.local/share/chezmoi'):
            args.source_dir = os.path.expanduser('~/.local/share/dragonarchy/poco-x3-pro/omalauncher/chezmoi')
        manifests /= 'mobile'
        paths = [manifests / (name + '.manifest') for name in ('common', 'mobile')]
    else:
        paths, selection = select_manifests(repo, args.host, check_paths=False)
    if not args.recover_only:
        require(paths, f'No manifests found in {manifests}')
    progress = sys.stderr if args.print_apply_generation else sys.stdout

    def check_manifests():
        if args.profile is not None:
            require(manifests.is_dir(), f'Mobile manifest directory not found: {manifests}')
            for path in paths:
                require(path.is_file(), f'Required mobile manifest missing: {path.stem}')
        else:
            validate_manifests(paths)

    root = source_root(args.source_dir)
    if args.recover_only and not root.parent.exists():
        print('==> No source transaction directory exists; nothing to recover.')
        return
    transaction = Transaction(root)
    require_no_foreign_state(root)
    transaction.validate()
    # Reject unsupported/malformed input before creating or opening a lock,
    # including recovery-only calls and sources with an existing lock.
    # Re-read under the lock below; this preflight is not writer authentication.
    transaction.read()
    if not args.recover_only and transaction.status == 'absent':
        # Fresh invalid inputs must fail even when the source parent exists.
        check_manifests()
        plan(repo, paths, args.host, root)
    if args.recover_only and not transaction.recovery_needs_lock():
        print('==> No source transaction exists; nothing to recover.')
        return
    if not args.recover_only and not transaction.lock.exists():
        # With no lock yet, avoid creating one for a source that is already
        # known to be uncopyable. Only inspect states whose recovery is a
        # non-mutating topology check; interrupted transactions recover first
        # under the lock below. Repeat the scan under the lock in sync().
        if transaction.status in ('absent', 'complete'):
            transaction.recover()
            reject_hardlinks(root)
    if not args.recover_only:
        root.parent.mkdir(parents=True, exist_ok=True)
    source_root(args.source_dir)
    fd = open_sync_lock(transaction, allow_new=not args.recover_only)
    with os.fdopen(fd, 'r+b') as lock:
        # Apply holds this same lock while running chezmoi and post-apply
        # helpers. Refuse recursive or concurrent sync rather than deadlock.
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        transaction = Transaction(root)
        require_no_foreign_state(root)
        transaction.validate()
        transaction.read()
        check_sync_lock(transaction, lock.fileno())
        foreign_state_barrier(root, lock.fileno())
        if args.recover_only:
            transaction.classify_recovery()
        transaction.recover()
        if transaction.status == 'complete':
            finish_sync_lock(transaction, lock.fileno())
        if args.recover_only:
            print('==> Source transaction recovery complete; no desired state applied.')
            return
        # The desired payload may have become invalid while a prior source was
        # parked. Restore an authorized transaction before validating the plan.
        check_manifests()
        entries, _ = plan(repo, paths, args.host, root)
        print(f'==> chezmoi-sync: host={args.host} source={root}', file=progress, flush=True)
        published = transaction.sync(entries)
        transaction.read()
        require(transaction.status == 'complete', 'Source journal did not complete; retain and inspect')
        finish_sync_lock(transaction, lock.fileno())
        if args.print_apply_generation:
            generation = completed_generation(transaction, stat_signature(os.fstat(lock.fileno())),
                                              selection['host_desktop_stack'], selection['host_zoom_external'],
                                              published=published)
            foreign_state_barrier(root, lock.fileno())
            print(generation, flush=True)
    print('==> Source sync complete; no home targets applied.', file=progress)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError) as error:
        print(f'Error: {error}', file=sys.stderr)
        sys.exit(1)
