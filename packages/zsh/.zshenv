# Read data, never source it or treat a missing file as consent.
dragon_opencode_enabled() {
  local marker="$HOME/.config/dragon/activation/opencode" state
  [[ -f "$marker" && ! -L "$marker" && -r "$marker" ]] || return 1
  if IFS= read -r -d '' state < "$marker"; then
    return 1  # NUL-terminated data is not an activation record.
  fi
  case "${1:-v1}" in
    v1) [[ "$state" == $'dragonarchy-opencode-enabled-v1\n' ]] ;;
    v2) [[ "$state" == $'dragonarchy-opencode-v2-enabled-v1\n' ]] ;;
    *) return 1 ;;
  esac
}

if [[ "$OSTYPE" == darwin* ]]; then
  dragon_darwin_path() {
    typeset -gU path
    export HOMEBREW_PREFIX=/opt/homebrew
    path=("$HOME/.cargo/bin" "$HOME/.local/bin" /opt/homebrew/bin /opt/homebrew/sbin "${path[@]}")
    if dragon_opencode_enabled; then
      path=("$HOME/.opencode/bin" "${path[@]}")
    fi
    export PATH
  }
  dragon_darwin_path
  return 0
fi

# Clear Cursor-injected ARGV0 so argv0-sensitive tools like rustup behave
# normally in Cursor-launched zsh shells without affecting other terminals.
if [[ -n "${ARGV0:-}" ]]; then
  case "${ARGV0##*/}" in
    cursor|cursor.appimage)
      if [[ -n "${CURSOR_AGENT:-}" || -n "${CURSOR_TRACE_ID:-}" || -n "${CURSOR_EXTENSION_HOST_ROLE:-}" || -n "${VSCODE_IPC_HOOK:-}" || "${TERM_PROGRAM:-}" == "Cursor" || "${TERM_PROGRAM:-}" == "vscode" ]]; then
        unset ARGV0
      fi
      ;;
  esac
fi

# >>> cursor-installer path >>>
if [ -f "$HOME/.local/share/cursor-installer/shell-path.sh" ]; then
  . "$HOME/.local/share/cursor-installer/shell-path.sh"
fi
# <<< cursor-installer path <<<

# pnpm
export PNPM_HOME="$HOME/.local/share/pnpm"
case ":$PATH:" in
  *":$PNPM_HOME:"*) ;;
  *) export PATH="$PNPM_HOME:$PATH" ;;
esac
# pnpm end

if dragon_opencode_enabled || dragon_opencode_enabled v2; then
  case ":$PATH:" in
    *":$HOME/.opencode/bin:"*) ;;
    *) export PATH="$HOME/.opencode/bin:$PATH" ;;
  esac
fi

if dragon_opencode_enabled; then
  export OPENCODE_EXPERIMENTAL=0
  export OPENCODE_EXPERIMENTAL_WORKSPACES=true
  export OPENCODE_EXPERIMENTAL_HTTPAPI=true
  export OPENCODE_EXPERIMENTAL_SMART_RULES=true
  export OPENCODE_EXPERIMENTAL_BASH_BACKGROUND=true
  export OPENCODE_EXPERIMENTAL_LSP_TOOL=true
  export OPENCODE_EXPERIMENTAL_PLAN_MODE=true
  export OPENCODE_EXPERIMENTAL_FILEWATCHER=true
  export OPENCODE_EXPERIMENTAL_NATIVE_LLM=false
fi

if [[ -d /opt/SEGGER/JLink ]]; then
  case ":${LD_LIBRARY_PATH-}:" in
    *:/opt/SEGGER/JLink:*) ;;
    *) export LD_LIBRARY_PATH="/opt/SEGGER/JLink${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" ;;
  esac
  case ":${PATH-}:" in
    *:/opt/SEGGER/JLink:*) ;;
    *) export PATH="/opt/SEGGER/JLink${PATH:+:$PATH}" ;;
  esac
fi

if [[ -r "$HOME/.cargo/env" ]]; then
  . "$HOME/.cargo/env"
fi
