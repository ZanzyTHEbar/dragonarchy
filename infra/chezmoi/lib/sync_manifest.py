"""Validate manifests and plan native chezmoi source entries without mutation."""

import fnmatch
import hashlib
import os
from pathlib import Path
import re
import stat
import struct


def require(condition, message):
    if not condition:
        raise ValueError(message)


def require_checkout_attrs(source, kind, label):
    """Permit normalizable checkout POSIX ACLs, never propagate them."""
    is_fd = isinstance(source, int)
    attrs = os.listxattr(source) if is_fd else os.listxattr(source, follow_symlinks=False)
    allowed = {'system.posix_acl_access'} if kind == 'regular' else (
        {'system.posix_acl_access', 'system.posix_acl_default'} if kind == 'directory' else set())
    require(set(attrs) <= allowed, f'Unsupported checkout ACL/xattrs: {label!r}')
    if 'system.posix_acl_access' in attrs:
        data = (os.getxattr(source, 'system.posix_acl_access') if is_fd else
                os.getxattr(source, 'system.posix_acl_access', follow_symlinks=False))
        require(len(data) >= 4 and (len(data) - 4) % 8 == 0
                and struct.unpack_from('<I', data)[0] == 2,
                f'Unsupported checkout ACL encoding: {label!r}')
        entries = [struct.unpack_from('<HHI', data, offset) for offset in range(4, len(data), 8)]
        group = [perm for tag, perm, _ in entries if tag == 4]
        mask = [perm for tag, perm, _ in entries if tag == 16]
        info = os.fstat(source) if is_fd else os.stat(source, follow_symlinks=False)
        # st_mode's group bits describe the ACL mask, not necessarily the
        # owning group. Dropping such an ACL must not grant that group access.
        require(len(group) == len(mask) == 1 and mask[0] == (info.st_mode >> 3) & 7
                and group[0] & mask[0] == mask[0],
                f'Checkout ACL cannot be stripped without widening group access: {label!r}')


def relative(value, kind):
    require(value and not value.startswith('/') and
            all(part not in ('', '.', '..') for part in value.split('/')) and
            '\0' not in value, f'Invalid manifest {kind} path: {value}')


def directory_chain(path, label, leaf=False):
    current = Path(path.anchor)
    parts = path.parts[1:] if path.is_absolute() else path.parts
    for part in parts if leaf else parts[:-1]:
        current /= part
        require(not current.is_symlink(), f'{label} contains a symlink: {current}')
        require(not current.exists() or current.is_dir(),
                f'{label} is not a directory: {current}')


def source_root(value):
    require(value.startswith('/'), f'--source-dir must be absolute: {value}')
    require(value != '/', '--source-dir cannot be the filesystem root')
    require(all(p not in ('', '.', '..') for p in value[1:].split('/')),
            f'--source-dir must be canonical: {value}')
    path = Path(value)
    directory_chain(path, '--source-dir', leaf=True)
    return path


