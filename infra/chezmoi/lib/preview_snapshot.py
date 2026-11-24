#!/usr/bin/env python3
"""Copy a stable source and its ownership journal for a local preview."""

from contextlib import nullcontext
import fcntl
import os
from pathlib import Path
import shutil
import sys

from sync_engine import (Transaction, check_sync_lock, require_no_lock_intent,
                         restore_stage_ownership, source_tree, target_absence_barrier,
                         verify_retained_source)
from sync_manifest import require, source_root


def snapshot(source, output):
    root = source_root(source)
    target = source_root(output)
    require(not target.exists(), f'Preview source already exists: {target}')
    require(not target.is_relative_to(root) and not root.is_relative_to(target),
            'Preview and original source paths must not overlap')
    transaction = Transaction(root)
    transaction.validate()

    # Never create a lock in the user's home just to preview. If one already
    # exists, coordinate the copy with the same lock as source reconciliation.
    if os.path.lexists(transaction.lock):
        fd = os.open(transaction.lock, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
        lock = os.fdopen(fd, 'r+b')
    else:
        lock = nullcontext()
    with lock as opened:
        if opened is not None:
            fcntl.flock(opened, fcntl.LOCK_EX | fcntl.LOCK_NB)
        else:
            require(not os.path.lexists(transaction.lock), 'Source transaction lock appeared during preview')
            require_no_lock_intent(root)
        transaction.validate()
        transaction.check_target_cutover()
        transaction.read()
        if opened is not None:
            check_sync_lock(transaction, opened.fileno())
            target_absence_barrier(root, opened.fileno())
        require(transaction.status in ('absent', 'complete'),
                'Source transaction requires recovery before preview')
        require(not transaction.stage.exists() and not transaction.backup.exists(),
                'Source transaction has untracked lifecycle paths')
        require(transaction.status != 'complete' or (opened is not None and root.is_dir()),
                'Completed source transaction is missing its lock or source')
        original = source_tree(root)
        if original is not None:
            shutil.copytree(root, target, symlinks=True)
            copied = source_tree(target, require_restorable_groups=False)
            restore_stage_ownership(target, original, copied)
            verify_retained_source(original, source_tree(target), set(), {})
            require(source_tree(root) == original, 'Source changed during preview copy')
        else:
            target.mkdir()
        if transaction.status == 'complete':
            shutil.copyfile(transaction.state, Path(str(target) + '.chezmoi-sync-state'))
        if opened is None:
            transaction.validate()
            transaction.check_cutover()
            transaction.check_target_cutover()
            require_no_lock_intent(root)
            require(not os.path.lexists(transaction.lock) and not transaction.state.exists()
                    and not transaction.stage.exists() and not transaction.backup.exists(),
                    'Source transaction changed during preview')
        else:
            check_sync_lock(transaction, opened.fileno())


if __name__ == '__main__':
    try:
        if len(sys.argv) != 3:
            raise ValueError('Preview snapshot requires source and output paths')
        snapshot(*sys.argv[1:])
    except (ValueError, OSError) as error:
        print(f'Error: {error}', file=sys.stderr)
        sys.exit(1)
