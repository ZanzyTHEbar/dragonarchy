#!/usr/bin/env python3
"""Ship only manifest inputs and run the existing transaction engine on the target."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'infra/chezmoi/lib'))
from host_selection import SNAPSHOT, manifest_paths, selection_from_data, validate_manifests
from sync_manifest import (REMOTE_COMPONENTS, REVIEW_COMPONENTS, bundle_paths,
                           capture_bundle_inventory, plan, require_checkout_attrs, source_root)


# The tempfile is owned by the selected user. Repair only directory permissions,
# without traversing symlinks, before removing read-only payloads from staging.
CLEANUP_CODE = '''import os, shutil, stat, sys
root = sys.argv[1]
if os.path.lexists(root):
    if os.path.islink(root) or not os.path.isdir(root):
        raise ValueError("remote staging root is not a real directory")
    for directory, dirs, files in os.walk(root, topdown=True, followlinks=False):
        os.chmod(directory, stat.S_IMODE(os.stat(directory).st_mode) | 0o700)
    shutil.rmtree(root)
'''


def relative_path(value):
    if not value or value.startswith("/") or any(p in {"", ".", ".."} for p in value.split("/")):
        raise ValueError(f"Invalid manifest path: {value}")
    return value


def source_signature(info):
    return tuple(getattr(info, 'st_' + field) for field in
                 ('dev', 'ino', 'mode', 'uid', 'gid', 'nlink', 'size', 'mtime_ns', 'ctime_ns'))


def check_selection_path(repo):
    parent = os.open(repo, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in ('infra', 'chezmoi'):
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
            os.close(parent)
            parent = child
        try:
            info = os.stat('host-selection.json', dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            return
        if not stat.S_ISREG(info.st_mode):
            raise ValueError('Host selection path is not a regular file')
    finally:
        os.close(parent)


def open_regular(repo, relative):
    parts = Path(relative).parts
    parent = os.open(repo, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    source = None
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
            os.close(parent)
            parent = child
        named = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
        if not stat.S_ISREG(named.st_mode):
            raise ValueError(f'Bundle input is not a regular file: {relative}')
        source = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                         dir_fd=parent)
        before = os.fstat(source)
        require_checkout_attrs(source, 'regular', relative)
        if (not stat.S_ISREG(before.st_mode) or source_signature(named) != source_signature(before)
                or source_signature(before) != source_signature(
                    os.stat(parts[-1], dir_fd=parent, follow_symlinks=False))):
            raise ValueError(f'Bundle input is not a safe regular file: {relative}')
        return source, parent, before
    except BaseException:
        if source is not None:
            os.close(source)
        os.close(parent)
        raise


def copy_regular(repo, relative, target):
    """Copy only a no-follow regular file reached through no-follow parents."""
    source, parent, before = open_regular(repo, relative)
    try:
        source_root(str(target.parent))
        target.parent.mkdir(parents=True, exist_ok=True)
        out = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        checksum = hashlib.sha256()
        with os.fdopen(out, 'wb') as stream, os.fdopen(os.dup(source), 'rb') as incoming:
            while block := incoming.read(1024 * 1024):
                checksum.update(block)
                stream.write(block)
            stream.flush()
            os.fchmod(stream.fileno(), stat.S_IMODE(before.st_mode))
            os.utime(stream.fileno(), ns=(before.st_atime_ns, before.st_mtime_ns))
        copied = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            result = hashlib.sha256()
            while block := os.read(copied, 1024 * 1024):
                result.update(block)
            if (not stat.S_ISREG(os.fstat(copied).st_mode)
                    or stat.S_IMODE(os.fstat(copied).st_mode) != stat.S_IMODE(before.st_mode)
                    or result.digest() != checksum.digest()):
                raise ValueError(f'Bundle copy verification failed: {relative}')
        finally:
            os.close(copied)
        if (source_signature(before) != source_signature(os.fstat(source))
                or source_signature(before) != source_signature(
                    os.stat(Path(relative).name, dir_fd=parent, follow_symlinks=False))):
            raise ValueError(f'Bundle input changed while copying: {relative}')
    finally:
        os.close(source)
        os.close(parent)


def inventory_selection(repo, host, inventory):
    """Resolve controller-side remote selection from the explicit inventory."""
    if not inventory or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]*', host):
        raise ValueError('Remote bundle requires an explicit inventory and literal host')
    result = subprocess.run(
        ['ansible-inventory', '-i', str(inventory), '--host', host],
        env={key: value for key, value in os.environ.items() if key != 'INVENTORY_JSON'},
        capture_output=True, text=True)
    if result.returncode:
        raise ValueError(f'Unable to resolve explicit inventory for host: {host}')
    selection = selection_from_data(json.loads(result.stdout), host)
    manifests = manifest_paths(repo, selection)
    validate_manifests(manifests)
    return manifests, selection


def build_bundle(repo, bundle, host, inventory=None, *, reviewed_selection=None):
    check_selection_path(repo)
    if reviewed_selection is None:
        if os.path.lexists(repo / SNAPSHOT):
            raise ValueError('Controller checkout has a frozen host selection; retain and inspect it')
        manifests, selection = inventory_selection(repo, host, inventory)
    else:
        selection = reviewed_selection
        manifests = manifest_paths(repo, selection)
        validate_manifests(manifests)
    source_root(str(bundle))
    if os.path.lexists(bundle):
        info = bundle.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or any(bundle.iterdir()):
            raise ValueError('Bundle destination must be a fresh empty directory')
    else:
        bundle.mkdir(mode=0o700)
    components = (*REMOTE_COMPONENTS, *(REVIEW_COMPONENTS if reviewed_selection is not None else ()))
    for relative in (*[str(path.relative_to(repo)) for path in manifests], *components):
        copy_regular(repo, relative, bundle / relative)
    # Plan the effective payload before opening/copying it, including host
    # overrides and exclusions. Never traverse a superseded package leaf.
    entries, _ = plan(repo, manifests, host, bundle / '.planned-source')
    payload = {str(path.relative_to(repo)): (path, kind) for path, kind in entries.values()}
    directories = []
    for relative, (path, kind) in sorted(payload.items(), key=lambda item: (item[0].count('/'), item[0])):
        target = bundle / relative
        if kind == 'directory':
            before = path.lstat()
            if not stat.S_ISDIR(before.st_mode):
                raise ValueError(f'Unsupported bundle directory: {relative}')
            require_checkout_attrs(path, 'directory', relative)
            target.mkdir(parents=True, exist_ok=True)
            directories.append((path, target, before))
        elif kind == 'symlink':
            before = path.lstat()
            if not stat.S_ISLNK(before.st_mode) or os.listxattr(path, follow_symlinks=False):
                raise ValueError(f'Unsupported bundle symlink: {relative}')
            source_root(str(target.parent))
            target.parent.mkdir(parents=True, exist_ok=True)
            link = os.readlink(path)
            target.symlink_to(link)
            if source_signature(before) != source_signature(path.lstat()) or os.readlink(target) != link:
                raise ValueError(f'Bundle symlink changed while copying: {relative}')
        else:
            copy_regular(repo, relative, target)
    (bundle / SNAPSHOT).write_text(json.dumps(selection) + '\n')
    for source, target, before in reversed(directories):
        if source_signature(before) != source_signature(source.lstat()):
            raise ValueError('Bundle directory changed while copying')
        target.chmod(stat.S_IMODE(before.st_mode))
        os.utime(target, ns=(before.st_atime_ns, before.st_mtime_ns), follow_symlinks=False)
    copied_entries, _ = plan(bundle, [bundle / path.relative_to(repo) for path in manifests],
                             host, bundle / '.planned-source')
    shape = lambda tree, base: {rel: (str(path.relative_to(base)), kind)
                                for rel, (path, kind) in tree.items()}
    if shape(entries, repo) != shape(copied_entries, bundle):
        raise ValueError('Bundle selected payload differs from the effective plan')
    capture_bundle_inventory(bundle, bundle_paths(repo, manifests, entries, reviewed_selection is not None))


def build_review_bundle(repo, destination, host, inventory_path):
    """Create a retained private bundle; never copy the offline inventory."""
    from cutover_plan import offline_inventory
    from review_bundle import NAME, evidence
    from sync_manifest import source_root

    if os.geteuid() == 0:
        raise ValueError('Build reviewed bundles as a non-root user')
    if os.path.lexists(repo / SNAPSHOT):
        raise ValueError('Build reviewed bundles from canonical source, not a frozen bundle')
    data, inventory_file, inventory_bytes = offline_inventory(inventory_path, host, repo)
    selection = selection_from_data(data, host)
    destination = source_root(destination)
    if destination.is_relative_to(repo) or repo.is_relative_to(destination):
        raise ValueError('Reviewed bundle must not overlap the repository')
    if inventory_file.is_relative_to(destination):
        raise ValueError('Offline inventory must not be inside the bundle')
    parent = destination.parent
    info = parent.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o700):
        raise ValueError('Reviewed bundle parent must be user-owned and mode 0700')
    if os.path.lexists(destination):
        raise ValueError('Reviewed bundle destination already exists')
    root = destination / '.review-source'
    before = evidence(repo, host, selection, root)
    os.mkdir(destination, 0o700)
    os.chmod(destination, 0o700)
    print(f'Reviewed bundle initializing: {destination}; retain incomplete artifacts.', flush=True)
    build_bundle(repo, destination, host, reviewed_selection=selection)
    # The retained bundle's reviewed entrypoints require its evidence even if
    # both marker files are accidentally removed. This is not authentication.
    for name in ('chezmoi-cutover-plan', 'chezmoi-source-recovery', 'chezmoi-source-render',
                 'chezmoi-source-candidate', 'chezmoi-source-merge', 'chezmoi-source-transition',
                 'chezmoi-target-recovery', 'chezmoi-target-exchange'):
        wrapper = destination / 'infra/chezmoi/bin' / name
        contents = wrapper.read_bytes()
        if not contents.startswith(b'#!/usr/bin/env bash\n'):
            raise ValueError('Unexpected reviewed entrypoint; retain bundle')
        wrapper.write_bytes(contents.replace(b'#!/usr/bin/env bash\n',
                                             b'#!/usr/bin/env bash\nexport DRAGONARCHY_REVIEW_BUNDLE=1\n', 1))
    after = evidence(repo, host, selection, root)
    copied = evidence(destination, host, selection, root)
    if before != after or before != copied:
        raise ValueError('Reviewed source or copied selected payload changed; retain bundle')
    manifests = manifest_paths(destination, selection)
    entries, _ = plan(destination, manifests, host, root)
    copied['transport'] = capture_bundle_inventory(
        destination, bundle_paths(destination, manifests, entries, True))
    copied['inventory_sha256'] = hashlib.sha256(inventory_bytes).hexdigest()
    receipt = destination / NAME
    fd = os.open(receipt, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write((json.dumps(copied, sort_keys=True) + '\n').encode())
        stream.flush()
        os.fsync(stream.fileno())
    for directory in (receipt.parent, destination, parent):
        directory_fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    print(f'Reviewed bundle retained: {destination}; inventory is separate and was not copied.')


def create_archive(bundle, archive):
    def validate_member(member):
        relative_path(member.name)
        if member.issym():
            target = os.path.normpath(os.path.join(os.path.dirname(member.name), member.linkname))
            if os.path.isabs(member.linkname) or target == ".." or target.startswith("../"):
                raise ValueError(f"Archive symlink escapes payload: {member.name}")
        elif not (member.isdir() or member.isfile()):
            raise ValueError(f"Unsupported archive entry: {member.name}")
        return member

    # Only our validated bundle is archived; never follow payload symlinks.
    with tarfile.open(archive, "w", dereference=False) as output:
        for path in sorted(bundle.iterdir()):
            output.add(path, arcname=path.name, filter=validate_member)


def selected_user_pre_tasks(host, user):
    return [
        {'name': 'Require the exact selected host', 'ansible.builtin.assert': {
            'that': [f'ansible_play_hosts_all == [{json.dumps(host)}]']}},
        {'name': 'Require the selected non-root user', 'ansible.builtin.command': {
            'argv': ['python3', '-c',
                     'import os, pwd, sys; uid = os.geteuid(); sys.exit(uid == 0 or uid != pwd.getpwnam(sys.argv[1]).pw_uid)',
                     user]}, 'changed_when': False},
    ]


def recover_only(args, repo):
    # Re-resolve the tuple from the selected inventory, rather than accepting a
    # caller-supplied home/source or controller environment as authorization.
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]*', args.host):
        raise ValueError('Host must be a literal safe inventory host name')
    if args.host == 'poco-x3-pro':
        raise ValueError('Recovery does not support the isolated mobile host')
    def inventory_list(*options):
        output = subprocess.run(['ansible-inventory', '-i', args.inventory, '--list', *options],
                                capture_output=True, text=True, check=True)
        inventory = json.loads(output.stdout)
        if not isinstance(inventory, dict) or not isinstance(inventory.get('_meta'), dict):
            raise ValueError('Invalid inventory host listing')
        hostvars = inventory['_meta'].get('hostvars')
        if not isinstance(hostvars, dict):
            raise ValueError('Invalid inventory host listing')
        hosts = set(hostvars)
        groups = set()
        for name, group in inventory.items():
            if name == '_meta':
                continue
            if (not isinstance(group, dict) or not isinstance(group.get('hosts', []), list)
                    or not isinstance(group.get('children', []), list)):
                raise ValueError('Invalid inventory group listing')
            groups.add(name)
            for child in group.get('children', []):
                if not isinstance(child, str):
                    raise ValueError('Invalid inventory group listing')
                groups.add(child)
            for host in group.get('hosts', []):
                if not isinstance(host, str):
                    raise ValueError('Invalid inventory host listing')
                hosts.add(host)
        return hosts, groups

    hosts, groups = inventory_list()
    if args.host not in hosts or args.host in groups:
        raise ValueError('Recovery requires an exact inventory host that is not also a group')
    limited, _ = inventory_list('--limit', args.host)
    if limited != {args.host}:
        raise ValueError('Recovery inventory limit must select exactly the requested host')
    inventory = subprocess.run(['ansible-inventory', '-i', args.inventory, '--host', args.host],
                               capture_output=True, text=True, check=True)
    data = json.loads(inventory.stdout)
    checked, checked_parent, _ = open_regular(repo, 'scripts/lib/target-tuple.py')
    os.close(checked)
    os.close(checked_parent)
    result = subprocess.run([sys.executable, str(repo / 'scripts/lib/target-tuple.py'), 'resolve', args.user],
                            env={**os.environ, 'INVENTORY_JSON': inventory.stdout},
                            capture_output=True, text=True, check=True)
    if result.stdout.rstrip('\n').split('\t') != ['remote-host', 'ssh', args.user, args.home, args.source]:
        raise ValueError('Recovery target does not match the remote inventory tuple')
    selection = selection_from_data(data, args.host)

    with tempfile.TemporaryDirectory(prefix='dotfiles-recovery-') as temporary:
        root = Path(temporary)
        bundle = root / 'repo'
        for relative in ('infra/chezmoi/bin/chezmoi-sync', 'infra/chezmoi/lib/sync_engine.py',
                         'infra/chezmoi/lib/sync_manifest.py', 'infra/chezmoi/lib/host_selection.py',
                         'scripts/lib/target-tuple.py'):
            copy_regular(repo, relative, bundle / relative)
        (bundle / SNAPSHOT).write_text(json.dumps(selection) + '\n')
        archive = root / 'recovery.tar'
        create_archive(bundle, archive)
        remote = '{{ dotfiles_remote_stage.path }}'
        play = [{'hosts': args.host, 'gather_facts': False, 'become': True,
                 'become_user': args.user, 'environment': {'HOME': args.home},
                 'pre_tasks': selected_user_pre_tasks(args.host, args.user),
                 'tasks': [
                     {'name': 'Create isolated remote recovery directory', 'ansible.builtin.tempfile': {
                         'state': 'directory', 'prefix': 'dotfiles-chezmoi-recovery-'}, 'register': 'dotfiles_remote_stage'},
                     {'block': [
                         {'name': 'Extract recovery engine', 'ansible.builtin.unarchive': {
                             'src': str(archive), 'dest': remote + '/', 'remote_src': False,
                             'extra_opts': ['--same-permissions', '--no-same-owner']}},
                         {'name': 'Validate target filesystem before recovery', 'ansible.builtin.command': {'argv': [
                             'python3', remote + '/scripts/lib/target-tuple.py', 'check-paths', args.home, args.source]}, 'changed_when': False},
                         {'name': 'Recover authorized source transaction only', 'ansible.builtin.command': {'argv': [
                             'bash', remote + '/infra/chezmoi/bin/chezmoi-sync', '--recover-only',
                             '--host', args.host, '--source-dir', args.source]}},
                     ], 'always': [{'name': 'Remove isolated remote recovery directory', 'ansible.builtin.command': {
                         'argv': ['python3', '-c', CLEANUP_CODE, remote]}}]},
                 ]}]
        playbook = root / 'recover.json'
        playbook.write_text(json.dumps(play))
        return subprocess.run(['ansible-playbook', '-i', args.inventory, str(playbook),
                               '--limit', args.host, '--connection', 'ssh']).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("inventory", "host", "user", "home", "source"):
        parser.add_argument("--" + name, required=name == "host")
    parser.add_argument('--recover-only', action='store_true')
    parser.add_argument('--review-bundle', help='Fresh private retained bundle directory; no SSH or cleanup')
    parser.add_argument('--review-inventory-json', help='Separate private full offline inventory JSON')
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]
    if args.review_bundle or args.review_inventory_json:
        if (not args.review_bundle or not args.review_inventory_json or args.recover_only
                or any((args.inventory, args.user, args.home, args.source))):
            parser.error('Reviewed bundle requires only --host, --review-bundle and --review-inventory-json')
        build_review_bundle(repo, args.review_bundle, args.host, args.review_inventory_json)
        return
    if not all((args.inventory, args.user, args.home, args.source)):
        parser.error('Normal remote sync requires --inventory, --user, --home and --source')
    if not args.user or args.user == "root":
        parser.error("--user must select a non-root account")
    if args.recover_only:
        raise SystemExit(recover_only(args, repo))
    with tempfile.TemporaryDirectory(prefix="dotfiles-remote-", dir="/tmp/opencode" if Path("/tmp/opencode").is_dir() else None) as temp:
        bundle = Path(temp) / "repo"
        build_bundle(repo, bundle, args.host, args.inventory)
        # Reject unsafe distributable content before any bytes leave the controller.
        # This isolated source is never the SSH target's filesystem path.
        sync = str(bundle / "infra/chezmoi/bin/chezmoi-sync")
        validation = subprocess.run([sync, "--host", args.host, "--source-dir", str(Path(temp) / "validation")])
        if validation.returncode:
            raise SystemExit(validation.returncode)
        archive = Path(temp) / "payload.tar"
        create_archive(bundle, archive)
        selection = json.loads((bundle / SNAPSHOT).read_text())
        remote = "{{ dotfiles_remote_stage.path }}"
        play = [{"hosts": args.host, "gather_facts": False, "become": True,
                 "become_user": args.user, "environment": {"HOME": args.home},
                 "pre_tasks": selected_user_pre_tasks(args.host, args.user),
                 "tasks": [
            {"name": "Create isolated remote payload directory", "ansible.builtin.tempfile": {
                "state": "directory", "prefix": "dotfiles-chezmoi-"}, "register": "dotfiles_remote_stage"},
            {"block": [
                {"name": "Extract isolated payload preserving directory modes", "ansible.builtin.unarchive": {
                    "src": str(archive), "dest": remote + "/", "remote_src": False,
                    "extra_opts": ["--same-permissions", "--no-same-owner"]}},
                {"name": "Validate target filesystem before mutation", "ansible.builtin.command": {"argv": [
                    "python3", remote + "/scripts/lib/target-tuple.py", "check-paths", args.home, args.source]}, "changed_when": False},
                {"name": "Validate apply identity before source reconciliation",
                 "ansible.builtin.command": {"argv": [
                     "python3", "-B", remote + "/infra/chezmoi/lib/guarded_apply.py",
                     "--user", args.user, "--home", args.home, "--source", args.source,
                     "--desktop-stack", selection['host_desktop_stack'], "--preflight-only",
                     *(["--zoom-external"] if selection['host_zoom_external'] else [])]},
                 "changed_when": False},
                {"name": "Reconcile owned source paths transactionally", "ansible.builtin.command": {"argv": [
                    "bash", remote + "/infra/chezmoi/bin/chezmoi-sync", "--host", args.host, "--source-dir", args.source]}},
                {"name": "Apply user state and post-apply actions under the source lock",
                 "ansible.builtin.command": {"argv": [
                     "python3", "-B", remote + "/infra/chezmoi/lib/guarded_apply.py",
                     "--user", args.user, "--home", args.home, "--source", args.source,
                     "--desktop-stack", selection['host_desktop_stack'],
                     *(["--zoom-external"] if selection['host_zoom_external'] else [])]}},
            ], "always": [{"name": "Remove isolated remote payload directory", "ansible.builtin.command": {
                "argv": ["python3", "-c", CLEANUP_CODE, remote]}}]},
        ]}]
        playbook = Path(temp) / "sync.json"
        playbook.write_text(json.dumps(play))
        raise SystemExit(subprocess.run(["ansible-playbook", "-i", args.inventory, str(playbook),
                                        "--limit", args.host, "--connection", "ssh"]).returncode)


if __name__ == "__main__":
    main()
