"""Inventory-owned manifest selection, frozen into isolated remote bundles."""

import json
import os
import re
import subprocess
import sys


SNAPSHOT = 'infra/chezmoi/host-selection.json'
INVENTORY = 'infra/ansible/inventory/hosts.yml'
CONFIG_OPT_INS = ('opencode', 'opencode-v2', 'quiet-orbit', 'typora', 'xournalpp', 'zed', 'zed-ai')
PACKAGE_CONFIGS = ('cargo-gc', 'fastfetch', 'lazygit', 'yazi')


def inventory_json(raw):
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'Duplicate inventory field: {key}')
            result[key] = value
        return result

    return json.loads(raw, object_pairs_hook=unique_object)


def require_literal_host(host):
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]*', host):
        raise ValueError('Host must be a literal safe inventory host name')


def recovery_inventory(inventory, host, *, config=None):
    """Resolve an exact host, not a group or a host pattern."""
    require_literal_host(host)
    env = {key: value for key, value in os.environ.items() if key != 'INVENTORY_JSON'}
    if config is not None:
        env['ANSIBLE_CONFIG'] = str(config)

    def query(*options):
        result = subprocess.run(['ansible-inventory', '-i', str(inventory), *options],
                                env=env, capture_output=True, text=True)
        if result.returncode:
            raise ValueError(f'Unable to resolve recovery inventory for host: {host}')
        return inventory_json(result.stdout)

    def listing(*options):
        data = query('--list', *options)
        meta = data.get('_meta') if isinstance(data, dict) else None
        hostvars = meta.get('hostvars') if isinstance(meta, dict) else None
        if not isinstance(hostvars, dict) or any(not isinstance(v, dict) for v in hostvars.values()):
            raise ValueError('Invalid inventory host listing')
        hosts = set(hostvars)
        groups = set(data) - {'_meta'}
        for name in data.keys() - {'_meta'}:
            group = data[name]
            if not isinstance(group, dict):
                raise ValueError('Invalid inventory group listing')
            for field, result in (('hosts', hosts), ('children', groups)):
                names = group.get(field, [])
                if not isinstance(names, list) or any(not isinstance(n, str) for n in names):
                    raise ValueError('Invalid inventory group listing')
                result.update(names)
        return hosts, groups

    hosts, groups = listing()
    if host not in hosts or host in groups:
        raise ValueError('Recovery requires an exact inventory host that is not also a group')
    limited, _ = listing('--limit', host)
    if limited != {host}:
        raise ValueError('Recovery inventory limit must select exactly the requested host')
    data = query('--host', host)
    if not isinstance(data, dict):
        raise ValueError('Invalid recovery inventory host variables')
    return data


