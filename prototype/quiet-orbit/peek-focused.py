#!/usr/bin/env python3
"""Request a Quiet Orbit peek for Hyprland's currently focused connector."""

import json
import re
import subprocess
import sys


def main():
    if len(sys.argv) != 1:
        print("usage: peek-focused.py", file=sys.stderr)
        return 2
    try:
        output = subprocess.run(
            ["hyprctl", "monitors", "-j"],
            check=True, capture_output=True, text=True, timeout=2,
        ).stdout
        monitors = json.loads(output)
        if not isinstance(monitors, list):
            raise ValueError("monitor response is not a list")
        focused = [m for m in monitors if isinstance(m, dict) and m.get("focused") is True]
        if len(focused) != 1:
            raise ValueError("expected exactly one focused monitor")
        name = focused[0].get("name")
        if not isinstance(name, str) or re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", name) is None:
            raise ValueError("unsupported connector name")
        subprocess.run(
            ["pleamar", "--say", "orbit", "text peek_target " + name],
            check=True, timeout=3,
        )
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        print(f"quiet-orbit peek: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
