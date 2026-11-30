#!/usr/bin/env bash
#
# bootloader.sh - Detection and safe kernel parameter helpers
#
# Provides:
#   - detect_bootloader
#   - boot_append_kernel_params "token1 token2"
#   - boot_rebuild_if_changed
#
# Bootloaders supported: systemd-boot, limine, grub, uki (fallback)
# All updates are idempotent and create backups before modifying files.

# Fallback minimal logging if not sourced
if ! declare -F log_info >/dev/null 2>&1; then
  log_info()    { echo "[INFO] $*"; }
  log_success() { echo "[SUCCESS] $*"; }
  log_warning() { echo "[WARNING] $*"; }
  log_error()   { echo "[ERROR] $*"; }
  log_step()    { echo "[STEP] $*"; }
fi

# Track whether we changed boot parameters
BOOT_PARAMS_CHANGED=false
BOOT_LIMINE_REBUILD_ROOT=
BOOT_LIMINE_REBUILD_RECEIPT=

# ------------------------ Detection ------------------------

detect_bootloader() {
  local is_uefi=0
  [[ -d /sys/firmware/efi ]] && is_uefi=1

  # systemd-boot
  if command -v bootctl >/dev/null 2>&1 && bootctl is-installed >/dev/null 2>&1; then
    echo systemd-boot; return
  fi
  if [[ -f /boot/loader/loader.conf || -d /boot/loader/entries ]]; then
    echo systemd-boot; return
  fi

  # Limine
  if [[ -f /boot/limine.cfg || -f /boot/limine.conf || -f /boot/limine/limine.cfg || -f /boot/limine/limine.conf ]]; then
    echo limine; return
  fi

  # GRUB
  if [[ -f /etc/default/grub || -f /boot/grub/grub.cfg ]] || command -v grub-install >/dev/null 2>&1; then
    echo grub; return
  fi

  # UKI-only fallback
  if [[ $is_uefi -eq 1 ]]; then
    if compgen -G "/boot/efi/EFI/Linux/*.efi" >/dev/null 2>&1 || compgen -G "/efi/EFI/Linux/*.efi" >/dev/null 2>&1; then
      echo uki; return
    fi
  fi

  echo unknown
}

# ------------------------ Merge & Helpers ------------------------

boot__merge_params() {
  # shellcheck disable=SC2206
  local current_tokens=($1)
  # shellcheck disable=SC2206
  local add_tokens=($2)
  local out=()
  local -A seen=()
  for t in "${current_tokens[@]}"; do
    if [[ -n "$t" && -z "${seen[$t]:-}" ]]; then out+=("$t"); seen["$t"]=1; fi
  done
  for t in "${add_tokens[@]}"; do
    if [[ -n "$t" && -z "${seen[$t]:-}" ]]; then out+=("$t"); seen["$t"]=1; fi
  done
  printf "%s" "${out[*]}"
}

boot__dedupe_params_string() {
  # Remove duplicate tokens from a cmdline-like string while preserving order.
  # shellcheck disable=SC2206
  local tokens=($1)
  local out=()
  local -A seen=()
  for t in "${tokens[@]}"; do
    if [[ -n "$t" && -z "${seen[$t]:-}" ]]; then
      out+=("$t")
      seen["$t"]=1
    fi
  done
  printf "%s" "${out[*]}"
}

boot__append_cmdline() {
  local params="$1"; local target="/etc/kernel/cmdline"
  if [[ ! -f "$target" ]]; then
    log_warning "Kernel cmdline file not found at $target; skipping to avoid breaking boot"
    return 0
  fi
  local existing merged
  existing="$(tr '\n' ' ' < "$target" | xargs || true)"
  merged="$(boot__merge_params "$existing" "$params")"
  if [[ "$merged" == "$existing" ]]; then
    log_info "Kernel cmdline already contains desired parameters"
    return 0
  fi
  cp "$target" "${target}.backup.$(date +%Y%m%d_%H%M%S)"
  printf "%s\n" "$merged" > "${target}.tmp"
  mv "${target}.tmp" "$target"
  sync
  log_success "Updated $target (backup created)"
  BOOT_PARAMS_CHANGED=true
}

