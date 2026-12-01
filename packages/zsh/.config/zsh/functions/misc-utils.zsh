#!/usr/bin/env zsh
#
# misc-utils.zsh - Miscellaneous utility functions
#
# This file contains a collection of functions for miscellaneous utilities.
#

# y shell wrapper that provides the ability to change the current working directory when exiting Yazi.
y() {
    local tmp cwd
    tmp="$(mktemp -t "yazi-cwd.XXXXXX")"
    yazi "$@" --cwd-file="$tmp"
    if cwd="$(cat -- "$tmp")" && [ -n "$cwd" ] && [ "$cwd" != "$PWD" ]; then
        builtin cd -- "$cwd"
    fi
    rm -f -- "$tmp"
}

# Prints random height bars across the width of the screen
# (great with lolcat application on new terminal windows)
function random_bars() {
    local columns=$(tput cols)
    local chars=(  ▂ ▃ ▄ ▅ ▆ ▇ █)
    local colors=(31 32 33 34 35 36 37 90 91 92 93 94 95 96)
    for ((i = 1; i <= $columns; i++))
    do
        printf "\e[%sm%s\e[0m" "${colors[RANDOM%${#colors} + 1]}" "${chars[RANDOM%${#chars} + 1]}"
    done
    printf "\n"
}

#######################################################
# Calendar Functions (Example for specific months)
#######################################################

showcalendarjd() {
    local YEAR=$(date +%Y)
    if [[ "$PLATFORM" == macos ]]; then
        /usr/bin/cal "$YEAR"
        return
    fi
    for monthly in "Jul" "Aug" "Sep" "Oct"; do
        gcal -j -s Mon -K --iso-week-number=yes ${monthly} ${YEAR}
        echo
    done
}

showcalendarjdb() {
    local YEAR=$(date +%Y)
    if [[ "$PLATFORM" == macos ]]; then
        /usr/bin/cal "$YEAR"
        return
    fi
    for monthly in "Jul" "Aug" "Sep" "Oct"; do
        gcal -jb -s Mon -K --iso-week-number=yes ${monthly} ${YEAR}
        echo
    done
}

showcalendarcw() {
    local YEAR=$(date +%Y)
    if [[ "$PLATFORM" == macos ]]; then
        /usr/bin/cal "$YEAR"
        return
    fi
    for monthly in "Jul" "Aug" "Sep" "Oct"; do
        gcal -s Mon -K --iso-week-number=yes ${monthly} ${YEAR}
        echo
    done
}

