"""Record explicit target dispositions against an offline cutover report.

This is review input only. It does not inspect a home, authorize adoption, or
invoke source sync, recovery, publication or apply.
"""

import argparse
import base64
import binascii
import hashlib
import json
import os
from pathlib import Path
import sys

from cutover_plan import read_regular
from sync_manifest import require


SCHEMA = 'dragonarchy-cutover-decisions-v1'


def byte_path(value):
    require(isinstance(value, str), 'Expected a base64 byte path')
    raw = base64.b64decode(value, validate=True)
    require(base64.b64encode(raw).decode('ascii') == value and b'\0' not in raw,
            'Invalid or noncanonical byte path')
    return raw


def report(path):
    require(os.path.isabs(path), 'Report path must be absolute')
    raw = read_regular(Path(path))
    data = json.loads(raw)
    require(data['schema'] == 'dragonarchy-cutover-plan-v1'
            and data['authorization'] is False and data['apply_supported'] is False,
            'Expected a non-authorizing cutover report')
    home = os.fsencode(data['target']['home'])
    require(home.startswith(b'/') and home != b'/' and os.path.normpath(home) == home,
            'Invalid reported home')
    entries = {}
    for item in data['desired']:
        encoded = item['target_path']['bytes_base64']
        absolute = byte_path(encoded)
        relative = byte_path(item['target_relative']['bytes_base64'])
        require(relative and not relative.startswith(b'/')
                and all(part not in (b'', b'.', b'..') for part in relative.split(b'/'))
                and absolute == home + b'/' + relative, 'Invalid reported target path')
        require(encoded not in entries, 'Target alias/duplicate requires separate resolution')
        require(item['existing']['kind'] in ('absent', 'regular', 'directory', 'symlink',
                                               'special', 'blocked-ancestor'),
                'Invalid target observation')
        entries[encoded] = item
    return hashlib.sha256(raw).hexdigest(), data, entries


def select_decisions(decisions, plan_hash, entries):
    require(isinstance(decisions, dict)
            and set(decisions) == {'schema', 'plan_sha256', 'decisions'}
            and decisions['schema'] == SCHEMA and decisions['plan_sha256'] == plan_hash
            and isinstance(decisions['decisions'], list),
            'Decision file does not bind the exact report bytes')
    selected = {}
    for decision in decisions['decisions']:
        require(isinstance(decision, dict) and set(decision) == {'target_base64', 'action'},
                'Invalid decision record')
        key, action = decision['target_base64'], decision['action']
        byte_path(key)
        require(key in entries and key not in selected, 'Unknown or duplicate target decision')
        kind = entries[key]['existing']['kind']
        allowed = {'preserve'}
        if kind == 'absent':
            allowed.add('create')
        elif kind in ('regular', 'symlink'):
            allowed.add('replace')
        require(action in allowed, 'Choose an explicit supported review disposition for every target')
        selected[key] = action
    require(set(selected) == set(entries), 'Every reported desired target needs an explicit disposition')
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True, help='Absolute path to an offline cutover-plan JSON report')
    parser.add_argument('--decisions', help='Absolute path to the edited decision template')
    args = parser.parse_args()
    plan_hash, plan, entries = report(args.plan)
    if args.decisions is None:
        # Null is deliberately not a default decision, even for matching bytes.
        output = {'schema': SCHEMA, 'plan_sha256': plan_hash,
                  'decisions': [{'target_base64': key, 'action': None} for key in entries]}
    else:
        require(os.path.isabs(args.decisions), 'Decision path must be absolute')
        decisions = json.loads(read_regular(Path(args.decisions)))
        selected = select_decisions(decisions, plan_hash, entries)
        output = {'schema': SCHEMA, 'plan_sha256': plan_hash,
                  'target': plan['target'], 'blockers': plan['blockers'],
                  'decisions': [{'target_base64': key, 'action': selected[key],
                                 'reported_target': entries[key]} for key in entries],
                  'target_choices_complete': True, 'review_complete': False,
                  'freshness_verified': False,
                  'adoption_authorized': False, 'apply_supported': False}
    print(json.dumps(output, ensure_ascii=True, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, binascii.Error) as error:
        print(f'Refused: {error}', file=sys.stderr)
        sys.exit(2)
