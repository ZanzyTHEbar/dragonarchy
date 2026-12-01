"""First publication and exact repeat checks for the babygirl profile."""

from contextlib import contextmanager
import ctypes
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import unicodedata

from sync_manifest import relative, require


DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
RECEIPT = ".dragonarchy-babygirl.json"
PENDING = ".dragonarchy-pending"
SOURCE = ".local/share/chezmoi"
PACKAGES = ".local/share/dragonarchy/babygirl-packages"
LIBC = ctypes.CDLL(None, use_errno=True)


def exclusive_rename(origin, name, destination, new_name):
    """renameatx_np with RENAME_EXCL; neither files nor directories are replaced."""
    rename = LIBC.renameatx_np
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                       ctypes.c_char_p, ctypes.c_uint]
    if rename(origin, os.fsencode(name), destination, os.fsencode(new_name), 0x4) != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), new_name)


def plain_acl(fd, label, *, home=False):
    """Allow ACL-free objects and the usual non-inherited Darwin home delete denial."""
    get_acl = LIBC.acl_get_fd_np
    get_acl.restype = ctypes.c_void_p
    ctypes.set_errno(0)
    acl = get_acl(fd, 0x100)  # ACL_TYPE_EXTENDED
    if not acl:
        require(ctypes.get_errno() == errno.ENOENT, f"Cannot inspect ACL on {label}")
        return
    free = LIBC.acl_free
    free.argtypes = [ctypes.c_void_p]
    try:
        get_entry = LIBC.acl_get_entry
        get_entry.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)]
        entry = ctypes.c_void_p()
        if get_entry(acl, 0, ctypes.byref(entry)) == -1 and ctypes.get_errno() == errno.EINVAL:
            return  # Empty extended ACL.
        require(home, f"Unsupported ACL on {label}")
        require(get_entry(acl, 1, ctypes.byref(entry)) == -1 and ctypes.get_errno() == errno.EINVAL,
                f"Unsupported ACL on {label}")
        to_text = LIBC.acl_to_text
        to_text.restype = ctypes.c_void_p
        to_text.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ssize_t)]
        length = ctypes.c_ssize_t()
        text = to_text(acl, ctypes.byref(length))
        require(bool(text), f"Cannot inspect ACL on {label}")
        try:
            data = ctypes.string_at(text, length.value).decode("ascii").splitlines()
            require(len(data) == 2 and data[0] == "!#acl 1" and
                    re.fullmatch(r"group:[A-F0-9-]{36}:everyone:12:deny:delete", data[1]),
                    f"Unsupported home ACL on {label}")
        finally:
            free(text)
    finally:
        free(acl)


def folded(name):
    return unicodedata.normalize("NFD", name).casefold()


def inspect(fd, name):
    matches = [item for item in os.listdir(fd) if folded(item) == folded(name)]
    require(not matches or matches == [name], f"Case/Unicode collision at {name!r}: {matches!r}")
    try:
        info = os.stat(name, dir_fd=fd, follow_symlinks=False)
    except FileNotFoundError:
        require(not matches, f"Path changed during inspection: {name}")
        return None
    require(matches == [name], f"Path changed or has an alternate spelling: {name}")
    return info


def identity(info):
    return [info.st_dev, info.st_ino, getattr(info, "st_birthtime", None)]


def unchanged(before, after):
    return identity(before) == identity(after) and all(
        getattr(before, f"st_{field}") == getattr(after, f"st_{field}")
        for field in ("uid", "gid", "mode", "nlink", "size", "mtime_ns", "ctime_ns")
    )


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def unique_json(data):
    def object_pairs(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "Duplicate JSON object key")
        return result
    return json.loads(data, object_pairs_hook=object_pairs)


def directory_names(paths):
    return {str(parent) for path in paths for parent in Path(path).parents if parent != Path(".")}


