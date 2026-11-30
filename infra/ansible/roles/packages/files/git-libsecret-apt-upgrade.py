#!/usr/bin/python3 -I
"""Guard selected apt transactions and bounded fresh Git helper enrollment."""

import base64
from collections import deque
import hashlib
import json
import os
import posixpath
import pwd
import re
import shlex
import stat
import subprocess
import sys
import tarfile


PACKAGE = "dragonarchy-git-libsecret"
VERSION = "2.53.0-1"
HELPER_DEB = "/var/cache/dragonarchy-git-libsecret-v2/helper.deb"
PROTECTED = (
    "/usr/lib/git-core/git-credential-libsecret",
    "/usr/lib/git-core/git-credential-libsecret.dpkg-new",
    "/usr/lib/git-core/git-credential-libsecret.dpkg-tmp",
    "/usr/lib/git-core/git-credential-libsecret.dpkg-old",
    "/usr/lib/git-core/git-credential-libsecret.dpkg-dist",
    "/usr/lib/git-core/.dragonarchy-git-libsecret-v1",
    "/usr/share/doc/dragonarchy-git-libsecret",
    "/usr/local/share/dragon-git-libsecret",
    "/var/lib/dragonarchy-git-libsecret",
    "/var/cache/dragonarchy-git-libsecret-v2",
    "/var/cache/dragonarchy/git-libsecret-build",
    "/var/cache/dragonarchy/git-2.53.0.tar.xz",
)
NO_ACTION = ("Simulate", "Download-Only", "Print-URIs")
VIVALDI_DEB = "/var/cache/dragonarchy/vivaldi-stable_8.3.4191.30-1_amd64.deb"
VIVALDI_VERSION = "8.3.4191.30-1"
VIVALDI_SHA256 = "f657f0838447d115784ff4065f9151f010f082d624c1e2e126c4853559657f8b"


def apt_config(binary, queries):
    # argv[0] selects the scope; no configuration values go to the logs.
    args = [binary, "shell"]
    for index, query in enumerate(queries):
        args.extend([f"N{index}", query])
    result = subprocess.run(args, executable="/usr/bin/apt-config",
                            text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    if result.returncode:
        raise ValueError("cannot read apt configuration")
    values = {}
    for line in result.stdout.splitlines():
        words = shlex.split(line)
        if len(words) != 1 or "=" not in words[0]:
            raise ValueError("unrecognized apt-config output")
        key, value = words[0].split("=", 1)
        if key not in {f"N{i}" for i in range(len(queries))} or key in values:
            raise ValueError("unrecognized apt-config setting")
        values[key] = value
    return [values.get(f"N{i}", "") for i in range(len(queries))]


def refuse_no_action(binary="apt-get"):
    values = apt_config(binary, [f"APT::Get::{option}/b" for option in NO_ACTION])
    for index, option in enumerate(NO_ACTION):
        if values[index] not in ("", "true", "false"):
            raise ValueError("unrecognized apt no-action setting")
        if values[index] == "true":
            raise ValueError(f"APT::Get::{option} is enabled; no package action was performed")


def require_matching_state_config(apt_pkg):
    # Python's cache is used only for installed state/provider identification,
    # never to select versions. Refuse different state/index views.
    paths = [
        ("Dir::State::status", "f"),
        ("Dir::State::extended_states", "f"),
        ("Dir::State::lists", "d"),
        ("Dir::Etc::sourcelist", "f"),
        ("Dir::Etc::sourceparts", "d"),
        ("Dir::Cache::pkgcache", "f"),
        ("Dir::Cache::srcpkgcache", "f"),
        ("APT::Architecture", ""),
        ("RootDir", ""),
    ]
    config = apt_pkg.config
    expected = []
    for key, kind in paths:
        if not config.exists(key):
            expected.append("")
        elif kind == "f":
            expected.append(config.find_file(key))
        elif kind == "d":
            expected.append(config.find_dir(key))
        else:
            expected.append(config.find(key))
    queries = [key + ("/" + kind if kind else "") for key, kind in paths]
    if apt_config("apt-get", queries) != expected:
        raise ValueError("apt-get and python-apt use different package state or index views")
    # apt-mark must operate on the same package status and extended state.
    mark_indexes = (0, 1, 7, 8)
    if apt_config("apt-mark", [queries[i] for i in mark_indexes]) != [expected[i] for i in mark_indexes]:
        raise ValueError("apt-mark and python-apt use different package state views")
    for binary in ("apt-get", "apt-mark"):
        for setting in ("Architectures", "BarbarianArchitectures"):
            key = f"Binary::{binary}::APT::{setting}"
            if config.exists(key) and (config.find(key) or config.value_list(key)):
                raise ValueError(f"{binary} has a separate {setting} list")
    setting = apt_config("apt-mark", ["APT::Mark::Simulate/b"])[0]
    if setting not in ("", "false"):
        raise ValueError("apt-mark simulation is enabled or unrecognized")


def installed_owner(cache, name):
    import apt_pkg

    try:
        package = cache[name]
        if package._pkg.current_state == apt_pkg.CURSTATE_INSTALLED:
            return package.name
        return None
    except KeyError:
        if not cache.is_virtual_package(name):
            return None
        providers = [
            package.name for package in cache.get_providing_packages(name, candidate_only=False)
            if package._pkg.current_state == apt_pkg.CURSTATE_INSTALLED
            and package.installed is not None and name in package.installed.provides
        ]
        providers = sorted(set(providers))
        if len(providers) > 1:
            raise ValueError(f"multiple installed providers for {name}")
        return providers[0] if providers else None


def auto_packages():
    result = subprocess.run(["/usr/bin/apt-mark", "showauto"], check=True,
                            text=True, stdout=subprocess.PIPE)
    return set(result.stdout.splitlines())


def verify_vivaldi_file(path, original=False):
    digest = hashlib.sha256()
    flags = os.O_RDONLY | (os.O_NOFOLLOW if original else 0)
    with os.fdopen(os.open(path, flags), "rb") as artifact:
        info = os.fstat(artifact.fileno())
        if original:
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or
                    info.st_nlink != 1 or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH)):
                raise ValueError("Vivaldi bootstrap is not a protected regular file")
        for block in iter(lambda: artifact.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != VIVALDI_SHA256:
        raise ValueError("Vivaldi transaction archive does not match the verified deb")
    return info.st_dev, info.st_ino


def witness_info(fd, identity):
    info = os.fstat(fd)
    if (fd < 3 or not stat.S_ISREG(info.st_mode) or info.st_nlink != 0 or
            info.st_uid != 0 or (info.st_dev, info.st_ino) != identity or
            info.st_size not in (0, 1)):
        raise ValueError("invalid transaction witness descriptor")
    return info


def verify_helper_file(path, digest, original=False):
    flags = os.O_RDONLY | (os.O_NOFOLLOW if original else 0)
    with os.fdopen(os.open(path, flags), "rb") as artifact:
        info = os.fstat(artifact.fileno())
        if (not stat.S_ISREG(info.st_mode) or
                (original and (info.st_uid != 0 or info.st_nlink != 1 or
                               info.st_mode & (stat.S_IWGRP | stat.S_IWOTH)))):
            raise ValueError("Git helper archive is not a protected regular file")
        checksum = hashlib.sha256()
        for block in iter(lambda: artifact.read(1024 * 1024), b""):
            checksum.update(block)
    if checksum.hexdigest() != digest:
        raise ValueError("Git helper archive changed during enrollment")
    return info.st_dev, info.st_ino


def archive_name(name):
    if not name or name.startswith("/") or "\n" in name or "\x00" in name:
        raise ValueError("invalid dependency archive path")
    if ".." in name.split("/"):
        raise ValueError("dependency archive path contains parent traversal")
    return posixpath.normpath("/" + name)


def overlaps(path, target):
    return path == target or path.startswith(target + "/") or target.startswith(path.rstrip("/") + "/")


def resolve_staged(path, links):
    # Resolve both installed and proposed symlinks, including relative links.
    pending = deque(path.split("/"))
    parts = []
    followed = 0
    while pending:
        part = pending.popleft()
        if part in ("", "."):
            continue
        if part == "..":
            if parts:
                parts.pop()
            continue
        candidate = "/" + "/".join(parts + [part])
        target = links.get(candidate)
        if target is None and os.path.islink(candidate):
            target = os.readlink(candidate)
        if target is None:
            parts.append(part)
            continue
        followed += 1
        if followed > 40:
            raise ValueError("dependency path contains a symlink loop")
        if target.startswith("/"):
            parts = []
        pending.extendleft(reversed(target.split("/")))
    return "/" + "/".join(parts)


def dpkg_state_file(name, required=True):
    directory = os.lstat("/var/lib/dpkg")
    if (not stat.S_ISDIR(directory.st_mode) or directory.st_uid != 0 or
            directory.st_mode & 0o022):
        raise ValueError("unsafe dpkg administrative directory")
    path = "/var/lib/dpkg/" + name
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        if required:
            raise
        return None
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or
            info.st_nlink != 1 or info.st_mode & 0o022):
        os.close(fd)
        raise ValueError("unsafe dpkg state file")
    return os.fdopen(fd, "r", encoding="utf-8")


