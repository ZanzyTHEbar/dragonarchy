"""Build a reviewed, offline merged source without publishing it."""

import argparse
import binascii
import codecs
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

from cutover_plan import GO_SPACE, decoded_path, inventory_tuple, read_regular, reviewed_manifests
from source_candidate import SCHEMA as CANDIDATE_SCHEMA, relative_parts, source_evidence
from source_recovery import (READ, SLOTS, bound, canonical, evidence, fresh, metadata, mount_id, open_dir,
                             outside, packed, read_file, regular, scan, sha, stable,
                             supported, unpacked, verify, write_file)
from sync_engine import Transaction, encode_v2
from sync_manifest import plan, require
from target_exchange import source_lock


SCHEMA = 'dragonarchy-source-merge-decisions-v1'
BLOCKERS = ['live source and cooperative lock not revalidated',
            'target-home conflicts and rendering not reviewed',
            'separate reviewed source and journal transition required',
            'runtime, filesystem race and crash behavior not qualified']
# Historical v1 receipts contain an implementation-readiness claim.
OLD_BLOCKERS = ['live source and cooperative lock not revalidated',
                'target-home conflicts and rendering not reviewed',
                'source and journal publication and rollback not implemented',
                'runtime, filesystem race and crash behavior not qualified']


def selected_entries(repo, host, inventory, root, inventory_sha256):
    manifests, selection = reviewed_manifests(repo, host, inventory, root, inventory_sha256)
    inputs = [{'path': packed(path), 'sha256': sha(read_regular(path))} for path in manifests]
    entries, _ = plan(repo, manifests, host, root)
    return entries, selection, inputs


def desired_evidence(payload, kind):
    before = payload.lstat()
    if kind == 'directory':
        require(stat.S_ISDIR(before.st_mode), 'Desired directory changed type')
        result = ('d', format(stat.S_IMODE(before.st_mode), 'o'), '-')
    elif kind == 'symlink':
        require(stat.S_ISLNK(before.st_mode), 'Desired symlink changed type')
        raw = os.fsencode(os.readlink(payload))
        require(before.st_size > 0 and len(raw) == before.st_size, 'Desired link size unsupported')
        result = ('f', '644', sha(raw))
    else:
        require(kind == 'regular' and stat.S_ISREG(before.st_mode), 'Desired file changed type')
        result = ('f', format(stat.S_IMODE(before.st_mode), 'o'), sha(read_regular(payload)))
    require(evidence(payload.lstat()) == evidence(before), 'Desired payload changed')
    return result


def content_semantics(origin, record, index, parts, objects, candidate_source):
    parent = os.dup(objects) if origin == 'old' else open_relative(candidate_source, parts[:-1])
    try:
        name = str(index) if origin == 'old' else parts[-1]
        fd = os.open(name, READ, dir_fd=parent)
        try:
            before = os.fstat(fd)
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                    and mount_id(fd) == mount_id(parent), 'Invalid source content object')
            if origin == 'desired':
                require(evidence(before) == record['evidence'], 'Candidate content changed')
            decoder = codecs.getincrementaldecoder(sys.getfilesystemencoding())(
                errors=sys.getfilesystemencodeerrors())
            checksum = hashlib.sha256()
            nonspace = False
            contains_nul = False
            while block := os.read(fd, 1024 * 1024):
                checksum.update(block)
                contains_nul |= b'\0' in block
                nonspace |= any(char not in GO_SPACE for char in decoder.decode(block))
            nonspace |= any(char not in GO_SPACE for char in decoder.decode(b'', final=True))
            require(checksum.hexdigest() == record['sha256']
                    and evidence(os.fstat(fd)) == evidence(before)
                    and evidence(os.stat(name, dir_fd=parent, follow_symlinks=False)) == evidence(before),
                    'Source content changed during semantic inspection')
            return nonspace, contains_nul
        finally:
            os.close(fd)
    finally:
        os.close(parent)


def check_aliases(recipes, objects, candidate_source):
    names = {'/'.join(parts): record['kind'] == 'directory'
             for parts, (_, record, _) in recipes.items() if parts}
    targets = {}
    decoded = {}
    for parts, (origin, record, index) in recipes.items():
        if not parts:
            continue
        hidden = next((part for part in parts if part.startswith('.')), None)
        if hidden:
            require(not hidden.startswith('.chezmoi'), f'Source control needs review: {packed("/".join(parts))}')
            continue
        require(record['kind'] != 'symlink',
                f'Visible source symlink semantics need review: {packed("/".join(parts))}')
        rel = '/'.join(parts)
        target, flags = decoded_path(rel, record['kind'] == 'directory', names)
        decoded[parts] = packed(target)
        if record['kind'] == 'regular':
            nonspace, contains_nul = content_semantics(origin, record, index, parts, objects, candidate_source)
            if 'symlink' in flags:
                require(nonspace and not contains_nul, f'Unsupported rendered link: {packed(rel)}')
            else:
                require(nonspace or 'empty' in flags, f'Possible source removal needs review: {packed(rel)}')
        require(target not in targets or targets[target] == rel,
                f'Source aliases need review: {packed(targets.get(target, ""))}, {packed(rel)}')
        targets[target] = rel
    return decoded


