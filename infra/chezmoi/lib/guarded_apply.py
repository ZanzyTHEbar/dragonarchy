"""Serialize the existing apply and post-apply actions with explicit exchanges.

This is not target ownership or authorization for an existing home.
"""

import argparse
import os
from pathlib import Path
import pwd
import subprocess
import sys

from sync_engine import Transaction
from sync_manifest import require, source_root
from target_exchange import source_lock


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('user', 'home', 'source'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--desktop-stack', choices=('none', 'hyprland'), required=True)
    parser.add_argument('--zoom-external', action='store_true')
    parser.add_argument('--preflight-only', action='store_true')
    args = parser.parse_args()
    identity = validate_identity(args)
    if args.preflight_only:
        return
    home = Path(args.home)
    source = Path(args.source)
    with source_lock(identity, target_absence='required'):
        require(validate_identity(args) == identity, 'Apply identity changed while acquiring the lock')
        tx = Transaction(source)
        tx.check_cutover()
        tx.check_target_cutover()
        tx.validate()
        tx.read()
        require(tx.status == 'complete' and source.is_dir()
                and not tx.stage.exists() and not tx.backup.exists(),
                'Source transaction is not complete; retain and inspect before apply')
        subprocess.run(['chezmoi', '--source', str(source), '--destination', str(home), 'apply'],
                       check=True)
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
