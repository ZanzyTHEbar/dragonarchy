#!/usr/bin/env python3
"""Own only the SDDM theme drop-in; preserve foreign administrator files."""

import ctypes
import errno
import fcntl
import hashlib
import json
import os
import re
import stat
import sys
import uuid


STATE = "/etc/.dragon-sddm-config"
DROPINS = "/etc/sddm.conf.d"
TARGET = DROPINS + "/10-theme.conf"
ID = re.compile(r"^[0-9a-f]{32}$")
THEME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def valid_identity(value):
    return (isinstance(value, list) and len(value) == 2
            and all(type(part) is int and part >= 0 for part in value))


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def rename_noreplace(source, destination):
    libc = ctypes.CDLL(None, use_errno=True)
    try:
        rename = libc.renameat2
    except AttributeError as exc:
        raise ValueError("renameat2 is required for config bootstrap") from exc
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                       ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(-100, os.fsencode(source), -100, os.fsencode(destination), 1) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), destination)


def directory(path, mode):
    s = os.lstat(path)
    require(stat.S_ISDIR(s.st_mode) and s.st_uid == 0 and s.st_gid == 0
            and stat.S_IMODE(s.st_mode) == mode, "unsafe directory: " + path)
    return [s.st_dev, s.st_ino]


def lock_identity(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        s = os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and s.st_gid == 0
                and stat.S_IMODE(s.st_mode) == 0o600 and s.st_nlink == 1,
                "unsafe config owner lock")
        return [s.st_dev, s.st_ino]
    finally:
        os.close(fd)