def require_fresh_package(name):
    # A version-2 old-version field does not prove absence of residual dpkg
    # state. Do not attempt to predict obsolete-file removal on an upgrade.
    import apt_pkg

    with dpkg_state_file("status") as status:
        for section in apt_pkg.TagFile(status):
            if "Package" not in section or "Status" not in section:
                raise ValueError("unrecognized dpkg status entry")
            if section["Package"] != name:
                continue
            if (not re.fullmatch(r"(?:unknown|install|hold|deinstall|purge) ok not-installed",
                                 section["Status"]) or "Conffiles" in section):
                raise ValueError(f"package {name} has installed or residual dpkg state")
    directory = "/var/lib/dpkg/info"
    info = os.lstat(directory)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022):
        raise ValueError("unsafe dpkg information directory")
    prefix = re.compile(r"^" + re.escape(name) + r"(?::[A-Za-z0-9-]+)?\.")
    if any(prefix.match(item) for item in os.listdir(directory)):
        raise ValueError(f"package {name} has residual dpkg information")


def require_clean_dpkg_updates():
    directory = os.lstat("/var/lib/dpkg")
    if not stat.S_ISDIR(directory.st_mode) or directory.st_uid != 0 or directory.st_mode & 0o022:
        raise ValueError("unsafe dpkg administrative directory")
    updates = "/var/lib/dpkg/updates"
    info = os.lstat(updates)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022 or
            os.listdir(updates)):
        raise ValueError("dpkg has unsafe or pending administrative updates")


def inspect_installed_dependency(name, version):
    # Version 2 has no architecture field. Only a single fully installed
    # native/all instance can be bound to its old dpkg inventory.
    import apt_pkg

    apt_pkg.init_config()
    apt_pkg.init_system()
    architectures = apt_pkg.get_architectures()
    if len(architectures) != 1:
        raise ValueError("APT version 2 cannot bind multiarch installed state")
    found = []
    with dpkg_state_file("status") as status:
        for section in apt_pkg.TagFile(status):
            if "Package" not in section or "Status" not in section:
                raise ValueError("unrecognized dpkg status entry")
            if section["Package"] == name:
                found.append({key: section[key] for key in
                              ("Status", "Version", "Architecture", "Conffiles")
                              if key in section})
    if (len(found) != 1 or found[0].get("Status") not in
            ("install ok installed", "hold ok installed") or
            found[0].get("Version") != version or
            found[0].get("Architecture") not in ("all", architectures[0])):
        raise ValueError(f"dependency {name} has ambiguous or interrupted installed state")

    directory = "/var/lib/dpkg/info"
    info = os.lstat(directory)
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
        raise ValueError("unsafe dpkg information directory")
    list_pattern = re.compile(r"^" + re.escape(name) + r"(?::[A-Za-z0-9-]+)?\.list$")
    lists = [item for item in os.listdir(directory) if list_pattern.fullmatch(item)]
    allowed = {name + ".list", name + ":" + architectures[0] + ".list"}
    if len(lists) != 1 or lists[0] not in allowed:
        raise ValueError(f"dependency {name} has ambiguous installed file ownership")

    old = []
    with dpkg_state_file("info/" + lists[0]) as inventory:
        for line in inventory:
            if not line.endswith("\n"):
                raise ValueError("incomplete installed file inventory")
            path = line[:-1]
            if path == "/.":
                path = "/"
            if (not path.startswith("/") or path.startswith("//") or
                    posixpath.normpath(path) != path or "\x00" in path or "\r" in path):
                raise ValueError("unrecognized installed file path")
            old.append((path, "old", "", 0, 0, ""))
    if not old:
        raise ValueError(f"dependency {name} has an empty installed file inventory")
    for line in found[0].get("Conffiles", "").splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"\s*(/.+) ([0-9a-f]{32}|newconffile)(?: obsolete)?", line)
        if not match:
            raise ValueError("unrecognized installed conffile metadata")
        path = match.group(1)
        if (path.startswith("//") or posixpath.normpath(path) != path or
                "\x00" in path or "\r" in path):
            raise ValueError("unrecognized installed conffile path")
        old.append((path, "old-conffile", "", 0, 0, ""))
    return old


