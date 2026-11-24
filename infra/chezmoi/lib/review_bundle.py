"""Integrity evidence for an explicit, operator-retained reviewed bundle."""

import hashlib
import json
import os
from pathlib import Path
import stat

from cutover_plan import identity, read_regular, unique_json
from host_selection import manifest_paths, validate_manifests
from sync_manifest import allowed_source, bundle_paths, capture_bundle_inventory, plan, relative, require


NAME = 'infra/chezmoi/review-bundle.json'
SCHEMA = 'dragonarchy-reviewed-bundle-v2'


def evidence(repo, host, selection, root):
    manifests = manifest_paths(repo, selection)
    validate_manifests(manifests)
    entries, _ = plan(repo, manifests, host, root)
    payload = []
    for rel, (path, kind) in sorted(entries.items(), key=lambda item: os.fsencode(item[0])):
        before = path.lstat()
        require(not os.listxattr(path, follow_symlinks=False),
                'Reviewed payload ACLs/xattrs require separate preservation')
        item = {'source': rel, 'payload': str(path.relative_to(repo)), 'kind': kind,
                'mode': stat.S_IMODE(before.st_mode)}
        if kind == 'regular':
            item['sha256'] = hashlib.sha256(read_regular(path)).hexdigest()
        elif kind == 'symlink':
            item['link'] = os.readlink(path)
        require(identity(before) == identity(path.lstat()), 'Reviewed bundle payload changed during inspection')
        payload.append(item)
    return {'schema': SCHEMA, 'host': host, 'selection': selection,
            'manifests': [{'path': str(path.relative_to(repo)),
                           'sha256': hashlib.sha256(read_regular(path)).hexdigest()}
                          for path in manifests],
            'payload': payload, 'identity_authenticated': False, 'adoption_authorized': False}


def verify_bundle(repo, host, selection, root, inventory_sha256):
    receipt = unique_json(read_regular(repo / NAME))
    require(isinstance(receipt, dict) and isinstance(receipt.get('payload'), list),
            'Invalid reviewed bundle receipt')
    recorded = {}
    for index, item in enumerate(receipt['payload']):
        require(isinstance(item, dict) and isinstance(item.get('payload'), str)
                and item.get('kind') in ('regular', 'directory', 'symlink'),
                'Invalid reviewed bundle payload')
        path = item['payload']
        relative(path, 'reviewed payload')
        require(allowed_source(path, host), 'Reviewed payload is outside allowed roots')
        recorded[index] = (repo / path, item['kind'])
    manifests = manifest_paths(repo, selection)
    transport = capture_bundle_inventory(
        repo, bundle_paths(repo, manifests, recorded, True), allow_receipt=True)
    require(json.dumps(receipt.get('transport'), sort_keys=True) == json.dumps(transport, sort_keys=True),
            'Reviewed bundle transport changed or is incomplete')
    expected = evidence(repo, host, selection, root)
    expected['inventory_sha256'] = inventory_sha256
    expected['transport'] = transport
    require(json.dumps(receipt, sort_keys=True) == json.dumps(expected, sort_keys=True),
            'Reviewed bundle transport, manifests or selected payload changed or are incomplete')