class Home:
    def __init__(self, path, fd):
        self.path = path
        self.fd = fd
        self.device = os.fstat(fd).st_dev
        self.uid = os.getuid()
        self.check_dir(fd, str(path), home=True)

    def check_dir(self, fd, label, *, home=False):
        info = os.fstat(fd)
        require(info.st_uid == self.uid and info.st_dev == self.device and
                not info.st_mode & 0o7022 and info.st_mode & 0o700 == 0o700 and
                not getattr(info, "st_flags", 0), f"Unsafe or unwritable directory: {label}")
        plain_acl(fd, label, home=home)

    @contextmanager
    def directory(self, path, *, create=False):
        fd = os.dup(self.fd)
        try:
            parts = () if path == "." else Path(path).parts
            if parts:
                relative(path, "home")
            for name in parts:
                info = inspect(fd, name)
                if info is None and create:
                    os.mkdir(name, 0o700, dir_fd=fd)
                    info = inspect(fd, name)
                if info is None:
                    yield None
                    return
                require(stat.S_ISDIR(info.st_mode), f"Expected a real directory at {path}: {name}")
                child = os.open(name, DIR, dir_fd=fd)
                os.close(fd)
                fd = child
                require(identity(info) == identity(os.fstat(fd)), f"Directory changed: {path}")
                self.check_dir(fd, path)
            yield fd
        finally:
            os.close(fd)

    def info(self, path):
        parent, name = os.path.split(path)
        with self.directory(parent or ".") as fd:
            return inspect(fd, name) if fd is not None else None

    def file(self, fd, name):
        info = inspect(fd, name)
        if info is None:
            return None, None
        require(stat.S_ISREG(info.st_mode) and info.st_uid == self.uid and
                info.st_dev == self.device and info.st_nlink == 1 and
                not info.st_mode & 0o7022 and not getattr(info, "st_flags", 0) and
                info.st_size <= 16 * 1024 * 1024, f"Unsafe regular file: {name}")
        with os.fdopen(os.open(name, FILE, dir_fd=fd), "rb") as stream:
            actual = os.fstat(stream.fileno())
            require(unchanged(info, actual), f"File changed before read: {name}")
            plain_acl(stream.fileno(), name)
            data = stream.read(16 * 1024 * 1024 + 1)
            after = os.fstat(stream.fileno())
            require(unchanged(actual, after) and len(data) == after.st_size,
                    f"File changed while reading: {name}")
        return fingerprint(info, data), data

    def read(self, path):
        parent, name = os.path.split(path)
        with self.directory(parent or ".") as fd:
            return self.file(fd, name) if fd is not None else (None, None)

    def absent(self, path):
        require(self.info(path) is None, f"Occupied unmanaged path: {self.path / path}")


def fingerprint(info, data):
    return {"file": identity(info), "mode": stat.S_IMODE(info.st_mode),
            "mtime": info.st_mtime_ns, "sha256": sha256(data)}


def verify_tree(home, root, allowed):
    """Check all names, including unknown leaves and compiled or hidden files."""
    directories = directory_names(allowed)
    for subdir in sorted(directories | {"."}):
        prefix = "" if subdir == "." else subdir + "/"
        names = {path[len(prefix):] for path in allowed | directories
                 if path.startswith(prefix) and "/" not in path[len(prefix):]}
        with home.directory(root if subdir == "." else f"{root}/{subdir}") as fd:
            if fd is not None:
                unexpected = set(os.listdir(fd)) - names
                require(not unexpected, f"Unmanaged entries in {root}/{subdir}: {sorted(unexpected)!r}")


