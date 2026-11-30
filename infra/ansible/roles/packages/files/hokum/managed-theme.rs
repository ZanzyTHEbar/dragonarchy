//! Cooperative reader for Dragonarchy's published Hokum palette.

use std::fs::{self, File, OpenOptions};
use std::io::{self, Read};
use std::os::fd::AsRawFd;
use std::os::fd::FromRawFd;
use std::os::unix::ffi::OsStrExt;
use std::os::unix::fs::{MetadataExt, OpenOptionsExt};
use std::path::{Path, PathBuf};
use std::sync::{Mutex, MutexGuard};

// Loading any newer config closes retention until the overlay accepts that
// exact load and its compiled script. Exhaustion and poisoning fail closed.
static HISTORY_GATE: Mutex<(Option<u64>, bool)> = Mutex::new((Some(0), false));

pub enum ConfigureOutcome {
    Applied(bool),
    Refused,
    Stale,
}

pub fn begin_load() -> Option<u64> {
    let Ok(mut gate) = HISTORY_GATE.lock() else { return None };
    gate.0 = gate.0.and_then(|revision| revision.checked_add(1));
    gate.1 = false;
    gate.0
}

pub fn lock_current_load(revision: Option<u64>) -> Option<MutexGuard<'static, (Option<u64>, bool)>> {
    let gate = HISTORY_GATE.lock().ok()?;
    (revision.is_some() && gate.0 == revision).then_some(gate)
}

pub fn current_load(revision: Option<u64>) -> bool {
    HISTORY_GATE.lock().is_ok_and(|gate| revision.is_some() && gate.0 == revision)
}

pub fn retain_if_safe(f: impl FnOnce()) {
    if let Ok(gate) = HISTORY_GATE.lock() && gate.0.is_some() && gate.1 {
        f();
    }
}

pub enum ReadError {
    Managed(String),
    Other,
}

fn current() -> PathBuf {
    crate::style::dir().parent().unwrap_or(Path::new(".")).join("current")
}

fn location(path: &Path) -> Option<PathBuf> {
    Some(path.parent()?.canonicalize().ok()?.join(path.file_name()?))
}

fn same_file(a: &Path, b: &Path) -> bool {
    match (fs::metadata(a), fs::metadata(b)) {
        (Ok(a), Ok(b)) => a.dev() == b.dev() && a.ino() == b.ino(),
        _ => false,
    }
}

fn is_managed(path: &Path, managed: &Path) -> bool {
    if path == managed || location(path).zip(location(managed)).is_some_and(|(a, b)| a == b)
        || same_file(path, managed)
    {
        return true;
    }
    // A dangling alias must not silently turn into an ordinary missing theme.
    if let Ok(link) = fs::read_link(path) {
        let target = if link.is_absolute() { link } else { path.parent().unwrap_or(Path::new(".")).join(link) };
        return target == managed || location(&target).zip(location(managed)).is_some_and(|(a, b)| a == b);
    }
    false
}

fn owned_directory(path: &Path, uid: u32) -> io::Result<()> {
    let m = fs::symlink_metadata(path)?;
    if !m.is_dir() || m.uid() != uid {
        return Err(io::Error::other(format!("unknown theme runtime directory: {}", path.display())));
    }
    Ok(())
}

fn owned_file(path: &Path, uid: u32) -> io::Result<File> {
    let file = OpenOptions::new().read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK | libc::O_CLOEXEC)
        .open(path)?;
    let m = file.metadata()?;
    if !m.is_file() || m.uid() != uid || m.nlink() != 1 {
        return Err(io::Error::other(format!("unknown theme runtime file: {}", path.display())));
    }
    Ok(file)
}

fn unchanged_file(path: &Path, file: &File, before: &fs::Metadata, uid: u32) -> io::Result<()> {
    let after = file.metadata()?;
    let named = fs::symlink_metadata(path)?;
    if !after.is_file() || after.uid() != uid || after.nlink() != 1
        || !named.is_file() || named.uid() != uid || named.nlink() != 1
        || (before.dev(), before.ino()) != (after.dev(), after.ino())
        || (after.dev(), after.ino()) != (named.dev(), named.ino())
        || (before.len(), before.mtime(), before.mtime_nsec(), before.ctime(), before.ctime_nsec())
            != (after.len(), after.mtime(), after.mtime_nsec(), after.ctime(), after.ctime_nsec())
    {
        return Err(io::Error::other(format!("theme runtime file changed: {}", path.display())));
    }
    Ok(())
}

