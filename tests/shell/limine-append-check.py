"""Exercise the shared helper on private, disposable boot fixtures."""
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

HELPER = Path(__file__).resolve().parents[2] / "scripts/lib/bootloader.sh"
ASUS = "acpi_osi=! acpi_osi='Windows 2020' acpi_backlight=native"
AMD = "amdgpu.modeset=1"
MODERN = b"/Linux\n  protocol: linux\n  cmdline: "
PENDING = ".dragonarchy-limine-rebuild-pending"


def bash(script, *args, cwd, path="/usr/bin:/bin", status=0):
    return subprocess.run(
        ["/bin/bash", "--noprofile", "--norc", "-euc", script, "fixture", str(HELPER), *args],
        cwd=cwd, env={"PATH": str(path), "LC_ALL": "C", "MOCK_STATUS": str(status)},
        capture_output=True, text=True, timeout=10,
    )


def append(root, params, *, path):
    return bash('''
        source "$1"
        sync() { return 90; }
        if boot__append_limine "$2" "$PWD"; then status=0; else status=$?; fi
        printf 'changed=%s\\n' "$BOOT_PARAMS_CHANGED"
        exit "$status"
    ''', params, cwd=root, path=path)


def rejected(root, params, reason, *, path):
    paths = [root, *root.rglob("*")]
    before = {p: p.lstat() for p in paths}
    result = append(root, params, path=path)
    assert result.returncode == 1 and reason in result.stderr, result
    assert "changed=false" in result.stdout, result
    assert set(paths) == {root, *root.rglob("*")}
    for p in paths:
        after = p.lstat()
        assert (after.st_ino, after.st_mtime_ns, after.st_ctime_ns) == (
            before[p].st_ino, before[p].st_mtime_ns, before[p].st_ctime_ns
        ), p


def apply(root, params, *, path, status=0):
    return bash('''
        source "$1"
        sync() { return 90; }
        boot__append_limine "$2" "$PWD"
        boot_rebuild_if_changed
        boot_rebuild_if_changed
        printf 'changed=%s\\n' "$BOOT_PARAMS_CHANGED"
    ''', params, cwd=root, path=path, status=status)


def executable(path, content):
    path.write_text(content)
    path.chmod(0o700)