def recipes_and_template(snapshot, candidate_records, state_hash, report_hash, snapshot_hash, inputs,
                         entries, objects, candidate_source):
    old = {relative_parts(item): (index, item) for index, item in enumerate(snapshot['records'])
           if item['slot'] == 'source'}
    desired = {relative_parts(item): item for item in candidate_records if item['slot'] == 'source'}
    require(() in old and old[()][1]['kind'] == 'directory', 'Snapshot source root must exist')
    for slot in ('stage', 'backup'):
        root = next(item for item in snapshot['records'] if item['slot'] == slot and not item['parts'])
        require(root['kind'] == 'absent', f'Interrupted source {slot} requires separate recovery')
    recipes = {parts: ('desired', item, None) for parts, item in desired.items()}
    decisions = []
    shared = set()
    for parts, (index, item) in old.items():
        require(item['kind'] in ('directory', 'regular', 'symlink'), 'Unsupported old source entry')
        if item['kind'] != 'directory':
            require(item['evidence']['nlink'] == 1, 'Hardlinked old source entry refused')
        if item['kind'] == 'symlink':
            raw = os.fsencode(unpacked(item['link']))
            require(item['evidence']['size'] > 0 and len(raw) == item['evidence']['size'],
                    'Old symlink text may be truncated')
        if parts in desired:
            chosen = desired[parts]
            if item['kind'] == chosen['kind'] == 'directory':
                if '/'.join(parts) in entries:
                    require(stat.S_IMODE(item['metadata']['mode']) ==
                            stat.S_IMODE(chosen['metadata']['mode']),
                            f'Selected shared directory mode differs: {packed("/".join(parts))}')
                action = 'share-directory'
                recipes[parts] = ('old', item, index)
                shared.add('/'.join(parts))
            elif item['kind'] == chosen['kind'] == 'regular':
                action = 'use-desired'
            else:
                raise ValueError(f'Unsupported source type collision: {packed("/".join(parts))}')
        else:
            action = 'retain-unowned'
            recipes[parts] = ('old', item, index)
        decisions.append({'source_path_base64': packed('/'.join(parts)),
                          'existing_kind': item['kind'], 'existing_metadata': item['metadata'],
                          'existing_sha256': item.get('sha256'), 'existing_link_base64': item.get('link'),
                          'desired_kind': desired[parts]['kind'] if parts in desired else None,
                          'desired_metadata': desired[parts]['metadata'] if parts in desired else None,
                          'desired_sha256': desired[parts].get('sha256') if parts in desired else None,
                          'required_action': action, 'action': None})
    decoded = check_aliases(recipes, objects, candidate_source)
    for item, parts in zip(decisions, old):
        item['decoded_target_base64'] = decoded.get(parts)
    template = {'schema': SCHEMA, 'snapshot_manifest_sha256': snapshot_hash,
                'candidate_state_sha256': state_hash, 'candidate_report_sha256': report_hash,
                'candidate_source_sha256': sha(json.dumps(stable(candidate_records),
                                                           sort_keys=True).encode()),
                'manifest_inputs': inputs, 'decisions': decisions}
    return recipes, shared, template


def validate_choices(actual, template):
    require(isinstance(actual, dict) and set(actual) == set(template), 'Invalid decision document')
    for field in ('schema', 'snapshot_manifest_sha256', 'candidate_state_sha256',
                  'candidate_report_sha256', 'candidate_source_sha256', 'manifest_inputs'):
        require(actual[field] == template[field], f'Decision binding changed: {field}')
    require(isinstance(actual['decisions'], list)
            and len(actual['decisions']) == len(template['decisions']), 'Every old entry needs a decision')
    expected = {item['source_path_base64']: item for item in template['decisions']}
    seen = set()
    for item in actual['decisions']:
        require(isinstance(item, dict) and 'source_path_base64' in item, 'Invalid source decision')
        key = item['source_path_base64']
        require(key in expected and key not in seen, 'Unknown or duplicate source decision')
        baseline = expected[key]
        require(item == {**baseline, 'action': baseline['required_action']},
                f'Explicit required disposition missing: {key}')
        seen.add(key)
    require(seen == set(expected), 'Every old entry needs a decision')