SCRIPT_PAYLOADS = frozenset({
    'scripts/theme-manager/screenshot',
    'scripts/theme-manager/screenrecord',
    'scripts/theme-manager/font-menu',
    'scripts/theme-manager/cursors/cursor-menu',
    'scripts/hardware/thermal-profile-cycle',
    'scripts/hardware/battery-monitor',
    'scripts/hardware/power-saving-mode',
    'scripts/theme-manager/toggle-idle',
    'scripts/theme-manager/idle-status',
    'scripts/theme-manager/power-menu',
    'scripts/theme-manager/lib/live.py',
    'scripts/theme-manager/lib/wallpaper-utils.sh',
    'scripts/theme-manager/wallpaper-run',
    'scripts/theme-manager/wallpaper-apply',
    'scripts/theme-manager/wayle-theme-apply',
    'scripts/theme-manager/theme-apply',
    'scripts/theme-manager/theme-preview',
    'scripts/theme-manager/theme-preview-revert',
    'scripts/theme-manager/theme-preview-clear',
    'scripts/theme-manager/theme-bg-next',
    'scripts/theme-manager/theme-bg-apply',
    'scripts/theme-manager/theme-bg-undo',
    'scripts/theme-manager/theme-set-background',
    'scripts/theme-manager/theme-list',
    'scripts/theme-manager/theme-gallery-preview',
    'scripts/theme-manager/theme-favorite-toggle',
    'scripts/theme-manager/theme-install',
    'scripts/theme-manager/theme-update',
    'scripts/theme-manager/theme-remove',
    'scripts/theme-manager/generate-kitty-themes',
    'scripts/theme-manager/generate-gtk-themes',
    'scripts/theme-manager/generate-btop-themes',
    'scripts/theme-manager/generate-clipse-themes',
    'scripts/theme-manager/generate-walker-themes',
    'scripts/theme-manager/generate-pleamar-themes',
    'scripts/theme-manager/keybindings-menu',
    'scripts/theme-manager/lib/theme-utils.sh',
    'scripts/walker/walker-clipboard',
    'scripts/walker/restart-walker.sh',
    'scripts/theme-manager/restart-walker-elephant',
    'scripts/utilities/clipboard-menu',
    'scripts/utilities/clipse-wrapper',
    'scripts/utilities/launch-clipse.sh',
    'scripts/utilities/keyboard-layout',
    'scripts/utilities/web-apps',
    'scripts/utilities/moonlight-media',
    'scripts/hardware/disk-usage',
    'scripts/hardware/thermals',
    'scripts/theme-manager/dynamic-monitors',
})

# Remote entrypoint import closure. Keep this explicit: unrelated local Python
# files, including untracked files and symlinks, are never transport inputs.
REMOTE_COMPONENTS = (
    'infra/chezmoi/bin/chezmoi-sync',
    'infra/chezmoi/lib/sync_manifest.py', 'infra/chezmoi/lib/sync_engine.py',
    'infra/chezmoi/lib/host_selection.py', 'infra/chezmoi/lib/guarded_apply.py',
    'infra/chezmoi/lib/target_exchange.py', 'infra/chezmoi/lib/target_recovery.py',
    'infra/chezmoi/lib/cutover_plan.py', 'infra/chezmoi/lib/cutover_review.py',
    'infra/chezmoi/lib/source_recovery.py', 'scripts/lib/target-tuple.py',
)
REVIEW_COMPONENTS = (
    'infra/chezmoi/bin/chezmoi-cutover-plan', 'infra/chezmoi/bin/chezmoi-cutover-review',
    'infra/chezmoi/bin/chezmoi-source-recovery', 'infra/chezmoi/bin/chezmoi-source-render',
    'infra/chezmoi/bin/chezmoi-source-candidate', 'infra/chezmoi/bin/chezmoi-source-merge',
    'infra/chezmoi/bin/chezmoi-source-transition', 'infra/chezmoi/bin/chezmoi-target-recovery',
    'infra/chezmoi/bin/chezmoi-target-exchange',
    'infra/chezmoi/lib/review_bundle.py', 'infra/chezmoi/lib/source_render.py',
    'infra/chezmoi/lib/source_candidate.py', 'infra/chezmoi/lib/source_merge.py',
    'infra/chezmoi/lib/source_transition.py',
)


def bundle_paths(repo, manifests, entries, reviewed):
    paths = {str(path.relative_to(repo)) for path in manifests}
    paths.update(str(path.relative_to(repo)) for path, _ in entries.values())
    paths.update(REMOTE_COMPONENTS)
    if reviewed:
        paths.update(REVIEW_COMPONENTS)
    paths.add('infra/chezmoi/host-selection.json')
    for path in tuple(paths):
        parts = path.split('/')
        paths.update('/'.join(parts[:index]) for index in range(1, len(parts)))
    return paths