boot__append_systemd_boot_entry() {
  local entry="$1"; local params="$2"
  [[ -f "$entry" ]] || return 0
  local current merged
  current="$(grep -m1 '^options ' "$entry" | sed 's/^options[[:space:]]\+//')"
  if [[ -z "$current" ]]; then
    log_warning "No 'options' line found in $entry; skipping"
    return 0
  fi
  merged="$(boot__merge_params "$current" "$params")"
  if [[ "$merged" == "$current" ]]; then
    log_info "Boot entry already contains desired parameters: $entry"
    return 0
  fi
  cp "$entry" "${entry}.backup.$(date +%Y%m%d_%H%M%S)"
  awk -v repl="$merged" 'BEGIN{done=0} /^options / && !done {print "options " repl; done=1; next} {print}' "$entry" > "${entry}.tmp"
  mv "${entry}.tmp" "$entry"
  sync
  log_success "Updated boot entry: $entry (backup created)"
  BOOT_PARAMS_CHANGED=true
}

boot__append_systemd_boot() {
  local params="$1"
  local changed=0
  if [[ -d /boot/loader/entries ]]; then
    while IFS= read -r entry; do
      if boot__append_systemd_boot_entry "$entry" "$params"; then
        changed=1
      fi
    done < <(find /boot/loader/entries -name '*.conf' 2>/dev/null || true)
  fi
  return $changed
}

boot__limine_cfg_path() {
  if [[ -f /boot/limine.conf ]]; then echo /boot/limine.conf; return; fi
  if [[ -f /boot/limine.cfg ]]; then echo /boot/limine.cfg; return; fi
  if [[ -f /boot/limine/limine.cfg ]]; then echo /boot/limine/limine.cfg; return; fi
  if [[ -f /boot/limine/limine.conf ]]; then echo /boot/limine/limine.conf; return; fi
  return 1
}

