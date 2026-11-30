"""Apply the exact reconciled source generation and hold its lock through post-hooks.

This is not general target ownership or authorization for an existing home.
"""

import argparse
import hashlib
import os
from pathlib import Path
import pwd
import re
import stat
import subprocess
import sys

from fastfetch_publish import (
    CARGO_GC, FASTFETCH, FORMER_INPUT, NVIM_HEALTH, NVIM_INIT, NVIM_PLUGINS, NVIM_SNACKS,
    OPENCODE_V2, YAZI_CONFIG, YAZI_KEYMAP, ZSHENV, ZSHRC,
    Publisher, selected_input,
)
from sync_engine import Transaction, completed_generation, source_lock
from sync_manifest import RESERVED, destination, normalized, require, source_root


ACTIVATION = 'dot_config/dragon/activation/opencode'
OPENCODE_V2_ACTIVATION = b'dragonarchy-opencode-v2-enabled-v1\n'
ACTIVATION_BYTES = {b'dragonarchy-opencode-enabled-v1\n', b'dragonarchy-opencode-disabled-v1\n',
                    OPENCODE_V2_ACTIVATION}
OPENCODE_V2_HELPERS = ('oc2-worker', 'oc2-mcp')
PRESERVED_PREFERENCES = (
    'dot_config/opencode', 'dot_config/dragon/opencode', 'dot_config/zed',
    'dot_config/Typora/themes/ia_typora.css', 'dot_config/dragon/defaults/xournalpp',
    'dot_config/lazygit/config.yml',
    *(f'dot_opencode/bin/{name}' for name in OPENCODE_V2_HELPERS),
)
FASTFETCH_DEFAULT = FASTFETCH.default
CORE_PUBLICATIONS = (ZSHRC, ZSHENV, NVIM_INIT, NVIM_PLUGINS, NVIM_HEALTH, NVIM_SNACKS)
OPTIONAL_MAPPINGS = (*PRESERVED_PREFERENCES, ACTIVATION,
    'dot_config/yazi',
    'dot_config/zsh/functions/opencode-utils.zsh', 'dot_config/zsh/opencode.completions.zsh',
    'dot_config/nvim/lua/custom/plugins/opencode.lua',
    'dot_config/nvim/lua/custom/plugins/codecompanion.lua',
)

# Paths read, preserved or published by the automatic post-apply hooks.
# Keep these distinct from the named inputs installed by the session manifests.
ZOOM_PREFERENCE_STATE = '.config/.dragon-zoom-preferences'
ZOOM_RUNTIME_PATHS = (
    '.config/zoomus.conf', '.config/dragon/zoom-configure.lock',
    '.local/share/applications/Zoom.desktop', '.local/share/applications/zoom.desktop',
)
THEME_RUNTIME_PATHS = tuple('.config/' + rel for rel in (
    # Selection, identity, recovery and cooperative locks.
    'current/theme', 'current/.theme-snapshots', 'current/.published-palette',
    'current/.theme-bootstrap.lock', 'current/.theme-operation.lock',
    'current/.dragon-hokum-theme.kdl', 'current/.dragon-hokum-theme.owner',
    # Initialize-if-absent preferences.
    'theme-manager/wallpaper.conf', 'kitty/font.conf', 'btop/btop.conf',
    'gtk-3.0/settings.base.ini', 'gtk-4.0/settings.base.ini', 'clipse/config.json',
    'elephant/websearch.toml', 'elephant/clipboard.toml',
    *(f'hypr/local/{name}.lua' for name in ('monitor', 'keyboard', 'cursor', 'user', 'host')),
    # Bootstrap publications and the incumbent inputs whose presence stops it.
    'hypr/colors-theme.lua', 'kitty/colors.conf', 'gtk-3.0/gtk.css', 'gtk-4.0/gtk.css',
    'btop/themes/current.theme', 'clipse/custom_theme.json', 'walker/themes/current/style.css',
    'quiet-orbit/palette.plm', 'hypr/hyprland.conf', 'hypr/colors-theme.conf',
    *(f'hypr/config/{name}.conf' for name in (
        'monitor.local', 'keyboard.local', 'user-config', 'host-config')),
))


def validate_identity(args):
    home = source_root(args.home)
    source = source_root(args.source)
    account = pwd.getpwnam(args.user)
    require(args.user != 'root' and account.pw_uid != 0 and account.pw_uid == os.geteuid()
            and account.pw_dir == str(home) and os.environ.get('HOME') == str(home)
            and source == home / '.local/share/chezmoi',
            'Apply account, home or source differs from the selected local account')
    require(not args.zoom_external or args.desktop_stack == 'hyprland',
            'External Zoom requires the selected desktop')
    return {'source': str(source), 'uid': account.pw_uid}


