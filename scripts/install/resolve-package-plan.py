"""Resolve the managed package plan from a single yq JSON document."""
import json
import locale
import sys


TIERS = {"pacman": "repo", "apt": "repo", "paru": "aur", "script": "script"}
PLATFORM_MANAGERS = {"arch": {"pacman", "paru", "script"}, "debian": {"apt", "script"}}


def table(value, path):
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a table")
    return value


def strings(entry, field, path, *, required=False):
    if required and field not in entry:
        raise ValueError(f"{path}.{field}: required field is missing")
    values = entry.get(field, [])
    if not isinstance(values, list):
        raise ValueError(f"{path}.{field}: expected an array of strings")
    for index, value in enumerate(values):
        if (not isinstance(value, str) or not value.strip() or value == "null"
                or any(char in value for char in "\r\n\0")):
            raise ValueError(f"{path}.{field}[{index}]: expected a nonblank, single-line string (not 'null')")
    return values


def resolve(document, manifest, platform, host, feature_csv, groups_csv, lookup_csv):
    if platform not in PLATFORM_MANAGERS:
        raise ValueError(f"Unsupported platform {platform!r}; expected arch or debian")
    requested = [group for group in lookup_csv.split(",") if group]
    if not requested:
        raise ValueError("--groups must select at least one manifest group")

    platforms = table(table(document, "manifest").get("platforms"), "platforms")
    platform_path = f"platforms.{platform}"
    managers = table(platforms.get(platform), platform_path)
    if not managers:
        raise ValueError(f"{platform_path}: no managers found")
    manager_tables = [
        (manager, table(managers[manager], f"{platform_path}.{manager}"))
        for manager in sorted(managers, key=locale.strxfrm)
    ]

    groups = []
    unresolved = []
    by_manager = {manager: {} for manager in TIERS}
    for group in requested:
        entries = []
        for manager, manager_groups in manager_tables:
            if group not in manager_groups:
                continue
            path = f"{platform_path}.{manager}.{group}"
            if manager not in PLATFORM_MANAGERS[platform]:
                raise ValueError(f"{path}: unsupported manager for platform {platform}")
            entry = table(manager_groups[group], path)
            packages = strings(entry, "packages", path, required=True)
            features = strings(entry, "requires_features", path)
            hosts = strings(entry, "requires_hosts", path)
            excludes = strings(entry, "exclude_hosts", path)
            if (any(f",{feature}," not in f",{feature_csv}," for feature in features)
                    or (hosts and host not in hosts) or host in excludes):
                continue
            if platform == "arch":
                packages = ["power-profiles-daemon" if p == "powerprofilesctl" else p for p in packages]
            entries.append(dict(manager=manager, group=group, tier=TIERS[manager], packages=packages))
            for package in packages:
                by_manager[manager].setdefault(locale.strxfrm(package), package)
        if not entries:
            unresolved.append(group)
        elif not any(entry["packages"] for entry in entries):
            raise ValueError(f"{platform_path}: selected group {group!r} has no packages")
        groups.extend(entries)

    if unresolved:
        raise ValueError(
            f"Requested manifest group(s) missing or disabled for platform={platform} "
            f"host={host or '<unset>'} features={feature_csv or '<none>'}: {' '.join(unresolved)}"
        )

    # Retain the old flat lists' sort -u collation without reordering provenance.
    ordered = {manager: [packages[key] for key in sorted(packages)]
               for manager, packages in by_manager.items()}
    return dict(
        manifest=manifest,
        platform=platform,
        host=host,
        feature_csv=feature_csv,
        # Provenance historically trims spaces at the ends, unlike the lookup CSV.
        requested_groups=[group for part in groups_csv.split(",") if (group := part.strip(" "))],
        groups=groups,
        by_manager=ordered,
        ansible_install={manager: ordered[manager] for manager in ("pacman", "apt")},
        pending={manager: ordered[manager] for manager in ("paru", "script")},
    )


if __name__ == "__main__":
    manifest = sys.argv[1]
    try:
        locale.setlocale(locale.LC_COLLATE, "")
    except locale.Error:
        pass  # Like sort, fall back to the default collation if unavailable.
    try:
        plan = resolve(json.load(sys.stdin), *sys.argv[1:])
    except ValueError as error:
        sys.exit(f"export-package-plan: {manifest}: {error}")
    print(json.dumps(plan, ensure_ascii=False, indent=2))