with tempfile.TemporaryDirectory(prefix="limine-append-") as directory:
    scratch = Path(directory)
    no_tools = scratch / "no-tools"
    tools = scratch / "tools"
    for bin_dir in (no_tools, tools):
        bin_dir.mkdir()
        (bin_dir / "python3").symlink_to(sys.executable)
    for tool in ("mkinitcpio", "dracut"):
        executable(tools / tool, f'''#!/bin/sh
printf 'mock: {tool} %s\\n' "$*"
exit "$MOCK_STATUS"
''')

    modern = scratch / "modern"
    modern.mkdir()
    config = modern / "limine.conf"
    command = b'root=/dev/test  label="two words"\tmodprobe.blacklist=a* dup dup acpi_osi=!'
    # A coincidentally matching filename and a stale fixed temp must remain inert.
    (modern / "modprobe.blacklist=actual").touch()
    stale_temp = modern / "limine.conf.tmp"
    stale_temp.write_bytes(b"not ours\n")
    header = b"# comment\r\n/+Arch\r\n  comment: installed\r\n  //Normal\r\n"
    option = b"\tKeRnEl_CmDlInE:\t"
    suffix = b"\t \r\n\tprotocol: linux\r\n/EFI\r\n  protocol: efi\r\n  cmdline: leave alone\r\n"
    last = b"/Fallback\nprotocol: linux\ncmdline: root=other"
    original = header + option + command + suffix + last
    config.write_bytes(original)
    config.chmod(0o640)
    result = apply(modern, ASUS, path=tools, status=17)
    assert result.returncode == 17 and "mock: mkinitcpio -P" in result.stdout, result
    assert "rebuild remains pending" in result.stderr and (modern / PENDING).is_file(), result
    pair = b'acpi_osi="Windows 2020" acpi_backlight=native'
    assert config.read_bytes() == (
        header + option + command + b" " + pair + suffix + last + b" acpi_osi=! " + pair
    )
    backup, = modern.glob("limine.conf.backup.*")
    assert backup.read_bytes() == original
    assert stat.S_IMODE(config.stat().st_mode) == stat.S_IMODE(backup.stat().st_mode) == 0o640
    assert stale_temp.read_bytes() == b"not ours\n"
    assert not list(modern.glob("limine.conf.tmp.*"))
    inode = config.stat().st_ino
    result = apply(modern, ASUS, path=no_tools)
    assert result.returncode == 1 and "no initramfs tool" in result.stderr, result
    assert (modern / PENDING).is_file()
    rejected(modern, AMD, "pending Limine rebuild must finish", path=tools)
    result = apply(modern, ASUS, path=tools)
    assert result.returncode == 0 and "changed=true" in result.stdout, result
    assert result.stdout.count("mock: mkinitcpio -P") == 1 and not (modern / PENDING).exists(), result
    result = apply(modern, ASUS, path=tools)
    assert result.returncode == 0 and "changed=false" in result.stdout, result
    assert "mock:" not in result.stdout, result
    assert list(modern.glob("*.backup.*")) == [backup] and config.stat().st_ino == inode

    legacy = scratch / "legacy"
    (legacy / "limine").mkdir(parents=True)
    cfg = legacy / "limine" / "limine.cfg"
    cfg_body = b':Linux\n  PROTOCOL=linux\n  KERNEL_CMDLINE=root=old foo="has spaces"\n'
    cfg.write_bytes(cfg_body)
    (tools / "mkinitcpio").unlink()
    result = apply(legacy, AMD, path=tools)
    assert result.returncode == 0 and "changed=true" in result.stdout, result
    assert result.stdout.count("mock: dracut --regenerate-all --force") == 1, result
    assert cfg.read_bytes() == cfg_body[:-1] + b" amdgpu.modeset=1\n"

    for failure in ("before", "after"):
        fault_tools = scratch / f"{failure}-tools"
        fault_tools.mkdir()
        fault_root = scratch / f"{failure}-publish"
        fault_root.mkdir()
        cfg = fault_root / "limine.conf"
        content = MODERN + b"quiet\n"
        cfg.write_bytes(content)
        original_inode = cfg.stat().st_ino
        executable(fault_tools / "python3", f'''#!{sys.executable}
import os
import sys

replace, fsync = os.replace, os.fsync
published = False

def interrupted_replace(*args):
    global published
    if {failure == "before"}:
        raise OSError("injected interruption before replacement")
    replace(*args)
    published = True

def interrupted_fsync(fd):
    if published:
        raise OSError("injected directory flush failure after replacement")
    fsync(fd)

os.replace, os.fsync = interrupted_replace, interrupted_fsync
sys.argv = sys.argv[1:]
exec(compile(sys.stdin.read(), "<boot helper>", "exec"))
''')
        result = append(fault_root, AMD, path=fault_tools)
        assert result.returncode == 1 and "injected" in result.stderr, result
        assert (fault_root / PENDING).is_file()
        if failure == "before":
            assert cfg.read_bytes() == content and cfg.stat().st_ino == original_inode
        else:
            assert cfg.read_bytes() == MODERN + b"quiet amdgpu.modeset=1\n"
        result = apply(fault_root, AMD, path=tools)
        assert result.returncode == 0 and "changed=true" in result.stdout, result
        assert result.stdout.count("mock: dracut --regenerate-all --force") == 1, result
        assert not (fault_root / PENDING).exists()
        backups = list(fault_root.glob("*.backup.*"))
        assert len(backups) == (2 if failure == "before" else 1)
        assert all(backup.read_bytes() == content for backup in backups)

    for conflict, reason in [
        ("bytes", "unknown config state"), ("inode", "unknown config state"),
        ("path", "conflicting pending"), ("ambiguous", "expected exactly one"),
        ("missing", "expected exactly one"), ("torn", "invalid pending Limine rebuild receipt"),
        ("symlink", "not a regular file"),
    ]:
        root = scratch / conflict
        root.mkdir()
        cfg = root / "limine.conf"
        cfg.write_bytes(MODERN + b"quiet\n")
        result = append(root, AMD, path=tools)
        assert result.returncode == 0 and "changed=true" in result.stdout, result
        marker = root / PENDING
        if conflict == "bytes":
            cfg.write_bytes(cfg.read_bytes() + b"# foreign edit\n")
        elif conflict == "inode":
            other = root / "other"
            other.write_bytes(cfg.read_bytes())
            os.replace(other, cfg)
        elif conflict == "path":
            cfg.rename(root / "Limine.conf")
        elif conflict == "ambiguous":
            (root / "limine.cfg").write_bytes(cfg_body)
        elif conflict == "missing":
            cfg.unlink()
        elif conflict == "torn":
            marker.write_bytes(b"{")
        else:
            displaced = marker.rename(root / "displaced")
            marker.symlink_to(displaced)
        rejected(root, AMD, reason, path=tools)

    changed_before_rebuild = scratch / "changed-before-rebuild"
    changed_before_rebuild.mkdir()
    cfg = changed_before_rebuild / "limine.conf"
    cfg.write_bytes(MODERN + b"quiet\n")
    result = bash('''
        source "$1"
        boot__append_limine "$2" "$PWD"
        printf '# foreign edit\\n' >> limine.conf
        boot_rebuild_if_changed
    ''', AMD, cwd=changed_before_rebuild, path=tools)
    assert result.returncode == 1 and "unknown config state" in result.stderr, result
    assert "mock:" not in result.stdout and (changed_before_rebuild / PENDING).is_file(), result

    change_during_rebuild = scratch / "rebuild-modifies-config"
    change_during_rebuild.mkdir()
    cfg = change_during_rebuild / "limine.conf"
    cfg.write_bytes(MODERN + b"quiet\n")
    executable(tools / "mkinitcpio", '#!/bin/sh\nprintf "# foreign edit\\n" >> limine.conf\n')
    result = apply(change_during_rebuild, AMD, path=tools)
    assert result.returncode == 1 and "unknown config state" in result.stderr, result
    assert (change_during_rebuild / PENDING).is_file()
    assert cfg.read_bytes().endswith(b"# foreign edit\n")

    invalid = scratch / "invalid"
    invalid.mkdir()
    cfg = invalid / "limine.conf"
    for data, params, reason in [
        (MODERN + b"root=first\n" + MODERN + b"amdgpu.modeset=0\n", AMD, "conflicting amdgpu.modeset"),
        (MODERN + b"amdgpu.modeset\n", AMD, "conflicting amdgpu.modeset"),
        (MODERN + b'nvidia_drm.modeset=0\n', "nvidia-drm.modeset=1", "conflicting nvidia_drm.modeset"),
        (MODERN + b'acpi_osi="Windows 2020"\n', ASUS, "conflicting acpi_osi"),
        (MODERN + b'acpi_osi=! acpi_osi="Other Windows"\n', ASUS, "conflicting acpi_osi"),
        (MODERN + b"quiet\n", "quiet quiet=0", "repeated requested parameter"),
        (MODERN + b'quiet\n', 'quiet\ninject=1', "unsupported command-line characters"),
        (MODERN + b'root=a\n  kernel_cmdline: root=b\n', AMD, "repeated command line"),
        (MODERN + b'root=a\n  PROTOCOL=linux\n', AMD, "mixed Limine syntax"),
        (MODERN + b'root=a\n/Linux missing cmdline\nprotocol: linux\n', AMD, "explicit protocol and command line"),
        (b"//Orphan\nprotocol: linux\ncmdline: quiet\n", AMD, "malformed menu entry"),
        (b"cmdline: quiet\n" + MODERN + b"quiet\n", AMD, "misplaced"),
        (b"/EFI\nprotocol: efi\ncmdline: quiet\n", AMD, "no explicit Linux command lines"),
        (MODERN + b'root=${ROOT}\n', AMD, "Limine macro"),
        (MODERN + b'root=bad\x00quiet\n', AMD, "control character"),
        (MODERN + b'root="unclosed\n', AMD, "unsupported command-line token"),
        (MODERN + b'root=abc\\\n', AMD, "unsupported command-line token"),
        (MODERN + b'root=a -- initflag\n', AMD, "-- separator"),
        (MODERN + b'root=a # inline\n', AMD, "unsupported command-line token"),
        (MODERN + b'root=a x=' + b"z" * 4080 + b"\n", AMD, "exceeds Limine command-line buffer"),
    ]:
        cfg.write_bytes(data)
        rejected(invalid, params, reason, path=tools)
        assert cfg.read_bytes() == data

    cfg.unlink()
    rejected(invalid, AMD, "exactly one", path=tools)
    cfg.symlink_to(invalid / "missing")
    rejected(invalid, AMD, "not a regular file", path=tools)
    cfg.unlink()
    os.mkfifo(cfg)
    rejected(invalid, AMD, "not a regular file", path=tools)
    cfg.unlink()
    cfg.write_bytes(MODERN + b"quiet\n")
    alias = invalid / "alias"
    alias.hardlink_to(cfg)
    rejected(invalid, AMD, "not a singly linked", path=tools)
    alias.unlink()
    alternate = invalid / "limine.cfg"
    alternate.write_bytes(cfg_body)
    rejected(invalid, AMD, "exactly one", path=tools)
    alternate.unlink()
    alternate = invalid / "limine"
    alternate.symlink_to(legacy / "limine", target_is_directory=True)
    rejected(invalid, AMD, "not a real Limine config directory", path=tools)
    alternate.unlink()
    alternate = invalid / "limine.cfg"
    cfg.unlink()
    alternate.write_bytes(b':Linux\nPROTOCOL=linux\nCMDLINE="root=a quiet"\n')
    rejected(invalid, AMD, "unsupported command-line token", path=tools)

    rebuild = '''
        source "$1"
        PATH=/nowhere
        BOOT_PARAMS_CHANGED=$2
        mock_status=$4
        if [[ "$3" == both || "$3" == mkinitcpio ]]; then
            mkinitcpio() { printf 'mock: mkinitcpio %s\\n' "$*"; return "$mock_status"; }
        fi
        if [[ "$3" == both || "$3" == dracut ]]; then
            dracut() { printf 'mock: dracut %s\\n' "$*"; return "$mock_status"; }
        fi
        boot_rebuild_if_changed
        printf 'changed=%s\\n' "$BOOT_PARAMS_CHANGED"
    '''
    for changed, tools, command, exit_code in [
        ("false", "both", None, 0),
        ("true", "both", "mock: mkinitcpio -P", 17),
        ("true", "dracut", "mock: dracut --regenerate-all --force", 23),
        ("true", "mkinitcpio", "mock: mkinitcpio -P", 0),
        ("true", "dracut", "mock: dracut --regenerate-all --force", 0),
        ("true", "none", None, 0),
    ]:
        result = bash(rebuild, changed, tools, str(exit_code), cwd=scratch)
        assert result.returncode == exit_code, result
        assert [line for line in result.stdout.splitlines() if line.startswith("mock:")] == (
            [command] if command else []
        ), result
        if exit_code == 0:
            assert f"changed={changed}" in result.stdout, result

print("Limine append and mocked rebuild checks passed")