def check_dpkg_namespace(links):
    # Refuse relevant diversions and overrides rather than infer dpkg's
    # package-specific redirection or effective ancestor ownership.
    def relevant(path):
        if (not path.startswith("/") or path.startswith("//") or
                posixpath.normpath(path) != path or "\x00" in path):
            raise ValueError("unrecognized dpkg namespace path")
        return any(overlaps(resolved, target)
                   for resolved in (path, os.path.realpath(path), resolve_staged(path, links))
                   for target in PROTECTED)

    diversions = dpkg_state_file("diversions", required=False)
    if diversions is not None:
        with diversions:
            records = diversions.read().splitlines()
        if len(records) % 3:
            raise ValueError("unrecognized dpkg diversions database")
        for index in range(0, len(records), 3):
            original, destination, owner = records[index:index + 3]
            if not owner or relevant(original) or relevant(destination):
                raise ValueError("dpkg diversion affects the protected Git namespace")

    overrides = dpkg_state_file("statoverride", required=False)
    if overrides is not None:
        with overrides:
            for line in overrides:
                fields = line.rstrip("\n").split(None, 3)
                if (len(fields) != 4 or not re.fullmatch(r"[0-7]+", fields[2]) or
                        relevant(fields[3])):
                    raise ValueError("dpkg stat override affects or cannot be bound to the protected Git namespace")


def check_dependency_paths(entries, existing_ancestors=False, old_entries=()):
    # Check the current namespace as well as all proposed links in this round.
    # Reject ambiguity instead of attempting to predict dpkg's package order.
    links = {}
    for path, kind, link, mode, uid, uname in entries:
        if kind == "symlink":
            location = os.path.join(os.path.realpath(posixpath.dirname(path)),
                                    posixpath.basename(path))
            if location in links:
                raise ValueError("ambiguous dependency symlink actions")
            links[location] = link
    for location in links:
        parent = posixpath.dirname(location)
        if resolve_staged(parent, links) != os.path.realpath(parent):
            raise ValueError("dependency symlink has an ambiguous staged parent")
    check_dpkg_namespace(links)
    for path, kind, link, mode, uid, uname in (*entries, *old_entries):
        for resolved in (path, os.path.realpath(path), resolve_staged(path, links)):
            if existing_ancestors:
                parent = posixpath.dirname(resolved)
                while parent != "/":
                    if any(target.startswith(parent + "/") for target in PROTECTED):
                        info = os.lstat(parent)
                        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or
                                info.st_mode & 0o022):
                            raise ValueError("protected namespace ancestor is absent or unsafe")
                    parent = posixpath.dirname(parent)
            for target in PROTECTED:
                if resolved == target or resolved.startswith(target + "/"):
                    raise ValueError("dependency claims the protected Git namespace")
                if target.startswith(resolved.rstrip("/") + "/") and resolved != "/":
                    if kind in ("old", "old-retained"):
                        if path != resolved or kind != "old-retained":
                            raise ValueError("upgrade may remove a protected namespace ancestor")
                        info = os.lstat(path)
                        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or
                                info.st_mode & 0o022):
                            raise ValueError("installed protected ancestor is unsafe")
                        continue
                    if kind != "directory" or uid != 0 or uname not in ("", "root") or mode & 0o022:
                        raise ValueError("dependency changes a protected namespace ancestor")
                    if existing_ancestors:
                        info = os.lstat(resolved)
                        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or
                                info.st_mode & 0o022):
                            raise ValueError("protected namespace ancestor is absent or unsafe")
        if kind in ("symlink", "hardlink"):
            if not link or "\n" in link or "\x00" in link:
                raise ValueError("invalid dependency link target")
            if kind == "hardlink":
                destination = archive_name(link)
            else:
                destination = link if link.startswith("/") else posixpath.join(posixpath.dirname(path), link)
            for resolved in (os.path.realpath(destination), resolve_staged(destination, links)):
                if any(overlaps(resolved, target) for target in PROTECTED):
                    raise ValueError("dependency link reaches the protected Git namespace")


def archive_digest(fd):
    digest = hashlib.sha256()
    offset = 0
    while True:
        data = os.pread(fd, 1024 * 1024, offset)
        if not data:
            return digest.hexdigest()
        digest.update(data)
        offset += len(data)


def read_deb_tar(fd, option, visitor):
    # dpkg-deb decompresses the same already-open archive; no files are extracted.
    proc = subprocess.Popen(
        ["/usr/bin/dpkg-deb", option, f"/proc/self/fd/{fd}"],
        pass_fds=(fd,), stdout=subprocess.PIPE)
    try:
        with tarfile.open(fileobj=proc.stdout, mode="r|") as archive:
            for member in archive:
                if member.pax_headers or archive.pax_headers:
                    raise ValueError("unsupported PAX dependency archive")
                visitor(archive, member)
        while proc.stdout.read(1024 * 1024):
            pass
        if proc.wait() != 0:
            raise ValueError("cannot read dependency archive")
    except Exception:
        proc.terminate()
        proc.wait()
        raise
    finally:
        proc.stdout.close()