def capture_bundle_inventory(repo, expected, *, allow_receipt=False):
    """Inspect exactly the allowlisted names without following bundle links."""
    found = set()
    records = []

    def signature(info):
        return tuple(getattr(info, 'st_' + field) for field in
                     ('dev', 'ino', 'mode', 'uid', 'gid', 'nlink', 'size', 'mtime_ns', 'ctime_ns'))

    def walk(fd, prefix=''):
        with os.scandir(fd) as scan:
            names = sorted((item.name for item in scan), key=os.fsencode)
        for name in names:
            rel = prefix + '/' + name if prefix else name
            if allow_receipt and rel == 'infra/chezmoi/review-bundle.json':
                continue
            require(rel in expected, 'Unknown bundle artifact; retain and inspect')
            before = os.stat(name, dir_fd=fd, follow_symlinks=False)
            item = {'path': rel, 'mode': stat.S_IMODE(before.st_mode)}
            if stat.S_ISLNK(before.st_mode):
                require(not os.listxattr(repo / rel, follow_symlinks=False),
                        'Bundle symlink ACLs/xattrs unsupported')
                item.update(kind='symlink', link=os.readlink(name, dir_fd=fd))
            else:
                require(stat.S_ISDIR(before.st_mode) or stat.S_ISREG(before.st_mode),
                        'Unsupported bundle artifact')
                flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_NOATIME
                if stat.S_ISDIR(before.st_mode):
                    flags |= os.O_DIRECTORY
                child = os.open(name, flags, dir_fd=fd)
                try:
                    require(signature(before) == signature(os.fstat(child)) and not os.listxattr(child),
                            'Bundle artifact metadata changed or is unsupported')
                    if stat.S_ISDIR(before.st_mode):
                        item['kind'] = 'directory'
                    else:
                        require(stat.S_ISREG(before.st_mode), 'Unsupported bundle artifact')
                        checksum = hashlib.sha256()
                        while block := os.read(child, 1024 * 1024):
                            checksum.update(block)
                        item.update(kind='regular', sha256=checksum.hexdigest())
                    found.add(rel)
                    records.append(item)
                    if stat.S_ISDIR(before.st_mode):
                        walk(child, rel)
                    require(signature(before) == signature(os.fstat(child)),
                            'Bundle artifact changed during inspection')
                finally:
                    os.close(child)
                require(signature(before) == signature(os.stat(name, dir_fd=fd, follow_symlinks=False)),
                        'Bundle artifact changed during inspection')
                continue
            require(signature(before) == signature(os.stat(name, dir_fd=fd, follow_symlinks=False)),
                    'Bundle link changed during inspection')
            found.add(rel)
            records.append(item)

    root = os.open(repo, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        walk(root)
    finally:
        os.close(root)
    require(found == expected, 'Missing bundle artifact')
    return records


def allowed_source(source, host):
    dragon_icons = {
        f'assets/dragon/icons/hicolor/{size}x{size}/apps/dragon-control.png'
        for size in (16, 24, 32, 48, 64, 96, 128, 192, 256, 512)
    }
    return (source.startswith(('packages/', f'hosts/{host}/dotfiles/')) or
            source in SCRIPT_PAYLOADS or source in dragon_icons)


def manifest_records(manifest, host):
    # Only literal LF separates records; do not translate or consume CR.
    for number, line in enumerate(manifest.read_bytes().decode('utf-8', 'surrogateescape').split('\n'), 1):
        require('\r' not in line, f'Manifest record contains CR at {manifest}:{number}')
        if not line or line.startswith('#'):
            continue
        fields = line.split('|')
        require(len(fields) == 3, f'Malformed manifest record at {manifest}:{number}')
        mode, source, target = (field.replace('__HOST__', host) for field in fields)
        relative(target, 'destination')
        if mode == 'exclude':
            require(not source, f'Exclude source field must be empty at {manifest}:{number}')
        else:
            require(mode in ('required', 'optional'), f'Unknown manifest mode: {mode}')
            relative(source, 'source')
            require(allowed_source(source, host),
                    f'Manifest source is outside the allowed roots: {source}')
        yield mode, source, target


def destination(root, rel):
    relative(rel, 'destination')
    directory_chain(root, 'Destination path', leaf=True)
    directory_chain(root / rel, 'Destination path')
    return root / rel


def kind(path):
    mode = path.lstat().st_mode
    if stat.S_ISLNK(mode):
        return 'symlink'
    if stat.S_ISDIR(mode):
        return 'directory'
    require(stat.S_ISREG(mode), f'Unsupported file type: {path}')
    return 'regular'


RESERVED = ('dot executable private symlink literal empty readonly create modify '
            'remove exact run once encrypted after before external onchange').split()
ATTRIBUTES = re.compile(r'^(?:(?:private|readonly|empty|executable|symlink)_)+')


def encode(name):
    hidden = name.startswith('.')
    bare = name[1:] if hidden else name
    reserved = bare.endswith('.tmpl') or any(bare.startswith(p + '_') for p in RESERVED)
    result = ('dot_' if hidden else '') + ('literal_' if reserved else '') + bare
    return result + ('.tmpl' if result.endswith('.tmpl') else '')


def direct(name):
    if name.endswith('.tmpl'):
        if name.startswith('dot_') and not name.startswith('dot_literal_'):
            return 'dot_literal_' + name[4:] + '.tmpl'
        if not name.startswith('literal_'):
            return 'literal_' + name + '.tmpl'
    return name


def prefix(path, entry_kind):
    if entry_kind == 'symlink':
        return 'symlink_'
    info = path.stat()
    result = 'private_' if info.st_mode & 0o077 == 0 else ''
    if info.st_mode & 0o222 == 0:
        result += 'readonly_'
    if entry_kind == 'regular':
        if info.st_size == 0:
            result += 'empty_'
        if info.st_mode & 0o111:
            result += 'executable_'
    return result


def normalized(rel):
    return '/'.join(ATTRIBUTES.sub('', part) for part in rel.split('/'))


UNSAFE_NAMES = '''.env* .git .gitmodules .gitattributes .gitkeep .package readme*
.vscode .idea .vs .fleet .project .classpath .settings *.code-workspace
*.sublime-project *.sublime-workspace identity *.pem *.key *.crt *.cer *.der
*.p12 *.pfx *.jks *.keystore *~ *.bak *.backup *.old *.orig *.rej *.swp *.swo
*.log *.log.* clipboard_history.json'''.split()
for _name in '''secret secrets credential credentials password passwd token api_key
api-key apikey access_token access-token auth_token auth-token client_secret
client-secret private_key private-key'''.split():
    UNSAFE_NAMES.extend((_name, _name + '.*'))
for _name in ('id_rsa', 'id_dsa', 'id_ecdsa', 'id_ed25519', 'id_xmss'):
    UNSAFE_NAMES.extend((_name, _name + '-*', _name + '_*'))
UNSAFE_DIRS = set('''.cache node_modules bower_components vendor build dist out target
coverage backup backups .next .nuxt .svelte-kit .angular .turbo .parcel-cache
.vite .webpack .rollup.cache .yarn .pnpm-store .terraform .gradle .m2 .venv venv
env __pycache__ .pytest_cache .mypy_cache .ruff_cache .tox .nox'''.split())
SECRET_KEY = (r'api[_-]?key|apikey|access[_-]?token|auth[_-]?token|bearer[_-]?token|'
              r'client[_-]?secret|aws[_-]?access[_-]?key[_-]?id|'
              r'aws[_-]?secret[_-]?access[_-]?key|database[_-]?url|db[_-]?password|'
              r'password|passwd|secret|token|private[_-]?key|credentials?')
PRIVATE_KEY = re.compile(rb'-----BEGIN ([A-Z0-9 ]+ )?PRIVATE KEY( BLOCK)?-----')
ASSIGNMENT = re.compile(
    r'''^\s*(export\s+)?([a-z0-9]+_)*(''' + SECRET_KEY + r''')\s*[:=]\s*(['"][^$]|[a-z0-9_+/-]+={0,2}(\s*(#.*)?$))''',
    re.I | re.ASCII)
JSON_SECRET = re.compile(r'"(' + SECRET_KEY + r')"\s*:\s*"[^${"]+"', re.I | re.ASCII)


def safe_entry(path, entry_kind, target, root):
    name = path.name.lower()
    unsafe = any(fnmatch.fnmatchcase(name, pattern) for pattern in UNSAFE_NAMES)
    unsafe |= entry_kind == 'directory' and name in UNSAFE_DIRS
    if entry_kind == 'regular':
        content = path.read_bytes()
        text = content.decode('latin1')
        unsafe |= bool(PRIVATE_KEY.search(content) or JSON_SECRET.search(text))
        unsafe |= any(ASSIGNMENT.search(line) and not re.search(r'^[^:=]*[:=]\s*\$\{\{', line)
                      for line in text.splitlines())
    require(not unsafe, f'Unsafe distributable artifact: {path}')
    if entry_kind == 'symlink':
        link = os.readlink(path)
        resolved = Path(os.path.normpath(os.path.join(root / target, '..', link)))
        require(resolved == root or root in resolved.parents,
                f'Symlink target escapes --source-dir: {path} -> {link}')


def plan(repo, manifests, host, root):
    records = []
    excludes = set()
    for manifest in manifests:
        for mode, source, target in manifest_records(manifest, host):
            destination(root, target)
            if mode == 'exclude':
                excludes.add(normalized(target))
                continue
            path = repo / source
            directory_chain(path, 'Source path')
            exists = path.exists() or path.is_symlink()
            require(exists or mode == 'optional', f'Required source missing: {source}')
            entry_kind = kind(path) if exists else None
            records.append((mode, source, target, entry_kind))

    overrides = set()
    for index, first in enumerate(records):
        for second in records[:index]:
            require(first[2] != second[2], f'Duplicate logical destination: {first[2]}')
            parent, child = sorted((first, second), key=lambda r: len(r[2]))
            if not child[2].startswith(parent[2] + '/'):
                continue
            allowed = (parent[0] == 'required' and parent[1].startswith('packages/') and
                       parent[3] == 'directory' and child[0] == 'optional' and
                       child[1].startswith(f'hosts/{host}/dotfiles/') and
                       child[3] in (None, 'regular'))
            require(allowed, f'Mapped parent/child destination conflict: {first[2]} and {second[2]}')
            if child[3] is not None:
                overrides.add(child[2])

    entries = {}

    def walk(path, target, logical):
        entry_kind = kind(path)
        destination(root, target)
        if normalized(target) in excludes:
            return
        safe_entry(path, entry_kind, target, root)
        require(target not in entries, f'Duplicate rendered destination: {target}')
        entries[target] = (path, entry_kind)
        if entry_kind == 'directory':
            require(os.access(path, os.R_OK | os.X_OK), f'Directory is not readable/searchable: {path}')
            for child in sorted(path.iterdir()):
                child_logical = logical + '/' + child.name
                # A selected host file replaces this exact package mapping.
                if child_logical in overrides:
                    continue
                child_kind = kind(child)
                walk(child, target + '/' + prefix(child, child_kind) + encode(child.name),
                     child_logical)

    for _, source, target, entry_kind in records:
        if entry_kind is None:
            continue
        path = repo / source
        parent, _, name = target.rpartition('/')
        rendered = (parent + '/' if parent else '') + prefix(path, entry_kind) + direct(name)
        walk(path, rendered, target)
    return entries, excludes