def open_relative(root, parts):
    fd = os.dup(root)
    try:
        for part in parts:
            child = os.open(part, READ | os.O_DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        raise


def build_tree(output, objects, candidate_source, recipes):
    os.mkdir('source', 0o700, dir_fd=output)
    root = os.open('source', READ | os.O_DIRECTORY, dir_fd=output)
    directories = {(): root}
    try:
        for parts in sorted(recipes, key=lambda value: (len(value), tuple(map(os.fsencode, value)))):
            if not parts:
                continue
            origin, record, index = recipes[parts]
            parent = directories[parts[:-1]]
            name = parts[-1]
            meta = record['metadata']
            if record['kind'] == 'directory':
                os.mkdir(name, 0o700, dir_fd=parent)
                directories[parts] = os.open(name, READ | os.O_DIRECTORY, dir_fd=parent)
            elif record['kind'] == 'symlink':
                require(origin == 'old', 'Unexpected desired source symlink')
                os.symlink(unpacked(record['link']), name, dir_fd=parent)
                os.chown(name, meta['uid'], meta['gid'], dir_fd=parent, follow_symlinks=False)
                os.utime(name, ns=(meta['atime_ns'], meta['mtime_ns']), dir_fd=parent, follow_symlinks=False)
                require(metadata(os.stat(name, dir_fd=parent, follow_symlinks=False)) == meta,
                        'Restored symlink metadata mismatch')
            else:
                source_parent = os.dup(objects) if origin == 'old' else open_relative(candidate_source, parts[:-1])
                try:
                    source_name = str(index) if origin == 'old' else name
                    src = os.open(source_name, READ, dir_fd=source_parent)
                    try:
                        before = os.fstat(src)
                        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                                and mount_id(src) == mount_id(source_parent), 'Invalid input file')
                        if origin == 'desired':
                            require(evidence(before) == record['evidence'], 'Candidate entry changed')
                        out = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                      0o600, dir_fd=parent)
                        with os.fdopen(out, 'wb') as stream:
                            require(regular(src, stream) == record['sha256'], 'Input bytes changed')
                            stream.flush()
                            os.fchown(stream.fileno(), meta['uid'], meta['gid'])
                            os.fchmod(stream.fileno(), stat.S_IMODE(meta['mode']))
                            os.utime(stream.fileno(), ns=(meta['atime_ns'], meta['mtime_ns']))
                            os.fsync(stream.fileno())
                        require(evidence(os.fstat(src)) == evidence(before)
                                and evidence(os.stat(source_name, dir_fd=source_parent,
                                                     follow_symlinks=False)) == evidence(before),
                                'Input changed during copying')
                    finally:
                        os.close(src)
                finally:
                    os.close(source_parent)
            os.fsync(parent)
        for parts in sorted(directories, key=len, reverse=True):
            meta = recipes[parts][1]['metadata']
            fd = directories[parts]
            os.fchown(fd, meta['uid'], meta['gid'])
            os.fchmod(fd, stat.S_IMODE(meta['mode']))
            os.utime(fd, ns=(meta['atime_ns'], meta['mtime_ns']))
            os.fsync(fd)
    finally:
        for fd in reversed(list(directories.values())):
            os.close(fd)


def verify_tree(output, recipes, check_atime=False):
    records = scan(output, {'source': 'source'})
    actual = {relative_parts(item): item for item in records}
    require(set(actual) == set(recipes), 'Merged source has unknown or missing entries')
    for parts, (_, expected, _) in recipes.items():
        observed = actual[parts]
        require(observed['kind'] == expected['kind']
                and all(observed['metadata'][field] == expected['metadata'][field]
                        for field in (('mode', 'uid', 'gid', 'mtime_ns', 'atime_ns')
                                      if check_atime else ('mode', 'uid', 'gid', 'mtime_ns'))),
                f'Merged metadata mismatch: {packed("/".join(parts))}')
        for field in ('sha256', 'link'):
            if field in expected:
                require(observed.get(field) == expected[field], f'Merged {field} mismatch: {packed("/".join(parts))}')
    return records


def restore_link_atimes(output, recipes, records):
    # Scanning link text may update link atime. Restore it only after the last
    # scan; compare pinned-parent entry identity before touching a name.
    actual = {relative_parts(item): item for item in records}
    root = os.open('source', READ | os.O_DIRECTORY, dir_fd=output)
    try:
        for parts, (_, record, _) in recipes.items():
            if record['kind'] != 'symlink':
                continue
            parent = open_relative(root, parts[:-1])
            try:
                name = parts[-1]
                require(evidence(os.stat(name, dir_fd=parent, follow_symlinks=False)) ==
                        actual[parts]['evidence'], 'Merged symlink changed before restoring atime')
                meta = record['metadata']
                os.utime(name, ns=(meta['atime_ns'], meta['mtime_ns']),
                         dir_fd=parent, follow_symlinks=False)
                require(metadata(os.stat(name, dir_fd=parent, follow_symlinks=False)) == meta,
                        'Merged symlink metadata mismatch after inspection')
                os.fsync(parent)
            finally:
                os.close(parent)
    finally:
        os.close(root)


