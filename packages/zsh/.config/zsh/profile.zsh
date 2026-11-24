# ZSH Profile Configuration
# Platform detection
case "$(uname -s)" in
Darwin*)
    export PLATFORM="macos"
    ;;
Linux*)
    export PLATFORM="linux"
    # Detect specific Linux distributions
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        export LINUX_DISTRO="$ID"
    fi
    ;;
*)
    export PLATFORM="unknown"
    ;;
esac

# Host detection
export HOSTNAME="$(hostname | cut -d. -f1)"

# Dragonarchy repo cache used by managed runtime installs.
if [[ -z "${DOTFILES_ROOT:-}" && -e "$HOME/.dotfiles-profile/current/scripts/lib/logging.sh" ]]; then
    export DOTFILES_ROOT="$HOME/.dotfiles-profile/current"
fi

# Load platform-specific configurations
case "$PLATFORM" in
"macos")
    # macOS specific exports
    export HOMEBREW_PREFIX="/opt$HOMEbrew"
    export PATH="$HOMEBREW_PREFIX/bin:$HOMEBREW_PREFIX/sbin:$PATH"

    # Load Homebrew environment if available
    if [[ -f "$HOMEBREW_PREFIX/bin/brew" ]]; then
        eval "$($HOMEBREW_PREFIX/bin/brew shellenv)"
    fi

    # macOS specific aliases
    alias airport='/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport'
    alias flushdns='sudo dscacheutil -flushcache && sudo killall -HUP mDNSResponder'
    ;;