boot__limine_operation() {
  # Keep the planner in the shared payload: managed roles install this file alone.
  python3 - "$@" <<'PY'
import fcntl
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path


def config_path(root):
    candidates = []
    for directory in (root, root / "limine"):
        if directory != root and not os.path.lexists(directory):
            continue
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError(f"not a real Limine config directory: {directory}")
        for path in directory.iterdir():
            if path.name.lower() in ("limine.conf", "limine.cfg"):
                candidates.append(path)
    if len(candidates) != 1:
        raise ValueError("expected exactly one local Limine config under /boot")
    return candidates[0]


CONTROL = re.compile(rb"[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f]")
ARG = re.compile(rb"""([a-zA-Z0-9_.-]+)(?:=("[^"\\]*"|'[^'\\]*'|[^ \t"'\\]*))?(?=[ \t]|$)""")
ACPI_OSI = b"acpi_osi"
ACPI_SEQUENCE = [b"!", b"Windows 2020"]


def tokens(text, *, request=False):
    if CONTROL.search(text) or b"\n" in text or b"\r" in text or b"${" in text:
        raise ValueError("unsupported command-line characters or Limine macro")
    while text := text.lstrip(b" \t"):
        match = ARG.match(text)
        if not match or match[1] == b"--":
            raise ValueError("unsupported command-line token, quoting, or -- separator")
        key, value = match.groups()
        raw = match[0]
        if value and value.startswith(b"'"):
            # The declared ASUS profile uses single quotes as input notation,
            # but Linux next_arg only groups whitespace inside double quotes.
            if not request or b'"' in value:
                raise ValueError("single quotes are unsupported in existing kernel command lines")
            value = value[1:-1]
            raw = key + b'="' + value + b'"'
        elif value and value.startswith(b'"'):
            value = value[1:-1]
        yield key.replace(b"-", b"_"), value, raw
        text = text[match.end():]


def plan(config, params, legacy):
    """Return replacement bytes, without touching the filesystem."""
    desired = list(tokens(params, request=True))
    selected = {}
    for key, value, _ in desired:
        selected.setdefault(key, []).append(value)
    if not selected:
        raise ValueError("no requested kernel parameters")
    for key, values in selected.items():
        if len(values) != 1 and (key, values) != (ACPI_OSI, ACPI_SEQUENCE):
            raise ValueError(f"unsupported repeated requested parameter: {os.fsdecode(key)}")

    if CONTROL.search(config) or b"${" in config or re.search(rb"\r(?!\n)", config):
        raise ValueError("unsupported config control character or Limine macro")
    marker, delimiter = (b":", b"=") if legacy else (b"/", b":")
    option = re.compile(rb"([a-zA-Z0-9_]+)" + delimiter + rb"[ \t]*")
    non_linux = (b"limine", b"multiboot", b"multiboot1", b"multiboot2")
    non_linux += ((b"chainload", b"chainload_next") if legacy else
                  (b"efi", b"uefi", b"efi_chainload", b"bios", b"bios_chainload"))
    lines = config.splitlines(keepends=True)
    depth = 0
    protocol = cmdline = None
    linux_entries = 0

    def finish(next_depth):
        nonlocal linux_entries
        if not depth:
            return
        if next_depth > depth:
            if protocol is not None or cmdline is not None:
                raise ValueError("menu directory has a protocol or command line")
            return
        if protocol in non_linux:
            return
        if protocol != b"linux" or cmdline is None:
            raise ValueError("each Linux entry needs an explicit protocol and command line")
        index, offset = cmdline
        original = lines[index]
        end = len(original.rstrip(b"\r\n"))
        body = original[offset:end].rstrip(b" \t")
        if not legacy and len(body) >= 4096:
            raise ValueError(f"line {index + 1}: exceeds Limine command-line buffer")
        found = {key: [] for key in selected}
        for key, value, _ in tokens(body):
            if key in found:
                found[key].append(value)
        for key, values in found.items():
            wanted = selected[key]
            if len(wanted) == 1:
                compatible = all(value == wanted[0] for value in values)
            else:
                # Inserting a missing reset after the Windows override would
                # reverse its effect; only extend a matching prefix.
                compatible = values == wanted[:len(values)]
            if not compatible:
                raise ValueError(f"line {index + 1}: conflicting {os.fsdecode(key)}")
        missing = [raw for key, value, raw in desired if value not in found[key]]
        if missing:
            insert = offset + len(body)
            added = (b" " if body else b"") + b" ".join(missing)
            if not legacy and len(body) + len(added) >= 4096:
                raise ValueError(f"line {index + 1}: exceeds Limine command-line buffer")
            lines[index] = original[:insert] + added + original[insert:]
        linux_entries += 1

    for index, raw in enumerate(lines):
        line = raw.rstrip(b"\r\n").lstrip(b" \t")
        if not line or line.startswith(b"#"):
            continue
        if line.startswith(marker):
            title = line.lstrip(marker)
            next_depth = len(line) - len(title)
            label = title[1:] if title.startswith(b"+") else title
            if next_depth > depth + 1 or not label.strip(b" \t"):
                raise ValueError(f"line {index + 1}: malformed menu entry")
            finish(next_depth)
            depth = next_depth
            protocol = cmdline = None
            continue
        match = option.match(line)
        if not match or (legacy and match[1] != match[1].upper()):
            raise ValueError(f"line {index + 1}: unsupported or mixed Limine syntax")
        key = match[1].lower()
        if key == b"protocol":
            if not depth or protocol is not None:
                raise ValueError(f"line {index + 1}: misplaced or repeated protocol")
            # Legacy Limine uses the exact value after '='; modern trims it.
            option_end = len(match[1]) + 1 if legacy else match.end()
            protocol = line[option_end:] if legacy else line[option_end:].rstrip(b" \t")
        if key in (b"cmdline", b"kernel_cmdline"):
            if not depth or cmdline is not None:
                raise ValueError(f"line {index + 1}: misplaced or repeated command line")
            cmdline = index, len(raw) - len(raw.lstrip(b" \t")) + match.end()
    finish(0)
    if not linux_entries:
        raise ValueError("no explicit Linux command lines in Limine config")
    return b"".join(lines)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_uid,
            info.st_gid, info.st_size, info.st_mtime_ns]


def same_file(first, second):
    return identity(first) == identity(second) and first.st_ctime_ns == second.st_ctime_ns


def read_regular(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f"not a regular file: {path}")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError(f"not a singly linked regular file: {path}")
        data = handle.read()
    if not same_file(info, path.lstat()):
        raise ValueError(f"file changed while reading: {path}")
    return info, data


def proof(info, data):
    return {"file": identity(info), "sha256": digest(data)}


def topology(root, root_fd, path):
    parent = path.parent.lstat()
    root_info = root.lstat()
    opened = os.fstat(root_fd)
    if (root_info.st_dev, root_info.st_ino) != (opened.st_dev, opened.st_ino):
        raise ValueError(f"Limine root changed: {root}")
    if not stat.S_ISDIR(parent.st_mode) or path != config_path(root):
        raise ValueError("Limine config selection changed")
    return [str(path), root_info.st_dev, root_info.st_ino, parent.st_dev, parent.st_ino]


def check_receipt_file(info, marker):
    if info.st_uid != os.geteuid() or info.st_mode & 0o022:
        raise ValueError(f"unsafe pending Limine rebuild receipt: {marker}")


