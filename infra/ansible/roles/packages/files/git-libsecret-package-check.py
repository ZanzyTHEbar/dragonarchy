#!/usr/bin/env python3
"""Admit only a fresh or controller-enrolled dpkg-owned Git helper."""

import glob
import os
from pathlib import Path
import stat
import subprocess
import sys


PACKAGE = "dragonarchy-git-libsecret"
VERSION = "2.53.0-1"
HELPER = "/usr/lib/git-core/git-credential-libsecret"
DOC = "/usr/share/doc/dragonarchy-git-libsecret/copyright"
PROVENANCE_DIR = "/var/lib/dragonarchy-git-libsecret"
PROVENANCE = PROVENANCE_DIR + "/provenance"
WORKSPACE = "/var/cache/dragonarchy-git-libsecret-v2"
RECORD = (
    "dragonarchy-git-libsecret 2.53.0-1\n"
    "https://www.kernel.org/pub/software/scm/git/git-2.53.0.tar.xz\n"
    "sha256:5818bd7d80b061bbbdfec8a433d609dc8818a05991f731ffc4a561e2ca18c653\n"
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exists(path):
    return os.path.lexists(path)


def command(*args, allowed=(0,)):
    result = subprocess.run(args, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    require(result.returncode in allowed,
            f"{args[0]} failed ({result.returncode}): {result.stderr.strip()}")
    return result


def protected(path, mode, directory=False):
    info = os.lstat(path)
    require((stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))
            and info.st_uid == 0 and stat.S_IMODE(info.st_mode) == mode
            and (directory or info.st_nlink == 1), f"Unexpected metadata: {path}")


def check():
    require(os.geteuid() == 0, "Inspection requires root")
    require(sys.argv[1:] in ([], ["fresh-build"]), "Invalid inspection mode")
    building = bool(sys.argv[1:])

    for parent in ("/usr", "/usr/lib", "/usr/lib/git-core", "/usr/share",
                   "/usr/share/doc", "/usr/local", "/usr/local/share",
                   "/var", "/var/lib", "/var/cache", "/var/cache/dragonarchy"):
        if not exists(parent):
            continue
        info = os.lstat(parent)
        require(stat.S_ISDIR(info.st_mode) and info.st_uid == 0
                and not info.st_mode & 0o022, f"Unsafe parent: {parent}")

    old_paths = [
        "/usr/lib/git-core/.dragonarchy-git-libsecret-v1",
        "/usr/local/share/dragon-git-libsecret",
        "/var/cache/dragonarchy/git-libsecret-build",
        "/var/cache/dragonarchy/git-2.53.0.tar.xz",
        HELPER + ".dpkg-new", HELPER + ".dpkg-tmp",
        HELPER + ".dpkg-old", HELPER + ".dpkg-dist",
    ]
    for path in old_paths:
        require(not exists(path), f"Existing state requires review: {path}")
    workspaces = glob.glob("/var/cache/dragonarchy-git-libsecret-*")
    if building:
        require(workspaces == [WORKSPACE], "Unexpected or missing build workspace")
        protected(WORKSPACE, 0o700, directory=True)
    else:
        require(not workspaces, f"Existing build workspace requires review: {workspaces}")

    diversions = command("/usr/bin/dpkg-divert", "--list").stdout
    require(HELPER not in diversions and DOC not in diversions,
            "A helper or documentation diversion requires review")

    status = command("/usr/bin/dpkg-query", "-W",
                     "-f=${Status}\t${Version}\t${Architecture}", PACKAGE,
                     allowed=(0, 1))
    owner = command("/usr/bin/dpkg-query", "-S", HELPER, allowed=(0, 1))
    doc_owner = command("/usr/bin/dpkg-query", "-S", DOC, allowed=(0, 1))
    if status.returncode == 1 and not status.stdout:
        require(owner.returncode == 1 and doc_owner.returncode == 1,
                "A native package claims the helper or documentation path")
        for path in (HELPER, "/usr/share/doc/dragonarchy-git-libsecret", PROVENANCE_DIR):
            require(not exists(path), f"Existing state requires review: {path}")
        print("ABSENT")
        return

    require(not building, "Package identity appeared during the build")
    architecture = command("/usr/bin/dpkg", "--print-architecture").stdout.strip()
    require(status.returncode == 0 and
            status.stdout in (f"install ok installed\t{VERSION}\t{architecture}",
                              f"hold ok installed\t{VERSION}\t{architecture}"),
            "Unknown or interrupted provider package state")
    require(owner.returncode == 0 and owner.stdout.strip() == f"{PACKAGE}: {HELPER}"
            and doc_owner.returncode == 0 and doc_owner.stdout.strip() == f"{PACKAGE}: {DOC}",
            "Provider files have unexpected dpkg ownership")
    protected(PROVENANCE_DIR, 0o700, directory=True)
    protected(PROVENANCE, 0o600)
    require(set(os.listdir(PROVENANCE_DIR)) == {"provenance"}
            and Path(PROVENANCE).read_text(encoding="utf-8") == RECORD,
            "Provider provenance is missing or unexpected")
    protected(HELPER, 0o755)
    protected(DOC, 0o644)
    protected("/usr/share/doc/dragonarchy-git-libsecret", 0o755, directory=True)
    checksums = command("/usr/bin/dpkg-query", "--control-show", PACKAGE, "md5sums").stdout
    entries = {line.split(None, 1)[1] for line in checksums.splitlines()
               if len(line.split(None, 1)) == 2}
    require(entries == {HELPER.lstrip("/"), DOC.lstrip("/")},
            "Provider package lacks complete dpkg integrity metadata")
    verification = command("/usr/bin/dpkg", "--verify", PACKAGE)
    require(not verification.stdout.strip(), "Provider package files differ from dpkg metadata")
    print("READY")


if __name__ == "__main__":
    try:
        check()
    except (OSError, ValueError, UnicodeError) as error:
        print(f"Git libsecret: {error}; preserve state for explicit review.", file=sys.stderr)
        sys.exit(1)