def inspect_dependency(path, name, version, installed=False):
    import apt_pkg
    apt_pkg.init_config()

    # Reject aliases and untrusted writable archive directories. The _apt
    # sandbox may own an acquired archive; its account is trusted here.
    if not path.startswith("/") or posixpath.normpath(path) != path:
        raise ValueError("unexpected dependency archive pathname")
    parent = "/"
    for component in path.strip("/").split("/")[:-1]:
        parent = posixpath.join(parent, component)
        info = os.lstat(parent)
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or
                info.st_mode & 0o022):
            raise ValueError("unsafe dependency archive directory")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        try:
            apt_uid = pwd.getpwnam("_apt").pw_uid
        except KeyError:
            apt_uid = 0
        if (not stat.S_ISREG(info.st_mode) or info.st_uid not in (0, apt_uid) or
                info.st_nlink != 1 or info.st_mode & 0o022):
            raise ValueError("unsafe dependency archive metadata")
        before = archive_digest(fd)
        control = {}
        conffiles = []
        seen_control = set()

        def control_member(archive, member):
            item = archive_name(member.name)
            if item == "/" and member.isdir():
                return
            if item.count("/") != 1 or not member.isfile() or item in seen_control:
                raise ValueError("unexpected dependency control archive member")
            seen_control.add(item)
            if item in ("/control", "/conffiles"):
                if member.size > 1024 * 1024:
                    raise ValueError("oversized dependency control metadata")
                data = archive.extractfile(member).read()
                if len(data) != member.size:
                    raise ValueError("truncated dependency control metadata")
                if item == "/control":
                    control["data"] = data.decode("utf-8")
                else:
                    conffiles.extend(data.decode("utf-8").splitlines())

        read_deb_tar(fd, "--ctrl-tarfile", control_member)
        if "data" not in control:
            raise ValueError("dependency archive lacks control metadata")
        fields = []
        for line in control["data"].splitlines():
            if line and not line[0].isspace():
                field, separator, _ = line.partition(":")
                if not separator or not re.fullmatch(r"[A-Za-z0-9-]+", field):
                    raise ValueError("unrecognized dependency control field")
                fields.append(field.lower())
        if len(fields) != len(set(fields)):
            raise ValueError("duplicate dependency control field")
        section = apt_pkg.TagSection(control["data"])
        if (section["Package"] != name or section["Version"] != version or
                section["Architecture"] not in ["all", *apt_pkg.get_architectures()]):
            raise ValueError("dependency archive identity differs from the apt action")
        if installed and "Replaces" in section and section["Replaces"].strip():
            raise ValueError("dependency upgrade has unreviewed package replacement effects")
        for field in ("Replaces", "Breaks", "Conflicts", "Provides"):
            if field in section and re.search(
                    r"(?<![a-z0-9+.-])dragonarchy-git-libsecret(?![a-z0-9+.-])",
                    section[field], re.IGNORECASE):
                raise ValueError("dependency has a conflicting Git helper relationship")
        entries = []
        for line in conffiles:
            line = line.rstrip()
            if line.startswith("remove-on-upgrade "):
                line = line[len("remove-on-upgrade "):]
            if not line.startswith("/") or ".." in line.split("/") or "\x00" in line:
                raise ValueError("unrecognized dependency conffile")
            entries.append((posixpath.normpath(line), "conffile", "", 0, 0, ""))

        seen = set()

        def data_member(archive, member):
            item = archive_name(member.name)
            if item in seen:
                raise ValueError("duplicate dependency archive path")
            seen.add(item)
            if member.isdir():
                kind = "directory"
            elif member.type in (tarfile.REGTYPE, tarfile.AREGTYPE):
                kind = "file"
            elif member.issym():
                kind = "symlink"
            elif member.islnk():
                kind = "hardlink"
            else:
                raise ValueError("unsupported dependency archive member type")
            entries.append((item, kind, member.linkname, member.mode, member.uid, member.uname))

        read_deb_tar(fd, "--fsys-tarfile", data_member)
        final = os.stat(path, follow_symlinks=False)
        after = os.fstat(fd)
        if ((final.st_dev, final.st_ino) != (info.st_dev, info.st_ino) or
                (after.st_size, after.st_mtime_ns, after.st_ctime_ns) !=
                (info.st_size, info.st_mtime_ns, info.st_ctime_ns) or
                archive_digest(fd) != before):
            raise ValueError("dependency archive changed during inspection")
        return entries, (path, info.st_dev, info.st_ino, before)
    finally:
        os.close(fd)


def recheck_dependency_archive(binding):
    path, device, inode, digest = binding
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or (info.st_dev, info.st_ino) != (device, inode) or
                archive_digest(fd) != digest):
            raise ValueError("dependency archive changed before the apt hook completed")
    finally:
        os.close(fd)