def apply_environment(source):
    env = dict(os.environ)
    # These are explicit operator requests recognized by the local launcher.
    # Check them here too, including for direct and remote calls.
    require(not env.get('CHEZMOI_CONFIG_FILE'),
            'CHEZMOI_CONFIG_FILE is not supported by managed apply; leave the config in place and unset the override')
    require(env.get('CHEZMOI_SOURCE_DIR', '') in ('', source),
            'CHEZMOI_SOURCE_DIR differs from the selected managed source')
    return {key: value for key, value in env.items() if not key.startswith('CHEZMOI_')}


def check_withdrawn_mappings(source, home):
    # Source sync cannot delete unowned entries, including the implicit
    # fontconfig directory left by the old regular-file mapping. Even empty,
    # that directory renders as a replacement for a folded Stow link.
    for rel in ('dot_config/fontconfig', 'dot_local/share/applications/nvim.desktop'):
        path = destination(source, rel)
        try:
            path.lstat()
        except FileNotFoundError:
            continue
        raise ValueError(f'Withdrawn mapping or its source directory still exists: {path}; '
                         'review the source and journal before applying')

    # Retained entries under these shared parents cannot authorize replacing
    # a redirected ancestor and thereby removing an excluded leaf.
    for source_parent, target_parent in (
            ('dot_config', '.config'), ('dot_local', '.local'),
            ('dot_local/share', '.local/share'),
            ('dot_local/share/applications', '.local/share/applications')):
        if not (source / source_parent).is_dir():
            continue
        target = home / target_parent
        try:
            info = target.lstat()
        except FileNotFoundError:
            continue
        require(stat.S_ISDIR(info.st_mode),
                f'Non-directory ancestor of a withdrawn target: {target}; '
                         'review the target before applying')


def verify_generation(args, source, held_lock):
    tx = Transaction(source)
    require(completed_generation(tx, held_lock, args.desktop_stack, args.zoom_external)
            == args.source_generation,
            'Source generation changed after reconciliation; refusing to apply')
    return tx.old


SOURCE_CONTROLS = {
    '.chezmoiignore', '.chezmoiignore.tmpl', '.chezmoiremove', '.chezmoiremove.tmpl',
    '.chezmoiexternals', '.chezmoiscripts',
    *(f'.chezmoiexternal.{fmt}{suffix}'
      for fmt in ('json', 'toml', 'yaml') for suffix in ('', '.tmpl')),
}


def check_source_controls(source):
    # These controls can change the effective source, add or filter target
    # actions, or run scripts outside the mapping checks below. Don't interpret
    # contents or follow links.
    def walk(directory):
        with os.scandir(directory) as entries:
            for entry in entries:
                name = entry.name
                require(not (name in SOURCE_CONTROLS
                             or (directory == source and name == '.chezmoiroot')),
                        f'Unsupported chezmoi source control: {entry.path!r}; preserve and review it')
                if name.startswith('.'):
                    continue
                if entry.is_dir(follow_symlinks=False):
                    walk(Path(entry.path))
                else:
                    # Chezmoi selects the script kind on the leading run_,
                    # before condition, timing, literal naming or suffixes.
                    # A real directory uses different attributes; a link is
                    # checked by its own name, regardless of its referent.
                    require(not name.startswith('run_'),
                            f'Unsupported chezmoi source script: {entry.path!r}; preserve and review it')

    walk(source)


def logical_part(name):
    # Recognize alternate source spellings that could render a reserved path.
    # dot_ and literal_ are not interchangeable with the other attributes.
    hidden = ''
    while (prefix := name.partition('_')[0]) in RESERVED and '_' in name:
        name = name.split('_', 1)[1]
        if prefix == 'dot':
            hidden = 'dot_'
        elif prefix == 'literal':
            if not hidden and name.startswith('dot_'):
                return 'literal_' + name
            break
    return hidden + name.removesuffix('.tmpl')


