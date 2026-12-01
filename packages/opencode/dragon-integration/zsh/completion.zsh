# The Linux opt-in loader sources this after compinit. Darwin uses its pinned
# native runtime to publish an autoloadable _opencode instead.

_opencode_yargs_completions()
{
  local reply
  local si=$IFS
  IFS=$'
' reply=($(COMP_CWORD="$((CURRENT-1))" COMP_LINE="$BUFFER" COMP_POINT="$CURSOR" opencode --get-yargs-completions "${words[@]}"))
  IFS=$si
  if [[ ${#reply} -gt 0 ]]; then
    _describe 'values' reply
  else
    _default
  fi
}

_dragon_opencode_completion() {
  local version native
  # Probe on first completion, not at every shell startup.
  version=$(command opencode --version 2>/dev/null) || { _default; return; }
  case "$version" in
    'opencode v2.'*|2.*)
      native=$(command opencode --completions zsh 2>/dev/null) || { _default; return; }
      if [[ "$native" == "#compdef opencode"$'\n'* ]]; then
        source /dev/stdin <<< "$native"
        if (( $+functions[_opencode] )); then
          compdef _opencode opencode
          _opencode "$@"
          return
        fi
      fi
      ;;
    'opencode v1.'*|1.*)
      compdef _opencode_yargs_completions opencode
      _opencode_yargs_completions "$@"
      return
      ;;
  esac
  _default
}

compdef _dragon_opencode_completion opencode
