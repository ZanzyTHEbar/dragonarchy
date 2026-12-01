"""Publish the passive Quiet Orbit enrollment on its separately identified guest."""

from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import platform
import pwd
import re
import stat
import tempfile

from ansible.module_utils.basic import AnsibleModule


KEYBOARD = "keyboard.lua"
MARKER = "quiet-orbit-machine-id"


def verify_guest():
    if (os.geteuid(), os.getegid()) != (0, 0):
        raise ValueError("Quiet Orbit enrollment requires root.")
    release = platform.freedesktop_os_release()
    kernel = os.uname()
    if (kernel.sysname, kernel.machine) != ("Linux", "x86_64") or (
            release.get("ID"), release.get("VERSION_ID"), release.get("VERSION_CODENAME")
    ) != ("ubuntu", "26.04", "resolute"):
        raise ValueError("Quiet Orbit enrollment requires Ubuntu 26.04 Resolute amd64.")
    try:
        account = pwd.getpwuid(1000)
    except KeyError as error:
        raise ValueError("The native ubuntu account (UID 1000, /home/ubuntu) is missing.") from error
    if (account.pw_name, account.pw_dir) != ("ubuntu", "/home/ubuntu"):
        raise ValueError("The native account must be ubuntu (UID 1000, /home/ubuntu).")


@contextmanager
def root_directory(path, *, parent=None, mode=None):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    try:
        info = os.fstat(fd)
        if (info.st_uid, info.st_gid) != (0, 0) or info.st_mode & 0o022 or (
                mode is not None and stat.S_IMODE(info.st_mode) != mode):
            raise ValueError(f"Refusing unsafe system directory: {path}")
        yield fd
    finally:
        os.close(fd)


def read_root_file(directory, name, limit, *, mode=None):
    try:
        fd = os.open(name, os.O_PATH | os.O_NOFOLLOW, dir_fd=directory)
    except FileNotFoundError:
        return None
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or (info.st_uid, info.st_gid, info.st_nlink) != (0, 0, 1)
                or info.st_mode & 0o022 or (mode is not None and stat.S_IMODE(info.st_mode) != mode)):
            raise ValueError(f"Refusing unsafe or unknown system file: {name}")
        with open(f"/proc/self/fd/{fd}", "rb") as stream:
            return stream.read(limit + 1)
    finally:
        os.close(fd)


def publish_pair(directory, files):
    with tempfile.TemporaryDirectory(prefix=".quiet-orbit-", dir=f"/proc/self/fd/{directory}") as temporary:
        stage = Path(temporary)
        for name, content in files.items():
            with (stage / name).open("xb") as stream:
                stream.write(content)
                stream.flush()
                os.fchmod(stream.fileno(), 0o644)
                os.fsync(stream.fileno())

        # Publish the enabling marker last. link(2) refuses every existing leaf.
        staged_keyboard = stage / KEYBOARD
        os.link(staged_keyboard, KEYBOARD, dst_dir_fd=directory, follow_symlinks=False)
        try:
            os.link(stage / MARKER, MARKER, dst_dir_fd=directory, follow_symlinks=False)
        except OSError:
            try:
                current = os.stat(KEYBOARD, dir_fd=directory, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                if (os.path.samestat(current, staged_keyboard.stat()) and
                        (current.st_uid, current.st_gid, current.st_nlink) == (0, 0, 2) and
                        stat.S_IMODE(current.st_mode) == 0o644 and
                        staged_keyboard.read_bytes() == files[KEYBOARD]):
                    os.unlink(KEYBOARD, dir_fd=directory)
            raise


def enroll(etc, expected_machine_id, keyboard_lua, check_mode):
    if not re.fullmatch(r"[0-9a-f]{32}", expected_machine_id) or expected_machine_id == "0" * 32:
        raise ValueError("Supply the expected nonzero 32-digit lowercase machine ID from the private inventory.")
    expected_id = expected_machine_id.encode("ascii")
    files = {KEYBOARD: keyboard_lua.encode("utf-8"), MARKER: b"dev-vm " + expected_id + b"\n"}
    with root_directory(etc) as etc_fd:
        actual = read_root_file(etc_fd, "machine-id", 64)
        if actual not in (expected_id, expected_id + b"\n"):
            raise ValueError("The native /etc/machine-id does not match the independently supplied guest ID.")

        try:
            os.stat("dragonarchy", dir_fd=etc_fd, follow_symlinks=False)
        except FileNotFoundError:
            if check_mode:
                return True
            try:
                os.mkdir("dragonarchy", 0o755, dir_fd=etc_fd)
            except FileExistsError:
                # Another run made the directory. Verify it and take the same lock.
                pass

        with root_directory("dragonarchy", parent=etc_fd, mode=0o755) as directory:
            fcntl.flock(directory, fcntl.LOCK_EX)
            existing = {name: read_root_file(directory, name, len(content), mode=0o644)
                        for name, content in files.items()}
            if existing == files:
                return False
            if any(content is not None for content in existing.values()):
                raise ValueError("Preserving incomplete or differing Quiet Orbit enrollment files; review both root paths.")
            if not check_mode:
                publish_pair(directory, files)
            return True


def main():
    module = AnsibleModule(
        argument_spec={
            "expected_machine_id": {"type": "str", "required": True, "no_log": True},
            "keyboard_lua": {"type": "str", "required": True},
        },
        supports_check_mode=True,
    )
    old_umask = os.umask(0o022)
    try:
        verify_guest()
        changed = enroll("/etc", module.params["expected_machine_id"], module.params["keyboard_lua"], module.check_mode)
    except (OSError, ValueError) as error:
        module.fail_json(msg=str(error))
    finally:
        os.umask(old_umask)
    module.exit_json(changed=changed)


if __name__ == "__main__":
    main()