def check_mime_mappings(source):
    # The desktop hook must see the actual prior user preferences, not what
    # unrestricted chezmoi apply left behind. Exclusions only govern sync;
    # unjournaled source entries survive it and can still render.
    parents = {'dot_config', 'dot_local', 'dot_local/share', 'dot_local/share/applications'}
    preference_dirs = {'dot_config', 'dot_local/share/applications'}

    def walk(directory, parent=''):
        for path in directory.iterdir():
            part = logical_part(path.name)
            rel = f'{parent}/{part}' if parent else part
            if parent in preference_dirs and (part in ('mimeapps.list', 'defaults.list')
                                              or part.endswith('-mimeapps.list')):
                raise ValueError(f'Static source maps a runtime MIME preference: {path}; preserve and review it')
            if rel in parents:
                # An exact, redirected or other alternate parent is not a
                # safe container: it can remove preferences without a leaf.
                require(path.name == part and stat.S_ISDIR(path.lstat().st_mode),
                        f'Unsafe source ancestor of runtime MIME preferences: {path}; preserve and review it')
                walk(path, rel)

    walk(source)


def runtime_source_part(name, directory):
    # The other guards' logical_part is a broader heuristic; chezmoi consumes
    # attributes in order and uses different ones for files and directories.
    # In particular a directory named kitty.tmpl maps kitty.tmpl, not kitty.
    if name.startswith('.') or (not directory and name.startswith('run_')):
        return None, False
    destructive = False
    if directory:
        for prefix in ('remove_', 'external_', 'exact_'):
            if name.startswith(prefix):
                destructive = True
                name = name.removeprefix(prefix)
        name = name.removeprefix('private_').removeprefix('readonly_')
    else:
        kind = next((p for p in ('remove_', 'symlink_', 'create_', 'modify_')
                     if name.startswith(p)), '')
        name = name.removeprefix(kind)
        if kind not in ('remove_', 'symlink_'):
            for prefix in ('encrypted_', 'private_', 'readonly_', 'empty_', 'executable_'):
                if prefix != 'empty_' or kind != 'modify_':
                    name = name.removeprefix(prefix)
    if name.startswith('dot_'):
        name = '.' + name[4:]
    else:
        name = name.removeprefix('literal_')
    # The file parser strips .tmpl first, then .literal; neither is a
    # directory suffix.
    return (name if directory else name.removesuffix('.tmpl').removesuffix('.literal')), destructive


def check_runtime_mappings(source, home, owner, protected, *, allowed=()):
    leaves = {Path(rel) for rel in protected}
    ancestors = {parent for leaf in leaves for parent in leaf.parents}

    def walk(directory, parent=Path('.')):
        for path in directory.iterdir():
            mode = path.lstat().st_mode
            is_dir = stat.S_ISDIR(mode)
            # A source link can be interpreted using its referent's type. Don't
            # follow it; check both spellings before allowing an ancestor.
            kinds = (False, True) if stat.S_ISLNK(mode) else (is_dir,)
            for kind in kinds:
                part, destructive = runtime_source_part(path.name, kind)
                if not part or part == '..':
                    continue
                logical = parent / part
                if logical in leaves:
                    require(stat.S_ISREG(mode) and str(path.relative_to(source)) in allowed,
                            f'Static source maps a runtime {owner} path: {path}; preserve and review it')
                    continue
                if logical not in ancestors:
                    continue
                # A literal_. entry can collapse onto the current parent
                # (including the source root), so it is not a safe container.
                require(part != '.' and is_dir and not destructive,
                        f'Unsafe source ancestor of runtime {owner} paths: {path}; preserve and review it')
                target = home / logical
                try:
                    info = target.lstat()
                except FileNotFoundError:
                    pass
                else:
                    require(stat.S_ISDIR(info.st_mode),
                            f'Non-directory target ancestor of runtime {owner} paths: {target}; '
                            'preserve and review it')
                walk(path, logical)

    walk(source)


def require_existing_optional_target(target, info, evidence, source_rel, logical, umask):
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            and info.st_uid == os.geteuid(),
            f'Existing optional target is not a regular unlinked user file: {target}')
    # Read only, never adopt or overwrite a different pre-existing preference.
    # The one exception is our dedicated activation slot's literal values.
    with os.fdopen(os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_NOATIME), 'rb') as stream:
        require(os.fstat(stream.fileno()) == info and not os.listxattr(stream.fileno()),
                f'Existing optional target changed or has unsupported metadata: {target}')
        leaf = source_rel.rsplit('/', 1)[-1]
        attrs = leaf.removesuffix(normalized(leaf)).split('_')
        mode = (0o777 if 'executable' in attrs else 0o666) & ~umask
        if 'private' in attrs:
            mode &= 0o700
        if 'readonly' in attrs:
            mode &= ~0o222
        require(stat.S_IMODE(info.st_mode) == mode, f'Existing optional target has different mode: {target}')
        matches = (stream.read(max(map(len, ACTIVATION_BYTES)) + 1) in ACTIVATION_BYTES
                   if logical == ACTIVATION else hashlib.file_digest(stream, 'sha256').hexdigest() == evidence[2])
        require(matches, f'Existing optional target differs from selected content: {target}; preserve and review it')


