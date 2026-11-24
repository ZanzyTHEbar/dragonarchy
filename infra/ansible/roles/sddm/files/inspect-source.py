#!/usr/bin/env python3
"""Build a read-only content fingerprint of the six controller theme trees."""

import hashlib
import json
import os
import stat
import sys


NAMES = (
    "catppuccin-mocha-sky-sddm", "chili", "darkevil",
    "flateos", "sugar-dark", "sugar-light",
)


def main():
    if len(sys.argv) != 3:
        raise ValueError("expected source root and selected theme")
    root, selected = sys.argv[1:]
    if selected not in NAMES:
        raise ValueError("selected theme is not bundled")
    entries = {}

    def visit(path, rel):
        info = os.lstat(path)
        if stat.S_ISDIR(info.st_mode):
            entries[rel] = ["d"]
            with os.scandir(path) as directory:
                children = sorted(entry.name for entry in directory)
            for name in children:
                visit(os.path.join(path, name), name if rel == "." else rel + "/" + name)
        elif stat.S_ISREG(info.st_mode):
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                opened = os.fstat(fd)
                if (opened.st_dev, opened.st_ino) != (info.st_dev, info.st_ino):
                    raise ValueError("theme source changed during inspection")
                digest = hashlib.sha256()
                while True:
                    block = os.read(fd, 1024 * 1024)
                    if not block:
                        break
                    digest.update(block)
                after = os.fstat(fd)
                if (after.st_size, after.st_mtime_ns) != (info.st_size, info.st_mtime_ns):
                    raise ValueError("theme source changed during inspection")
            finally:
                os.close(fd)
            entries[rel] = ["f", info.st_size, digest.hexdigest()]
        else:
            raise ValueError("link or special theme source: " + path)

    visit(root, ".")
    if sorted(path for path in entries if "/" not in path and path != ".") != sorted(NAMES):
        raise ValueError("theme source roots differ from the six managed names")
    for name in NAMES:
        if entries.get(name) != ["d"] or entries.get(name + "/Main.qml", [None])[0] != "f":
            raise ValueError("theme is missing a regular Main.qml: " + name)
    data = json.dumps(entries, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    print(json.dumps({"fingerprint": hashlib.sha256(data).hexdigest()}))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        print("SDDM source inspection refused: " + str(error), file=sys.stderr)
        sys.exit(1)