class Publication:
    """Persist the prepared identities before moving any target leaf into place."""

    def __init__(self, home, root, targets, source=None):
        # targets maps home-relative paths to (mode, sha256 or None for release bytes).
        self.home = home
        self.root = root
        self.targets = targets
        self.source = {} if source is None else source

    def preflight(self, pins):
        home, root = self.home, self.root
        owner = home.info(root)
        if owner is None:
            for path in self.targets:
                home.absent(path)
            return None
        receipt_record, data = home.read(f"{root}/{RECEIPT}")
        require(receipt_record is not None, f"Missing ownership receipt: {home.path / root}")
        require(receipt_record["mode"] == 0o600 and
                stat.S_IMODE(owner.st_mode) == 0o700, f"Unsafe receipt directory or file: {root}")
        receipt = unique_json(data)
        require(isinstance(receipt, dict) and set(receipt) ==
                {"schema", "receipt", "directory", "pins", "source", "targets"} and
                receipt["schema"] == 1 and receipt["receipt"] == receipt_record["file"] and
                receipt["directory"] == identity(owner) and receipt["pins"] == pins and
                set(receipt["targets"]) == self.targets.keys() and set(receipt["source"]) == self.source.keys(),
                f"Unowned or changed publication; preserve for review: {root}")
        verify_tree(home, root, set(self.source) | {RECEIPT} |
                    {f"{PENDING}/{path}" for path in self.targets})
        for path, (mode, digest) in self.source.items():
            record, _ = home.read(f"{root}/{path}")
            require(record is not None and record == receipt["source"][path] and
                    record["mode"] == mode and record["sha256"] == digest,
                    f"Unowned or changed chezmoi source: {path}")
        pending = {}
        for path, (mode, digest) in self.targets.items():
            record, _ = home.read(path)
            staged, _ = home.read(f"{root}/{PENDING}/{path}")
            expected = receipt["targets"][path]
            require(expected["mode"] == mode and (digest is None or expected["sha256"] == digest) and
                    ((record == expected and staged is None) or (staged == expected and record is None)),
                    f"Unowned, missing or changed target: {home.path / path}")
            if staged is not None:
                pending[path] = staged
        return pending

    def publish_receipt(self, stage, pins):
        home, root = self.home, self.root
        require(self.preflight(pins) is None, f"Publication appeared during preparation: {root}")
        with os.fdopen(os.open(stage / RECEIPT, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as stream:
            receipt = {"schema": 1, "receipt": identity(os.fstat(stream.fileno())),
                       "directory": identity(stage.stat()), "pins": pins, "source": {}, "targets": {}}
            for table, intended, prefix in (("source", self.source, stage),
                                            ("targets", self.targets, stage / PENDING)):
                for path, (mode, digest) in intended.items():
                    record, _ = home.read(str((prefix / path).relative_to(home.path)))
                    require(record is not None and record["mode"] == mode and
                            (digest is None or record["sha256"] == digest), f"Invalid staged file: {path}")
                    receipt[table][path] = record
            json.dump(receipt, stream, sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        with home.directory(str(stage.parent.relative_to(home.path))) as origin:
            parent, name = os.path.split(root)
            with home.directory(parent, create=True) as destination:
                exclusive_rename(origin, stage.name, destination, name)

    def finish(self, pins, *, last=None, check_last=None):
        pending = self.preflight(pins)
        require(pending is not None, f"Publication receipt was not installed: {self.root}")
        require(last is None or last in pending or not pending,
                f"Activation already exists while the publication is incomplete: {self.root}")
        for path in sorted(pending, key=lambda path: (path == last, path)):
            if path == last:
                # The activation file becomes visible only after every other
                # leaf, including a previous run's publication, checks out.
                require(self.preflight(pins) == {last: pending[last]},
                        f"Cannot verify the activation boundary: {last}")
                if check_last is not None:
                    check_last()
            parent, name = os.path.split(path)
            stage = f"{self.root}/{PENDING}/{parent}".rstrip("/")
            with self.home.directory(stage) as origin:
                with self.home.directory(parent or ".", create=True) as destination:
                    require(inspect(destination, name) is None, f"Occupied target: {path}")
                    record, _ = self.home.file(origin, name)
                    require(record == pending[path], f"Staged object changed: {path}")
                    exclusive_rename(origin, name, destination, name)
        require(self.preflight(pins) == {}, f"Publication incomplete: {self.root}")
        return bool(pending)