"linux")
    # Linux specific configurations
    case "$LINUX_DISTRO" in
    "arch" | "cachyos" | "manjaro")
        # Arch-based distributions
        alias pacu='sudo pacman -Syu'
        alias pacs='pacman -Ss'
        alias paci='sudo pacman -S'
        alias pacr='sudo pacman -R'
        alias pacclean='sudo pacman -Sc'
        alias paruu='paru -Syu'
        alias parus='paru -Ss'
        alias parui='paru -S'
        ;;
    "ubuntu" | "debian")
        # Debian-based distributions
        # A private root-owned directory marks an installed managed caller,
        # not provider enrollment. The helper rechecks dpkg and provenance.
        dragon_aptu() {
            emulate -L zsh
            local state_path metadata owner mode links target packages package confirmation
            local -a workspaces
            for state_path in / /var /var/lib /var/cache /usr /usr/bin /usr/lib /usr/local /usr/local/share /var/lib/dpkg; do
                if [[ -L "$state_path" || ! -d "$state_path" || ! -r "$state_path" || ! -x "$state_path" ]] ||
                    ! metadata=$(command /usr/bin/stat -c '%u:%a' -- "$state_path"); then
                    print -u2 'aptu: cannot inspect managed state safely; preserve it for review.'
                    return 1
                fi
                owner=${metadata%%:*}; mode=${metadata#*:}
                if [[ "$owner" != 0 || "$mode" != <-> ]] || (( (8#$mode & 0022) != 0 )); then
                    print -u2 'aptu: unsafe managed-state directory; preserve it for review.'
                    return 1
                fi
            done
            state_path=/var/lib/dragonarchy-aptu
            if [[ -e "$state_path" || -L "$state_path" ]]; then
                if [[ -L "$state_path" || ! -d "$state_path" ]] ||
                    ! metadata=$(command /usr/bin/stat -c '%u:%a' -- "$state_path") ||
                    [[ "$metadata" != 0:700 ]]; then
                    print -u2 'aptu: unsafe managed helper directory; preserve it for review.'
                    return 1
                fi
                if (( $# )); then
                    print -u2 'aptu: arguments and unguarded bypass are not supported while a managed caller path exists.'
                    return 1
                fi
                # Do not elevate an executable reached through a writable path.
                state_path=/usr/bin/python3
                if [[ -L "$state_path" ]]; then
                    if ! metadata=$(command /usr/bin/stat -c '%u' -- "$state_path") ||
                        [[ "$metadata" != 0 ]] ||
                        ! target=$(command /usr/bin/readlink -- "$state_path") ||
                        [[ -z "$target" || "$target" == */* || "$target" == . || "$target" == .. ]]; then
                        print -u2 'aptu: unsafe Python executable path; preserve it for review.'
                        return 1
                    fi
                    state_path=/usr/bin/$target
                fi
                for state_path in /usr/bin/apt "$state_path"; do
                    if [[ -L "$state_path" || ! -f "$state_path" ]] ||
                        ! metadata=$(command /usr/bin/stat -c '%u:%a:%h' -- "$state_path"); then
                        print -u2 'aptu: cannot inspect privileged executable; preserve it for review.'
                        return 1
                    fi
                    owner=${metadata%%:*}; metadata=${metadata#*:}
                    mode=${metadata%%:*}; links=${metadata#*:}
                    if [[ "$owner" != 0 || "$mode" != <-> || "$links" != 1 ]] ||
                        (( (8#$mode & 0022) != 0 )); then
                        print -u2 'aptu: unsafe privileged executable; preserve it for review.'
                        return 1
                    fi
                done
                sudo /usr/bin/apt update && sudo /usr/bin/python3 -I -c '
import fcntl, hashlib, json, os, re, stat, sys
flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
fds = []
def identity(info):
    return [info.st_dev, info.st_ino]
def read_file(parent, name, mode):
    # Do not open a known special file, or block on a substituted FIFO.
    if not stat.S_ISREG(os.stat(name, dir_fd=parent, follow_symlinks=False).st_mode):
        raise ValueError("unsafe helper file: " + name)
    leaf = os.open(name, flags | os.O_NONBLOCK, dir_fd=parent)
    with os.fdopen(leaf, "rb") as source:
        info = os.fstat(source.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or
            info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != mode):
            raise ValueError("unsafe helper file: " + name)
        return info, source.read()
def record(parent, name):
    info, data = read_file(parent, name, 0o600)
    value = json.loads(data)
    if not isinstance(value, dict) or value.get("self") != identity(info):
        raise ValueError("invalid helper ownership record")
    return value
try:
    fd = os.open("/", flags | os.O_DIRECTORY)
    fds.append(fd)
    for part in ("var", "lib", "dragonarchy-aptu"):
        info = os.fstat(fd)
        if info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError("unsafe helper ancestor")
        fd = os.open(part, flags | os.O_DIRECTORY, dir_fd=fd)
        fds.append(fd)
    info = os.fstat(fd)
    if info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700:
        raise ValueError("unsafe helper directory")
    # Keep selection stable through the checker, apt process and its hook.
    fcntl.flock(fd, fcntl.LOCK_SH)
    owner = record(fd, "owner.json")
    if (set(owner) != {"format", "directory", "self"} or owner["format"] != 1 or
        owner["directory"] != identity(info)):
        raise ValueError("unverified helper owner")
    current = record(fd, "current.json")
    if (set(current) != {"format", "directory", "self", "generation", "generation_inode", "files"} or
        current["format"] != 1 or current["directory"] != identity(info) or
        not isinstance(current["generation"], str) or
        not re.fullmatch(r"g-[0-9a-f]{32}", current["generation"]) or
        not isinstance(current["files"], dict) or
        set(current["files"]) != {"upgrade.py", "package-check.py"}):
        raise ValueError("invalid helper selection")
    generation = os.open(current["generation"], flags | os.O_DIRECTORY, dir_fd=fd)
    fds.append(generation)
    info = os.fstat(generation)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or
        stat.S_IMODE(info.st_mode) != 0o700 or
        identity(info) != current["generation_inode"] or
        set(os.listdir(generation)) != {"upgrade.py", "package-check.py"}):
        raise ValueError("changed or incomplete helper generation")
    contents = {}
    for name, mode in (("upgrade.py", 0o700), ("package-check.py", 0o600)):
        info, data = read_file(generation, name, mode)
        if current["files"][name] != {"inode": identity(info), "sha256": hashlib.sha256(data).hexdigest()}:
            raise ValueError("changed helper generation file")
        contents[name] = data
    filename = "/var/lib/dragonarchy-aptu/" + current["generation"] + "/upgrade.py"
    sys.argv = [filename, "--interactive"]
    exec(compile(contents["upgrade.py"], filename, "exec"),
         {"__name__": "__main__", "__file__": filename})
except (OSError, ValueError, UnicodeError) as error:
    print("aptu: %s; preserve state for separately authorized review/cutover." % error, file=sys.stderr)
    sys.exit(1)
finally:
    for fd in reversed(fds):
        os.close(fd)
'
                return $?
            fi
            # A missing caller is not proof of non-enrollment. Recognizable
            # partial/old provider state must never fall through to plain apt.
            for state_path in /usr/lib/git-core /usr/share /usr/share/doc /var/cache/dragonarchy; do
                if [[ -e "$state_path" || -L "$state_path" ]]; then
                    if [[ -L "$state_path" || ! -d "$state_path" || ! -r "$state_path" || ! -x "$state_path" ]] ||
                        ! metadata=$(command /usr/bin/stat -c '%u:%a' -- "$state_path"); then
                        print -u2 'aptu: cannot inspect prior managed state; preserve it for review.'
                        return 1
                    fi
                    owner=${metadata%%:*}; mode=${metadata#*:}
                    if [[ "$owner" != 0 || "$mode" != <-> ]] || (( (8#$mode & 0022) != 0 )); then
                        print -u2 'aptu: unsafe prior managed-state directory; preserve it for review.'
                        return 1
                    fi
                fi
            done
            workspaces=(/var/cache/dragonarchy-git-libsecret-*(N))
            if [[ -e /var/lib/dragonarchy-git-libsecret || -L /var/lib/dragonarchy-git-libsecret ]] ||
                [[ -e /usr/local/share/dragon-git-libsecret || -L /usr/local/share/dragon-git-libsecret ]] ||
                [[ -e /usr/share/doc/dragonarchy-git-libsecret || -L /usr/share/doc/dragonarchy-git-libsecret ]] ||
                [[ -e /usr/lib/git-core/.dragonarchy-git-libsecret-v1 || -L /usr/lib/git-core/.dragonarchy-git-libsecret-v1 ]] ||
                [[ -e /var/cache/dragonarchy/git-libsecret-build || -L /var/cache/dragonarchy/git-libsecret-build ]] ||
                [[ -e /var/cache/dragonarchy/git-2.53.0.tar.xz || -L /var/cache/dragonarchy/git-2.53.0.tar.xz ]] ||
                (( ${#workspaces} )); then
                print -u2 'aptu: managed Git state exists without its caller; preserve it for review.'
                return 1
            fi
            if [[ -L /var/lib/dpkg/status || ! -f /var/lib/dpkg/status || ! -r /var/lib/dpkg/status ]] ||
                ! metadata=$(command /usr/bin/stat -c '%u:%a:%h' -- /var/lib/dpkg/status); then
                print -u2 'aptu: cannot inspect host dpkg status safely; refusing an unguarded upgrade.'
                return 1
            fi
            owner=${metadata%%:*}; metadata=${metadata#*:}
            mode=${metadata%%:*}; links=${metadata#*:}
            if [[ "$owner" != 0 || "$mode" != <-> || "$links" != 1 ]] ||
                (( (8#$mode & 0022) != 0 )); then
                print -u2 'aptu: unsafe host dpkg status; refusing an unguarded upgrade.'
                return 1
            fi
            if ! packages=$(command /usr/bin/dpkg-query --admindir=/var/lib/dpkg -W -f='${binary:Package}\n'); then
                print -u2 'aptu: cannot inspect dpkg state; refusing an unguarded upgrade.'
                return 1
            fi
            for package in "${(@f)packages}"; do
                if [[ "$package" == dragonarchy-git-libsecret || "$package" == dragonarchy-git-libsecret:* ]]; then
                    print -u2 'aptu: Git package state exists without its managed caller; preserve it for review.'
                    return 1
                fi
            done
            if [[ "${1:-}" != --unguarded ]]; then
                print -u2 'aptu: selection cannot be established; no verified managed caller was found.'
                print -u2 'aptu: to explicitly run an unguarded upgrade, use aptu --unguarded [upgrade arguments].'
                return 1
            fi
            shift
            print -u2 'aptu: WARNING: this runs plain apt without the managed Git provider protection or transaction hook.'
            print -u2 'aptu: the limited checks found no managed state; this does not establish that the host is unselected.'
            print -u2 'aptu: a missing or unrecognized managed installation could be damaged. Type UNGUARDED to proceed:'
            if ! IFS= read -r confirmation < /dev/tty || [[ "$confirmation" != UNGUARDED ]]; then
                print -u2 'aptu: unguarded upgrade cancelled; no apt command was started.'
                return 1
            fi
            sudo apt update && sudo apt upgrade "$@"
        }
        alias aptu='dragon_aptu'
        alias apts='apt search'
        alias apti='sudo apt install'
        alias aptr='sudo apt remove'
        alias aptclean='sudo apt autoremove && sudo apt autoclean'
        ;;
    esac
    ;;
esac

export EDITOR="${EDITOR-nvim}"
export VISUAL="${VISUAL-nvim}"
export SUDO_EDITOR="${SUDO_EDITOR-nvim}"
export FCEDIT="${FCEDIT-nvim}"
if command -v kitty >/dev/null 2>&1; then
    export TERMINAL="${TERMINAL-kitty}"
fi
export PROTON_ENABLE_WAYLAND=1
if [[ -n "${WAYLAND_DISPLAY:-}" || -n "${DISPLAY:-}" ]] \
    && [[ -x /usr/bin/vivaldi-stable ]] && whence -p vivaldi-stable >/dev/null 2>&1; then
    export BROWSER="${BROWSER-vivaldi-stable}"
    export CHROME_EXECUTABLE="${CHROME_EXECUTABLE-/usr/bin/vivaldi-stable}"
fi

export LIBVIRT_DEFAULT_URI="qemu:///system"
export LS_COLORS=$(echo $LS_COLORS | sed "s/ow=34/ow=37;40/")
# Development environment setup
if command -v pyenv &>/dev/null; then
    export PYENV_ROOT="$HOME/.pyenv"
    export PATH="$PYENV_ROOT/bin:$PATH"
    eval "$(pyenv init -)"
fi

# Node version manager
if [[ -d "${NVM_DIR:-$HOME/.nvm}" ]]; then
    export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
    [[ -s "$NVM_DIR/nvm.sh" ]] && source "$NVM_DIR/nvm.sh"
    [[ -s "$NVM_DIR/bash_completion" ]] && source "$NVM_DIR/bash_completion"
fi

# Rust environment
if [[ -f "$HOME/.cargo/env" ]]; then
    source "$HOME/.cargo/env"
fi

# Go environment
if command -v go &>/dev/null; then
    export GOPATH="${GOPATH:-$HOME/go}"
    export PATH="$GOPATH/bin:$PATH"
fi

# Ruby environment
if command -v rbenv &>/dev/null; then
    eval "$(rbenv init -)"
fi

# Java environment
if [[ -n "${JAVA_HOME:-}" ]]; then
    export PATH="$JAVA_HOME/bin:$PATH"
fi

# Path manipulation functions
pathappend() {
    for ARG in "$@"; do
        if [ -d "$ARG" ] && [[ ":$PATH:" != *":$ARG:"* ]]; then
            PATH="${PATH:+"$PATH:"}$ARG"
        fi
    done
}

pathprepend() {
    for ARG in "$@"; do
        if [ -d "$ARG" ] && [[ ":$PATH:" != *":$ARG:"* ]]; then
            PATH="$ARG${PATH:+":$PATH"}"
        fi
    done
}

# Apply PATH configuration using path functions
pathprepend "$HOME/bin" "$HOME/sbin" "$HOME/.local/bin" "$HOME/local/bin" "$HOME/.bin" "$HOME/.local/share/dragon"
pathappend "/usr/local/bin" "/usr/local/go/bin"
pathappend

# Development environment paths
if [[ -n "$GOPATH" ]]; then
    pathappend "$GOPATH/bin"
fi

# Existing personal Rust managers must win over the distro development default,
# even if the user has no generated cargo/env file. Never select a toolchain here.
if [[ -d "${CARGO_HOME:-$HOME/.cargo}/bin" ]]; then
    export PATH="${CARGO_HOME:-$HOME/.cargo}/bin:$PATH"
fi

# PNPM setup
export PNPM_HOME="$HOME/.local/share/pnpm"
case ":$PATH:" in
*":$PNPM_HOME:"*) ;;
*) export PATH="$PNPM_HOME:$PATH" ;;
esac

# Keep an existing user fnm executable ahead of the managed system default.
# Initialize once, without changing versions, aliases or project preferences.
FNM_PATH="$HOME/.local/share/fnm"
if [[ -x "$FNM_PATH/fnm" ]]; then
    pathprepend "$FNM_PATH"
fi
# Do not activate two Node managers in the same shell. An existing nvm wins.
if [[ ! -s "${NVM_DIR:-$HOME/.nvm}/nvm.sh" ]] && command -v fnm >/dev/null 2>&1; then
    eval "$(fnm env --shell zsh)"
fi

# Resolve the real command after personal PATH setup; subprocesses cannot use
# the interactive bat alias. Respect caller-selected pagers, even if empty.
if (( ! ${+PAGER} )); then
    if whence -p bat >/dev/null 2>&1; then
        export PAGER=bat
        if (( ! ${+MANPAGER} )) && whence -p col >/dev/null 2>&1; then
            export MANPAGER="sh -c 'col -bx | bat -l man -p'"
        fi
    elif whence -p batcat >/dev/null 2>&1; then
        export PAGER=batcat
        if (( ! ${+MANPAGER} )) && whence -p col >/dev/null 2>&1; then
            export MANPAGER="sh -c 'col -bx | batcat -l man -p'"
        fi
    fi
fi

[ -f "$HOME/.local/share/../bin/env" ] && . "$HOME/.local/share/../bin/env"

# Keep the existing default without replacing a caller-selected Git config.
if (( ! ${+GIT_CONFIG_GLOBAL} )); then
    GIT_CONFIG_GLOBAL="$HOME/.gitconfig"
fi
export GIT_CONFIG_GLOBAL

# Use an existing GCR socket for an unset agent or known unexpanded GCR value.
# A user-supplied agent (including an explicitly empty value) must win.
if [[ -n "${XDG_RUNTIME_DIR:-}" && -S "$XDG_RUNTIME_DIR/gcr/ssh" ]]; then
    if (( ! ${+SSH_AUTH_SOCK} )); then
        export SSH_AUTH_SOCK="$XDG_RUNTIME_DIR/gcr/ssh"
    else
        case "$SSH_AUTH_SOCK" in
            '/run/user/$UID/gcr/ssh'|'${XDG_RUNTIME_DIR}/gcr/ssh')
                export SSH_AUTH_SOCK="$XDG_RUNTIME_DIR/gcr/ssh"
                ;;
        esac
    fi
fi

# OMP Harness
export PATH="${OMP_BUN_BIN_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/.bun/bin}:$PATH"
