#!/usr/bin/env python3
"""Install pinned upstream Passage and its private Rage backend, without user state."""

import hashlib
import io
import json
import os
from pathlib import Path
import re
import shlex
import stat
import struct
import subprocess
import sys
import tarfile
import urllib.request


REVISION = "cb144e6fa556ccb9ddc4267dafbb2dbb69fc2b58"
SOURCE_URL = f"https://raw.githubusercontent.com/FiloSottile/passage/{REVISION}/src/password-store.sh"
SOURCE_SHA256 = "1b62dd38b5487089b0737f91f1378e44613f4c3ffe23b6074d1a02db96a29647"
RAGE_VERSION = "0.12.1"
ARCHIVES = {
    "x86_64": ("x86_64", "c5d7ab41fbf1213590e89721fd2b8eb122e84518c155ce35866f1c5759a3a29f", 62,
               "/lib64/ld-linux-x86-64.so.2"),
    "aarch64": ("arm64", "d6814986f9fb0c62bdd4f40a3672468ef3d64d0a3e894ffceb6d1a618309964b", 183,
                "/lib/ld-linux-aarch64.so.1"),
}
ROOT = Path("/usr/local/lib/dragonarchy-passage")
PUBLIC = Path("/usr/local/bin/passage")
KEYGEN = Path("/usr/local/bin/rage-keygen")
OWNER = "dragonarchy-passage-1.7.4a0-rage-0.12.1-v1"
LICENSES = {
    "PASSAGE-COPYING": (
        f"https://raw.githubusercontent.com/FiloSottile/passage/{REVISION}/COPYING",
        "e9306c3e4bfa47630a6e2a365afc3ba58b55cd768571fd2cd9d0c4b9d500fef0"),
    "RAGE-LICENSE-MIT": (
        "https://raw.githubusercontent.com/str4d/rage/v0.12.1/LICENSE-MIT",
        "fe56c030c2d8c3404a37fe711cebb27ebea13d0aacf7e3524db4198335ad8cd1"),
    "RAGE-LICENSE-APACHE": (
        "https://raw.githubusercontent.com/str4d/rage/v0.12.1/LICENSE-APACHE",
        "3708458dee7f359ac6c9c5558023ed481be87e5372c43ebd7f2ca7ad23c12026"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe_directory(path):
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022,
            f"Unsafe or redirected directory: {path}")


def safe_file(path, mode):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == mode, f"Foreign or unsafe file: {path}")


def libc_version():
    result = subprocess.run(["/usr/bin/getconf", "GNU_LIBC_VERSION"], text=True,
                            capture_output=True, check=True)
    match = re.fullmatch(r"glibc (\d+)\.(\d+)(?:\.(\d+))?\s*", result.stdout)
    require(match is not None, "Cannot establish the target glibc version")
    version = tuple(int(part or 0) for part in match.groups())
    require(version >= (2, 35, 0), "Rage release requires glibc 2.35 or newer")
    return version