def verify_merged(path, identity, recipes, shared, template, decisions, tx):
    """Reconstruct expected output from reviewed inputs; never trust receipt alone."""
    output = open_dir(path)
    try:
        def control(name):
            fd = os.open(name, READ, dir_fd=output)
            try:
                before = os.fstat(fd)
                require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                        and before.st_uid == identity['uid']
                        and stat.S_IMODE(before.st_mode) == 0o600
                        and mount_id(fd) == mount_id(output), 'Unsupported merged control')
                supported(fd)
                data = read_file(output, name)
                require(evidence(os.fstat(fd)) == evidence(before)
                        and evidence(os.stat(name, dir_fd=output, follow_symlinks=False)) == evidence(before),
                        'Merged control changed')
                return data
            finally:
                os.close(fd)

        info = os.fstat(output)
        require(info.st_uid == identity['uid'] and stat.S_IMODE(info.st_mode) == 0o700
                and not os.listxattr(output), 'Merged directory is not private')
        require(set(os.listdir(output)) == {'source', 'source.chezmoi-sync-state',
                                            'source.chezmoi-sync-lock', 'MERGED.json'},
                'Unknown or missing merged artifacts')
        # Unknown entries are encountered before scan can compare the path set.
        # Even an unexpected symlink must not have its atime changed by readlink.
        require(hasattr(os, 'ST_NOATIME') and os.fstatvfs(output).f_flag & os.ST_NOATIME,
                'Merged output requires a noatime mount for read-only verification')
        receipt_raw = control('MERGED.json')
        receipt = json.loads(receipt_raw)
        expected = {
            'schema': SCHEMA, 'identity': identity,
            'snapshot_manifest_sha256': template['snapshot_manifest_sha256'],
            'candidate_state_sha256': template['candidate_state_sha256'],
            'candidate_report_sha256': template['candidate_report_sha256'],
            'candidate_source_sha256': template['candidate_source_sha256'],
            'decisions_sha256': sha(decisions), 'manifest_inputs': template['manifest_inputs'],
            'shared_directories_unowned': sorted(packed(rel) for rel in shared),
            'unselected_entries_unowned': True, 'old_journal_decoded': False,
            'live_source_revalidated': False, 'publication_authorized': False,
            'target_applied': False, 'requires_reviewed_publication_and_recovery': True,
            'unresolved_blockers': BLOCKERS,
        }
        require(receipt == expected or receipt == {**expected, 'unresolved_blockers': OLD_BLOCKERS},
                'Merged receipt does not match reviewed inputs')
        require(control('source.chezmoi-sync-lock') == b'', 'Merged lock changed')
        owned = {rel: attributes for rel, attributes in tx.old.items() if rel not in shared}
        journal = encode_v2('complete', owned)
        require(control('source.chezmoi-sync-state') == journal,
                'Merged journal does not match reviewed selected ownership')
        before = verify_tree(output, recipes, check_atime=True)
        require(stable(verify_tree(output, recipes, check_atime=True)) == stable(before),
                'Merged source changed during verification')
        require(control('source.chezmoi-sync-state') == journal
                and control('source.chezmoi-sync-lock') == b''
                and control('MERGED.json') == receipt_raw
                and set(os.listdir(output)) == {'source', 'source.chezmoi-sync-state',
                                                 'source.chezmoi-sync-lock', 'MERGED.json'},
                'Merged artifacts changed during verification')
        bound(output, path)
        return sha(receipt_raw), sha(journal), sha(json.dumps(stable(before), sort_keys=True).encode())
    finally:
        os.close(output)


def stage_source(path, identity, snapshot, snapshot_hash, recipes, shared, tx,
                 objects, candidate_source, recheck_inputs, verified):
    """Stage a reviewed source beside the live source, without exchanging names."""
    source = Path(identity['source'])
    path = canonical(path)
    require(path.parent == source.parent
            and re.fullmatch(r'\.dragonarchy-source-stage-[a-zA-Z0-9_-]{8,64}', path.name),
            'Stage must be a fresh named direct child of the source parent')
    require(all(item['kind'] != 'symlink' for item in snapshot['records'])
            and all(item['kind'] != 'symlink' for _, item, _ in recipes.values()),
            'Same-filesystem stage does not support source snapshot symlinks')
    roots = {slot: snapshot['roots'][slot] for slot in SLOTS}
    root_records = {item['slot']: item for item in snapshot['records'] if not item['parts']}
    require(root_records['source']['kind'] == 'directory'
            and root_records['state']['kind'] == 'regular'
            and root_records['lock']['kind'] == 'regular'
            and root_records['stage']['kind'] == root_records['backup']['kind'] == 'absent',
            'Stage requires existing source, journal and lock, and absent sync stage/backup')
    with source_lock(identity, target_absence='required') as lock:
        Transaction(source).check_target_cutover()
        return stage_source_locked(path, identity, snapshot, snapshot_hash, recipes, shared, tx,
                                   objects, candidate_source, recheck_inputs, verified, lock)


