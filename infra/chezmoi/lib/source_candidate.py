"""Build separate offline old-source restoration and fresh desired v2 candidate."""

import argparse
import binascii
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from types import SimpleNamespace

from cutover_plan import inventory_tuple, reviewed_manifests
from source_recovery import (READ, bound, fresh, open_dir, outside, packed, read_file,
                             restore, scan, sha, stable, unpacked, verify, write_file)
from source_render import materialize
from sync_engine import Transaction, encode_v2
from sync_manifest import plan, require


SCHEMA = 'dragonarchy-offline-source-candidate-v1'


def relative_parts(record):
    return tuple(unpacked(part) for part in record['parts'])


def source_evidence(records, entries):
    actual = {relative_parts(item): item for item in records if item['slot'] == 'source'}
    expected_paths = {()}
    for rel in entries:
        parts = tuple(rel.split('/'))
        expected_paths.update(parts[:index] for index in range(1, len(parts) + 1))
    require(set(actual) == expected_paths, 'Unknown or missing candidate source entries')
    owned = {}
    for rel, (_, kind) in entries.items():
        item = actual.get(tuple(rel.split('/')))
        expected = 'directory' if kind == 'directory' else 'regular'
        require(item is not None and item['kind'] == expected,
                f'Candidate source entry missing or changed type: {rel!r}')
        mode = format(stat.S_IMODE(item['metadata']['mode']), 'o')
        owned[rel] = ('d', mode, '-') if expected == 'directory' else ('f', mode, item['sha256'])
    return owned


def disposition_inputs(snapshot, entries):
    planned = {rel: ('directory' if kind == 'directory' else 'regular')
               for rel, (_, kind) in entries.items()}
    for rel in list(planned):
        parts = rel.split('/')
        for index in range(1, len(parts)):
            planned.setdefault('/'.join(parts[:index]), 'directory')
    collisions, unselected = [], []
    for item in snapshot['records']:
        if item['slot'] != 'source' or not item['parts']:
            continue
        rel = '/'.join(relative_parts(item))
        record = {'source_path_base64': packed(rel), 'existing_kind': item['kind'],
                  'historical_ownership': 'unverified'}
        if rel in planned:
            record.update(desired_source_kind=planned[rel], disposition='required')
            collisions.append(record)
        else:
            record['disposition'] = 'retain-from-baseline-review-required'
            unselected.append(record)
    return collisions, unselected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True)
    parser.add_argument('--user', required=True)
    parser.add_argument('--inventory-json', required=True)
    parser.add_argument('--offline-local-inspection', action='store_true')
    parser.add_argument('--snapshot', required=True, help='Verified independent source snapshot')
    parser.add_argument('--destination', required=True, help='Fresh directory under a private parent')
    parser.add_argument('--acknowledge-unmerged', action='store_true', required=True,
                        help='Candidate omits old source data and must not be published or applied')
    args = parser.parse_args()
    for name in ('target', 'connection', 'home', 'source_dir'):
        setattr(args, name, None)
    repo = Path(__file__).resolve().parents[3]
    inventory, identity = inventory_tuple(args, repo)
    snapshot_path = outside(args.snapshot, identity)
    output = outside(args.destination, identity)
    require(not output.is_relative_to(snapshot_path) and not snapshot_path.is_relative_to(output)
            and not output.is_relative_to(repo) and not repo.is_relative_to(output),
            'Candidate, snapshot and repository must not overlap')
    snapshot_fd = open_dir(snapshot_path)
    envelope = None
    try:
        snapshot = verify(snapshot_fd, identity)
        snapshot_hash = sha(read_file(snapshot_fd, 'manifest.json'))
        bound(snapshot_fd, snapshot_path)
        manifests, selection = reviewed_manifests(
            repo, args.host, inventory, output / 'candidate' / 'source',
            identity['inventory_snapshot']['sha256'])

        mask = os.umask(0o077)
        try:
            envelope = fresh(str(output))
            # Reconstruct every snapshot slot separately. This includes opaque
            # state/lock/stage/backup bytes; none are used as v2 authority.
            restore(SimpleNamespace(snapshot=str(snapshot_path), destination=str(output / 'baseline')),
                    identity)
            os.mkdir('candidate', 0o700, dir_fd=envelope)
            candidate = os.open('candidate', READ | os.O_DIRECTORY, dir_fd=envelope)
        finally:
            os.umask(mask)
        try:
            root = output / 'candidate' / 'source'
            entries, _ = plan(repo, manifests, args.host, root)
            materialize(candidate, entries)
            before = scan(candidate, {'source': 'source'})
            owned = source_evidence(before, entries)
            mask = os.umask(0o077)
            try:
                # Exclusive writes into a fresh offline directory, never
                # Transaction.write over an existing/opaque journal.
                write_file(candidate, 'source.chezmoi-sync-lock', b'')
                write_file(candidate, 'source.chezmoi-sync-state', encode_v2('complete', owned))
                os.fsync(candidate)
            finally:
                os.umask(mask)
            tx = Transaction(root)
            tx.validate()
            tx.read()
            require(tx.status == 'complete' and tx.old == owned,
                    'Fresh candidate journal does not match generated entries')
            tx.recover()  # Complete topology check only; no recovery writes.
            require(stable(scan(candidate, {'source': 'source'})) == stable(before),
                    'Candidate source changed during journal creation')
            collisions, unselected = disposition_inputs(snapshot, entries)
            require(verify(snapshot_fd, identity) == snapshot
                    and sha(read_file(snapshot_fd, 'manifest.json')) == snapshot_hash,
                    'Snapshot changed during candidate creation')
            bound(snapshot_fd, snapshot_path)
            bound(candidate, output / 'candidate')
            bound(envelope, output)
            mask = os.umask(0o077)
            try:
                write_file(envelope, 'CANDIDATE.json', (json.dumps({
                    'schema': SCHEMA, 'identity': identity, 'selection': selection,
                    'snapshot_manifest_sha256': snapshot_hash,
                    'baseline': str(output / 'baseline'),
                    'candidate_source': str(root), 'candidate_journal': str(tx.state),
                    'old_journal_semantics': 'opaque-not-decoded',
                    'source_ownership_authorized': False, 'ready_for_publication': False,
                    'target_applied': False, 'live_source_revalidated': False,
                    'repository_snapshot_consistent': False, 'aliases_reviewed': False,
                    'old_source_merged_into_candidate': False,
                    'exact_source_collisions': collisions, 'unselected_source_entries': unselected
                }, sort_keys=True) + '\n').encode())
                os.fsync(envelope)
            finally:
                os.umask(mask)
        finally:
            os.close(candidate)
    finally:
        if envelope is not None:
            os.close(envelope)
        os.close(snapshot_fd)
    print(json.dumps({'status': 'offline-candidate-created', 'ready_for_publication': False,
                      'source_ownership_authorized': False, 'target_applied': False}))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, StopIteration, binascii.Error,
            subprocess.SubprocessError) as error:
        print(f'Refused: {error}. Any created artifacts are retained; no automatic cleanup/retry.',
              file=sys.stderr)
        sys.exit(2)