def inspect_elf(data, arch):
    require(len(data) >= 64 and data[:6] == b"\x7fELF\x02\x01", "Rage is not a 64-bit little-endian ELF")
    elf_type, machine = struct.unpack_from("<HH", data, 16)
    require(elf_type in (2, 3) and machine == ARCHIVES[arch][2], "Rage ELF architecture/type mismatch")
    phoff = struct.unpack_from("<Q", data, 32)[0]
    phsize, phnum = struct.unpack_from("<HH", data, 54)
    require(phsize >= 56 and phnum > 0 and phoff + phsize * phnum <= len(data),
            "Invalid Rage ELF program headers")
    interpreter = None
    loads = []
    dynamic = None
    for index in range(phnum):
        offset = phoff + index * phsize
        kind = struct.unpack_from("<I", data, offset)[0]
        file_offset, virtual = struct.unpack_from("<QQ", data, offset + 8)
        size = struct.unpack_from("<Q", data, offset + 32)[0]
        require(file_offset + size <= len(data), "Invalid Rage ELF segment")
        if kind == 1:
            loads.append((virtual, file_offset, size))
        elif kind == 2:
            require(dynamic is None, "Multiple Rage dynamic segments")
            dynamic = (file_offset, size)
        if kind == 3:
            require(interpreter is None and 1 < size < 256 and file_offset + size <= len(data),
                    "Invalid Rage ELF interpreter")
            raw = data[file_offset:file_offset + size]
            require(raw.endswith(b"\0"), "Invalid Rage interpreter terminator")
            interpreter = raw[:-1].decode("ascii")
    require(interpreter == ARCHIVES[arch][3] and os.path.exists(interpreter),
            "Rage ELF interpreter is unexpected or missing")
    required = [tuple(int(part or b"0") for part in match)
                for match in re.findall(rb"GLIBC_(\d+)\.(\d+)(?:\.(\d+))?", data)]
    require(required and max(required) <= libc_version(), "Rage ELF requires a newer or unknown glibc")
    require(dynamic is not None and dynamic[1] % 16 == 0, "Invalid Rage dynamic segment")
    entries = [struct.unpack_from("<qQ", data, offset)
               for offset in range(dynamic[0], dynamic[0] + dynamic[1], 16)]
    strings = [value for tag, value in entries if tag == 5]
    string_sizes = [value for tag, value in entries if tag == 10]
    require(len(strings) == len(string_sizes) == 1, "Invalid Rage dynamic string table")
    tables = [file_offset + strings[0] - virtual for virtual, file_offset, size in loads
              if virtual <= strings[0] and strings[0] + string_sizes[0] <= virtual + size]
    require(len(tables) == 1, "Rage dynamic string table is outside load segments")
    table = data[tables[0]:tables[0] + string_sizes[0]]
    needed = []
    for tag, value in entries:
        if tag == 1:
            require(value < len(table), "Invalid Rage shared library reference")
            end = table.find(b"\0", value)
            require(end > value, "Invalid Rage shared library name")
            name = table[value:end].decode("ascii")
            require("/" not in name, "Rage shared library name contains a path")
            needed.append(name)
    require(needed, "Rage has no declared shared libraries")
    cache = subprocess.run(["/sbin/ldconfig", "-p"], text=True, capture_output=True, check=True).stdout
    for name in needed:
        candidates = [line.rsplit(" => ", 1)[-1].strip() for line in cache.splitlines()
                      if line.strip().startswith(name + " ") and " => " in line]
        found = False
        for path in candidates:
            try:
                with open(path, "rb") as library:
                    header = library.read(20)
                if (header[:6] == b"\x7fELF\x02\x01" and
                        struct.unpack_from("<H", header, 18)[0] == ARCHIVES[arch][2]):
                    found = True
                    break
            except (OSError, struct.error):
                continue
        require(found, f"Missing target-architecture Rage library: {name}")


def _preflight(arch):
    require(os.geteuid() == 0, "Passage provider must run as root")
    require(arch in ARCHIVES, "Unsupported Passage backend architecture")
    require(os.uname().sysname == "Linux" and os.uname().machine == arch,
            "Passage backend architecture must match the native Linux target")
    release = {}
    for line in Path("/etc/os-release").read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            parsed = shlex.split(value)
            release[key] = parsed[0] if parsed else ""
    require(release.get("ID") in ("arch", "cachyos")
            or (release.get("ID") == "debian" and release.get("VERSION_ID", "").split(".")[0] == "13")
            or (release.get("ID") == "ubuntu" and release.get("VERSION_ID") == "26.04"),
            "Passage supports Arch/CachyOS, Debian 13 or Ubuntu 26.04")
    for parent in (Path("/usr"), Path("/usr/local"), Path("/usr/local/lib"), Path("/usr/local/bin")):
        safe_directory(parent)
    libc_version()

    # Never adopt another system command, even if it happens to be executable.
    paths = ["/usr/bin", "/bin", "/usr/sbin", "/sbin", "/usr/local/sbin", "/snap/bin"]
    paths.extend(part for part in os.environ.get("PATH", "").split(os.pathsep) if part.startswith("/"))
    for directory in paths:
        if os.path.realpath(directory) == str(PUBLIC.parent):
            continue
        for command in ("passage", "rage-keygen"):
            candidate = os.path.join(directory, command)
            require(not os.path.lexists(candidate), f"Foreign Passage provider command: {candidate}")
    for link, name in ((PUBLIC, "passage"), (KEYGEN, "rage-keygen")):
        if os.path.lexists(link):
            require(link.is_symlink() and os.readlink(link) == str(ROOT / name),
                    f"Foreign Passage provider command: {link}")
            require(ROOT.exists(), "Passage provider link has no managed provider")

    if not os.path.lexists(ROOT):
        return False
    safe_directory(ROOT)
    require({entry.name for entry in ROOT.iterdir()} ==
            {"passage", "rage", "rage-keygen", "extensions", ".owner.json", *LICENSES},
            f"Incomplete or foreign Passage provider at {ROOT}; preserve it for explicit recovery")
    safe_directory(ROOT / "extensions")
    require(not any((ROOT / "extensions").iterdir()), "Foreign system Passage extensions require reconciliation")
    safe_file(ROOT / ".owner.json", 0o644)
    safe_file(ROOT / "passage", 0o755)
    safe_file(ROOT / "rage", 0o755)
    safe_file(ROOT / "rage-keygen", 0o755)
    for name, (_, checksum) in LICENSES.items():
        safe_file(ROOT / name, 0o644)
        require(digest((ROOT / name).read_bytes()) == checksum, f"Modified provider license: {name}")
    marker = json.loads((ROOT / ".owner.json").read_text())
    require(marker == {
        "owner": OWNER, "architecture": arch, "source_sha256": SOURCE_SHA256,
        "archive_sha256": ARCHIVES[arch][1],
        "passage_sha256": digest((ROOT / "passage").read_bytes()),
        "rage_sha256": digest((ROOT / "rage").read_bytes()),
        "keygen_sha256": digest((ROOT / "rage-keygen").read_bytes()),
    }, "Passage owner, release or installed content differs; explicit recovery required")
    inspect_elf((ROOT / "rage").read_bytes(), arch)
    inspect_elf((ROOT / "rage-keygen").read_bytes(), arch)
    return True


