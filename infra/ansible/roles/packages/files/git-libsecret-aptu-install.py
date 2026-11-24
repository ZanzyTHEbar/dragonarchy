#!/usr/bin/python3
"""Publish paired private aptu helpers only within a newly owned installation."""

import base64
import fcntl
import hashlib
import json
import os
import re
import secrets
import stat
import sys


DIRECTORY = "dragonarchy-aptu"
FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
MODES = {"upgrade.py": 0o700, "package-check.py": 0o600}


def identity(info):
    return [info.st_dev, info.st_ino]


def directory(fd, mode=None):
    info = os.fstat(fd)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or
            info.st_mode & 0o022 or
            (mode is not None and stat.S_IMODE(info.st_mode) != mode)):
        raise ValueError("unsafe aptu installation directory")
    return info


def read_file(parent, name, mode):
    # Avoid opening a known special file; nonblocking also prevents a FIFO
    # substituted before open from hanging the metadata check.
    if not stat.S_ISREG(os.stat(name, dir_fd=parent, follow_symlinks=False).st_mode):
        raise ValueError("unsafe aptu file: " + name)
    fd = os.open(name, FLAGS | os.O_NONBLOCK, dir_fd=parent)
    with os.fdopen(fd, "rb") as source:
        info = os.fstat(source.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or
                info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != mode):
            raise ValueError("unsafe aptu file: " + name)
        return info, source.read()


def write_file(parent, name, mode, content):
    fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW |
                 os.O_CLOEXEC, mode, dir_fd=parent)
    with os.fdopen(fd, "wb") as out:
        os.fchmod(out.fileno(), mode)
        out.write(content)
        out.flush()
        os.fsync(out.fileno())
        return os.fstat(out.fileno())


def write_record(parent, name, make_record):
    # The record binds its own created inode, not a pre-existing namesake.
    fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW |
                 os.O_CLOEXEC, 0o600, dir_fd=parent)
    with os.fdopen(fd, "wb") as out:
        os.fchmod(out.fileno(), 0o600)
        record = make_record(os.fstat(out.fileno()))
        out.write((json.dumps(record, sort_keys=True) + "\n").encode())
        out.flush()
        os.fsync(out.fileno())


def record(parent, name):
    info, data = read_file(parent, name, 0o600)
    value = json.loads(data)
    if not isinstance(value, dict) or value.get("self") != identity(info):
        raise ValueError("invalid aptu ownership record: " + name)
    return value


def verify_owner(dest):
    owner = record(dest, "owner.json")
    if (set(owner) != {"format", "directory", "self"} or
            owner["format"] != 1 or owner["directory"] != identity(directory(dest, 0o700))):
        raise ValueError("aptu ownership evidence does not bind this directory")


def selected(dest):
    try:
        current = record(dest, "current.json")
    except FileNotFoundError:
        return None
    if (set(current) != {"format", "directory", "self", "generation", "generation_inode", "files"} or
            current["format"] != 1 or current["directory"] != identity(directory(dest, 0o700)) or
            not isinstance(current["generation"], str) or
            not re.fullmatch(r"g-[0-9a-f]{32}", current["generation"]) or
            not isinstance(current["files"], dict) or set(current["files"]) != set(MODES)):
        raise ValueError("invalid aptu selection")
    gen = os.open(current["generation"], FLAGS | os.O_DIRECTORY, dir_fd=dest)
    try:
        if identity(directory(gen, 0o700)) != current["generation_inode"] or set(os.listdir(gen)) != set(MODES):
            raise ValueError("changed or incomplete aptu generation")
        contents = {}
        for name, mode in MODES.items():
            info, data = read_file(gen, name, mode)
            if current["files"][name] != {"inode": identity(info), "sha256": hashlib.sha256(data).hexdigest()}:
                raise ValueError("changed aptu generation file: " + name)
            contents[name] = data
        return contents
    finally:
        os.close(gen)


def publish(dest, payloads):
    generation = "g-" + secrets.token_hex(16)
    os.mkdir(generation, 0o700, dir_fd=dest)
    gen = os.open(generation, FLAGS | os.O_DIRECTORY, dir_fd=dest)
    try:
        gen_info = directory(gen, 0o700)
        files = {}
        for name, mode in MODES.items():
            data = payloads[name]
            info = write_file(gen, name, mode, data)
            files[name] = {"inode": identity(info), "sha256": hashlib.sha256(data).hexdigest()}
        os.fsync(gen)
        os.fsync(dest)
    finally:
        os.close(gen)
    temp = "selection-" + secrets.token_hex(16)
    write_record(dest, temp, lambda info: {
        "format": 1, "directory": identity(directory(dest, 0o700)),
        "self": identity(info), "generation": generation,
        "generation_inode": identity(gen_info), "files": files,
    })
    # The only replaceable name was either absent or verified under this lock.
    os.replace(temp, "current.json", src_dir_fd=dest, dst_dir_fd=dest)
    os.fsync(dest)


def main():
    if os.geteuid() != 0 or len(sys.argv) != 3:
        raise ValueError("root and both controller payloads are required")
    # Directory modes are part of the ownership contract; a restrictive
    # inherited umask must not strand a newly created, unusable directory.
    os.umask(0o077)
    payloads = {name: base64.b64decode(value, validate=True) for name, value in
                zip(MODES, sys.argv[1:])}
    flags = FLAGS | os.O_DIRECTORY
    fds = []
    try:
        parent = os.open("/", flags)
        fds.append(parent)
        directory(parent)
        for component in ("var", "lib"):
            parent = os.open(component, flags, dir_fd=parent)
            fds.append(parent)
            directory(parent)
        try:
            os.mkdir(DIRECTORY, 0o700, dir_fd=parent)
            fresh = True
        except FileExistsError:
            fresh = False
        dest = os.open(DIRECTORY, flags, dir_fd=parent)
        fds.append(dest)
        directory(dest, 0o700)
        fcntl.flock(dest, fcntl.LOCK_EX)
        if fresh:
            write_record(dest, "owner.json", lambda info: {
                "format": 1, "directory": identity(directory(dest, 0o700)),
                "self": identity(info),
            })
            os.fsync(dest)
            os.fsync(parent)
        verify_owner(dest)
        # A prior invocation may have stopped after creating the record or
        # selecting a generation but before synchronizing its directory.
        os.fsync(dest)
        os.fsync(parent)
        previous = selected(dest)
        if previous == payloads:
            print("UNCHANGED")
            return
        publish(dest, payloads)
        if selected(dest) != payloads:
            raise ValueError("aptu publication did not select the complete generation")
        print("CHANGED")
    finally:
        for fd in reversed(fds):
            os.close(fd)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, UnicodeError) as error:
        print(f"aptu helper installation: {error}; preserve state for separately authorized review/cutover.", file=sys.stderr)
        sys.exit(1)