if (( $+functions[dragon_opencode_enabled] )) && dragon_opencode_enabled; then
ops() {
  dragon_opencode_enabled || return 1
  setopt localoptions pipefail
  if ! command -v opencode &> /dev/null; then
    print -u2 $'\e[31m✗ Error: opencode command not found\e[0m'
    return 1
  fi
  local -a model_args parser
  if [[ "$PLATFORM" == macos ]]; then
    # V2 emits incremental JSON text parts; use the user's native provider.
    parser=(/Library/Developer/CommandLineTools/usr/bin/python3 -IB -c '
import json
import sys
for line in sys.stdin:
    event = json.loads(line)
    if event["type"] == "error":
        sys.exit("OpenCode reported an error")
    if event["type"] == "text":
        sys.stdout.write(event["part"]["text"])
')
  elif ! command -v jq &> /dev/null; then
    print -u2 $'\e[31m✗ Error: jq is required (for JSON parsing)\e[0m'
    return 1
  else
    model_args=(--model openrouter/cohere/north-mini-code:free)
    parser=(jq -j 'if .type == "text" then if (.part.text | type) == "string" then .part.text else "invalid opencode text event" | halt_error(1) end elif .type == "error" then "opencode reported an error" | halt_error(1) else empty end')
  fi

  if [[ $# -eq 0 && -t 0 ]]; then
    print -u2 $'\e[33mUsage:\e[0m ops "your request" [--file file.txt --image img.png ...]'
    return 1
  fi

  local -a request_parts=() opencode_args=()
  for arg in "$@"; do
    if [[ $arg == -* ]]; then
      opencode_args+=("$arg")
    else
      request_parts+=("$arg")
    fi
  done

  local request="${(j: :)request_parts}"

  if ! [[ -t 0 ]]; then
    local input=$(cat)
    request="=== INPUT FROM PIPE ===\n${input}\n\n${request}"
  fi

  # Lighter prompt — tool restrictions are now enforced by the agent itself
  local prompt="Provide a complete zsh script for this request.

Rules:
- Output ONLY the raw script.
- Start directly with a proper shebang.
- No explanations, no markdown, no code fences.

Request: $request"

  local script generation_failed=0
  # Preserve trailing newlines without letting the sentinel mask pipeline errors.
  script=$(opencode run "$prompt" \
    --log-level ERROR \
    --format json \
    "${model_args[@]}" \
    --agent ask \
    "${opencode_args[@]}" \
    | "${parser[@]}"
    pipeline_status=$?
    printf '.' || exit 1
    exit "$pipeline_status"
  ) || generation_failed=1
  script="${script%.}"
  if (( generation_failed )); then
    print -u2 -- "ops: generation or JSON parsing failed; partial output is untrusted."
    if [[ -n "$script" ]]; then
      if whence -p od >/dev/null 2>&1; then
        print -u2 -- "ops: partial output as hexadecimal bytes (stderr):"
        printf '%s' "$script" | LC_ALL=C command od -A n -v -t x1 >&2 \
          || print -u2 -- "ops: failed to display partial output."
      else
        print -u2 -- "ops: od unavailable; partial output cannot be displayed safely."
      fi
    fi
    return 1
  fi

  if [[ -z "$script" || "$script" =~ ^[[:space:]]*$ ]]; then
    print -u2 $'\e[31m✗ Error: No script content captured from opencode\e[0m'
    return 1
  fi

  if [[ -t 1 ]]; then
    if [[ "$PLATFORM" == macos ]] && printf '%s' "$script" | /usr/bin/pbcopy; then
      print -u2 -- "ops: pbcopy accepted the script."
    elif [[ "$PLATFORM" != macos && -n "${WAYLAND_DISPLAY:-}" ]] && whence -p wl-copy >/dev/null 2>&1 \
        && printf '%s' "$script" | command wl-copy; then
      print -u2 -- "ops: wl-copy accepted the script."
    else
      if ! whence -p od >/dev/null 2>&1; then
        print -u2 -- "ops: clipboard unavailable or copy failed; od unavailable for safe display."
        return 1
      fi
      print -u2 -- "ops: clipboard unavailable or copy failed; script follows as hexadecimal bytes on stdout."
      printf '%s' "$script" | LC_ALL=C command od -A n -v -t x1 \
        || { print -u2 -- "ops: failed to display script."; return 1; }
    fi
  else
    printf '%s' "$script"
  fi
}
fi

dotview() {
  emulate -L zsh
  local input="$1"
  local format="${2:-png}"          # default PNG; pass svg/pdf/etc as 2nd arg
  local base="${input:t:r}"         # basename without extension
  local tmpout="/tmp/${base}.${format}" preview_dir

  if [[ -z "$input" || ! -f "$input" ]]; then
    print -u2 "Usage: dotview <file.dot> [format]"
    print -u2 "   e.g. dotview graph.dot          # → PNG"
    print -u2 "        dotview graph.dot svg      # → SVG"
    return 1
  fi

  if [[ "$PLATFORM" == macos ]]; then
    [[ "$format" == [a-zA-Z0-9]## ]] || return 1
    preview_dir=$(/usr/bin/mktemp -d "${TMPDIR:-/tmp}/dragon-dotview.XXXXXXXX") || return
    tmpout="$preview_dir/${base}.${format}"
  fi

  dot -T"$format" "$input" -o "$tmpout" || return 1

  if [[ "$PLATFORM" == macos ]]; then
    /usr/bin/open "$tmpout" || return
  else
    xdg-open "$tmpout"
  fi

  # Optional: echo the temp path for scripting/debug
  print "Rendered → $tmpout"
}
