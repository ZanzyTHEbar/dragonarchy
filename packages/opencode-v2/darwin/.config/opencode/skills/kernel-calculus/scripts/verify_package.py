#!/usr/bin/env python3
"""Standard-library sanity checker for the KΛ skill package (not agent validation)."""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parent.parent
skill = root / 'SKILL.md'
text = skill.read_text(encoding='utf-8')
assert text.startswith('---\n'), 'Missing YAML frontmatter'
parts = text.split('---\n', 2)
assert len(parts) == 3, 'Malformed frontmatter'
header, body = parts[1], parts[2]
assert re.search(r'^name:\s*kernel-calculus\s*$', header, re.M), 'Wrong skill ID'
assert re.search(r'^description:\s*\S+', header, re.M), 'Missing description'
assert 'opencode/autoinvoke: true' in header, 'Autoload default changed unexpectedly'
assert len(body) < 16000, 'Main skill has grown too large; keep supporting guidance in references'
paths = re.findall(r'`((?:references|examples|evals)/[a-z0-9-]+\.md)`', body)
assert len(set(paths)) >= 6, 'Insufficient linked supporting documents'
for p in sorted(set(paths)):
    target = root / p
    assert target.is_file(), f'Missing referenced document: {p}'
for must in ('bytes/op', 'allocs/op', 'keep-as-is', 'domain', 'cancellation', 'stop'):
    assert must.lower() in text.lower(), f'Missing core guidance: {must}'
assert (root / 'CHANGELOG.md').is_file()
assert (root / 'evals/acceptance-cases.md').read_text().count('| K') >= 16
print(f'PASS: {root.name}, {len(set(paths))} references, opt-in metadata, edge-case/evaluation coverage')
