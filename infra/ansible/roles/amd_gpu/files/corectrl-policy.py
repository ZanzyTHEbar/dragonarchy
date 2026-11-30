#!/usr/bin/env python3
"""Publish one CoreCtrl polkit rule without adopting existing destinations."""

import base64
import json
import os
import stat
import sys


OWNER = "/etc/.dragonarchy-corectrl-policy"
ANCHOR = OWNER + "/90-corectrl.rules"
TARGET = "/etc/polkit-1/rules.d/90-corectrl.rules"
PARENTS = ("/etc", "/etc/polkit-1", "/etc/polkit-1/rules.d")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def lstat(path):
    try:
        return os.lstat(path)
    except FileNotFoundError:
        return None


def safe_parents():
    for path in PARENTS:
        item = lstat(path)
        if item is None:
            continue
        require(stat.S_ISDIR(item.st_mode) and item.st_uid == 0
                and not item.st_mode & 0o022, "unsafe policy parent: " + path)


def read_anchor(expected):
    fd = os.open(ANCHOR, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as source:
        item = os.fstat(source.fileno())
        require(stat.S_ISREG(item.st_mode) and item.st_uid == 0
                and item.st_gid == 0 and stat.S_IMODE(item.st_mode) == 0o644
                and item.st_nlink == 2, "unsafe CoreCtrl policy anchor")
        require(source.read(len(expected) + 1) == expected,
                "owned CoreCtrl policy differs from the declared source")
        return item


def inspect(expected):
    safe_parents()
    owner = lstat(OWNER)
    target = lstat(TARGET)
    if owner is None:
        require(target is None,
                "unowned CoreCtrl rule exists; preserve it for explicit cutover")
        return "absent"

    require(stat.S_ISDIR(owner.st_mode) and owner.st_uid == 0
            and owner.st_gid == 0 and stat.S_IMODE(owner.st_mode) == 0o700,
            "unrecognized CoreCtrl policy owner")
    require(set(os.listdir(OWNER)) == {"90-corectrl.rules"},
            "incomplete or foreign CoreCtrl policy owner; preserve for inspection")
    require(target is not None and stat.S_ISREG(target.st_mode),
            "CoreCtrl target missing or not a regular file; preserve for inspection")
    anchor = read_anchor(expected)
    require((target.st_dev, target.st_ino) == (anchor.st_dev, anchor.st_ino),
            "unowned CoreCtrl rule exists; preserve it for explicit cutover")
    return "owned"


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def ensure_rule_parents():
    safe_parents()
    require(lstat("/etc") is not None, "missing policy parent: /etc")
    for path in PARENTS[1:]:
        safe_parents()
        if lstat(path) is not None:
            continue
        # mkdir refuses a path that appeared since inspection; do not adopt it.
        os.mkdir(path, 0o755)
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fchown(fd, 0, 0)
            os.fchmod(fd, 0o755)
            os.fsync(fd)
        finally:
            os.close(fd)
        sync_dir(os.path.dirname(path))
    safe_parents()


def publish(expected):
    if inspect(expected) == "owned":
        return False
    ensure_rule_parents()
    require(inspect(expected) == "absent", "CoreCtrl policy ownership changed")

    # An interrupted bootstrap is intentionally left for explicit inspection.
    os.mkdir(OWNER, 0o700)
    os.chown(OWNER, 0, 0)
    os.chmod(OWNER, 0o700)
    sync_dir("/etc")
    fd = os.open(ANCHOR, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as output:
        os.fchown(output.fileno(), 0, 0)
        os.fchmod(output.fileno(), 0o644)
        output.write(expected)
        output.flush()
        os.fsync(output.fileno())
    sync_dir(OWNER)
    # link() never replaces a file or symlink that appeared since inspection.
    os.link(ANCHOR, TARGET, follow_symlinks=False)
    sync_dir(os.path.dirname(TARGET))
    require(inspect(expected) == "owned", "CoreCtrl policy publication changed")
    return True


def main():
    require(os.geteuid() == 0, "CoreCtrl policy inspection requires root")
    require(len(sys.argv) == 3 and sys.argv[1] in ("inspect", "apply"),
            "expected inspect or apply and an encoded source")
    expected = base64.b64decode(sys.argv[2], validate=True)
    require(0 < len(expected) <= 16384, "invalid CoreCtrl policy source length")
    if sys.argv[1] == "inspect":
        result = {"state": inspect(expected)}
    else:
        result = {"changed": publish(expected)}
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        print("CoreCtrl policy refused: " + str(error), file=sys.stderr)
        sys.exit(1)