def check_transaction(witness=None, helper=None, fresh=False):
    # APT sends this before invoking dpkg, including configure/remove actions.
    if witness is not None:
        witness_info(*witness)
    if os.environ.get("APT_HOOK_INFO_FD") != "0" or sys.stdin.readline() != "VERSION 2\n":
        raise ValueError("APT did not supply the requested version 2 hook protocol")
    for line in sys.stdin:
        if line == "\n":
            break
    else:
        raise ValueError("incomplete APT hook configuration")
    if fresh or helper is not None:
        require_clean_dpkg_updates()
    vivaldi_unpack = False
    helper_unpack = False
    dependency_entries = []
    old_dependency_entries = []
    dependency_unpacks = {}
    dependency_archives = []
    for line in sys.stdin:
        if not line.endswith("\n"):
            raise ValueError("incomplete APT package action")
        fields = line.rstrip("\n").split(maxsplit=4)
        if (len(fields) != 5 or not re.fullmatch(r"[a-z0-9][a-z0-9+.-]*", fields[0]) or
                fields[2] not in ("<", "=", ">")):
            raise ValueError("unrecognized APT package action")
        unpack = fields[4] not in ("**CONFIGURE**", "**REMOVE**")
        if unpack and not fields[4].startswith("/"):
            raise ValueError("APT reported an unrecognized package action")
        if helper is not None or fresh:
            if fields[0] != PACKAGE:
                if fields[4] == "**REMOVE**":
                    raise ValueError("fresh Git enrollment would remove a package")
                if unpack:
                    if fields[3] == "-" or fields[0] in dependency_unpacks:
                        raise ValueError("ambiguous dependency unpack action")
                    installed = fresh and fields[1] != "-"
                    if installed:
                        import apt_pkg
                        old = inspect_installed_dependency(fields[0], fields[1])
                        comparison = apt_pkg.version_compare(fields[1], fields[3])
                        if ((fields[2] == "<" and comparison >= 0) or
                                (fields[2] == "=" and comparison != 0) or
                                fields[2] not in ("<", "=")):
                            raise ValueError("unexpected installed dependency version transition")
                    else:
                        if fields[1:3] != ["-", "<"]:
                            raise ValueError("ambiguous dependency unpack action")
                        require_fresh_package(fields[0])
                    entries, binding = inspect_dependency(fields[4], fields[0], fields[3], installed)
                    if installed:
                        retained = {path for path, kind, _, _, _, _ in entries if kind == "directory"}
                        old_dependency_entries.extend(
                            (path, "old-retained" if kind == "old" and path in retained else kind,
                             link, mode, uid, uname)
                            for path, kind, link, mode, uid, uname in old)
                    dependency_entries.extend(entries)
                    dependency_archives.append(binding)
                    dependency_unpacks[fields[0]] = fields[3]
                else:
                    import apt_pkg
                    apt_pkg.init_config()
                    if len(apt_pkg.get_architectures()) != 1:
                        raise ValueError("APT version 2 cannot bind multiarch dependency configuration")
                    if fields[3] == "-" or dependency_unpacks.get(fields[0]) != fields[3]:
                        raise ValueError("dependency configuration has no preceding inspected unpack in this apt round")
                continue
            if fresh:
                raise ValueError("APT would change the not-yet-enrolled Git helper")
            if fields[4] == "**REMOVE**":
                raise ValueError("fresh Git enrollment would remove the helper")
            if unpack:
                digest, identity = helper
                if fields[1:4] != ["-", "<", VERSION] or helper_unpack:
                    raise ValueError("unexpected fresh Git helper unpack")
                require_fresh_package(PACKAGE)
                if (verify_helper_file(HELPER_DEB, digest, original=True) != identity or
                        verify_helper_file(fields[4], digest) != identity):
                    raise ValueError("APT did not select the freshly built Git archive")
                helper_unpack = True
            elif (fields[1:4] not in (["-", "<", VERSION], [VERSION, "=", VERSION]) or
                  (not helper_unpack and witness_info(*witness).st_size != 1)):
                raise ValueError("unexpected Git helper configuration action")
            continue
        if fields[0] == PACKAGE:
            raise ValueError("APT would change the enrolled Git helper")
        if witness is not None and fields[0] == "vivaldi-stable" and unpack:
            if (not fields[4].startswith("/") or
                    fields[1:4] != ["-", "<", VIVALDI_VERSION] or
                    vivaldi_unpack):
                raise ValueError("unexpected Vivaldi package action")
            original = verify_vivaldi_file(VIVALDI_DEB, original=True)
            if verify_vivaldi_file(fields[4]) != original:
                raise ValueError("APT did not select the protected Vivaldi archive")
            vivaldi_unpack = True
    if helper is not None or fresh:
        check_dependency_paths(dependency_entries, existing_ancestors=fresh,
                               old_entries=old_dependency_entries)
        for binding in dependency_archives:
            recheck_dependency_archive(binding)
    # Record only after the whole action stream has passed, including any
    # later action on the protected helper. Apt invokes hook rounds serially.
    if vivaldi_unpack or helper_unpack:
        fd, identity = witness
        if witness_info(fd, identity).st_size != 0 or os.pwrite(fd, b"1", 0) != 1:
            raise ValueError("duplicate or incomplete transaction witness")


def hook_options(witness=None, helper=None, fresh=False):
    # The script action transfers this file for the lifetime of the command.
    # Refuse a path that would need shell quoting in APT's hook command.
    path = os.path.abspath(__file__)
    if not re.fullmatch(r"/[A-Za-z0-9_./-]+", path):
        raise ValueError("unsafe APT hook path")
    hook = path + (" --apt-hook-fresh" if fresh else " --apt-hook")
    if witness is not None:
        fd, identity = witness
        hook = f"{path} --apt-hook-vivaldi {fd} {identity[0]} {identity[1]}"
        if helper is not None:
            digest, archive = helper
            hook = (f"{path} --apt-hook-helper {fd} {identity[0]} {identity[1]} "
                    f"{digest} {archive[0]} {archive[1]}")
    # A unique list key avoids replacing a user's existing hook.
    key = "dragonarchy-" + os.urandom(16).hex()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", key):
        raise ValueError("unsafe APT hook key")
    options = [
        "-o", f"DPkg::Pre-Install-Pkgs::{key}={hook}",
        "-o", f"DPkg::Tools::Options::{path}::Version=2",
        "-o", f"DPkg::Tools::Options::{path}::InfoFD=0",
    ]
    if witness is not None:
        options.extend(["-o", f"APT::Keep-Fds::{key}={witness[0]}"])
    return options


def upgrade():
    refuse_no_action()
    require_host_dpkg_config()
    require_simple_dpkg_config()
    # Keep the installed version selected without changing its auto/manual mark.
    os.execv("/usr/bin/apt-get", [
        "/usr/bin/apt-get", "upgrade", "-y", "--no-remove",
        "-o", "APT::Get::Only-Upgrade=true",
        *hook_options(),
        f"{PACKAGE}={VERSION}",
    ])


def interactive_upgrade():
    # This entrypoint exists only in the root-private installation. Presence of
    # the executable is not enrollment: run the same checker as the role.
    path = os.path.abspath(__file__)
    if (os.geteuid() != 0 or not re.fullmatch(
            r"/var/lib/dragonarchy-aptu/g-[0-9a-f]{32}/upgrade\.py", path)):
        raise ValueError("interactive upgrade requires the selected private generation")
    checker = os.path.join(os.path.dirname(path), "package-check.py")
    def enrolled():
        result = subprocess.run(["/usr/bin/python3", "-I", checker], check=True,
                                text=True, stdout=subprocess.PIPE)
        if result.stdout != "READY\n":
            raise ValueError("the selected Git provider is not enrolled")

    enrolled()
    refuse_no_action("apt")
    require_host_dpkg_config("apt")
    require_simple_dpkg_config()
    # Use apt, not the role's noninteractive apt-get -y: preserve its normal
    # prompts and allow-new policy while pinning the already installed helper.
    result = subprocess.run(["/usr/bin/apt", *hook_options(), "-o",
                             "APT::Get::Only-Upgrade=true", "upgrade",
                             f"{PACKAGE}={VERSION}"])
    if result.returncode:
        raise SystemExit(result.returncode if result.returncode > 0 else 128 - result.returncode)
    enrolled()


