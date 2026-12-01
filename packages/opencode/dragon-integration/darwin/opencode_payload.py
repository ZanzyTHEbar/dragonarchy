"""Render the Darwin OpenCode package or stage its files for offline review."""

import argparse
import json
import os
from pathlib import Path
import stat
import sys

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "infra/chezmoi/lib"))

from sync_manifest import directory_chain, plan, require

CONFIG = ".config/opencode"
CLI_DEFAULTS = ".config/dragon/opencode/defaults/cli.json"
MARKER = ".config/dragon/activation/opencode"
BASE = REPO / "packages/opencode" / CONFIG
MARKER_SOURCE = REPO / "infra/chezmoi/app-state/opencode-enabled"
MANIFEST = REPO / "infra/chezmoi/manifests/app-opencode.manifest"
PROFILE = Path(__file__).with_name("profile.json")


def darwin_payload(selected):
    """Return {home-relative target: (mode, bytes)} for a manifest plan."""
    directory_chain(PROFILE, "Darwin OpenCode profile")
    require(stat.S_ISREG(PROFILE.lstat().st_mode), "Expected a regular Darwin OpenCode profile")
    profile = json.loads(PROFILE.read_bytes())
    overrides = profile["opencode"]
    require(set(overrides) <= {"shell", "update"}, "Unexpected Darwin OpenCode overrides")
    omitted = set(profile["omit_skills"])
    payload = {}
    for path, kind in selected.values():
        if path == MARKER_SOURCE:
            require(kind == "regular", "Expected a regular OpenCode activation record")
            payload[MARKER] = (0o600, path.read_bytes())
            continue
        if not path.is_relative_to(BASE):
            continue
        require(kind != "symlink", f"Darwin OpenCode payload links are unsupported: {path}")
        if kind != "regular":
            continue
        name = path.relative_to(BASE).as_posix()
        category, _, member = name.partition("/")
        if name == "cli.json":
            target = CLI_DEFAULTS
        elif name in {"opencode.json", "AGENTS.md"}:
            target = f"{CONFIG}/{name}"
        elif category in {"agents", "commands"} and name.endswith(".md"):
            target = f"{CONFIG}/{name}"
        elif category == "skills" and member.split("/", 1)[0] not in omitted:
            target = f"{CONFIG}/{name}"
        else:
            continue
        mode = 0o700 if path.stat().st_mode & 0o111 else 0o600
        payload[target] = (mode, path.read_bytes())

    config_path = f"{CONFIG}/opencode.json"
    require({MARKER, CLI_DEFAULTS, config_path, f"{CONFIG}/AGENTS.md"} <= payload.keys(),
            "Missing required Darwin OpenCode package files")
    mode, raw_config = payload[config_path]
    config = json.loads(raw_config)
    config.update(overrides)
    payload[config_path] = (mode, (json.dumps(config, indent=2) + "\n").encode())
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="a new directory for the staged package, never the live home")
    output = parser.parse_args().output.absolute()
    selected, _ = plan(REPO, [MANIFEST], "babygirl", output)
    payload = darwin_payload(selected)
    os.umask(0o077)
    output.mkdir(mode=0o700)
    for name, (mode, data) in sorted(payload.items()):
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(data)
    print(f"Staged {len(payload)} OpenCode files at {output}")


if __name__ == "__main__":
    main()