/// A missing native preference is distinct from an unsafe or unreadable one.
pub fn preference(path: &Path) -> io::Result<Option<String>> {
    if let Some(parent) = path.parent() {
        match fs::symlink_metadata(parent) {
            // SAFETY: geteuid has no preconditions and does not modify memory.
            Ok(m) if m.is_dir() && m.uid() == unsafe { libc::geteuid() } => {}
            Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(None),
            Err(e) => return Err(e),
            Ok(_) => return Err(io::Error::other(format!("unsafe preference directory: {}", parent.display()))),
        }
    }
    let named = match fs::symlink_metadata(path) {
        Ok(m) => m,
        Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(None),
        Err(e) => return Err(e),
    };
    // SAFETY: geteuid has no preconditions and does not modify memory.
    let uid = unsafe { libc::geteuid() };
    if !named.is_file() || named.uid() != uid {
        return Err(io::Error::other(format!("unsafe preference: {}", path.display())));
    }
    let mut file = OpenOptions::new().read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK | libc::O_CLOEXEC)
        .open(path)?;
    let opened = file.metadata()?;
    if !opened.is_file() || opened.uid() != uid
        || (opened.dev(), opened.ino()) != (named.dev(), named.ino())
    {
        return Err(io::Error::other(format!("preference changed: {}", path.display())));
    }
    let mut source = String::new();
    file.read_to_string(&mut source)?;
    Ok(Some(source))
}

pub fn script(path: &Path) -> io::Result<Option<String>> {
    match fs::symlink_metadata(path) {
        Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(None),
        Err(e) => return Err(e),
        Ok(_) => {}
    }
    let named = fs::metadata(path)?;
    if !named.is_file() { return Err(io::Error::other("script is not a regular file")); }
    let mut file = OpenOptions::new().read(true)
        .custom_flags(libc::O_NONBLOCK | libc::O_CLOEXEC).open(path)?;
    let opened = file.metadata()?;
    if !opened.is_file() || (opened.dev(), opened.ino()) != (named.dev(), named.ino()) {
        return Err(io::Error::other("script changed while opening"));
    }
    let mut source = String::new();
    file.read_to_string(&mut source)?;
    Ok(Some(source))
}

fn publication_lock(current: &Path) -> io::Result<File> {
    // SAFETY: geteuid has no preconditions and does not modify memory.
    let uid = unsafe { libc::geteuid() };
    owned_directory(current, uid)?;
    let lock_path = current.join(".theme-bootstrap.lock");
    let lock = owned_file(&lock_path, uid)?;
    // SAFETY: lock is a live file descriptor; flock only operates on that descriptor.
    if unsafe { libc::flock(lock.as_raw_fd(), libc::LOCK_SH) } != 0 {
        return Err(io::Error::last_os_error());
    }
    let locked = lock.metadata()?;
    let named = fs::symlink_metadata(&lock_path)?;
    if !named.is_file() || named.uid() != uid || named.nlink() != 1
        || (locked.dev(), locked.ino()) != (named.dev(), named.ino())
    {
        return Err(io::Error::other("theme publication lock changed"));
    }
    Ok(lock)
}

fn read_managed(current: &Path) -> io::Result<String> {
    // SAFETY: geteuid has no preconditions and does not modify memory.
    let uid = unsafe { libc::geteuid() };
    let snapshots = current.join(".theme-snapshots");
    owned_directory(&snapshots, uid)?;
    for entry in fs::read_dir(&snapshots)? {
        if entry?.file_name().as_encoded_bytes().starts_with(b".recovery-") {
            return Err(io::Error::other("unresolved theme recovery; inspect it before loading Hokum"));
        }
    }
    let theme_path = current.join(".dragon-hokum-theme.kdl");
    let receipt_path = current.join(".dragon-hokum-theme.owner");
    let mut file = owned_file(&theme_path, uid)?;
    let mut receipt = owned_file(&receipt_path, uid)?;
    let theme_before = file.metadata()?;
    let receipt_before = receipt.metadata()?;
    let mut bytes = Vec::new();
    file.read_to_end(&mut bytes)?;
    let mut marker = Vec::new();
    receipt.read_to_end(&mut marker)?;
    unchanged_file(&theme_path, &file, &theme_before, uid)?;
    unchanged_file(&receipt_path, &receipt, &receipt_before, uid)?;
    let digest = ring::digest::digest(&ring::digest::SHA256, &bytes);
    let mut expected = String::from("dragonarchy-hokum-theme-v1\n");
    for byte in digest.as_ref() {
        use std::fmt::Write;
        write!(&mut expected, "{byte:02x}").map_err(io::Error::other)?;
    }
    expected.push('\n');
    if marker != expected.as_bytes() {
        return Err(io::Error::other("managed Hokum theme ownership is missing or changed"));
    }
    String::from_utf8(bytes).map_err(|e| io::Error::new(io::ErrorKind::InvalidData, e))
}