def install(encoded, no_remove, fresh=False):
    # This bounded state=present implementation accepts only concrete native
    # package names. It does not silently reinterpret apt's regex syntax.
    import apt
    import apt_pkg

    names = json.loads(base64.b64decode(encoded, validate=True))
    if (not isinstance(names, list) or not names or
            any(not isinstance(n, str) or not re.fullmatch(r"[a-z0-9][a-z0-9+.-]+", n)
                or n.endswith(("+", "-")) or n == PACKAGE for n in names)):
        raise ValueError("expected a nonempty list of concrete native package names")
    refuse_no_action()
    require_matching_state_config(apt_pkg)
    require_host_dpkg_config()
    require_simple_dpkg_config()
    cache = apt.Cache()
    requested = []
    owners = {}
    for name in names:
        owner = installed_owner(cache, name)
        if owner:
            if owner.split(":", 1)[0] == PACKAGE:
                raise ValueError("the enrolled helper cannot be selected as a provider")
            owners[name] = owner
        else:
            requested.append(name)

    auto_before = auto_packages()
    if requested:
        args = [
            "/usr/bin/apt-get", "-y",
            "-o", "Dpkg::Options::=--force-confdef",
            "-o", "Dpkg::Options::=--force-confold",
            "-o", "APT::Cmd::Pattern-Only=true",
            *hook_options(fresh=fresh),
        ]
        if no_remove:
            args.append("--no-remove")
        args.extend(["install", *requested])
        subprocess.run(args, check=True)
    # Check satisfaction again in case apt selected a virtual provider or
    # inherited options left a requested package uninstalled.
    cache = apt.Cache()
    selected = []
    for name in names:
        owner = installed_owner(cache, name)
        if not owner or owner.split(":", 1)[0] == PACKAGE:
            raise ValueError(f"selected package {name} has no admissible installed provider")
        if name in owners and owner != owners[name]:
            raise ValueError(f"installed provider for {name} changed during installation")
        selected.append(owner)
    refuse_no_action()
    require_matching_state_config(apt_pkg)
    subprocess.run(["/usr/bin/apt-mark", "-o", "APT::Cmd::Pattern-Only=true",
                    "manual", *sorted(set(selected))], check=True)
    auto_after = auto_packages()
    if any(owner in auto_after for owner in selected):
        raise ValueError("selected package remains automatically installed")
    changed = bool(requested or (auto_before - auto_after))
    print("DRAGONARCHY_APT_CHANGED=" + ("true" if changed else "false"))


def require_host_dpkg_config(binary="apt-get"):
    state, root, chroot, dpkg = apt_config(binary, [
        "Dir::State::status/f", "RootDir", "DPkg::Chroot-Directory/d", "Dir::Bin::dpkg/f",
    ])
    if (state != "/var/lib/dpkg/status" or root not in ("", "/") or
            chroot not in ("", "/") or dpkg != "/usr/bin/dpkg" or
            any(key in os.environ for key in
                ("DPKG_ADMINDIR", "DPKG_ROOT", "DPKG_FORCE",
                 "DPKG_PATH_PASSWD", "DPKG_PATH_GROUP"))):
        raise ValueError("cannot bind apt to the inspected host dpkg state")
    # Dpkg options can redirect its state independently of apt. Permit only
    # conffile-selection flags and retain them in apt's configuration.
    dump = subprocess.run([binary, "-o", "APT::Config::Dump::EmptyValue=true",
                           "-o", 'APT::Config::Dump::Format=%F "%v";\n',
                           "dump", "DPkg::Options"],
                          executable="/usr/bin/apt-config", check=True,
                          text=True, stdout=subprocess.PIPE).stdout
    for line in dump.splitlines():
        if not re.fullmatch(
                r'DPkg::Options(?:::[^\s]*)?\s+"(?:|--(?:force|no-force|refuse)-'
                r'conf(?:def|old|new|miss|ask)(?:,conf(?:def|old|new|miss|ask))*)";', line):
            raise ValueError("inherited dpkg options cannot be bound to the inspected state")


def safe_dpkg_log(line):
    # A custom log must not alias protected state or be replaceable through an
    # untrusted directory. Apply the same checks to dpkg's default log.
    # Outside /var/log, admit only the dedicated Dragonarchy log.
    match = re.fullmatch(
        r"""log(?:[ \t]*=[ \t]*|[ \t]+)(["']?)"""
        r"""(/var/log/[A-Za-z0-9._/-]+|/var/lib/dragonarchy-dpkg-log/dpkg\.log)\1""",
        line,
    )
    if not match:
        return False
    path = match.group(2)
    if posixpath.normpath(path) != path:
        return False
    parent = "/"
    for component in path.strip("/").split("/")[:-1]:
        parent = posixpath.join(parent, component)
        info = os.lstat(parent)
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            return False
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return True
    return (stat.S_ISREG(info.st_mode) and info.st_uid == 0 and
            info.st_nlink == 1 and not info.st_mode & 0o022)


