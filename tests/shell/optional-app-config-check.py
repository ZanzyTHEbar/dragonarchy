"""Offline inventory/loader checks; no app launch or plugin bootstrap."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'infra/chezmoi/lib'))
from host_selection import inventory_json, manifest_paths, selection_from_data
from sync_manifest import plan


class Selection(unittest.TestCase):
    desktop = {'host_desktop_stack': 'hyprland', 'host_platform_family': 'arch', 'host_capabilities': [],
               'host_profile_packages': ['core_cli', 'hyprland_session']}

    def test_malformed_duplicate_unknown_and_incomplete(self):
        for raw in (None, 'opencode', ['zed', 'zed'], ['zed-ai'], ['Zed'], ['zed '], ['wayle'], [True]):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                selection_from_data({**self.desktop, 'host_config_opt_ins': raw}, 'fixture')
        with self.assertRaisesRegex(ValueError, 'Duplicate inventory field'):
            inventory_json('{"host_config_opt_ins":[],"host_config_opt_ins":["zed"]}')
        selection = selection_from_data(self.desktop, 'fixture')
        for key, invalid in (('host_config_opt_ins', ['opencode', 'opencode']),
                             ('package_config_selection', ['unknown']),
                             ('host_zoom_external', None),
                             ('hyprlock_fingerprint_contract', True)):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    selection_from_data({k: v for k, v in selection.items() if k != key}, 'fixture', frozen=True)
                with self.assertRaises(ValueError):
                    selection_from_data({**selection, key: invalid}, 'fixture', frozen=True)

    def test_optional_variants_and_profile_implied_activation(self):
        def entries(data, host='fixture'):
            selection = selection_from_data(data, host)
            self.assertEqual(selection_from_data(selection, host, frozen=True), selection)
            manifests = manifest_paths(ROOT, selection)
            return plan(ROOT, manifests, host, Path(tempfile.gettempdir()) / 'not-created')[0]

        off = entries(self.desktop)
        self.assertNotIn('dot_config/zed/settings.json', off)
        self.assertEqual(off['dot_config/dragon/activation/opencode'][0].read_text(),
                         'dragonarchy-opencode-disabled-v1\n')
        self.assertNotIn('dot_config/opencode/opencode.json', off)
        self.assertNotIn('dot_config/nvim/lua/custom/plugins/opencode.lua', off)
        self.assertNotIn('dot_config/zsh/functions/opencode-utils.zsh', off)
        selected = entries({**self.desktop, 'host_config_opt_ins': ['xournalpp', 'zed', 'typora']})
        settings = json.loads(selected['dot_config/zed/settings.json'][0].read_text())
        self.assertIs(settings['disable_ai'], True)
        self.assertIs(settings['show_edit_predictions'], False)
        self.assertFalse(set(settings) & {'agent', 'agent_servers', 'edit_predictions', 'session'})
        self.assertIn('dot_config/Typora/themes/ia_typora.css', selected)
        self.assertNotIn('dot_config/Typora/themes/ia_typora_night.css', selected)
        self.assertIn('dot_config/dragon/defaults/xournalpp/settings.xml', selected)
        self.assertNotIn('dot_config/xournalpp/settings.xml', selected)
        ai = entries({**self.desktop, 'host_config_opt_ins': ['zed-ai', 'zed']})
        self.assertIn('"disable_ai": false', ai['dot_config/zed/settings.json'][0].read_text())
        headless = {'host_desktop_stack': 'none', 'host_platform_family': 'debian',
                    'host_profile_packages': ['core_cli', 'dev', 'dev_vm_toolchain']}
        enabled = entries(headless, 'not-a-hostname-special-case')
        self.assertEqual(enabled['dot_config/dragon/activation/opencode'][0].read_text(),
                         'dragonarchy-opencode-enabled-v1\n')
        self.assertIn('dot_config/opencode/opencode.json', enabled)
        self.assertIn('dot_config/opencode/tui.json', enabled)
        self.assertIn('dot_config/opencode/agent/ask.md', enabled)
        self.assertIn('dot_config/opencode/command/actions.md', enabled)
        self.assertNotIn('dot_config/opencode/cli.json', enabled)
        self.assertNotIn('dot_config/opencode/agents', enabled)
        self.assertNotIn('dot_config/opencode/commands', enabled)
        self.assertIn('dot_config/dragon/opencode/nvim/codecompanion.lua', enabled)
        self.assertIn('dot_config/dragon/opencode/zsh/attach.zsh', enabled)
        self.assertFalse(any(path.startswith('dot_config/dragon/opencode/darwin') for path in enabled))
        self.assertIn('dot_config/lazygit/empty_config.yml', set(enabled))
        self.assertNotIn('dot_config/yazi', enabled)
        self.assertNotIn('dot_config/fastfetch', enabled)
        self.assertNotIn('dot_config/opencode/opencode.json',
                         entries({**headless, 'host_profile_packages': ['core_cli']}, 'dev-vm'))
        arch_core = entries({'host_desktop_stack': 'none', 'host_platform_family': 'arch',
                             'host_profile_packages': ['core_cli']})
        self.assertIn('dot_config/lazygit/empty_config.yml', set(arch_core))
        self.assertNotIn('dot_config/fastfetch', arch_core)
        self.assertNotIn('dot_config/yazi', arch_core)

    def test_explicit_v2_selection_is_exclusive_and_frozen_only_for_dev_vm(self):
        dev_vm = {'host_desktop_stack': 'none', 'host_platform_family': 'debian', 'host_role': 'server',
                  'host_profile_packages': ['core_cli', 'dev', 'dev_vm_toolchain']}
        off = selection_from_data(dev_vm, 'dev-vm')
        self.assertIn('app-opencode-disabled', {p.stem for p in manifest_paths(ROOT, off)})
        self.assertEqual(off['host_config_opt_ins'], [])
        with self.assertRaisesRegex(ValueError, 'through the opencode-v2 opt-in'):
            selection_from_data({**dev_vm, 'host_config_opt_ins': ['opencode']}, 'dev-vm')

        selected = {**dev_vm, 'host_config_opt_ins': ['opencode-v2']}
        frozen = selection_from_data(selected, 'dev-vm')
        self.assertEqual(selection_from_data(frozen, 'dev-vm', frozen=True), frozen)
        self.assertEqual({p.stem for p in manifest_paths(ROOT, frozen)}, {
            'app-cargo-gc', 'app-lazygit', 'app-opencode-v2', 'devtools-core', 'git-ssh', 'session-zsh',
        })
        for data, is_frozen in ((selected, False), (frozen, True)):
            with self.assertRaisesRegex(ValueError, 'headless Debian dev-vm server'):
                selection_from_data(data, 'microdragon', frozen=is_frozen)
            for field, value in (('host_desktop_stack', 'hyprland'), ('host_platform_family', 'arch'),
                                 ('host_role', 'desktop'), ('host_role', None)):
                with self.subTest(field=field, value=value, frozen=is_frozen):
                    with self.assertRaisesRegex(ValueError, 'headless Debian dev-vm server'):
                        selection_from_data({**data, field: value, 'host_capabilities': [],
                                             'hyprlock_fingerprint_contract': 1}, 'dev-vm', frozen=is_frozen)
            with self.assertRaisesRegex(ValueError, 'mutually exclusive'):
                selection_from_data({**data, 'host_config_opt_ins': ['opencode', 'opencode-v2']},
                                    'dev-vm', frozen=is_frozen)

    def test_darwin_opencode_package_stages_only_managed_files(self):
        package = ROOT / 'packages/opencode-v2/darwin'
        base = package / '.config/opencode'
        renderer = package / 'opencode_payload.py'
        with tempfile.TemporaryDirectory() as work:
            output = Path(work) / 'payload'
            subprocess.run([sys.executable, '-IB', renderer, output], cwd=ROOT, check=True,
                           capture_output=True, timeout=10)
            config = output / '.config/opencode'
            expected = json.loads((base / 'opencode.json').read_text())
            expected.update(shell='/bin/zsh', update='disable')
            self.assertEqual(json.loads((config / 'opencode.json').read_text()), expected)
            self.assertEqual(set(p.name for p in config.iterdir()),
                             {'opencode.json', 'AGENTS.md', 'agents', 'commands', 'skills'})
            self.assertTrue((config / 'agents/coordinator.md').is_file())
            self.assertTrue((config / 'commands/ponytail.md').is_file())
            self.assertTrue((config / 'skills/impeccable/reference/adapt.native.md').is_file())
            launcher = config / 'skills/impeccable/scripts/impeccable'
            self.assertEqual(launcher.stat().st_mode & 0o777, 0o700)
            self.assertFalse((config / 'skills/workmux').exists())
            self.assertFalse((config / 'skills/kernel-calculus/README.md').exists())
            self.assertEqual((output / '.config/dragon/opencode/defaults/cli.json').read_bytes(),
                             (base / 'cli.json').read_bytes())
            self.assertEqual((output / '.config/dragon/activation/opencode').read_bytes(),
                             b'dragonarchy-opencode-enabled-v1\n')


class Loader(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        self.home_config = self.home / '.config'
        self.marker = self.home_config / 'dragon/activation/opencode'
        self.marker.parent.mkdir(parents=True)
        self.env = {'HOME': str(self.home), 'PATH': '/usr/bin:/bin', 'XDG_DATA_HOME': str(self.home / 'data'),
                    'TMPDIR': str(self.home), 'LC_ALL': 'C.UTF-8'}
        (self.home / 'data/zinit/zinit.git').mkdir(parents=True)

    def write(self, relative, value):
        target = self.home / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(value)
        return target

    def states(self):
        yield 'off'
        self.marker.write_text('dragonarchy-opencode-disabled-v1\n')
        yield 'off'
        self.marker.write_text('dragonarchy-opencode-enabled-v1\n\n')
        yield 'off'
        self.marker.write_text('dragonarchy-opencode-enabled-v1\n')
        self.marker.rename(self.marker.with_name('enabled'))
        self.marker.symlink_to('enabled')
        yield 'off'
        self.marker.unlink()
        self.marker.write_text('dragonarchy-opencode-enabled-v1\n')
        yield 'v1'
        self.marker.write_text('dragonarchy-opencode-v2-enabled-v1\n\n')
        yield 'off'
        self.marker.write_text('dragonarchy-opencode-v2-enabled-v1\n')
        yield 'v2'

    def test_zsh_gates_old_slots_and_keeps_personal_module(self):
        zsh = ROOT / 'packages/zsh'
        shutil.copyfile(zsh / '.zshenv', self.home / '.zshenv')
        shutil.copyfile(zsh / '.zshrc', self.home / '.zshrc')
        self.write('.config/zsh/functions/opencode-utils.zsh', 'print OLD_ATTACH\n')
        self.write('.config/zsh/opencode.completions.zsh', 'print OLD_COMPLETE\n')
        self.write('.config/zsh/functions/personal.zsh', 'print PERSONAL\n')
        self.write('.config/dragon/opencode/zsh/attach.zsh', 'print MANAGED_ATTACH\n')
        self.write('.config/dragon/opencode/zsh/completion.zsh', 'print MANAGED_COMPLETE\n')
        shutil.copyfile(zsh / '.config/zsh/functions/misc-utils.zsh',
                        self.home_config / 'zsh/functions/misc-utils.zsh')
        command = ('zsh -ic \'print "vars:${OPENCODE_EXPERIMENTAL-unset}:$+functions[ops]"; '
                   '[[ ":$PATH:" != *":$HOME/.opencode/bin:"* ]] || print MANAGED_PATH; true\'')
        for state in self.states():
            out = subprocess.run(['script', '-qefc', command, '/dev/null'], cwd=self.home, env=self.env,
                                 capture_output=True, text=True, check=True, timeout=10).stdout
            self.assertNotIn('OLD_', out)
            self.assertIn('PERSONAL', out)
            self.assertIn('vars:0:1' if state == 'v1' else 'vars:unset:0', out)
            for marker in ('MANAGED_ATTACH', 'MANAGED_COMPLETE'):
                self.assertEqual(marker in out, state == 'v1')
            self.assertEqual('MANAGED_PATH' in out, state != 'off')

    def test_nvim_gates_old_slots_without_loading_plugins(self):
        fake = self.write('bin/opencode', '#!/bin/sh\nexit 99\n')
        fake.chmod(0o755)
        repo = ROOT / 'packages/nvim/.config/nvim'
        self.write('.config/nvim/lua/custom/plugins/opencode.lua', 'error("legacy OpenCode slot")')
        self.write('.config/nvim/lua/custom/plugins/codecompanion/init.lua', 'error("legacy companion slot")')
        self.write('.config/nvim/lua/custom/plugins/init.lua', 'return { "fixture/personal-init" }')
        self.write('.config/nvim/lua/custom/plugins/personal.lua', 'return {}')
        self.write('.config/dragon/opencode/nvim/opencode.lua', 'return {"managed-opencode"}')
        self.write('.config/dragon/opencode/nvim/codecompanion.lua', 'return {"managed-codecompanion"}')
        script = self.write('check.lua', '''
vim.opt.runtimepath:prepend(vim.env.HOME .. '/.config/nvim')
vim.opt.runtimepath:append(vim.env.DRAGON_TEST_NVIM)
local specs = require('dragon_plugins').imports()
local names = {}
for _, spec in ipairs(specs) do
  names[#names + 1] = type(spec.import) == 'string' and spec.import or spec.import()[1]
end
io.write(table.concat(names, '\\n'))
''')
        env = dict(self.env, DRAGON_TEST_NVIM=str(repo))
        for state in self.states():
            for executable in (False, True):
                result = subprocess.run(['nvim', '--headless', '-u', 'NONE', '-i', 'NONE', '-l', str(script)],
                                        env=dict(env, PATH=(str(fake.parent) + ':' if executable else '') +
                                                 self.env['PATH']), cwd=self.home, check=True,
                                        capture_output=True, text=True, timeout=10)
                names = set(result.stdout.splitlines())
                self.assertTrue({'custom.plugins.personal', 'custom.plugins.init', 'custom.plugins.snacks'} <= names)
                self.assertFalse({'custom.plugins.opencode', 'custom.plugins.codecompanion'} & names)
                self.assertEqual({'managed-opencode', 'managed-codecompanion'} <= names, state == 'v1' and executable)


if __name__ == '__main__':
    unittest.main()