def mount_id(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        with open("/proc/self/fdinfo/%d" % fd, encoding="ascii") as source:
            for line in source:
                if line.startswith("mnt_id:"):
                    return int(line.split(":", 1)[1])
        raise ValueError("mount identity unavailable: " + path)
    finally:
        os.close(fd)


def read_json(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as source:
        s = os.fstat(source.fileno())
        require(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and s.st_gid == 0
                and stat.S_IMODE(s.st_mode) == 0o600, "unsafe state record: " + path)
        data = source.read(1024 * 1024 + 1)
    require(len(data) <= 1024 * 1024, "oversized state record")

    def unique(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, "duplicate state key")
            value[key] = item
        return value

    return json.loads(data, object_pairs_hook=unique)


def create_json(path, value):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as output:
        output.write((json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode())
        output.flush()
        os.fsync(output.fileno())
    sync_dir(os.path.dirname(path))


def bootstrap():
    directory("/etc", 0o755)
    directory(DROPINS, 0o755)
    if not os.path.lexists(STATE):
        require(not os.path.lexists(TARGET), "foreign configuration destination")
        candidate = "/etc/.dragon-sddm-bootstrap-" + uuid.uuid4().hex
        os.mkdir(candidate, 0o700)
        for name in ("anchors", "links", "records", "journals"):
            child = candidate + "/" + name
            os.mkdir(child, 0o700)
            sync_dir(child)
        fd = os.open(candidate + "/lock",
                     os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        owner = {"version": 1, "etc": directory("/etc", 0o755),
                 "dropins": directory(DROPINS, 0o755),
                 "state": directory(candidate, 0o700),
                 "lock": lock_identity(candidate + "/lock"),
                 "children": {name: directory(candidate + "/" + name, 0o700)
                              for name in ("anchors", "links", "records", "journals")}}
        require(mount_id("/etc") == mount_id(DROPINS) == mount_id(candidate),
                "config owner requires one mount")
        create_json(candidate + "/owner.json", owner)
        sync_dir(candidate)
        try:
            rename_noreplace(candidate, STATE)
        except OSError as error:
            if error.errno != errno.EEXIST:
                raise
            # A competing candidate may have won; preserve this orphan.
        sync_dir("/etc")
    check_owner()


def check_owner():
    directory(STATE, 0o700)
    owner = read_json(STATE + "/owner.json")
    require(isinstance(owner, dict) and
            set(owner) == {"version", "etc", "dropins", "state", "lock", "children"}
            and type(owner["version"]) is int and owner["version"] == 1
            and all(valid_identity(owner[key]) for key in ("etc", "dropins", "state")),
            "invalid configuration owner")
    require(owner["lock"] == lock_identity(STATE + "/lock"), "config owner lock changed")
    require(owner["etc"] == directory("/etc", 0o755)
            and owner["dropins"] == directory(DROPINS, 0o755)
            and owner["state"] == directory(STATE, 0o700), "config parent changed")
    require(isinstance(owner["children"], dict)
            and set(owner["children"]) == {"anchors", "links", "records", "journals"},
            "invalid configuration state directories")
    mount = mount_id(STATE)
    require(mount == mount_id("/etc") == mount_id(DROPINS), "config mount changed")
    for name in ("anchors", "links", "records", "journals"):
        path = STATE + "/" + name
        require(valid_identity(owner["children"][name])
                and owner["children"][name] == directory(path, 0o700)
                and mount_id(path) == mount, "config state directory changed: " + name)


def current():
    path = STATE + "/current"
    if not os.path.lexists(path):
        return None
    s = os.lstat(path)
    require(stat.S_ISLNK(s.st_mode) and s.st_uid == 0 and s.st_gid == 0,
            "invalid config current pointer")
    value = os.readlink(path)
    require(ID.fullmatch(value), "invalid config current ID")
    return value


def pending():
    path = STATE + "/restart-pending"
    if not os.path.lexists(path):
        return None
    s = os.lstat(path)
    require(stat.S_ISLNK(s.st_mode) and s.st_uid == 0 and s.st_gid == 0,
            "invalid config restart marker")
    value = os.readlink(path)
    require(ID.fullmatch(value), "invalid config restart token")
    return value


def mark_pending():
    pending()
    token = uuid.uuid4().hex
    path = STATE + "/restart-next-" + token
    os.symlink(token, path)
    sync_dir(STATE)
    os.replace(path, STATE + "/restart-pending")
    sync_dir(STATE)


def acknowledge(token):
    require(ID.fullmatch(token) and not os.path.lexists(STATE + "/journal"),
            "cannot acknowledge invalid token or pending config journal")
    require(pending() == token, "config restart token changed; retry convergence")
    os.unlink(STATE + "/restart-pending")
    sync_dir(STATE)
    return {"acknowledged": True}


def same(path, identity):
    try:
        s = os.lstat(path)
    except FileNotFoundError:
        return identity is None
    return (identity is not None and stat.S_ISREG(s.st_mode)
            and [s.st_dev, s.st_ino] == identity)


def record(gen):
    require(isinstance(gen, str) and ID.fullmatch(gen), "invalid config generation ID")
    item = read_json(STATE + "/records/" + gen + ".json")
    require(isinstance(item, dict) and
            set(item) == {"version", "id", "theme", "identity", "mtime", "xattrs", "sha256"}
            and type(item["version"]) is int and item["version"] == 1
            and item["id"] == gen and isinstance(item["theme"], str)
            and THEME.fullmatch(item["theme"])
            and valid_identity(item["identity"])
            and type(item["mtime"]) is int and isinstance(item["xattrs"], dict)
            and all(isinstance(key, str) and isinstance(value, str)
                    and re.fullmatch(r"(?:[0-9a-f]{2})*", value)
                    for key, value in item["xattrs"].items())
            and isinstance(item["sha256"], str) and
            re.fullmatch(r"[0-9a-f]{64}", item["sha256"]), "invalid config generation record")
    path = STATE + "/anchors/" + gen
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        s = os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and [s.st_dev, s.st_ino] == item["identity"]
                and s.st_uid == 0 and s.st_gid == 0 and stat.S_IMODE(s.st_mode) == 0o644
                and s.st_nlink in (1, 2) and s.st_mtime_ns == item["mtime"],
                "config anchor identity or metadata changed")
        data = os.read(fd, 1024 * 1024 + 1)
        attributes = {key: os.getxattr(path, key, follow_symlinks=False).hex()
                      for key in sorted(os.listxattr(path, follow_symlinks=False))}
        require(data == ("[Theme]\nCurrent=" + item["theme"] + "\n").encode("ascii")
                and hashlib.sha256(data).hexdigest() == item["sha256"]
                and attributes == item["xattrs"], "managed config contents changed")
    finally:
        os.close(fd)
    return item


def inspect_file(path, vendor=False):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(path, flags)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("not a regular file")
        with os.fdopen(fd, "rb") as source:
            fd = -1
            data = source.read(1024 * 1024 + 1)
    finally:
        if fd != -1:
            os.close(fd)
    if len(data) > 1024 * 1024 or any(
        byte < 32 and byte not in (9, 10, 13) for byte in data
    ):
        raise ValueError("unsupported configuration")
    # Restrict parsing to ASCII so Python and Qt whitespace/UTF-8 handling
    # cannot disagree on a section or key. Never print configuration contents.
    text = data.decode("ascii")
    section = "General"
    for line in text.split("\n"):
        line = line.split("#", 1)[0].strip()
        if "=" in line:
            key, value = (part.strip() for part in line.split("=", 1))
            if section == "Theme":
                if vendor and key == "ThemeDir" and value != "/usr/share/sddm/themes":
                    raise ValueError("system theme directory conflicts")
                if not vendor and key in ("Current", "ThemeDir"):
                    raise ValueError("foreign theme selection")
        elif line.startswith("[") and line.endswith("]"):
            section = line[1:-1]


def inspect_admin_file(path, vendor=False):
    try:
        inspect_file(path, vendor=vendor)
    except (OSError, UnicodeError, ValueError) as exc:
        raise ValueError(f"{path!r}: {type(exc).__name__}") from exc


def scan_foreign():
    # SDDM's v0.21 CMake defaults use <prefix>/lib/sddm/sddm.conf.d.
    # Build-time overrides are possible; these two paths cannot prove the
    # compiled paths on an unqualified target.
    for root in ("/usr/lib/sddm/sddm.conf.d", "/usr/local/lib/sddm/sddm.conf.d"):
        if not os.path.lexists(root):
            continue
        directory(root, 0o755)
        with os.scandir(root) as entries:
            for entry in entries:
                if entry.name.startswith("."):
                    continue
                info = entry.stat(follow_symlinks=False)
                if stat.S_ISDIR(info.st_mode):
                    continue
                inspect_admin_file(entry.path, vendor=True)
    if os.path.lexists("/etc/sddm.conf"):
        inspect_admin_file("/etc/sddm.conf")
    if os.path.lexists(DROPINS):
        directory(DROPINS, 0o755)
        with os.scandir(DROPINS) as entries:
            for entry in entries:
                if entry.name.startswith(".") or entry.name == "10-theme.conf":
                    continue
                info = entry.stat(follow_symlinks=False)
                if stat.S_ISDIR(info.st_mode):
                    continue
                inspect_admin_file(entry.path)


def recover():
    path = STATE + "/journal"
    if not os.path.lexists(path):
        return False
    journal = read_json(path)
    require(isinstance(journal, dict) and
            set(journal) == {"version", "old", "new", "old_identity", "new_identity"}
            and type(journal["version"]) is int and journal["version"] == 1
            and isinstance(journal["new"], str) and ID.fullmatch(journal["new"])
            and (journal["old"] is None or
                 (isinstance(journal["old"], str) and ID.fullmatch(journal["old"])))
            and (journal["old_identity"] is None or valid_identity(journal["old_identity"]))
            and valid_identity(journal["new_identity"])
            and journal["old"] != journal["new"], "invalid config journal")
    old, new = journal["old"], journal["new"]
    s = os.lstat(path)
    anchored = os.lstat(STATE + "/journals/" + new + ".json")
    require(stat.S_ISREG(s.st_mode) and (s.st_dev, s.st_ino) ==
            (anchored.st_dev, anchored.st_ino) and s.st_nlink == 2,
            "config journal anchor changed")
    require(current() in (old, new), "config pointer conflicts with journal")
    old_record = record(old) if old is not None else None
    new_record = record(new)
    before = old_record["identity"] if old_record else None
    after = new_record["identity"]
    require(journal["old_identity"] == before and journal["new_identity"] == after,
            "config journal identities changed")
    temporary = STATE + "/links/" + new
    require(same(TARGET, before) or same(TARGET, after), "foreign config destination")
    require(not os.path.lexists(temporary) or same(temporary, after),
            "foreign temporary config link")
    mark_pending()
    if not same(TARGET, after):
        check_owner()
        require(same(TARGET, before), "config destination changed")
        anchor = STATE + "/anchors/" + new
        if old is None:
            os.link(anchor, TARGET, follow_symlinks=False)
        else:
            if not os.path.lexists(temporary):
                os.link(anchor, temporary, follow_symlinks=False)
                sync_dir(STATE + "/links")
            require(same(temporary, after) and same(TARGET, before),
                    "config publication identity changed")
            os.replace(temporary, TARGET)
        sync_dir(DROPINS)
    pointer = STATE + "/current-next"
    if current() != new:
        if not os.path.lexists(pointer):
            os.symlink(new, pointer)
            sync_dir(STATE)
        require(os.path.islink(pointer) and os.readlink(pointer) == new,
                "ambiguous config current pointer")
        os.replace(pointer, STATE + "/current")
        sync_dir(STATE)
    else:
        require(not os.path.lexists(pointer), "ambiguous pending config pointer")
    os.unlink(path)
    sync_dir(STATE)
    return True


def preflight():
    scan_foreign()
    if not os.path.lexists(STATE):
        require(not os.path.lexists(TARGET), "foreign config destination")
        return {"recovered": False}
    recovered = recover()
    gen = current()
    expected = record(gen)["identity"] if gen is not None else None
    require(same(TARGET, expected), "foreign or missing config destination")
    return {"recovered": recovered}


def publish(theme):
    require(THEME.fullmatch(theme), "invalid SDDM theme")
    scan_foreign()
    recovered = recover()
    gen = current()
    old = record(gen) if gen is not None else None
    require(same(TARGET, old["identity"] if old else None),
            "foreign or missing config destination")
    if old is not None and old["theme"] == theme:
        return {"changed": recovered}
    new = uuid.uuid4().hex
    data = ("[Theme]\nCurrent=" + theme + "\n").encode("ascii")
    path = STATE + "/anchors/" + new
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    with os.fdopen(fd, "wb") as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())
        s = os.fstat(output.fileno())
    sync_dir(STATE + "/anchors")
    attrs = {key: os.getxattr(path, key, follow_symlinks=False).hex()
             for key in sorted(os.listxattr(path, follow_symlinks=False))}
    item = {"version": 1, "id": new, "theme": theme,
            "identity": [s.st_dev, s.st_ino], "mtime": s.st_mtime_ns,
            "xattrs": attrs, "sha256": hashlib.sha256(data).hexdigest()}
    create_json(STATE + "/records/" + new + ".json", item)
    record(new)
    journal = {"version": 1, "old": gen, "new": new,
               "old_identity": old["identity"] if old else None,
               "new_identity": item["identity"]}
    saved = STATE + "/journals/" + new + ".json"
    create_json(saved, journal)
    mark_pending()
    os.link(saved, STATE + "/journal", follow_symlinks=False)
    sync_dir(STATE)
    recover()
    return {"changed": True}


def verify(theme):
    scan_foreign()
    require(not os.path.lexists(STATE + "/journal"), "config recovery pending")
    gen = current()
    require(gen is not None, "managed config missing")
    item = record(gen)
    require(item["theme"] == theme and same(TARGET, item["identity"]),
            "managed config selection or identity changed")
    return {"verified": True}


def inspect(theme):
    require(THEME.fullmatch(theme), "invalid SDDM theme")
    scan_foreign()
    if not os.path.lexists(STATE):
        require(not os.path.lexists(TARGET), "foreign config destination")
        return {"potential_change": True, "reason": "configuration not yet owned"}
    check_owner()
    # Open an existing lock without creating or modifying it. An incomplete
    # bootstrap cannot be safely classified as an empty installation.
    fd = os.open(STATE + "/lock", os.O_RDONLY | os.O_NOFOLLOW)
    try:
        s = os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and s.st_gid == 0
                and stat.S_IMODE(s.st_mode) == 0o600 and s.st_nlink == 1,
                "unsafe config owner lock")
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        check_owner()
        scan_foreign()
        require(not os.path.lexists(STATE + "/journal"), "config recovery required")
        require(not os.path.lexists(STATE + "/current-next"), "ambiguous config pointer")
        gen = current()
        item = record(gen) if gen is not None else None
        require(same(TARGET, item["identity"] if item else None),
                "foreign or missing config destination")
        waiting = pending() is not None
        changed = item is None or item["theme"] != theme or waiting
        return {"potential_change": changed,
                "reason": "config change or restart pending" if changed else "owned config matches"}
    finally:
        os.close(fd)


def main():
    require(os.geteuid() == 0, "SDDM config owner requires root")
    os.umask(0o022)
    require(len(sys.argv) in (2, 3), "invalid config owner arguments")
    op = sys.argv[1]
    if op == "inspect" and len(sys.argv) == 3:
        return inspect(sys.argv[2])
    if op == "preflight" and not os.path.lexists(STATE):
        return preflight()
    if op == "publish":
        bootstrap()
    else:
        check_owner()
    lock = os.open(STATE + "/lock", os.O_RDWR | os.O_NOFOLLOW)
    try:
        s = os.fstat(lock)
        require(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and s.st_gid == 0
                and stat.S_IMODE(s.st_mode) == 0o600 and s.st_nlink == 1,
                "unsafe config owner lock")
        fcntl.flock(lock, fcntl.LOCK_EX)
        check_owner()
        if op == "preflight" and len(sys.argv) == 2:
            return preflight()
        if op == "publish" and len(sys.argv) == 3:
            return publish(sys.argv[2])
        if op == "verify" and len(sys.argv) == 3:
            return verify(sys.argv[2])
        if op == "pending" and len(sys.argv) == 2:
            return {"pending": pending()}
        if op == "ack" and len(sys.argv) == 3:
            return acknowledge(sys.argv[2])
        raise ValueError("invalid config owner operation")
    finally:
        os.close(lock)


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"SDDM administrator configuration requires review: {exc}", file=sys.stderr)
        sys.exit(1)