def require_simple_dpkg_config():
    # dpkg reads its own configuration as well as apt's DPkg::Options.
    # Unknown options can redirect state, exclude files or force overwrites.
    directories = ["/etc/dpkg", "/etc/dpkg/dpkg.cfg.d"]
    home = os.environ.get("HOME")
    if home:
        if not os.path.isabs(home) or home.startswith("//") or posixpath.normpath(home) != home:
            raise ValueError("dpkg HOME cannot be inspected")
        directories.append(home)
    existing_directories = set()
    for directory in directories:
        current = "/"
        for component in ["", *directory.strip("/").split("/")]:
            if component:
                current = os.path.join(current, component)
            try:
                info = os.lstat(current)
            except FileNotFoundError:
                break
            if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or
                    info.st_mode & (stat.S_IWGRP | stat.S_IWOTH)):
                raise ValueError("unsafe dpkg configuration directory")
        else:
            existing_directories.add(directory)
    files = []
    directory = "/etc/dpkg/dpkg.cfg.d"
    if directory in existing_directories:
        # dpkg documents the shell pattern [0-9a-zA-Z_-]*: the first
        # character is restricted, but * can match any remaining characters.
        files.extend(os.path.join(directory, name)
                     for name in sorted(os.listdir(directory), key=os.fsencode)
                     if name[0] in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-")
    optional_files = ["/etc/dpkg/dpkg.cfg"]
    if home:
        optional_files.append(os.path.join(home, ".dpkg.cfg"))
    for path in optional_files:
        try:
            os.lstat(path)
        except FileNotFoundError:
            continue
        files.append(path)
    log_seen = False
    for path in files:
        if not stat.S_ISREG(os.lstat(path).st_mode):
            raise ValueError("unsafe dpkg configuration file")
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "r",
                       encoding="utf-8") as config:
            info = os.fstat(config.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or
                    info.st_mode & (stat.S_IWGRP | stat.S_IWOTH)):
                raise ValueError("unsafe dpkg configuration file")
            for line in config:
                line = line.strip()
                log_line = safe_dpkg_log(line)
                log_seen = log_seen or log_line
                if (line and not line.startswith("#") and line != "no-debsig" and
                        not re.fullmatch(
                            r"(?:force|no-force|refuse)-conf(?:def|old|new|miss|ask)"
                            r"(?:,conf(?:def|old|new|miss|ask))*", line) and
                        line not in (
                            "status-logger=(test -x /usr/lib/needrestart/dpkg-status && "
                            "/usr/lib/needrestart/dpkg-status || cat > /dev/null)",
                        ) and not log_line):
                    raise ValueError("dpkg configuration needs guarded transaction review")
    if not log_seen and not safe_dpkg_log("log /var/log/dpkg.log"):
        raise ValueError("unsafe default dpkg log")


def require_helper_files():
    for path, mode in (
            ("/usr/lib/git-core/git-credential-libsecret", 0o755),
            ("/usr/share/doc/dragonarchy-git-libsecret/copyright", 0o644)):
        info = os.lstat(path)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or
                info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != mode):
            raise ValueError("installed Git helper file metadata is unexpected")
        owner = subprocess.run(
            ["/usr/bin/dpkg-query", "--admindir=/var/lib/dpkg", "-S", path],
            check=True, text=True, stdout=subprocess.PIPE).stdout.strip()
        if owner != f"{PACKAGE}: {path}":
            raise ValueError("installed Git helper file owner is unexpected")
    verified = subprocess.run(
        ["/usr/bin/dpkg", "--admindir=/var/lib/dpkg", "--verify", PACKAGE],
        check=True, text=True, stdout=subprocess.PIPE).stdout
    if verified.strip():
        raise ValueError("installed Git helper files fail dpkg verification")


def install_vivaldi():
    # This is deliberately limited to first enrollment, not an upgrade or repair.
    import apt
    import apt.debfile
    import apt_pkg

    refuse_no_action()
    require_matching_state_config(apt_pkg)
    require_host_dpkg_config()
    require_simple_dpkg_config()
    verify_vivaldi_file(VIVALDI_DEB, original=True)
    cache = apt.Cache()
    deb = apt.debfile.DebPackage(VIVALDI_DEB, cache=cache)
    if "Recommends" in deb and deb["Recommends"].strip():
        raise ValueError("Vivaldi Recommends need local-deb semantics review")
    if (deb["Package"] != "vivaldi-stable" or deb["Version"] != VIVALDI_VERSION or
            deb["Architecture"] != "amd64" or apt_pkg.config.find("APT::Architecture") != "amd64"):
        raise ValueError("unexpected Vivaldi deb identity or native architecture")
    try:
        browser = cache["vivaldi-stable:amd64"]
    except KeyError:
        browser = None
    if browser is not None and browser._pkg.current_state != apt_pkg.CURSTATE_NOT_INSTALLED:
        raise ValueError("Vivaldi package state is not fresh; preserve it for review")

    if not hasattr(os, "memfd_create") or os.geteuid() != 0:
        raise ValueError("a root-owned anonymous Vivaldi transaction witness is required")
    fd = os.memfd_create("dragonarchy-vivaldi-witness", os.MFD_CLOEXEC)
    try:
        os.fchmod(fd, 0o600)
        info = os.fstat(fd)
        witness = (fd, (info.st_dev, info.st_ino))
        witness_info(*witness)
        try:
            subprocess.run([
                "/usr/bin/apt-get", "-y", "--no-remove",
                "-o", "Dpkg::Options::=--force-confdef",
                "-o", "Dpkg::Options::=--force-confold",
                "-o", "DPkg::Lock::Timeout=60",
                *hook_options(witness), "install", VIVALDI_DEB,
            ], pass_fds=(fd,), check=True)
            if witness_info(*witness).st_size != 1 or os.pread(fd, 2, 0) != b"1":
                raise ValueError("APT did not witness the verified Vivaldi unpack")
            cache = apt.Cache()
            browser = cache["vivaldi-stable:amd64"]
            if (browser._pkg.current_state != apt_pkg.CURSTATE_INSTALLED or
                    browser.installed is None or browser.installed.version != VIVALDI_VERSION):
                raise ValueError("Vivaldi was not installed at the verified version")
        except Exception:
            print("Vivaldi apt enrollment did not complete; package actions, "
                  "maintainer scripts or the earlier cache refresh may have completed. "
                  "Preserve state for review.", file=sys.stderr)
            raise
    finally:
        os.close(fd)
    print("DRAGONARCHY_APT_CHANGED=true")