def preflight(arch):
    try:
        return _preflight(arch)
    except (OSError, ValueError, KeyError, struct.error, subprocess.SubprocessError) as error:
        if os.path.lexists(ROOT):
            raise ValueError(
                f"{error}. Preserve {ROOT} and its contents; inspect ownership and "
                "recover explicitly before retrying. No automatic cleanup is authorized."
            ) from error
        raise


def fetch(url, checksum, limit):
    with urllib.request.urlopen(url, timeout=60) as response:
        data = response.read(limit + 1)
    require(len(data) <= limit and digest(data) == checksum, f"Release digest mismatch: {url}")
    return data


def render(source):
    text = source.decode("utf-8")
    old = 'AGE="${PASSAGE_AGE:-age}"'
    require(text.count(old) == 1, "Unexpected upstream Passage backend declaration")
    text = text.replace(old, f'AGE="{ROOT}/rage"', 1)
    require(text.count("age-keygen -o $IDENTITIES_FILE") == 1, "Unexpected upstream identity guidance")
    text = text.replace("age-keygen -o $IDENTITIES_FILE", "rage-keygen -o $IDENTITIES_FILE", 1)
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if "# PLATFORM_FUNCTION_FILE" in line]
    require(len(matches) == 1, "Unexpected upstream Passage platform declaration")
    # Upstream Makefile removes this line on Linux, where no platform file exists.
    lines.pop(matches[0])
    text = "".join(lines)
    require(text.count('SYSTEM_EXTENSION_DIR=""') == 1, "Unexpected upstream extension declaration")
    return text.replace('SYSTEM_EXTENSION_DIR=""', f'SYSTEM_EXTENSION_DIR="{ROOT}/extensions"', 1).encode()


def rage_from_archive(archive, arch):
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        result = {}
        all_members = tar.getmembers()
        for name in ("rage", "rage-keygen"):
            members = [item for item in all_members if item.name == f"rage/{name}"]
            require(len(members) == 1 and members[0].isreg() and members[0].size <= 50 * 1024 * 1024,
                    f"Unexpected upstream Rage archive layout for {name}")
            stream = tar.extractfile(members[0])
            require(stream is not None, f"Rage archive has no {name} payload")
            data = stream.read()
            require(len(data) == members[0].size, f"Truncated Rage archive member: {name}")
            inspect_elf(data, arch)
            result[name] = data
    return result


def write_file(directory, name, data, mode):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(name, flags, mode, dir_fd=directory)
    with os.fdopen(fd, "wb") as output:
        output.write(data)
        output.flush()
        os.fchmod(output.fileno(), mode)
        os.fsync(output.fileno())


def require_directory_binding(parent, directory):
    parent_opened = os.fstat(parent)
    parent_named = os.stat(ROOT.parent, follow_symlinks=False)
    opened = os.fstat(directory)
    named = os.stat(ROOT.name, dir_fd=parent, follow_symlinks=False)
    absolute = os.stat(ROOT, follow_symlinks=False)
    require(stat.S_ISDIR(parent_named.st_mode)
            and (parent_opened.st_dev, parent_opened.st_ino) == (parent_named.st_dev, parent_named.st_ino)
            and stat.S_ISDIR(opened.st_mode) and opened.st_uid == 0
            and not opened.st_mode & 0o022
            and (opened.st_dev, opened.st_ino) == (named.st_dev, named.st_ino)
            and (opened.st_dev, opened.st_ino) == (absolute.st_dev, absolute.st_ino),
            f"Passage provider directory changed during installation: {ROOT}")


