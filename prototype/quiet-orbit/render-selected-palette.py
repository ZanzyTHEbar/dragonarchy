#!/usr/bin/env python3
"""Render the managed selected theme to stdout without publishing an import."""

import fcntl
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile


def identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def render():
    config = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
    if not config.is_absolute() or '..' in config.parts:
        raise ValueError('XDG_CONFIG_HOME must be absolute without parent traversal')
    current = config / 'current'
    selection = current / 'theme'
    lock_path = current / '.theme-bootstrap.lock'
    renderer = Path(__file__).resolve().parents[2] / 'scripts/theme-manager/render-quiet-orbit-palette'

    # Never create a lock or write a selection; the managed engine owns both.
    lock_fd = os.open(lock_path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        lock_info = os.fstat(lock_fd)
        if not stat.S_ISREG(lock_info.st_mode) or lock_info.st_uid != os.geteuid() or lock_info.st_nlink != 1:
            raise ValueError('managed theme lock must be a user-owned regular file without hard links')
        fcntl.flock(lock_fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        selected = selection.lstat()
        if not stat.S_ISLNK(selected.st_mode):
            raise ValueError('current theme must be a symlink')
        directory_fd = os.open(selection, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            directory = os.fstat(directory_fd)
            palette_fd = os.open('hyprland-palette.conf', os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=directory_fd)
            try:
                before = os.fstat(palette_fd)
                if not stat.S_ISREG(before.st_mode):
                    raise ValueError('selected palette must be a regular file')
                with os.fdopen(palette_fd, 'rb', closefd=False) as stream:
                    data = stream.read()
                if identity(before) != identity(os.fstat(palette_fd)):
                    raise ValueError('selected palette changed while reading')
                with tempfile.TemporaryDirectory(prefix='quiet-orbit-palette-') as temp:
                    staged = Path(temp) / 'hyprland-palette.conf'
                    staged.write_bytes(data)
                    env = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'HOME': os.environ.get('HOME', '/'), 'TMPDIR': temp}
                    result = subprocess.run(['/bin/bash', str(renderer), str(staged)], env=env, capture_output=True, check=True)
                if (identity(selected) != identity(selection.lstat()) or
                        identity(directory)[:2] != identity(selection.stat())[:2] or
                        identity(before) != identity(os.stat('hyprland-palette.conf', dir_fd=directory_fd, follow_symlinks=False)) or
                        identity(lock_info)[:2] != identity(lock_path.lstat())[:2]):
                    raise ValueError('theme selection or palette changed while rendering')
                return result.stdout
            finally:
                os.close(palette_fd)
        finally:
            os.close(directory_fd)
    finally:
        os.close(lock_fd)


def main():
    if len(sys.argv) != 1:
        print('Usage: render-selected-palette.py', file=sys.stderr)
        return 2
    try:
        output = render()
        sys.stdout.buffer.write(output)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f'quiet-orbit: cannot render selected palette: {error}', file=sys.stderr)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            sys.stderr.buffer.write(error.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