def check_optional_mappings(source, home, owned, umask):
    """Fence app destinations against the *verified generation's* journal."""
    activation = [record for rel, record in owned.items() if normalized(rel) == ACTIVATION]
    require(len(activation) == 1 and activation[0][0] == 'f',
            'Exact source generation lacks the managed OpenCode activation record; reconcile again')
    require(activation[0][2] in {hashlib.sha256(value).hexdigest() for value in ACTIVATION_BYTES},
            'Managed OpenCode activation record is invalid; reconcile again')
    owned_parents = {str(parent) for rel in owned for parent in Path(rel).parents}
    def walk(directory, logical_parent='', source_parent='', target_parent=home):
        for path in directory.iterdir():
            part = logical_part(path.name)
            logical = logical_parent + part
            covered = any(logical == rel or logical.startswith(rel + '/') for rel in OPTIONAL_MAPPINGS)
            if not covered and not any(rel.startswith(logical + '/') for rel in OPTIONAL_MAPPINGS):
                continue
            rel = source_parent + path.name
            mode = path.lstat().st_mode
            require(normalized(rel) == logical and (rel in owned or (stat.S_ISDIR(mode)
                    and (not covered or rel in owned_parents))),
                    f'Unowned or alternate optional-app source mapping: {path}; preserve and review it')
            require(covered or stat.S_ISDIR(mode),
                    f'Non-directory optional-app source ancestor: {path}; preserve and review it')
            target = target_parent / ('.' + part[4:] if part.startswith('dot_') else part)
            try:
                info = target.lstat()
            except FileNotFoundError:
                info = None
            if stat.S_ISDIR(mode):
                require(info is None or stat.S_ISDIR(info.st_mode),
                        f'Non-directory optional-app target ancestor: {target}; preserve and review it')
                walk(path, logical + '/', rel + '/', target)
            elif info is not None and (logical == ACTIVATION or any(
                    logical == app or logical.startswith(app + '/') for app in PRESERVED_PREFERENCES)):
                require_existing_optional_target(target, info, owned[rel], rel, logical, umask)

    walk(source)
    return activation[0][2] == hashlib.sha256(OPENCODE_V2_ACTIVATION).hexdigest()