def pending_state(marker, owner, source, original):
    info, raw = read_regular(marker)
    check_receipt_file(info, marker)
    try:
        record = json.loads(raw)
    except ValueError as error:
        raise ValueError(f"invalid pending Limine rebuild receipt: {marker}") from error
    if not isinstance(record, dict) or set(record) != {"version", "owner", "before", "after", "ctime"}:
        raise ValueError(f"invalid pending Limine rebuild receipt: {marker}")
    before, after = record["before"], record["after"]
    for entry in (before, after):
        if (not isinstance(entry, dict) or set(entry) != {"file", "sha256"}
                or not isinstance(entry["file"], list) or len(entry["file"]) != len(identity(source))
                or any(type(value) is not int for value in entry["file"])
                or not isinstance(entry["sha256"], str)
                or not re.fullmatch("[0-9a-f]{64}", entry["sha256"])):
            raise ValueError(f"invalid pending Limine rebuild proof: {marker}")
    if (record["version"] != 1 or record["owner"] != owner
            or type(record["ctime"]) is not int or before["sha256"] == after["sha256"]):
        raise ValueError(f"conflicting pending Limine rebuild receipt: {marker}")
    current = proof(source, original)
    # A rename can change ctime; the staged post-image is bound by inode,
    # other metadata and bytes instead. Require ctime for the untouched source.
    if current == before and source.st_ctime_ns == record["ctime"]:
        return "unpublished", digest(raw)
    if current == after:
        return "published", digest(raw)
    raise ValueError(f"unknown config state for pending Limine rebuild: {marker}")