/// Resolve the published palette under the same lock as theme-bootstrap.
pub fn read(path: &Path) -> Result<(String, bool), ReadError> {
    let current = current();
    let managed = current.join(".dragon-hokum-theme.kdl");
    match publication_lock(&current) {
        Ok(_lock) => {
            if is_managed(path, &managed) {
                return read_managed(&current).map(|s| (s, true)).map_err(|e| ReadError::Managed(e.to_string()));
            }
        }
        Err(error) if is_managed(path, &managed) => return Err(ReadError::Managed(error.to_string())),
        Err(_) => {}
    }
    // Never open or read a personal file while holding the publication lock.
    // Recheck the descriptor after opening so a FIFO or device substituted
    // after metadata inspection cannot become a theme input.
    if !fs::metadata(path).map_err(|_| ReadError::Other)?.is_file() { return Err(ReadError::Other); }
    let mut file = OpenOptions::new().read(true)
        .custom_flags(libc::O_NONBLOCK | libc::O_CLOEXEC)
        .open(path).map_err(|_| ReadError::Other)?;
    let opened = file.metadata().map_err(|_| ReadError::Other)?;
    if !opened.is_file() { return Err(ReadError::Other); }
    let matches_managed = || {
        is_managed(path, &managed) || fs::metadata(&managed).ok()
            .is_some_and(|m| (opened.dev(), opened.ino()) == (m.dev(), m.ino()))
    };
    match publication_lock(&current) {
        Ok(_lock) => {
            if matches_managed() {
                return read_managed(&current).map(|s| (s, true)).map_err(|e| ReadError::Managed(e.to_string()));
            }
        }
        Err(error) if matches_managed() => return Err(ReadError::Managed(error.to_string())),
        Err(_) => {}
    }
    let mut source = String::new();
    file.read_to_string(&mut source).map_err(|_| ReadError::Other)?;
    Ok((source, false))
}

/// Wake once per observed recovery-directory event; never recover or poll.
pub fn watch(mut wake: impl FnMut() + Send + 'static) {
    std::thread::spawn(move || {
        let snapshots = current().join(".theme-snapshots");
        let result = (|| -> io::Result<()> {
            // SAFETY: geteuid has no preconditions and does not modify memory.
            owned_directory(&snapshots, unsafe { libc::geteuid() })?;
            let path = std::ffi::CString::new(snapshots.as_os_str().as_bytes())
                .map_err(|_| io::Error::other("theme recovery path contains NUL"))?;
            // SAFETY: inotify_init1 has no pointer arguments and returns a new descriptor.
            let fd = unsafe { libc::inotify_init1(libc::IN_CLOEXEC) };
            if fd < 0 { return Err(io::Error::last_os_error()); }
            // SAFETY: fd is newly owned and will be closed exactly once by File.
            let mut events = unsafe { File::from_raw_fd(fd) };
            // SAFETY: path is NUL terminated and lives through the call; fd is open.
            let watch = unsafe {
                libc::inotify_add_watch(events.as_raw_fd(), path.as_ptr(),
                    libc::IN_CREATE | libc::IN_DELETE | libc::IN_MOVED_FROM | libc::IN_MOVED_TO
                        | libc::IN_DELETE_SELF | libc::IN_MOVE_SELF)
            };
            if watch < 0 { return Err(io::Error::last_os_error()); }
            // Subscribe before sampling to close the initial event/snapshot race.
            wake();
            let mut buf = [0u8; 8192];
            loop {
                let n = events.read(&mut buf)?;
                if n == 0 { return Err(io::Error::other("theme recovery watch ended")); }
                let mut at = 0;
                let mut changed = false;
                while at + 16 <= n {
                    let mask = u32::from_ne_bytes(buf[at + 4..at + 8].try_into().map_err(|_| io::Error::other("short event"))?);
                    let len = u32::from_ne_bytes(buf[at + 12..at + 16].try_into().map_err(|_| io::Error::other("short event"))?) as usize;
                    if at + 16 + len > n { return Err(io::Error::other("short theme recovery event")); }
                    if mask & (libc::IN_DELETE_SELF | libc::IN_MOVE_SELF | libc::IN_IGNORED) != 0 {
                        return Err(io::Error::other("theme recovery directory changed"));
                    }
                    changed |= mask & libc::IN_Q_OVERFLOW != 0
                        || buf[at + 16..at + 16 + len].starts_with(b".recovery-");
                    at += 16 + len;
                }
                if changed { wake(); }
            }
        })();
        if let Err(error) = result { eprintln!("hokum: recovery watch unavailable: {error}"); }
    });
}