def install_helper():
    # The caller has just required fresh-build absence with the package checker.
    # No apt module is used here: missing python-apt cannot bootstrap itself.
    import apt
    import apt.debfile
    import apt_pkg

    refuse_no_action()
    require_matching_state_config(apt_pkg)
    require_host_dpkg_config()
    require_simple_dpkg_config()
    require_clean_dpkg_updates()
    require_fresh_package(PACKAGE)
    workspace = os.lstat(os.path.dirname(HELPER_DEB))
    if (not stat.S_ISDIR(workspace.st_mode) or workspace.st_uid != 0 or
            stat.S_IMODE(workspace.st_mode) != 0o700):
        raise ValueError("Git build workspace is not protected")
    with os.fdopen(os.open(HELPER_DEB, os.O_RDONLY | os.O_NOFOLLOW), "rb") as artifact:
        info = os.fstat(artifact.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or
                info.st_nlink != 1 or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH)):
            raise ValueError("Git build archive is not protected")
        digest = hashlib.sha256()
        for block in iter(lambda: artifact.read(1024 * 1024), b""):
            digest.update(block)
    helper = (digest.hexdigest(), (info.st_dev, info.st_ino))
    cache = apt.Cache()
    deb = apt.debfile.DebPackage(HELPER_DEB, cache=cache)
    architecture = subprocess.run(["/usr/bin/dpkg", "--print-architecture"],
                                  check=True, text=True, stdout=subprocess.PIPE).stdout.strip()
    if (deb["Package"] != PACKAGE or deb["Version"] != VERSION or
            deb["Architecture"] != architecture or
            apt_pkg.config.find("APT::Architecture") != architecture or
            "Depends" not in deb or not deb["Depends"].strip() or
            any(field in deb and deb[field].strip() for field in
                ("Replaces", "Breaks", "Conflicts", "Provides", "Recommends", "Pre-Depends"))):
        raise ValueError("unexpected fresh Git helper deb metadata")
    expected = {
        ".", "usr", "usr/lib", "usr/lib/git-core",
        "usr/lib/git-core/git-credential-libsecret", "usr/share",
        "usr/share/doc", "usr/share/doc/dragonarchy-git-libsecret",
        "usr/share/doc/dragonarchy-git-libsecret/copyright",
    }
    members = deb.filelist
    if (any(name.startswith("/") or ".." in name.split("/") for name in members) or
            len(members) != len(expected) or
            {posixpath.normpath(name) for name in members} != expected):
        raise ValueError("unexpected fresh Git helper package contents")
    for package in cache:
        if (package.name.split(":", 1)[0] == PACKAGE and
                package._pkg.current_state != apt_pkg.CURSTATE_NOT_INSTALLED):
            raise ValueError("Git helper package state is not fresh")
    if not hasattr(os, "memfd_create") or os.geteuid() != 0:
        raise ValueError("a root-owned anonymous Git transaction witness is required")
    fd = os.memfd_create("dragonarchy-git-witness", os.MFD_CLOEXEC)
    try:
        os.fchmod(fd, 0o600)
        info = os.fstat(fd)
        witness = (fd, (info.st_dev, info.st_ino))
        witness_info(*witness)
        try:
            subprocess.run([
                "/usr/bin/apt-get", "-y", "--no-remove",
                "-o", "Dpkg::Options::=--force-confdef",
                "-o", "Dpkg::Options::=--force-confold",
                "-o", "DPkg::Lock::Timeout=60",
                *hook_options(witness, helper), "install", HELPER_DEB,
            ], pass_fds=(fd,), check=True)
            if witness_info(*witness).st_size != 1 or os.pread(fd, 2, 0) != b"1":
                raise ValueError("APT did not witness the freshly built Git helper unpack")
            cache = apt.Cache()
            package = cache[f"{PACKAGE}:{architecture}"]
            if (package._pkg.current_state != apt_pkg.CURSTATE_INSTALLED or
                    package.installed is None or package.installed.version != VERSION):
                raise ValueError("Git helper was not installed at the required version")
            require_helper_files()
        except Exception:
            print("Git apt enrollment did not complete; package actions or scripts "
                  "may have completed. Preserve state for review.", file=sys.stderr)
            raise
    finally:
        os.close(fd)
    print("DRAGONARCHY_APT_CHANGED=true")


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["--apt-hook"]:
            check_transaction()
        elif sys.argv[1:] == ["--apt-hook-fresh"]:
            check_transaction(fresh=True)
        elif (len(sys.argv) == 5 and sys.argv[1] == "--apt-hook-vivaldi" and
              all(re.fullmatch(r"[0-9]+", value) for value in sys.argv[2:])):
            check_transaction((int(sys.argv[2]), (int(sys.argv[3]), int(sys.argv[4]))))
        elif (len(sys.argv) == 8 and sys.argv[1] == "--apt-hook-helper" and
              all(re.fullmatch(r"[0-9]+", value) for value in
                  (sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[6], sys.argv[7])) and
              re.fullmatch(r"[0-9a-f]{64}", sys.argv[5])):
            check_transaction((int(sys.argv[2]), (int(sys.argv[3]), int(sys.argv[4]))),
                              (sys.argv[5], (int(sys.argv[6]), int(sys.argv[7]))))
        elif sys.argv[1:] == ["--interactive"]:
            interactive_upgrade()
        elif sys.argv[1:] == ["--install-helper"]:
            install_helper()
        elif sys.argv[1:] == ["--install-vivaldi"]:
            install_vivaldi()
        elif not sys.argv[1:]:
            upgrade()
        elif len(sys.argv) == 4 and sys.argv[1] == "--install" and sys.argv[2] in ("no-remove", "allow-remove"):
            install(sys.argv[3], sys.argv[2] == "no-remove")
        elif len(sys.argv) == 4 and sys.argv[1] == "--install-fresh" and sys.argv[2] in ("no-remove", "allow-remove"):
            install(sys.argv[3], sys.argv[2] == "no-remove", fresh=True)
        else:
            raise ValueError("invalid invocation")
    except (OSError, UnicodeError, ValueError, KeyError, SystemError, tarfile.TarError,
            subprocess.CalledProcessError, ImportError) as error:
        if len(sys.argv) > 1 and sys.argv[1] == "--install-fresh":
            print("Earlier apt rounds, scripts, triggers, cache refresh or package marks "
                  "may have changed state; no rollback was performed.", file=sys.stderr)
        print(f"Git libsecret apt transaction: {error}; preserve state for review.", file=sys.stderr)
        sys.exit(1)
