"""Inventory-owned manifest selection, frozen into isolated remote bundles."""

import json
import os
import re
import subprocess


SNAPSHOT = 'infra/chezmoi/host-selection.json'


def selected_capabilities(data, *, require_explicit=False):
    capabilities = data.get('host_capabilities') if require_explicit else data.get('host_capabilities', [])
    if not isinstance(capabilities, list) or any(not isinstance(value, str) for value in capabilities):
        raise ValueError('host_capabilities must be a list of capability names')
    # Freeze only capabilities used for static payload selection.
    return [name for name in ('battery', 'fingerprint') if name in capabilities]


def selection_from_data(data, host, *, frozen=False):
    stack = data.get('host_desktop_stack') if isinstance(data, dict) else None
    if stack not in ('none', 'hyprland'):
        raise ValueError('host_desktop_stack must be an explicit inventory value: none or hyprland')
    zoom = data.get('host_zoom_external', False)
    if type(zoom) is not bool or (zoom and stack != 'hyprland'):
        raise ValueError('host_zoom_external must be boolean and requires hyprland when enabled')
    capabilities = selected_capabilities(data, require_explicit=frozen or stack == 'hyprland')
    fingerprint = data.get('hyprlock_fingerprint', False)
    if type(fingerprint) is not bool or (fingerprint and
            (stack != 'hyprland' or 'fingerprint' not in capabilities)):
        raise ValueError('hyprlock_fingerprint requires Hyprland and the fingerprint device capability')
    if frozen and fingerprint and data.get('hyprlock_fingerprint_contract') != 1:
        raise ValueError('Rebuild the frozen fingerprint selection from explicit inventory')
    selection = {'inventory_hostname': host, 'host_desktop_stack': stack,
                 'host_capabilities': capabilities, 'host_zoom_external': zoom}
    if stack == 'hyprland':
        platform = data.get('host_platform_family')
        if platform not in ('arch', 'debian'):
            raise ValueError('Hyprland requires an explicit host_platform_family: arch or debian')
        if frozen and type(data.get('hyprlock_fingerprint')) is not bool:
            raise ValueError('Frozen Hyprland selection lacks a hyprlock_fingerprint value')
        selection['host_platform_family'] = platform
        selection['hyprlock_fingerprint'] = fingerprint
        selection['hyprlock_fingerprint_contract'] = 1
    return selection


def validate_manifests(paths):
    for path in paths:
        if path.is_symlink() or not path.is_file():
            raise ValueError(f'Required selected manifest missing or unsafe: {path}')


def manifest_paths(repo, selection):
    names = ['devtools-core', 'git-ssh', 'session-zsh']
    if selection['host_desktop_stack'] == 'hyprland':
        platform = selection['host_platform_family']
        names.extend(['devtools-desktop', 'session-core', 'session-shell', 'session-notifications-hokum',
                      f'session-polkit-{platform}',
                      'session-hyprlock-fingerprint' if selection['hyprlock_fingerprint']
                      else 'session-hyprlock-password'])
        if 'battery' in selection['host_capabilities']:
            names.append('session-battery')
        if selection['host_zoom_external']:
            names.append('session-zoom')
    return [repo / 'infra/chezmoi/manifests' / (name + '.manifest') for name in sorted(names)]


def select_manifests(repo, host, inventory=None, *, check_paths=True):
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]*', host):
        raise ValueError('Host must be a literal safe inventory host name')
    snapshot = repo / SNAPSHOT
    if snapshot.is_symlink():
        raise ValueError('Host selection snapshot must not be a symlink')
    frozen = snapshot.exists()
    if frozen:
        data = json.loads(snapshot.read_text())
        if not isinstance(data, dict) or data.get('inventory_hostname') != host:
            raise ValueError('Host selection snapshot does not match selected host')
    elif 'INVENTORY_JSON' in os.environ:
        data = json.loads(os.environ['INVENTORY_JSON'])
    else:
        result = subprocess.run([
            'ansible-inventory', '-i', str(inventory or repo / 'infra/ansible/inventory/hosts.yml'),
            '--host', host], capture_output=True, text=True)
        if result.returncode:
            raise ValueError(f'Unable to resolve inventory host selection: {host}: {result.stderr.strip()}')
        data = json.loads(result.stdout)
    selection = selection_from_data(data, host, frozen=frozen)
    paths = manifest_paths(repo, selection)
    if check_paths:
        validate_manifests(paths)
    return paths, selection
