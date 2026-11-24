#!/usr/bin/env python3
"""Publish the six SDDM theme trees under one local-filesystem owner."""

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


BASE = "/usr/share/sddm"
THEMES = BASE + "/themes"
OWNER = BASE + "/.dragon-theme-owner"
STATE = OWNER + "/state"
GENERATIONS = OWNER + "/generations"
NAMES = (
    "catppuccin-mocha-sky-sddm", "chili", "darkevil",
    "flateos", "sugar-dark", "sugar-light",
)
ID = re.compile(r"^[0-9a-f]{32}$")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def fsync_dir(path):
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
        raise RuntimeError("renameat2 is required for generation publication") from exc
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
    return s


def mount_id(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        with open("/proc/self/fdinfo/%d" % fd, encoding="ascii") as source:
            for line in source:
                if line.startswith("mnt_id:"):
                    return int(line.split(":", 1)[1])
        raise RuntimeError("mount identity unavailable: " + path)
    finally:
        os.close(fd)


def identity(path, mode):
    s = directory(path, mode)
    return [s.st_dev, s.st_ino]


def lock_identity(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        s = os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and s.st_gid == 0
                and stat.S_IMODE(s.st_mode) == 0o600 and s.st_nlink == 1,
                "unsafe theme owner lock")
        return [s.st_dev, s.st_ino]
    finally:
        os.close(fd)


def read_json(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as source:
        s = os.fstat(source.fileno())
        require(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and s.st_gid == 0
                and stat.S_IMODE(s.st_mode) == 0o600, "unsafe state record: " + path)
        data = source.read(32 * 1024 * 1024 + 1)
    require(len(data) <= 32 * 1024 * 1024, "oversized state record: " + path)
    return json.loads(data)


def create_json(path, value):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as output:
        output.write((json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode())
        output.flush()
        os.fsync(output.fileno())
    fsync_dir(os.path.dirname(path))


def bootstrap():
    if not os.path.lexists(OWNER):
        container = BASE + "/.dragon-theme-bootstrap-" + uuid.uuid4().hex
        os.mkdir(container, 0o700)
        candidate = container + "/owner"
        os.mkdir(candidate, 0o700)
        candidate_state = candidate + "/state"
        candidate_generations = candidate + "/generations"
        os.mkdir(candidate_state, 0o700)
        os.mkdir(candidate_generations, 0o755)
        for name in ("staging", "anchors", "links", "records", "journals"):
            child = candidate_state + "/" + name
            os.mkdir(child, 0o700)
            fsync_dir(child)
        fd = os.open(candidate_state + "/lock",
                     os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        fsync_dir(candidate_generations)
        # Public themes must traverse the owner to reach generations, while
        # all administrative records remain behind the private state child.
        os.chmod(candidate, 0o755)
        bound = {
            "version": 1,
            "usr": identity("/usr", 0o755),
            "share": identity("/usr/share", 0o755),
            "base": identity(BASE, 0o755),
            "themes": identity(THEMES, 0o755),
            "owner": identity(candidate, 0o755),
            "state": identity(candidate_state, 0o700),
            "generations": identity(candidate_generations, 0o755),
            "lock": lock_identity(candidate_state + "/lock"),
            "children": {name: identity(candidate_state + "/" + name, 0o700)
                         for name in ("staging", "anchors", "links", "records", "journals")},
        }
        require(len({mount_id(path) for path in
                     (BASE, THEMES, candidate, candidate_state, candidate_generations)}) == 1,
                "SDDM owner requires one mount")
        create_json(candidate_state + "/owner.json", bound)
        fsync_dir(candidate_state)
        fsync_dir(candidate)
        fsync_dir(container)
        try:
            rename_noreplace(candidate, OWNER)
        except OSError as error:
            if error.errno != errno.EEXIST:
                raise
            # Another complete bootstrap may have won. Never remove our orphan.
        fsync_dir(container)
        fsync_dir(BASE)
    check_owner()


def check_owner():
    for path in ("/usr", "/usr/share", BASE, THEMES, OWNER, GENERATIONS):
        directory(path, 0o755)
    directory(STATE, 0o700)
    for name in ("staging", "anchors", "links", "records", "journals"):
        directory(STATE + "/" + name, 0o700)
    owner = read_json(STATE + "/owner.json")
    require(set(owner) == {"version", "usr", "share", "base", "themes", "owner", "state",
                           "generations", "lock", "children"}
            and owner["version"] == 1, "invalid owner record")
    require(owner["lock"] == lock_identity(STATE + "/lock"), "theme owner lock changed")
    for key, path, mode in (
        ("usr", "/usr", 0o755), ("share", "/usr/share", 0o755),
        ("base", BASE, 0o755), ("themes", THEMES, 0o755),
        ("owner", OWNER, 0o755),
        ("state", STATE, 0o700), ("generations", GENERATIONS, 0o755),
    ):
        require(owner[key] == identity(path, mode), "owner parent changed: " + path)
    owner_mount = mount_id(STATE)
    require(len({mount_id(path) for path in (BASE, THEMES, OWNER, STATE, GENERATIONS)}) == 1,
            "SDDM owner mount changed")
    require(isinstance(owner["children"], dict)
            and set(owner["children"]) == {"staging", "anchors", "links", "records", "journals"},
            "invalid state directory bindings")
    for name in ("staging", "anchors", "links", "records", "journals"):
        child = identity(STATE + "/" + name, 0o700)
        require(child == owner["children"][name]
                and mount_id(STATE + "/" + name) == owner_mount,
                "state directory changed: " + name)


def scan(root, synchronize=True):
    """Record exact tree identity, contents and relevant metadata; reject links."""
    result = {}
    root_stat = os.lstat(root)
    device = root_stat.st_dev
    mount = mount_id(root)
    require(mount == mount_id(os.path.dirname(root)), "tree mount changed: " + root)

    def visit(path, rel):
        s = os.lstat(path)
        require(s.st_dev == device and s.st_uid == 0 and s.st_gid == 0,
                "foreign owner or device in tree: " + path)
        attributes = {key: os.getxattr(path, key, follow_symlinks=False).hex()
                      for key in sorted(os.listxattr(path, follow_symlinks=False))}
        common = [s.st_dev, s.st_ino, stat.S_IMODE(s.st_mode), s.st_uid,
                  s.st_gid, s.st_mtime_ns, s.st_nlink, attributes]
        if stat.S_ISDIR(s.st_mode):
            require(stat.S_IMODE(s.st_mode) == 0o755 and mount_id(path) == mount,
                    "unsafe directory in tree: " + path)
            result[rel] = ["d"] + common
            with os.scandir(path) as entries:
                children = sorted(entry.name for entry in entries)
            for name in children:
                require(name not in (".", "..") and "/" not in name, "invalid tree path")
                visit(os.path.join(path, name), name if rel == "." else rel + "/" + name)
        elif stat.S_ISREG(s.st_mode):
            require(stat.S_IMODE(s.st_mode) == 0o644 and s.st_nlink == 1,
                    "unsafe file in tree: " + path)
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                opened = os.fstat(fd)
                require((opened.st_dev, opened.st_ino) == (s.st_dev, s.st_ino),
                        "file changed during scan: " + path)
                digest = hashlib.sha256()
                while True:
                    block = os.read(fd, 1024 * 1024)
                    if not block:
                        break
                    digest.update(block)
                require(os.fstat(fd).st_mtime_ns == s.st_mtime_ns,
                        "file changed during scan: " + path)
                if synchronize:
                    os.fsync(fd)
            finally:
                os.close(fd)
            result[rel] = ["f"] + common + [s.st_size, digest.hexdigest()]
        else:
            raise RuntimeError("link or special file in tree: " + path)

    visit(root, ".")
    require(sorted(k for k in result if "/" not in k and k != ".") == sorted(NAMES),
            "theme root set changed")
    for name in NAMES:
        require(result[name][0] == "d" and result.get(name + "/Main.qml", [None])[0] == "f",
                "theme is missing Main.qml: " + name)
    # Sync all directories after their contents before publishing a generation.
    if synchronize:
        for rel in sorted((p for p, v in result.items() if v[0] == "d"),
                          key=lambda p: p.count("/"), reverse=True):
            fsync_dir(root if rel == "." else root + "/" + rel)
    return result


def content_view(tree):
    # Identity and timestamps establish ownership, not source equality.
    return {p: [v[0], v[3], v[4], v[5], v[8]] + (v[9:] if v[0] == "f" else [])
            for p, v in tree.items()}


def remove_unchanged_stage(stage, tree):
    # Only this invocation's exclusive private stage is eligible. Re-scan it
    # before deleting, then recheck each inode; rmdir never removes additions.
    require(scan(stage) == tree, "staged tree changed before cleanup")
    paths = sorted(tree, key=lambda p: (p.count("/") + (p != "."), p), reverse=True)
    for rel in paths:
        path = stage if rel == "." else stage + "/" + rel
        saved = tree[rel]
        s = os.lstat(path)
        require((s.st_dev, s.st_ino, stat.S_IMODE(s.st_mode), s.st_uid, s.st_gid) ==
                tuple(saved[1:6]), "staged object changed during cleanup: " + path)
        if saved[0] == "f":
            require(stat.S_ISREG(s.st_mode) and s.st_nlink == 1
                    and s.st_mtime_ns == saved[6] and s.st_size == saved[9],
                    "staged file changed during cleanup: " + path)
            os.unlink(path)
        else:
            require(stat.S_ISDIR(s.st_mode), "staged directory changed: " + path)
            os.rmdir(path)
    fsync_dir(STATE + "/staging")


def record(gen, synchronize=True):
    require(isinstance(gen, str) and ID.fullmatch(gen), "invalid generation ID")
    value = read_json(STATE + "/records/" + gen + ".json")
    require(isinstance(value, dict) and set(value) == {"version", "id", "tree", "anchors"}
            and value["version"] == 1 and value["id"] == gen
            and isinstance(value["tree"], dict) and isinstance(value["anchors"], dict)
            and set(value["anchors"]) == set(NAMES), "invalid generation record")
    require(scan(GENERATIONS + "/" + gen, synchronize=synchronize) == value["tree"],
            "generation changed: " + gen)
    directory(STATE + "/anchors/" + gen, 0o700)
    directory(STATE + "/links/" + gen, 0o700)
    require(mount_id(STATE + "/anchors/" + gen) == mount_id(STATE)
            and mount_id(STATE + "/links/" + gen) == mount_id(STATE),
            "generation state mount changed")
    for name in NAMES:
        require(value["anchors"][name] == list(anchor(gen, name)),
                "theme anchor identity changed: " + name)
    return value


def anchor(gen, name):
    path = STATE + "/anchors/" + gen + "/" + name
    s = os.lstat(path)
    require(stat.S_ISLNK(s.st_mode) and s.st_uid == 0 and s.st_gid == 0
            and os.readlink(path) == "../.dragon-theme-owner/generations/" + gen + "/" + name,
            "invalid theme anchor: " + path)
    return (s.st_dev, s.st_ino)


def same(path, expected):
    try:
        s = os.lstat(path)
    except FileNotFoundError:
        return expected is None
    return expected is not None and stat.S_ISLNK(s.st_mode) and (s.st_dev, s.st_ino) == expected


def current():
    path = STATE + "/current"
    if not os.path.lexists(path):
        return None
    s = os.lstat(path)
    require(stat.S_ISLNK(s.st_mode) and s.st_uid == 0 and s.st_gid == 0,
            "invalid current generation pointer")
    gen = os.readlink(path)
    require(ID.fullmatch(gen), "invalid current generation ID")
    return gen


def pending():
    path = STATE + "/restart-pending"
    if not os.path.lexists(path):
        return None
    s = os.lstat(path)
    require(stat.S_ISLNK(s.st_mode) and s.st_uid == 0 and s.st_gid == 0,
            "invalid restart marker")
    token = os.readlink(path)
    require(ID.fullmatch(token), "invalid restart token")
    return token


def mark_pending():
    pending()
    token = uuid.uuid4().hex
    path = STATE + "/restart-next-" + token
    os.symlink(token, path)
    fsync_dir(STATE)
    os.replace(path, STATE + "/restart-pending")
    fsync_dir(STATE)


def acknowledge(token):
    require(ID.fullmatch(token) and not os.path.lexists(STATE + "/journal"),
            "cannot acknowledge an invalid token or pending journal")
    require(pending() == token, "restart token changed; retry convergence")
    os.unlink(STATE + "/restart-pending")
    fsync_dir(STATE)
    return {"acknowledged": True}


def recover():
    journal_path = STATE + "/journal"
    if not os.path.lexists(journal_path):
        return False
    journal = read_json(journal_path)
    require(isinstance(journal, dict) and
            set(journal) == {"version", "old", "new", "old_anchors", "new_anchors"}
            and journal["version"] == 1 and isinstance(journal["new"], str)
            and ID.fullmatch(journal["new"])
            and (journal["old"] is None or
                 (isinstance(journal["old"], str) and ID.fullmatch(journal["old"])))
            and journal["old"] != journal["new"], "invalid publication journal")
    old, new = journal["old"], journal["new"]
    journal_identity = os.lstat(journal_path)
    journal_copy = os.lstat(STATE + "/journals/" + new + ".json")
    require(stat.S_ISREG(journal_identity.st_mode)
            and (journal_identity.st_dev, journal_identity.st_ino) ==
            (journal_copy.st_dev, journal_copy.st_ino)
            and journal_identity.st_nlink == 2, "journal anchor changed")
    require(current() in (old, new), "current pointer conflicts with journal")
    old_record = record(old) if old is not None else None
    new_record = record(new)
    require(journal["old_anchors"] == (old_record["anchors"] if old_record else None)
            and journal["new_anchors"] == new_record["anchors"],
            "journal anchor identities changed")
    # Verify every name, not just the next name, before changing any of them.
    for name in NAMES:
        target = THEMES + "/" + name
        before = anchor(old, name) if old else None
        after = anchor(new, name)
        require(same(target, before) or same(target, after),
                "foreign or ambiguous public theme: " + target)
        temporary = STATE + "/links/" + new + "/" + name
        require(not os.path.lexists(temporary) or same(temporary, after),
                "foreign temporary publication link: " + temporary)
    mark_pending()
    for name in NAMES:
        check_owner()
        target = THEMES + "/" + name
        after = anchor(new, name)
        if same(target, after):
            continue
        before = anchor(old, name) if old else None
        require(same(target, before), "public theme changed: " + target)
        source = STATE + "/anchors/" + new + "/" + name
        if old is None:
            os.link(source, target, follow_symlinks=False)
        else:
            temporary = STATE + "/links/" + new + "/" + name
            if not os.path.lexists(temporary):
                os.link(source, temporary, follow_symlinks=False)
                fsync_dir(os.path.dirname(temporary))
            require(same(temporary, after) and same(target, before),
                    "publication identity changed: " + target)
            os.replace(temporary, target)
        fsync_dir(THEMES)
    pointer = STATE + "/current-next"
    if current() != new:
        if not os.path.lexists(pointer):
            os.symlink(new, pointer)
            fsync_dir(STATE)
        require(os.path.islink(pointer) and os.readlink(pointer) == new,
                "ambiguous current pointer")
        os.replace(pointer, STATE + "/current")
        fsync_dir(STATE)
    else:
        require(not os.path.lexists(pointer), "ambiguous pending current pointer")
    os.unlink(journal_path)
    fsync_dir(STATE)
    return True


def prepare():
    recovered = recover()
    old = current()
    if old is not None:
        record(old)
    for name in NAMES:
        require(same(THEMES + "/" + name, anchor(old, name) if old else None),
                "foreign or missing public theme: " + name)
    gen = uuid.uuid4().hex
    os.mkdir(STATE + "/staging/" + gen, 0o700)
    fsync_dir(STATE + "/staging")
    return {"stage": gen, "recovered": recovered}


def verify():
    require(not os.path.lexists(STATE + "/journal"), "publication recovery is pending")
    gen = current()
    require(gen is not None, "no published theme generation")
    record(gen)
    for name in NAMES:
        require(same(THEMES + "/" + name, anchor(gen, name)),
                "foreign or missing public theme: " + name)
    return {"verified": True}


def source_fingerprint(tree):
    entries = {path: ([value[0], value[9], value[10]] if value[0] == "f" else ["d"])
               for path, value in tree.items()}
    data = json.dumps(entries, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    return hashlib.sha256(data).hexdigest()


def inspect(fingerprint):
    require(re.fullmatch(r"[0-9a-f]{64}", fingerprint), "invalid source fingerprint")
    directory("/usr", 0o755)
    directory("/usr/share", 0o755)
    if os.path.lexists(BASE):
        directory(BASE, 0o755)
    if os.path.lexists(THEMES):
        directory(THEMES, 0o755)
    if not os.path.lexists(OWNER):
        for name in NAMES:
            require(not os.path.lexists(THEMES + "/" + name), "foreign theme destination: " + name)
        return {"potential_change": True, "reason": "themes not yet owned"}
    check_owner()
    fd = os.open(STATE + "/lock", os.O_RDONLY | os.O_NOFOLLOW)
    try:
        s = os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and s.st_gid == 0
                and stat.S_IMODE(s.st_mode) == 0o600 and s.st_nlink == 1,
                "unsafe theme owner lock")
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        check_owner()
        require(not os.path.lexists(STATE + "/journal"), "theme recovery required")
        require(not os.path.lexists(STATE + "/current-next"), "ambiguous theme pointer")
        gen = current()
        item = record(gen, synchronize=False) if gen else None
        for name in NAMES:
            require(same(THEMES + "/" + name, anchor(gen, name) if gen else None),
                    "foreign or missing public theme: " + name)
        waiting = pending() is not None
        if item is None or source_fingerprint(item["tree"]) != fingerprint or waiting:
            return {"potential_change": True, "reason": "theme content change or restart pending"}
        # Staging can acquire target-specific xattrs not inferable without a write.
        return {"potential_change": True,
                "reason": "theme contents match; staged filesystem metadata is unknown"}
    finally:
        os.close(fd)


def publish(gen):
    require(ID.fullmatch(gen), "invalid stage ID")
    recovered = recover()
    stage = STATE + "/staging/" + gen
    directory(stage, 0o700)
    os.chmod(stage, 0o755)
    tree = scan(stage)
    old = current()
    previous = record(old) if old else None
    # Check all incumbent public names before moving even one of them.
    for name in NAMES:
        require(same(THEMES + "/" + name, anchor(old, name) if old else None),
                "foreign or missing public theme: " + name)
    if previous and content_view(tree) == content_view(previous["tree"]):
        remove_unchanged_stage(stage, tree)
        return {"changed": recovered}
    rename_noreplace(stage, GENERATIONS + "/" + gen)
    fsync_dir(STATE + "/staging")
    fsync_dir(GENERATIONS)
    os.mkdir(STATE + "/anchors/" + gen, 0o700)
    os.mkdir(STATE + "/links/" + gen, 0o700)
    fsync_dir(STATE + "/anchors")
    fsync_dir(STATE + "/links")
    for name in NAMES:
        os.symlink("../.dragon-theme-owner/generations/" + gen + "/" + name,
                   STATE + "/anchors/" + gen + "/" + name)
    fsync_dir(STATE + "/anchors/" + gen)
    create_json(STATE + "/records/" + gen + ".json",
                {"version": 1, "id": gen, "tree": tree,
                 "anchors": {name: list(anchor(gen, name)) for name in NAMES}})
    new_record = record(gen)
    journal = {"version": 1, "old": old, "new": gen,
               "old_anchors": previous["anchors"] if previous else None,
               "new_anchors": new_record["anchors"]}
    journal_copy = STATE + "/journals/" + gen + ".json"
    create_json(journal_copy, journal)
    mark_pending()
    os.link(journal_copy, STATE + "/journal", follow_symlinks=False)
    fsync_dir(STATE)
    recover()
    return {"changed": True}


def main():
    require(os.geteuid() == 0, "SDDM theme publisher requires root")
    require(len(sys.argv) in (2, 3), "usage: publish-themes.py prepare | publish STAGE")
    if len(sys.argv) == 3 and sys.argv[1] == "inspect":
        print(json.dumps(inspect(sys.argv[2])))
        return
    os.umask(0o022)
    for path in ("/usr", "/usr/share", BASE, THEMES):
        directory(path, 0o755)
    bootstrap()
    lock_path = STATE + "/lock"
    fd = os.open(lock_path, os.O_RDWR | os.O_NOFOLLOW)
    try:
        s = os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and s.st_gid == 0
                and stat.S_IMODE(s.st_mode) == 0o600 and s.st_nlink == 1,
                "unsafe publisher lock")
        fcntl.flock(fd, fcntl.LOCK_EX)
        check_owner()
        if sys.argv[1:] == ["prepare"]:
            result = prepare()
        elif sys.argv[1:] == ["verify"]:
            result = verify()
        elif sys.argv[1:] == ["pending"]:
            result = {"pending": pending()}
        elif len(sys.argv) == 3 and sys.argv[1] == "ack":
            result = acknowledge(sys.argv[2])
        elif len(sys.argv) == 3 and sys.argv[1] == "publish":
            result = publish(sys.argv[2])
        else:
            raise RuntimeError("invalid publisher operation")
        print(json.dumps(result))
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as error:
        print("SDDM theme publication refused: " + str(error), file=sys.stderr)
        sys.exit(1)