def publish(root, root_fd, marker, path, owner, source, original, replacement):
    def prepare(label, content):
        fd, name = tempfile.mkstemp(prefix=f"{path.name}.{label}.", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as output:
                output.write(content)
                output.flush()
                current = os.fstat(fd)
                if (current.st_uid, current.st_gid) != (source.st_uid, source.st_gid):
                    os.fchown(fd, source.st_uid, source.st_gid)
                shutil.copystat(path, name)
                if label == "tmp":
                    os.utime(fd, ns=(current.st_atime_ns, current.st_mtime_ns))
                os.fsync(fd)
            return name
        except BaseException:
            os.unlink(name)
            raise

    def check_source():
        if topology(root, root_fd, path) != owner or not same_file(path.lstat(), source):
            raise ValueError(f"Limine config changed during update: {path}")

    check_source()
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        parent = os.fstat(directory)
        if [parent.st_dev, parent.st_ino] != owner[-2:]:
            raise ValueError(f"Limine config directory changed: {path.parent}")
        staged = prepare("tmp", replacement)
        try:
            check_source()
            prepare("backup", original)
            os.fsync(directory)
            check_source()
            record = {
                "version": 1, "owner": owner, "ctime": source.st_ctime_ns,
                "before": proof(source, original), "after": proof(os.lstat(staged), replacement),
            }
            raw = json.dumps(record, sort_keys=True).encode()
            # Never replace unknown evidence. An interrupted receipt write is
            # deliberately a refusal, not permission to guess what happened.
            fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as output:
                check_receipt_file(os.fstat(fd), marker)
                output.write(raw)
                output.flush()
                os.fsync(fd)
            os.fsync(root_fd)
            check_source()
            os.replace(staged, path)
            try:
                os.fsync(directory)
            except OSError as error:
                raise ValueError(f"replaced {path}, but could not flush its directory: {error}") from error
            current, data = read_regular(path)
            if topology(root, root_fd, path) != owner or proof(current, data) != record["after"]:
                raise ValueError(f"cannot verify published Limine config: {path}")
            return digest(raw)
        finally:
            if os.path.lexists(staged):
                os.unlink(staged)
    finally:
        os.close(directory)


def operate(root, action, argument):
    marker = root / ".dragonarchy-limine-rebuild-pending"
    root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        # Serialize this helper's own operations, including the rebuild.
        # Independent boot-config writers are outside the supported topology.
        fcntl.flock(root_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = config_path(root)
        owner = topology(root, root_fd, path)
        source, original = read_regular(path)
        try:
            marker.lstat()
        except FileNotFoundError:
            pending = None
        else:
            pending = pending_state(marker, owner, source, original)
        if action == "append":
            replacement = plan(original, os.fsencode(argument), path.suffix.lower() == ".cfg")
            if pending and pending[0] == "published":
                if replacement != original:
                    raise ValueError("a pending Limine rebuild must finish before editing the config again")
                print("pending", pending[1], path)
            else:
                if pending:
                    # Exact pre-image: nothing was published. Preserve the
                    # old backup, but retire the no-write receipt.
                    marker.unlink()
                    os.fsync(root_fd)
                if replacement != original:
                    receipt = publish(root, root_fd, marker, path, owner, source, original, replacement)
                    print("updated", receipt, path)
            return 0

        if pending != ("published", argument):
            raise ValueError(f"Limine rebuild receipt changed or publication is unverified: {marker}")
        # A prior pass may have replaced the config but failed to flush its directory.
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            parent = os.fstat(directory)
            if [parent.st_dev, parent.st_ino] != owner[-2:]:
                raise ValueError(f"Limine config directory changed: {path.parent}")
            os.fsync(directory)
        finally:
            os.close(directory)
        os.fsync(root_fd)
        if tool := shutil.which("mkinitcpio"):
            command = [tool, "-P"]
        elif tool := shutil.which("dracut"):
            command = [tool, "--regenerate-all", "--force"]
        else:
            raise ValueError(f"no initramfs tool found (mkinitcpio/dracut); rebuild remains pending: {marker}")
        status = subprocess.run(command, pass_fds=(root_fd,)).returncode
        if status:
            print(f"{Path(tool).name} failed; Limine rebuild remains pending: {marker}", file=sys.stderr)
            return status if status > 0 else 128 - status
        current, data = read_regular(path)
        if (topology(root, root_fd, path) != owner
                or pending_state(marker, owner, current, data) != pending):
            raise ValueError(f"Limine state changed during rebuild: {marker}")
        marker.unlink()
        os.fsync(root_fd)
        return 0
    finally:
        os.close(root_fd)


try:
    sys.exit(operate(Path(os.path.abspath(sys.argv[1])), sys.argv[2], sys.argv[3]))
except (OSError, ValueError) as error:
    sys.exit(f"Limine update failed: {error}")
PY
}

boot__append_limine() {
  local result action path
  BOOT_PARAMS_CHANGED=false
  BOOT_LIMINE_REBUILD_ROOT="${2:-/boot}"
  BOOT_LIMINE_REBUILD_RECEIPT=
  if ! result="$(boot__limine_operation "$BOOT_LIMINE_REBUILD_ROOT" append "$1")"; then
    return 1
  fi
  if [[ -n "$result" ]]; then
    IFS=' ' read -r action BOOT_LIMINE_REBUILD_RECEIPT path <<<"$result"
    BOOT_PARAMS_CHANGED=true
    if [[ "$action" == "updated" ]]; then
      log_success "Updated Limine config: $path (backup created; initramfs rebuild pending)"
    else
      log_info "Verified pending initramfs rebuild for Limine config: $path"
    fi
  else
    log_info "Limine command lines already contain desired parameters"
  fi
}

boot__dedupe_limine() {
  local cfg
  cfg="$(boot__limine_cfg_path || true)" || { log_warning "Limine config not found"; return 0; }
  local tmp changed=0 touched=0
  tmp="${cfg}.tmp"
  cp "$cfg" "${cfg}.backup.$(date +%Y%m%d_%H%M%S)"
  while IFS= read -r line; do
    if [[ "$line" =~ ^CMDLINE ]]; then
      local val dedup
      val="$(printf '%s' "$line" | sed -n 's/^CMDLINE[[:space:]]*=[[:space:]]*"\(.*\)"/\1/p')"
      dedup="$(boot__dedupe_params_string "$val")"
      if [[ "$dedup" != "$val" ]]; then
        printf 'CMDLINE="%s"\n' "$dedup" >> "$tmp"
        changed=1
        continue
      fi
      touched=1
    elif [[ "$line" =~ ^[[:space:]]*kernel_cmdline: ]]; then
      local prefix value dedup
      prefix="$(printf '%s' "$line" | sed -E 's/^([[:space:]]*kernel_cmdline:[[:space:]]*).*/\1/')"
      value="${line#"$prefix"}"
      value="$(printf '%s' "$value" | xargs || true)"
      dedup="$(boot__dedupe_params_string "$value")"
      if [[ "$dedup" != "$value" ]]; then
        printf '%s%s\n' "$prefix" "$dedup" >> "$tmp"
        changed=1
        touched=1
        continue
      fi
      touched=1
    fi
    printf '%s\n' "$line" >> "$tmp"
  done < "$cfg"
  if [[ $changed -eq 1 ]]; then
    mv "$tmp" "$cfg"; sync; log_success "Deduplicated Limine config: $cfg"; BOOT_PARAMS_CHANGED=true
  else
    rm -f "$tmp"
    if [[ $touched -eq 0 ]]; then
      log_warning "No kernel_cmdline entries found in Limine config while deduplicating"
    else
      log_info "Limine kernel_cmdline already deduplicated"
    fi
  fi
}

boot__append_grub() {
  local params="$1"; local cfg="/etc/default/grub"
  if [[ ! -f "$cfg" ]]; then
    log_warning "GRUB default config not found at $cfg"; return 0
  fi
  local current merged
  current="$(sed -n 's/^GRUB_CMDLINE_LINUX_DEFAULT="\(.*\)"/\1/p' "$cfg")"
  merged="$(boot__merge_params "$current" "$params")"
  if [[ "$merged" == "$current" ]]; then
    log_info "GRUB_CMDLINE_LINUX_DEFAULT already contains desired parameters"
  else
    cp "$cfg" "${cfg}.backup.$(date +%Y%m%d_%H%M%S)"
    sed -i "s/^GRUB_CMDLINE_LINUX_DEFAULT=\".*\"/GRUB_CMDLINE_LINUX_DEFAULT=\"$merged\"/" "$cfg"
    sync
    log_success "Updated $cfg (backup created)"
    BOOT_PARAMS_CHANGED=true
  fi
  if command -v grub-mkconfig >/dev/null 2>&1; then
    if grub-mkconfig -o /boot/grub/grub.cfg >/dev/null 2>&1; then
      log_success "Regenerated /boot/grub/grub.cfg"
    else
      log_warning "grub-mkconfig failed; please regenerate grub.cfg manually"
    fi
  fi
}

# Public API: append params according to detected bootloader
boot_append_kernel_params() {
  local params="$1"; local bl
  bl="$(detect_bootloader)"
  if [[ "$bl" != limine && ( -e /boot/.dragonarchy-limine-rebuild-pending || -L /boot/.dragonarchy-limine-rebuild-pending ) ]]; then
    log_error "Pending Limine rebuild but Limine is no longer detected; review /boot/.dragonarchy-limine-rebuild-pending"
    return 1
  fi
  case "$bl" in
    systemd-boot) boot__append_systemd_boot "$params" ;;
    limine)       boot__append_limine "$params" ;;
    grub)         boot__append_grub "$params" ;;
    uki)          boot__append_cmdline "$params" ;;
    *)            log_warning "Unknown bootloader; skipping kernel param changes" ;;
  esac
}