def install(arch):
    present = preflight(arch)
    changed = False
    if not present:
        source = fetch(SOURCE_URL, SOURCE_SHA256, 1024 * 1024)
        suffix, checksum = ARCHIVES[arch][:2]
        url = f"https://github.com/str4d/rage/releases/download/v{RAGE_VERSION}/rage-v{RAGE_VERSION}-{suffix}-linux.tar.gz"
        backend = rage_from_archive(fetch(url, checksum, 50 * 1024 * 1024), arch)
        passage = render(source)
        licenses = {name: fetch(url, sha256, 1024 * 1024)
                    for name, (url, sha256) in LICENSES.items()}
        # Publish the directory exclusively, then write only through its open
        # descriptor. Never remove incomplete state: a concurrent writer may
        # have added or replaced names, and pathname cleanup cannot prove ownership.
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        parent = os.open(ROOT.parent, flags)
        directory = None
        created = False
        try:
            parent_info = os.fstat(parent)
            require(stat.S_ISDIR(parent_info.st_mode) and parent_info.st_uid == 0
                    and not parent_info.st_mode & 0o022,
                    f"Unsafe or redirected directory: {ROOT.parent}")
            previous_umask = os.umask(0)
            try:
                os.mkdir(ROOT.name, 0o755, dir_fd=parent)
                created = True
            finally:
                os.umask(previous_umask)
            directory = os.open(ROOT.name, flags, dir_fd=parent)
            require_directory_binding(parent, directory)
            os.fsync(parent)
            previous_umask = os.umask(0)
            try:
                os.mkdir("extensions", 0o755, dir_fd=directory)
            finally:
                os.umask(previous_umask)
            write_file(directory, "passage", passage, 0o755)
            write_file(directory, "rage", backend["rage"], 0o755)
            write_file(directory, "rage-keygen", backend["rage-keygen"], 0o755)
            for name, content in licenses.items():
                write_file(directory, name, content, 0o644)
            marker = {"owner": OWNER, "architecture": arch, "source_sha256": SOURCE_SHA256,
                      "archive_sha256": checksum, "passage_sha256": digest(passage),
                      "rage_sha256": digest(backend["rage"]),
                      "keygen_sha256": digest(backend["rage-keygen"])}
            write_file(directory, ".owner.json", (json.dumps(marker, sort_keys=True) + "\n").encode(), 0o644)
            os.fsync(directory)
            require_directory_binding(parent, directory)
            require(preflight(arch), "Passage provider disappeared before validation")
            require_directory_binding(parent, directory)
        except Exception as error:
            if created:
                raise ValueError(
                    f"Passage installation did not finish at {ROOT}: {error}. "
                    "No automatic cleanup was attempted; preserve the directory and its contents "
                    "for explicit ownership inspection and recovery before retrying."
                ) from error
            if os.path.lexists(ROOT):
                raise ValueError(
                    f"Could not exclusively create {ROOT}: {error}. Preserve the existing "
                    "path and inspect its ownership; no automatic cleanup or adoption was attempted."
                ) from error
            raise
        finally:
            if directory is not None:
                os.close(directory)
            os.close(parent)
        changed = True
    parent = None
    directory = None
    try:
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        parent = os.open(ROOT.parent, flags)
        directory = os.open(ROOT.name, flags, dir_fd=parent)
        require_directory_binding(parent, directory)
        require(preflight(arch), "Passage provider disappeared before command publication")
        for link, name in ((PUBLIC, "passage"), (KEYGEN, "rage-keygen")):
            require_directory_binding(parent, directory)
            if not os.path.lexists(link):
                link.symlink_to(ROOT / name)
                changed = True
        require_directory_binding(parent, directory)
        require(preflight(arch), "Passage provider disappeared during command publication")
        require_directory_binding(parent, directory)
    except Exception as error:
        raise ValueError(
            f"Passage publication did not finish: {error}. Preserve {ROOT}, {PUBLIC}, "
            f"and {KEYGEN}; no automatic cleanup or replacement was attempted. "
            "Inspect their ownership before recovery; retry only after preflight succeeds."
        ) from error
    finally:
        if directory is not None:
            os.close(directory)
        if parent is not None:
            os.close(parent)
    if changed:
        print("PASSAGE_CHANGED")


if __name__ == "__main__":
    try:
        require(len(sys.argv) == 3 and sys.argv[1] in ("preflight", "install"), "Invalid provider invocation")
        if sys.argv[1] == "preflight":
            preflight(sys.argv[2])
        else:
            install(sys.argv[2])
    except (OSError, ValueError, KeyError, struct.error, subprocess.SubprocessError, tarfile.TarError) as error:
        print(f"Passage provider: {error}", file=sys.stderr)
        sys.exit(1)