def recovery_tuple(repo, data, user):
    result = subprocess.run(
        [sys.executable, str(repo / 'scripts/lib/target-tuple.py'), 'resolve', user],
        env={**os.environ, 'INVENTORY_JSON': json.dumps(data)}, capture_output=True, text=True)
    if result.returncode:
        raise ValueError(f'Unable to resolve recovery target tuple: {result.stderr.strip()}')
    return result.stdout.rstrip('\n').split('\t')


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
    zoom = data.get('host_zoom_external') if frozen else data.get('host_zoom_external', False)
    if type(zoom) is not bool or (zoom and stack != 'hyprland'):
        raise ValueError('host_zoom_external must be boolean and requires hyprland when enabled')
    capabilities = selected_capabilities(data, require_explicit=frozen or stack == 'hyprland')
    fingerprint = data.get('hyprlock_fingerprint', False)
    if type(fingerprint) is not bool or (fingerprint and
            (stack != 'hyprland' or 'fingerprint' not in capabilities)):
        raise ValueError('hyprlock_fingerprint requires Hyprland and the fingerprint device capability')
    if frozen and stack == 'hyprland' and (
            type(data.get('hyprlock_fingerprint_contract')) is not int
            or data['hyprlock_fingerprint_contract'] != 1):
        raise ValueError('Rebuild the frozen fingerprint selection from explicit inventory')

    def names(field, allowed=None):
        values = data.get(field) if frozen else data.get(field, [])
        if (not isinstance(values, list)
                or any(not isinstance(v, str) or not re.fullmatch(r'[a-z][a-z0-9_-]*', v)
                       for v in values)
                or len(set(values)) != len(values)
                or (allowed is not None and any(v not in allowed for v in values))):
            raise ValueError(f'{field} must be an explicit list of unique supported names')
        return set(values)

    selection = {'inventory_hostname': host, 'host_desktop_stack': stack,
                 'host_capabilities': capabilities, 'host_zoom_external': zoom}
    configs = names('host_config_opt_ins', CONFIG_OPT_INS)
    if configs & {'opencode-v2', 'quiet-orbit'}:
        platform, role = data.get('host_platform_family'), data.get('host_role')
        if (host, stack, platform, role) != ('dev-vm', 'none', 'debian', 'server'):
            name = 'Quiet Orbit' if 'quiet-orbit' in configs else 'OpenCode V2'
            raise ValueError(f'{name} requires the headless Debian dev-vm server profile')
        selection.update(host_platform_family=platform, host_role=role)
    if 'quiet-orbit' in configs:
        if data.get('display_manager') != 'none':
            raise ValueError('Quiet Orbit requires display_manager: none')
        selection['display_manager'] = 'none'
    if {'opencode', 'opencode-v2'} <= configs:
        raise ValueError('OpenCode V1 and V2 selections are mutually exclusive')
    if host == 'dev-vm' and 'opencode' in configs:
        raise ValueError('The dev-vm profile selects OpenCode only through the opencode-v2 opt-in')
    if frozen:
        package_configs = names('package_config_selection', PACKAGE_CONFIGS)
        if 'cargo-gc' in package_configs and (host != 'dev-vm' or stack != 'none'):
            raise ValueError('Frozen Cargo-GC selection requires the headless dev-vm profile')
        if package_configs & {'fastfetch', 'yazi'} and stack != 'hyprland':
            raise ValueError('Frozen Fastfetch and Yazi selections require Hyprland')
    else:
        profiles = names('host_profile_packages')
        if host != 'dev-vm' and 'dev_vm_toolchain' in profiles:
            configs.add('opencode')
        platform = data.get('host_platform_family')
        package_configs = set()
        if (host == 'dev-vm' and stack == 'none' and platform == 'debian'
                and data.get('host_role') == 'server' and 'dev_vm_toolchain' in profiles):
            package_configs.add('cargo-gc')
        if platform == 'arch' and 'core_cli' in profiles:
            package_configs.add('lazygit')
        if platform == 'debian' and 'dev' in profiles:
            package_configs.add('lazygit')
        if stack == 'hyprland':
            if 'hyprland_session' in profiles:
                package_configs.add('yazi')
            if ((platform == 'arch' and 'core_cli' in profiles) or
                    (platform == 'debian' and 'hyprland_session' in profiles)):
                package_configs.add('fastfetch')
    if 'zed-ai' in configs and 'zed' not in configs:
        raise ValueError('zed-ai requires a separate explicit zed opt-in')
    if stack != 'hyprland' and configs - {'opencode', 'opencode-v2', 'quiet-orbit'}:
        raise ValueError('Zed, Typora and Xournal++ configuration requires Hyprland')
    selection['host_config_opt_ins'] = sorted(configs)
    selection['package_config_selection'] = sorted(package_configs)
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
    configs = selection['host_config_opt_ins']
    names.extend(f'app-{name}' for name in selection['package_config_selection'])
    if 'opencode-v2' in configs:
        names.append('app-opencode-v2')
    else:
        names.append('app-opencode' if 'opencode' in configs else 'app-opencode-disabled')
    names.extend(f'app-{name}' for name in ('typora', 'xournalpp') if name in configs)
    if 'zed' in configs:
        names.append('app-zed-ai' if 'zed-ai' in configs else 'app-zed')
    hyprland = selection['host_desktop_stack'] == 'hyprland'
    quiet_orbit = 'quiet-orbit' in configs
    if hyprland or quiet_orbit:
        platform = selection['host_platform_family']
        names.extend(['devtools-desktop', 'session-core', 'session-shell', 'session-notifications-hokum',
                      f'session-polkit-{platform}',
                      'session-hyprlock-fingerprint' if hyprland and selection['hyprlock_fingerprint']
                      else 'session-hyprlock-password'])
        if platform == 'debian':
            names.append('session-autostart-debian')
    if hyprland:
        names.append('session-notifications-hokum-dbus')
        if 'battery' in selection['host_capabilities']:
            names.append('session-battery')
        if selection['host_zoom_external']:
            names.append('session-zoom')
    if quiet_orbit:
        names.append('session-quiet-orbit')
    return [repo / 'infra/chezmoi/manifests' / (name + '.manifest') for name in sorted(names)]


def frozen_selection(repo, host):
    snapshot = repo / SNAPSHOT
    if snapshot.is_symlink():
        raise ValueError('Host selection snapshot must not be a symlink')
    if not snapshot.exists():
        return None
    if not snapshot.is_file():
        raise ValueError('Host selection snapshot must be a regular file')
    data = inventory_json(snapshot.read_text())
    if not isinstance(data, dict) or data.get('inventory_hostname') != host:
        raise ValueError('Host selection snapshot does not match selected host')
    return data


def select_manifests(repo, host, inventory=None, *, check_paths=True):
    require_literal_host(host)
    data = frozen_selection(repo, host)
    frozen = data is not None
    if not frozen and 'INVENTORY_JSON' in os.environ:
        data = inventory_json(os.environ['INVENTORY_JSON'])
    elif not frozen:
        result = subprocess.run([
            'ansible-inventory', '-i', str(inventory or repo / INVENTORY),
            '--host', host], capture_output=True, text=True)
        if result.returncode:
            raise ValueError(f'Unable to resolve inventory host selection: {host}: {result.stderr.strip()}')
        data = inventory_json(result.stdout)
    selection = selection_from_data(data, host, frozen=frozen)
    paths = manifest_paths(repo, selection)
    if check_paths:
        validate_manifests(paths)
    return paths, selection