def opencode_v2_publication(source, home, owned, enabled):
    protected = [OPENCODE_V2.source, OPENCODE_V2.state,
                 *(f'.opencode/bin/{name}' for name in OPENCODE_V2_HELPERS)]
    allowed = []
    if enabled:
        shadow = Path(OPENCODE_V2.default).with_name(OPENCODE_V2.conflicting_sibling)
        protected.extend((OPENCODE_V2.default, str(shadow), '.config/dragon/activation/opencode'))
        allowed.extend(rel for rel in owned if normalized(rel) == ACTIVATION)
        for name in OPENCODE_V2_HELPERS:
            rel = f'dot_opencode/bin/executable_{name}'
            record = owned.get(rel)
            require(record is not None and record[:2] == ('f', '755'),
                    OPENCODE_V2.fail(f'expected managed executable {name} is missing or unsafe'))
            allowed.append(rel)
    # Check the real chezmoi aliases as well as the optional-app byte checks.
    check_runtime_mappings(source, home, OPENCODE_V2.name, protected, allowed=allowed)
    data = selected_input(source, owned, OPENCODE_V2)
    require((data is not None) == enabled,
            OPENCODE_V2.fail('activation record and published input selection disagree'))
    return Publisher(home, data, OPENCODE_V2) if enabled else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('user', 'home', 'source'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--desktop-stack', choices=('none', 'hyprland'), required=True)
    parser.add_argument('--zoom-external', action='store_true')
    parser.add_argument('--preflight-only', action='store_true')
    parser.add_argument('--source-generation')
    args = parser.parse_args()
    if args.preflight_only:
        if args.source_generation is not None:
            parser.error('--preflight-only checks identity before reconciliation; omit --source-generation')
    elif not re.fullmatch(r'v1:[0-9a-f]{64}', args.source_generation or ''):
        parser.error('Apply requires an exact --source-generation from reconciliation')
    identity = validate_identity(args)
    apply_env = apply_environment(identity['source'])
    if args.preflight_only:
        return
    home = Path(args.home)
    source = Path(args.source)
    # Bulk apply must not create directories its publishers will refuse.
    # Check existing optional files against the same mask as the child.
    umask = os.umask(0)
    os.umask(umask)
    umask |= 0o022
    with source_lock(source, identity['uid']) as held_lock:
        require(validate_identity(args) == identity, 'Apply identity changed while acquiring the lock')
        owned = verify_generation(args, source, held_lock)
        check_source_controls(source)
        check_runtime_mappings(source, home, FASTFETCH.name, (FASTFETCH_DEFAULT, FASTFETCH.state, FORMER_INPUT))
        for layout in (YAZI_KEYMAP, YAZI_CONFIG):
            check_runtime_mappings(source, home, layout.name, (layout.default, layout.state))
        check_withdrawn_mappings(source, home)
        # A hidden source input has no target action, but its encoded alias does.
        for layout in CORE_PUBLICATIONS:
            check_runtime_mappings(source, home, layout.name, (layout.default, layout.state, layout.source))
        # The former empty scaffold is now exclusively a personal import slot.
        check_runtime_mappings(source, home, 'Neovim personal plugin init.lua',
                               ('.config/nvim/lua/custom/plugins/init.lua',))
        opencode_v2 = check_optional_mappings(source, home, owned, umask)
        require(not opencode_v2 or args.desktop_stack == 'none', 'OpenCode V2 requires the headless dev-vm profile')
        # Retained Zoom evidence must survive subsequent deselection as well.
        check_runtime_mappings(source, home, 'Zoom preference state', (ZOOM_PREFERENCE_STATE,))
        if args.desktop_stack == 'hyprland':
            check_mime_mappings(source)
            if args.zoom_external:
                check_runtime_mappings(source, home, 'Zoom', ZOOM_RUNTIME_PATHS)
            check_runtime_mappings(source, home, 'theme', THEME_RUNTIME_PATHS)
        # Inspect every selected slot before bulk apply. Keep Fastfetch's
        # existing checks on prior publications even when deselected.
        publishers = []
        if publication := opencode_v2_publication(source, home, owned, opencode_v2):
            publishers.append(publication)
        for layout in CORE_PUBLICATIONS:
            data = selected_input(source, owned, layout)
            require(data is not None, layout.fail('input is missing from the reconciled generation'))
            publishers.append(Publisher(home, data, layout))
        publishers.append(Publisher(home, selected_input(source, owned, FASTFETCH), FASTFETCH))
        for layout in (YAZI_KEYMAP, YAZI_CONFIG):
            data = selected_input(source, owned, layout)
            if data is not None:
                publishers.append(Publisher(home, data, layout))
        if CARGO_GC.source in owned:
            check_runtime_mappings(source, home, CARGO_GC.name,
                                   (CARGO_GC.default, CARGO_GC.state, CARGO_GC.source,
                                    str(Path(CARGO_GC.default).with_name(CARGO_GC.conflicting_sibling))))
            publishers.append(Publisher(home, selected_input(source, owned, CARGO_GC), CARGO_GC))
        # An explicit empty TOML file avoids reopening a discovered operator
        # config. Chezmoi otherwise derives its state path from the config
        # directory, so keep persistent state in the selected home's usual slot.
        subprocess.run(
            ['chezmoi', '--config', os.devnull, '--config-format', 'toml',
             '--persistent-state', str(home / '.config/chezmoi/chezmoistate.boltdb'),
             '--source', str(source), '--destination', str(home), 'apply'],
            check=True, env=apply_env, umask=umask)
        for publisher in publishers:
            publisher.publish()
        if args.desktop_stack == 'hyprland':
            env = {**os.environ, 'HOME': str(home)}
            if args.zoom_external:
                subprocess.run([str(home / '.local/libexec/dragon/zoom-configure')], check=True,
                               env={**env, 'XDG_CONFIG_HOME': str(home / '.config'),
                                    'XDG_DATA_HOME': str(home / '.local/share')})
            subprocess.run([str(home / '.local/libexec/dragon/mime-defaults')], check=True,
                           env={**env, 'XDG_CONFIG_HOME': str(home / '.config'),
                                'XDG_DATA_HOME': str(home / '.local/share'),
                                'XDG_STATE_HOME': str(home / '.local/state')})
            subprocess.run([str(home / '.local/libexec/dragon/user-icon-cache')], check=True,
                           env={**env, 'XDG_STATE_HOME': str(home / '.local/state')})
            subprocess.run([str(home / '.local/bin/theme-bootstrap')], check=True,
                           env={**env, 'XDG_CONFIG_HOME': str(home / '.config')})


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(f'User apply failed or was blocked: {error}. '
              'Retain source and transaction state for inspection.', file=sys.stderr)
        sys.exit(2)