def stage_source_locked(path, identity, snapshot, snapshot_hash, recipes, shared, tx,
                        objects, candidate_source, recheck_inputs, verified, lock):
    """Build a stage only for a caller that already holds and checks the lock."""
    source = Path(identity['source'])
    path = canonical(path)
    require(path.parent == source.parent
            and re.fullmatch(r'\.dragonarchy-source-stage-[a-zA-Z0-9_-]{8,64}', path.name),
            'Stage must be a fresh named direct child of the source parent')
    require(all(item['kind'] != 'symlink' for item in snapshot['records'])
            and all(item['kind'] != 'symlink' for _, item, _ in recipes.values()),
            'Same-filesystem stage does not support source snapshot symlinks')
    roots = {slot: snapshot['roots'][slot] for slot in SLOTS}
    root_records = {item['slot']: item for item in snapshot['records'] if not item['parts']}
    require(root_records['source']['kind'] == 'directory'
            and root_records['state']['kind'] == 'regular'
            and root_records['lock']['kind'] == 'regular'
            and root_records['stage']['kind'] == root_records['backup']['kind'] == 'absent',
            'Stage requires existing source, journal and lock, and absent sync stage/backup')
    parent = open_dir(source.parent)
    stage = None
    old_source = None
    old_state = None
    try:
        def no_cutover_marker():
            for suffix in ('.chezmoi-sync-cutover', '.chezmoi-sync-source-release'):
                try:
                    os.stat(source.name + suffix, dir_fd=parent, follow_symlinks=False)
                except FileNotFoundError:
                    continue
                raise ValueError('A source cutover or release marker exists; preserve and inspect it')

        info = os.fstat(parent)
        require(info.st_uid == identity['uid'] and not stat.S_IMODE(info.st_mode) & 0o022,
                'Source parent must be owned and not group/world writable')
        supported(parent)
        # A newly introduced unknown symlink may be visited by scan before
        # its changed path set can be refused.
        require(hasattr(os, 'ST_NOATIME') and os.fstatvfs(parent).f_flag & os.ST_NOATIME,
                'Source parent requires a noatime mount for stage revalidation')
        require(stable(scan(parent, roots)) == stable(snapshot['records']),
                'Live source or transaction companions differ from independent snapshot')
        no_cutover_marker()
        old_source = os.open(roots['source'], READ | os.O_DIRECTORY, dir_fd=parent)
        old_state = os.open(roots['state'], READ, dir_fd=parent)
        def check_old_roots():
            for fd, slot in ((old_source, 'source'), (old_state, 'state')):
                expected = root_records[slot]['evidence']
                require(evidence(os.fstat(fd)) == expected
                        and evidence(os.stat(roots[slot], dir_fd=parent,
                                             follow_symlinks=False)) == expected
                        and mount_id(fd) == mount_id(parent),
                        f'Live {slot} identity or mount changed')
            no_cutover_marker()
        check_old_roots()
        lock_evidence = root_records['lock']['evidence']
        require(all(lock[field] == lock_evidence[field] for field in lock),
                'Held source lock differs from snapshot')
        recheck_inputs()
        bound(parent, source.parent)
        mask = os.umask(0o077)
        try:
            os.mkdir(path.name, 0o700, dir_fd=parent)
            stage = os.open(path.name, READ | os.O_DIRECTORY, dir_fd=parent)
            os.fsync(parent)
            print(json.dumps({'status': 'stage-initializing', 'stage': str(path),
                              'instruction': 'Retain all artifacts if interrupted.'}), flush=True)
            stage_info = os.fstat(stage)
            require(stage_info.st_uid == identity['uid'] and stat.S_IMODE(stage_info.st_mode) == 0o700
                    and mount_id(stage) == mount_id(parent), 'Stage directory identity or mount changed')
            supported(stage)
            build_tree(stage, objects, candidate_source, recipes)
            staged = verify_tree(stage, recipes, check_atime=True)
            owned = {rel: attributes for rel, attributes in tx.old.items() if rel not in shared}
            journal = encode_v2('complete', owned)
            write_file(stage, 'source.chezmoi-sync-state', journal)
            require(read_file(stage, 'source.chezmoi-sync-state') == journal,
                    'Staged journal changed')
            require(stable(verify_tree(stage, recipes, check_atime=True)) == stable(staged),
                    'Staged source changed')
            require(stable(scan(parent, roots)) == stable(snapshot['records']),
                    'Live source or companions changed during staging')
            recheck_inputs()
            check_old_roots()
            require(stable(verify_tree(stage, recipes, check_atime=True)) == stable(staged)
                    and read_file(stage, 'source.chezmoi-sync-state') == journal
                    and set(os.listdir(stage)) == {'source', 'source.chezmoi-sync-state'},
                    'Staged artifacts changed or unknown entries appeared')
            bound(parent, source.parent)
            bound(stage, path)
            require(mount_id(stage) == mount_id(parent), 'Stage mount changed')
            state_fd = os.open('source.chezmoi-sync-state', READ, dir_fd=stage)
            try:
                state_info = os.fstat(state_fd)
                require(stat.S_ISREG(state_info.st_mode) and state_info.st_uid == identity['uid']
                        and state_info.st_nlink == 1 and stat.S_IMODE(state_info.st_mode) == 0o600
                        and mount_id(state_fd) == mount_id(stage)
                        and evidence(os.stat('source.chezmoi-sync-state', dir_fd=stage,
                                             follow_symlinks=False)) == evidence(state_info),
                        'Staged journal identity changed')
                supported(state_fd)
            finally:
                os.close(state_fd)
            write_file(stage, 'STAGED.json', (json.dumps({
                'schema': 'dragonarchy-source-stage-v1', 'identity': identity,
                'snapshot_manifest_sha256': snapshot_hash,
                'merged_receipt_sha256': verified[0], 'merged_journal_sha256': verified[1],
                'merged_observation_sha256': verified[2], 'stage_path': str(path),
                'parent': {'dev': info.st_dev, 'ino': info.st_ino, 'uid': info.st_uid,
                           'gid': info.st_gid, 'mode': info.st_mode, 'mount_id': mount_id(parent)},
                'stage': {'dev': stage_info.st_dev, 'ino': stage_info.st_ino,
                          'mount_id': mount_id(stage)},
                'lock': lock, 'live_source': root_records['source']['evidence'],
                'live_journal': root_records['state']['evidence'],
                'staged_source': staged[0]['evidence'], 'staged_journal': evidence(state_info),
                'staged_observation_sha256': sha(json.dumps(stable(staged), sort_keys=True).encode()),
                'staged_journal_sha256': sha(journal), 'authorize_stage_asserted': True,
                'writers_quiescent_asserted': True, 'trusted_uid_stable_mount_asserted': True,
                'publication_authorized': False,
                'target_applied': False, 'source_or_journal_exchanged': False,
            }, sort_keys=True) + '\n').encode())
            os.fsync(stage)
            os.fsync(parent)
        finally:
            os.umask(mask)
    finally:
        if old_state is not None:
            os.close(old_state)
        if old_source is not None:
            os.close(old_source)
        if stage is not None:
            os.close(stage)
        os.close(parent)
    return {'status': 'source-staged-not-published', 'stage': str(path),
            'publication_authorized': False, 'target_applied': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('host', 'user', 'inventory-json', 'snapshot', 'candidate'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--offline-local-inspection', action='store_true')
    parser.add_argument('--inputs-quiescent', action='store_true', required=True,
                        help='Assert snapshot, candidate and repository have no concurrent writers')
    parser.add_argument('--decisions', help='Completed decision JSON; omit to print a template')
    parser.add_argument('--destination', help='Fresh private output; required with --decisions')
    parser.add_argument('--verify-merged', help='Existing offline merged output to verify; never publish')
    parser.add_argument('--stage-at', help='Fresh stage directory beside live source; does not publish')
    parser.add_argument('--authorize-stage', action='store_true')
    parser.add_argument('--writers-quiescent', action='store_true')
    parser.add_argument('--trusted-uid-stable-mount', action='store_true')
    args = parser.parse_args()
    require(not (args.destination and args.verify_merged), 'Choose creation or verification, not both')
    require(not args.stage_at or (args.verify_merged and args.authorize_stage
                                 and args.writers_quiescent and args.trusted_uid_stable_mount),
            'Staging requires --verify-merged and all explicit stage/quiescence/trust assertions')
    require(args.stage_at or not (args.authorize_stage or args.writers_quiescent
                                   or args.trusted_uid_stable_mount),
            'Stage authorization flags require --stage-at')
    require(bool(args.decisions) == bool(args.destination or args.verify_merged),
            'Use --decisions with either --destination or --verify-merged')
    for name in ('target', 'connection', 'home', 'source_dir'):
        setattr(args, name, None)
    repo = Path(__file__).resolve().parents[3]
    inventory, identity = inventory_tuple(args, repo)
    run(args, repo, inventory, identity)


def run(args, repo, inventory, identity, owner_stage=None):
    """Verify reviewed merge inputs; an owner callback may stage under its held lock."""
    snapshot_path = outside(args.snapshot, identity)
    bundle_path = outside(args.candidate, identity)
    require(not snapshot_path.is_relative_to(bundle_path) and not bundle_path.is_relative_to(snapshot_path),
            'Snapshot and candidate overlap')
    output = outside(args.destination, identity) if args.destination else None
    verification = outside(args.verify_merged, identity) if args.verify_merged else None
    if verification:
        for other in (snapshot_path, bundle_path, repo):
            require(not verification.is_relative_to(other) and not other.is_relative_to(verification),
                    'Merged output overlaps an input')
    if output:
        for other in (snapshot_path, bundle_path, repo):
            require(not output.is_relative_to(other) and not other.is_relative_to(output), 'Output overlaps an input')
    snapshot_fd = open_dir(snapshot_path)
    bundle = None
    candidate = None
    objects = None
    destination = None
    try:
        # readlink has no per-call O_NOATIME equivalent. Do not let verification
        # change even object-link atimes in the independent snapshot.
        preview = json.loads(read_file(snapshot_fd, 'manifest.json'))
        links = [index for index, item in enumerate(preview['records']) if item['kind'] == 'symlink']
        if links:
            require(hasattr(os, 'ST_NOATIME')
                    and os.fstatvfs(snapshot_fd).f_flag & os.ST_NOATIME,
                    'Snapshot containing symlinks requires a noatime mount')
            objects = os.open('objects', READ | os.O_DIRECTORY, dir_fd=snapshot_fd)
            require(mount_id(objects) == mount_id(snapshot_fd), 'Mounted snapshot object store refused')
            for index in links:
                linkfd = os.open(str(index), os.O_PATH | os.O_NOFOLLOW, dir_fd=objects)
                try:
                    require(stat.S_ISLNK(os.fstat(linkfd).st_mode)
                            and mount_id(linkfd) == mount_id(snapshot_fd),
                            'Mounted or changed snapshot symlink refused')
                finally:
                    os.close(linkfd)
        snapshot = verify(snapshot_fd, identity)
        snapshot_hash = sha(read_file(snapshot_fd, 'manifest.json'))
        bundle = open_dir(bundle_path)
        bundle_info = os.fstat(bundle)
        require(bundle_info.st_uid == identity['uid'] and stat.S_IMODE(bundle_info.st_mode) == 0o700
                and not os.listxattr(bundle), 'Candidate bundle is not private')
        report_raw = read_file(bundle, 'CANDIDATE.json')
        report = json.loads(report_raw)
        root_path = bundle_path / 'candidate' / 'source'
        require(report['schema'] == CANDIDATE_SCHEMA and report['identity'] == identity
                and report['snapshot_manifest_sha256'] == snapshot_hash
                and report['candidate_source'] == str(root_path)
                and report['candidate_journal'] == str(root_path) + '.chezmoi-sync-state'
                and report['source_ownership_authorized'] is False
                and report['target_applied'] is False
                and report['ready_for_publication'] is False
                and report['old_source_merged_into_candidate'] is False,
                'Candidate does not bind this snapshot and identity')
        candidate = open_dir(bundle_path / 'candidate')
        candidate_info = os.fstat(candidate)
        require(candidate_info.st_uid == identity['uid'] and stat.S_IMODE(candidate_info.st_mode) == 0o700
                and not os.listxattr(candidate)
                and set(os.listdir(candidate)) == {'source', 'source.chezmoi-sync-state', 'source.chezmoi-sync-lock'},
                'Candidate directory or artifacts changed')
        candidate_source = os.open('source', READ | os.O_DIRECTORY, dir_fd=candidate)
        try:
            entries, selection, inputs = selected_entries(
                repo, args.host, inventory, root_path, identity['inventory_snapshot']['sha256'])
            require(report['selection'] == selection, 'Candidate host selection changed')
            state_hash = sha(read_file(candidate, 'source.chezmoi-sync-state'))
            require(read_file(candidate, 'source.chezmoi-sync-lock') == b'', 'Candidate lock changed')
            tx = Transaction(root_path)
            tx.validate()
            tx.read()
            require(tx.status == 'complete', 'Candidate journal is not complete; no recovery attempted')
            tx.recover()
            before = scan(candidate, {'source': 'source'})
            require(tx.status == 'complete' and tx.old == source_evidence(before, entries),
                    'Candidate journal or source changed')
            require(all(tx.old[rel] == desired_evidence(*entry) for rel, entry in entries.items()),
                    'Desired repository payload changed')
            require(sha(read_file(candidate, 'source.chezmoi-sync-state')) == state_hash,
                    'Candidate journal changed')
            if objects is None:
                objects = os.open('objects', READ | os.O_DIRECTORY, dir_fd=snapshot_fd)
            recipes, shared, template = recipes_and_template(
                snapshot, before, state_hash, sha(report_raw), snapshot_hash, inputs,
                entries, objects, candidate_source)
            if not args.decisions:
                print(json.dumps(template, ensure_ascii=True, sort_keys=True))
                return
            decision_raw = read_regular(canonical(args.decisions))
            validate_choices(json.loads(decision_raw), template)
            if verification:
                verified = verify_merged(
                    verification, identity, recipes, shared, template, decision_raw, tx)
                def recheck_inputs():
                    current_inventory, current_identity = inventory_tuple(args, repo)
                    require(current_identity == identity and current_inventory == inventory,
                            'Inventory or selected account changed')
                    require(read_regular(canonical(args.decisions)) == decision_raw,
                            'Source decisions changed during verification')
                    require(verify(snapshot_fd, identity) == snapshot
                            and sha(read_file(snapshot_fd, 'manifest.json')) == snapshot_hash,
                            'Snapshot changed during verification')
                    require(stable(scan(candidate, {'source': 'source'})) == stable(before)
                            and sha(read_file(candidate, 'source.chezmoi-sync-state')) == state_hash
                            and read_file(candidate, 'source.chezmoi-sync-lock') == b''
                            and set(os.listdir(candidate)) == {'source', 'source.chezmoi-sync-state',
                                                                'source.chezmoi-sync-lock'}
                            and sha(read_file(bundle, 'CANDIDATE.json')) == sha(report_raw),
                            'Candidate changed during verification')
                    new_entries, new_selection, new_inputs = selected_entries(
                        repo, args.host, inventory, root_path, identity['inventory_snapshot']['sha256'])
                    require(new_entries == entries and new_selection == selection and new_inputs == inputs
                            and all(tx.old[rel] == desired_evidence(*entry) for rel, entry in entries.items()),
                            'Manifest selection or payload changed during verification')
                    require(verify_merged(verification, identity, recipes, shared, template, decision_raw, tx)
                            == verified, 'Merged output changed during verification')
                    bound(snapshot_fd, snapshot_path)
                    bound(bundle, bundle_path)
                    bound(candidate, bundle_path / 'candidate')
                if args.stage_at:
                    if owner_stage is None:
                        result = stage_source(args.stage_at, identity, snapshot, snapshot_hash, recipes,
                                              shared, tx, objects, candidate_source, recheck_inputs, verified)
                        print(json.dumps(result))
                    else:
                        return owner_stage(snapshot, snapshot_hash, recipes, shared, tx, objects,
                                           candidate_source, recheck_inputs, verified)
                    return
                recheck_inputs()
                print(json.dumps({'status': 'offline-merged-verified',
                                  'merged_receipt_sha256': verified[0],
                                  'merged_journal_sha256': verified[1],
                                  'merged_observation_sha256': verified[2],
                                  'live_source_revalidated': False,
                                  'publication_authorized': False, 'target_applied': False}))
                return
            mask = os.umask(0o077)
            try:
                destination = fresh(str(output))
                build_tree(destination, objects, candidate_source, recipes)
                merged = verify_tree(destination, recipes, check_atime=True)
                merged_by_path = {relative_parts(item): item for item in merged}
                owned = {}
                for rel, attributes in tx.old.items():
                    if rel in shared:
                        continue
                    item = merged_by_path[tuple(rel.split('/'))]
                    actual = (('d', format(stat.S_IMODE(item['metadata']['mode']), 'o'), '-')
                              if item['kind'] == 'directory' else
                              ('f', format(stat.S_IMODE(item['metadata']['mode']), 'o'), item['sha256']))
                    require(actual == attributes, f'Selected source changed: {packed(rel)}')
                    owned[rel] = actual
                write_file(destination, 'source.chezmoi-sync-lock', b'')
                write_file(destination, 'source.chezmoi-sync-state', encode_v2('complete', owned))
                result_tx = Transaction(output / 'source')
                result_tx.validate()
                result_tx.read()
                require(result_tx.status == 'complete' and result_tx.old == owned, 'Merged journal mismatch')
                result_tx.recover()
                require(stable(verify_tree(destination, recipes)) == stable(merged), 'Merged source changed')
                require(verify(snapshot_fd, identity) == snapshot
                        and sha(read_file(snapshot_fd, 'manifest.json')) == snapshot_hash,
                        'Snapshot changed during merge')
                require(stable(scan(candidate, {'source': 'source'})) == stable(before)
                        and sha(read_file(candidate, 'source.chezmoi-sync-state')) == state_hash
                        and read_file(candidate, 'source.chezmoi-sync-lock') == b''
                        and set(os.listdir(candidate)) == {'source', 'source.chezmoi-sync-state',
                                                            'source.chezmoi-sync-lock'}
                        and sha(read_file(bundle, 'CANDIDATE.json')) == sha(report_raw),
                        'Candidate changed during merge')
                require(all(tx.old[rel] == desired_evidence(*entry) for rel, entry in entries.items()),
                        'Desired repository payload changed during merge')
                new_entries, new_selection, new_inputs = selected_entries(
                    repo, args.host, inventory, root_path, identity['inventory_snapshot']['sha256'])
                require(new_entries == entries and new_selection == selection and new_inputs == inputs,
                        'Manifest selection or payload paths changed during merge')
                bound(snapshot_fd, snapshot_path)
                bound(bundle, bundle_path)
                bound(candidate, bundle_path / 'candidate')
                bound(destination, output)
                restore_link_atimes(destination, recipes, merged)
                write_file(destination, 'MERGED.json', (json.dumps({
                    'schema': SCHEMA, 'identity': identity, 'snapshot_manifest_sha256': snapshot_hash,
                    'candidate_state_sha256': state_hash, 'candidate_report_sha256': sha(report_raw),
                    'candidate_source_sha256': template['candidate_source_sha256'],
                    'decisions_sha256': sha(decision_raw), 'manifest_inputs': inputs,
                    'shared_directories_unowned': sorted(packed(rel) for rel in shared),
                    'unselected_entries_unowned': True, 'old_journal_decoded': False,
                    'live_source_revalidated': False, 'publication_authorized': False,
                    'target_applied': False, 'requires_reviewed_publication_and_recovery': True,
                    'unresolved_blockers': BLOCKERS
                }, sort_keys=True) + '\n').encode())
                os.fsync(destination)
            finally:
                os.umask(mask)
            print(json.dumps({'status': 'offline-merged', 'publication_authorized': False,
                              'target_applied': False}))
        finally:
            os.close(candidate_source)
    finally:
        for fd in (destination, objects, candidate, bundle, snapshot_fd):
            if fd is not None:
                os.close(fd)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, StopIteration, binascii.Error,
            subprocess.SubprocessError) as error:
        print(f'Refused: {error}. Any created artifacts are retained; no automatic cleanup/retry.',
              file=sys.stderr)
        sys.exit(2)