boot_dedupe_kernel_params() {
  local bl
  bl="$(detect_bootloader)"
  case "$bl" in
    limine) boot__dedupe_limine ;;
    systemd-boot|uki|grub)
      log_info "Kernel parameter dedupe not required for $bl (already handled during merge)"
      ;;
    *)
      log_warning "Unknown bootloader; skipping kernel parameter dedupe"
      ;;
  esac
}

# Public API: rebuild initramfs if changed
boot_rebuild_if_changed() {
  local rebuild_status
  if [[ -n "$BOOT_LIMINE_REBUILD_ROOT" ]]; then
    [[ -n "$BOOT_LIMINE_REBUILD_RECEIPT" ]] || return 0
    log_step "Rebuilding initramfs for the verified Limine update..."
    boot__limine_operation "$BOOT_LIMINE_REBUILD_ROOT" rebuild "$BOOT_LIMINE_REBUILD_RECEIPT" || return $?
    BOOT_LIMINE_REBUILD_RECEIPT=
    log_success "Limine initramfs rebuild succeeded"
    return 0
  fi
  if [[ "$BOOT_PARAMS_CHANGED" != "true" ]]; then
    return 0
  fi
  log_step "Rebuilding initramfs due to boot parameter changes..."
  if command -v mkinitcpio >/dev/null 2>&1; then
    if mkinitcpio -P; then
      log_success "mkinitcpio: presets rebuilt"
    else
      rebuild_status=$?
      log_warning "mkinitcpio failed; please verify configuration"
      return "$rebuild_status"
    fi
  elif command -v dracut >/dev/null 2>&1; then
    if dracut --regenerate-all --force; then
      log_success "dracut: images regenerated"
    else
      rebuild_status=$?
      log_warning "dracut failed; please verify configuration"
      return "$rebuild_status"
    fi
  else
    log_warning "No initramfs tool found (mkinitcpio/dracut); rebuild manually if needed"
  fi
}
