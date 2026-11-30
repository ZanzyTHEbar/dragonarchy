"""Exercise the installed background setter against disposable home fixtures."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]

with tempfile.TemporaryDirectory(prefix='theme-background-preflight-') as temporary:
    home = Path(temporary)
    config = home / 'config'
    state = home / 'state'
    records = state / 'dragon/theme-manager'
    records.mkdir(parents=True)
    generation = config / 'current/.theme-snapshots/fixture/test-theme'
    generation.mkdir(parents=True)
    (generation.parent / 'source').write_text(str(config / 'themes/test-theme'))
    selection = config / 'current/theme'
    selection.symlink_to(generation)
    background = config / 'current/background'
    before, after = generation / 'before.png', generation / 'after.png'
    for image in (before, after):
        image.touch()
    background.symlink_to(before)
    undo = records / 'prev-background'
    original_undo = b'previous user selection\n'
    undo.write_bytes(original_undo)
    history = records / 'theme-backgrounds.json'

    bin_dir = home / '.local/bin'
    bin_dir.mkdir(parents=True)
    shutil.copy2(ROOT / 'packages/theme-runtime/.local/bin/theme-bootstrap', bin_dir)
    shutil.copy2(ROOT / 'scripts/theme-manager/theme-set-background', bin_dir)
    live = home / '.local/libexec/dragon/theme-manager/lib/live.py'
    live.parent.mkdir(parents=True)
    shutil.copy2(ROOT / 'scripts/theme-manager/lib/live.py', live)
    env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(config), XDG_STATE_HOME=str(state))

    def select():
        return subprocess.run(
            [bin_dir / 'theme-set-background', '--no-gui', after],
            env=env, capture_output=True, text=True, timeout=10,
        )

    def unchanged():
        assert background.readlink() == before
        assert undo.read_bytes() == original_undo

    history.write_text('{"version": 2, "items": {}}')
    result = select()
    assert result.returncode == 1 and 'Unknown theme-backgrounds.json format' in result.stderr, result
    unchanged()
    assert history.read_text() == '{"version": 2, "items": {}}'

    # A valid history does not grant permission to adopt a non-managed theme.
    history.unlink()
    selection.unlink()
    selection.mkdir()
    result = select()
    assert result.returncode == 1 and 'no home is adopted' in result.stderr, result
    unchanged()
    assert selection.is_dir() and not selection.is_symlink()
    assert not history.exists()

    selection.rmdir()
    selection.symlink_to(generation)
    result = select()
    assert result.returncode == 0, result
    assert selection.readlink() == generation
    assert background.readlink() == after
    assert undo.read_text() == str(before) + '\n'
    assert json.loads(history.read_text()) == {'version': 1, 'items': {str(generation): str(after)}}
