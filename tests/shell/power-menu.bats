#!/usr/bin/env bats

setup() {
  ORIGINAL_PATH="$PATH"
  REPO_ROOT="$(cd "$BATS_TEST_DIRNAME/../.." && pwd)"
  export HOME="$BATS_TEST_TMPDIR/home"
  export XDG_CONFIG_HOME="$HOME/custom config"
  export XDG_RUNTIME_DIR="$BATS_TEST_TMPDIR/runtime"
  export WAYLAND_DISPLAY=fixture-wayland
  export MENU_CSS="$BATS_TEST_TMPDIR/menu.css"
  export PATH="$BATS_TEST_TMPDIR/bin"
  unset DRAGON_TUI_ONLY HYPRLAND_INSTANCE_SIGNATURE DRAGON_POWER_MENU_COMPOSITOR
  /bin/mkdir -p "$PATH" "$HOME"
  /bin/mkdir -p "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME/wlogout"
  printf '[]\n' >"$XDG_CONFIG_HOME/wlogout/layout"
  printf '/* static style */\n' >"$XDG_CONFIG_HOME/wlogout/style.css"
  /bin/ln -s /usr/bin/dirname "$PATH/dirname"
  /bin/ln -s /usr/bin/readlink "$PATH/readlink"
  /bin/cat >"$PATH/gum" <<'EOF'
#!/bin/bash
while read -r line; do :; done
echo Cancel
EOF
  /bin/chmod +x "$PATH/gum"
}

teardown() {
  export PATH="$ORIGINAL_PATH"
}

mock_menu() {
  /bin/cat >"$PATH/$1" <<'EOF'
#!/bin/bash
printf '%s\n' "${0##*/}" "$@"
[[ "$1" != --layout ]] || /bin/cat "$4" >"$MENU_CSS"
exit "${MENU_EXIT:-0}"
EOF
  /bin/chmod +x "$PATH/$1"
}

@test "selects native wlogout even when wleave exists with explicit managed layout and stylesheet" {
  mock_menu wleave
  mock_menu wlogout
  run /usr/bin/python3 "$REPO_ROOT/scripts/theme-manager/power-menu"
  [ "$status" -eq 0 ]
  [ "${lines[0]}" = wlogout ]
  [ "${lines[1]}" = --layout ]
  [ "${lines[2]}" = "$XDG_CONFIG_HOME/wlogout/layout" ]
  [ "${lines[3]}" = -C ]
  [[ "${lines[4]}" == "$XDG_RUNTIME_DIR"/dragon-power-*.css ]]
  /bin/grep -q 'wlogout/style.css' "$MENU_CSS"
  [ "${lines[5]}" = --buttons-per-row ]
  [ "${lines[6]}" = 3 ]
}

@test "native wlogout failure propagates without launching another menu" {
  mock_menu wlogout
  export MENU_EXIT=23
  run /usr/bin/python3 "$REPO_ROOT/scripts/theme-manager/power-menu"
  [ "$status" -eq 1 ]
  [ "${lines[0]}" = wlogout ]
  [[ "$output" == *'returned non-zero exit status 23'* ]]
}

@test "TUI-only mode bypasses both graphical menus" {
  mock_menu wleave
  mock_menu wlogout
  export DRAGON_TUI_ONLY=1
  run /usr/bin/python3 "$REPO_ROOT/scripts/theme-manager/power-menu"
  [ "$status" -eq 0 ]
  [ -z "$output" ]
}

@test "missing selected native UI refuses rather than silently using TUI" {
  run /usr/bin/python3 "$REPO_ROOT/scripts/theme-manager/power-menu"
  [ "$status" -eq 1 ]
  [[ "$output" == *'selected native UI wlogout is missing'* ]]
}

@test "a wleave incumbent is not a fallback for missing selected native UI" {
  mock_menu wleave
  run /usr/bin/python3 "$REPO_ROOT/scripts/theme-manager/power-menu"
  [ "$status" -eq 1 ]
  [[ "$output" == *'selected native UI wlogout is missing'* ]]
}

@test "power actions dispatch session-safe commands and gate hibernation" {
  mock_menu systemctl
  /bin/cat >"$PATH/busctl" <<'EOF'
#!/bin/bash
printf '%s\n' "${HIBERNATE_SUPPORT:-s \"no\"}"
EOF
  /bin/chmod +x "$PATH/busctl"
  for action in suspend reboot shutdown; do
    run /usr/bin/python3 "$REPO_ROOT/scripts/theme-manager/power-menu" --action "$action"
    [ "$status" -eq 0 ]
    [ "${lines[0]}" = systemctl ]
    if [[ "$action" = shutdown ]]; then
      [ "${lines[1]}" = poweroff ]
    else
      [ "${lines[1]}" = "$action" ]
    fi
  done
  run /usr/bin/python3 "$REPO_ROOT/scripts/theme-manager/power-menu" --action logout
  [ "$status" -eq 1 ]
  [[ "$output" == *'verified Hyprland session'* ]]
  run /usr/bin/python3 "$REPO_ROOT/scripts/theme-manager/power-menu" --action hibernate
  [ "$status" -eq 1 ]
  [[ "$output" == *'Hibernate unavailable'* ]]
  export HIBERNATE_SUPPORT='s "yes"'
  run /usr/bin/python3 "$REPO_ROOT/scripts/theme-manager/power-menu" --action hibernate
  [ "$status" -eq 0 ]
  [ "${lines[0]}" = systemctl ]
  [ "${lines[1]}" = hibernate ]
}

@test "lock uses personal config without rewriting it and refuses missing or nonregular config" {
  mock_menu hyprlock
  /bin/mkdir -p "$XDG_CONFIG_HOME/hypr"
  printf 'personal config\n' > "$HOME/personal-lock"
  /bin/ln -s "$HOME/personal-lock" "$XDG_CONFIG_HOME/hypr/hyprlock.conf"
  run /usr/bin/python3 "$REPO_ROOT/scripts/theme-manager/power-menu" --action lock
  [ "$status" -eq 0 ]
  [ "${lines[0]}" = hyprlock ]
  [ "${lines[1]}" = -c ]
  [ "${lines[2]}" = "$XDG_CONFIG_HOME/hypr/hyprlock.conf" ]
  [ "$(/bin/cat "$HOME/personal-lock")" = 'personal config' ]
  [ -L "$XDG_CONFIG_HOME/hypr/hyprlock.conf" ]

  /bin/rm "$XDG_CONFIG_HOME/hypr/hyprlock.conf"
  run /usr/bin/python3 "$REPO_ROOT/scripts/theme-manager/power-menu" --action lock
  [ "$status" -eq 1 ]
  [[ "$output" == *'missing or unreadable required configuration'* ]]
  [ ! -e "$XDG_CONFIG_HOME/hypr/hyprlock.conf" ]
  /usr/bin/mkfifo "$XDG_CONFIG_HOME/hypr/hyprlock.conf"
  run /usr/bin/timeout 5 /usr/bin/python3 "$REPO_ROOT/scripts/theme-manager/power-menu" --action lock
  [ "$status" -eq 1 ]
  [ -p "$XDG_CONFIG_HOME/hypr/hyprlock.conf" ]
  [ "$(/bin/cat "$HOME/personal-lock")" = 'personal config' ]
}

@test "lock refuses absent required theme input without modifying redirected personal config" {
  mock_menu hyprlock
  /bin/mkdir -p "$HOME/personal-hypr"
  /bin/ln -s "$HOME/personal-hypr" "$XDG_CONFIG_HOME/hypr"
  printf 'source = ~/.config/current/theme/hyprlock.conf\n' >"$HOME/personal-hypr/hyprlock.conf"
  run /usr/bin/python3 "$REPO_ROOT/scripts/theme-manager/power-menu" --action lock
  [ "$status" -eq 1 ]
  [[ "$output" == *'missing or unreadable required configuration'* ]]
  [ -L "$XDG_CONFIG_HOME/hypr" ]
  [ "$(/bin/cat "$HOME/personal-hypr/hyprlock.conf")" = 'source = ~/.config/current/theme/hyprlock.conf' ]
}

@test "shared manifests provision wlogout only and retain session-safe actions" {
  run /usr/bin/python3 - "$REPO_ROOT" <<'PY'
import json
import sys
import tomllib
from pathlib import Path

root = Path(sys.argv[1])
buttons = [json.loads(line) for line in (root / "packages/wlogout/.config/wlogout/layout").read_text().splitlines()]
assert {b["label"]: b["action"] for b in buttons} == {
    name: '"$HOME/.local/bin/power-menu" --action ' + name
    for name in ("lock", "hibernate", "logout", "shutdown", "suspend", "reboot")
}
assert len({b["keybind"] for b in buttons}) == len(buttons) == 6
assert all(b["text"] for b in buttons)
manifest = (root / "infra/chezmoi/manifests/session-core.manifest").read_text()
for name in ("layout", "style.css", "icons"):
    assert f"required|packages/wlogout/.config/wlogout/{name}|dot_config/wlogout/{name}" in manifest.splitlines()
shell_manifest = (root / "infra/chezmoi/manifests/session-shell.manifest").read_text()
assert [entry for entry in shell_manifest.splitlines() if "wleave" in entry] == ["exclude||dot_config/wleave"]
deps = tomllib.loads((root / "scripts/install/deps.manifest.toml").read_text())
assert "wlogout" in deps["platforms"]["arch"]["script"]["hyprland_session"]["packages"]
assert "wlogout" in deps["platforms"]["debian"]["apt"]["hyprland_session"]["packages"]
assert "wlogout" in deps["platforms"]["arch"]["pacman"]["hyprland_base"]["packages"]
assert "wleave-git" not in deps["platforms"]["arch"]["paru"]["hyprland_aur"]["packages"]
keybinds = (root / "packages/hyprland/.config/hypr/lua/bindings.lua").read_text()
lines = [line.strip() for line in keybinds.splitlines()]
power = lines.index('hl.bind("CTRL + ALT + DELETE", d.exec_cmd(\'"$HOME/.local/bin/power-menu"\'), { description = "Power menu" })')
assert lines[power - 1] == "if not dragon_vm_candidate then" and lines[power + 1] == "end"
assert 'hl.bind("SUPER + CTRL + ALT + M", d.exit(), { description = "Exit session" })' in keybinds.splitlines()
PY
  [ "$status" -eq 0 ]
}

@test "hyprlock setup preserves personal paths and snapshots selected palette" {
  export PATH="$ORIGINAL_PATH"
  /bin/mkdir -p "$XDG_CONFIG_HOME/hypr" "$XDG_CONFIG_HOME/current/theme"
  printf 'personal config\n' > "$HOME/personal-lock"
  /bin/ln -s "$HOME/personal-lock" "$XDG_CONFIG_HOME/hypr/hyprlock.conf"
  run /bin/bash "$REPO_ROOT/scripts/theme-manager/hyprlock-setup"
  [ "$status" -eq 0 ]
  [ "$(/bin/cat "$HOME/personal-lock")" = 'personal config' ]
  [ -L "$XDG_CONFIG_HOME/hypr/hyprlock.conf" ]

  /bin/rm "$XDG_CONFIG_HOME/hypr/hyprlock.conf"
  printf '$foreground = rgba(112233ff) # rgba(999999ff)\n$accent = rgba(abcdef88) # rgba(000000ff)\n' > "$XDG_CONFIG_HOME/current/theme/hyprland-palette.conf"
  run /bin/bash "$REPO_ROOT/scripts/theme-manager/hyprlock-setup"
  [ "$status" -eq 0 ]
  /bin/grep -q 'color = rgba(112233ff)' "$XDG_CONFIG_HOME/hypr/hyprlock.conf"
  /bin/grep -q 'check_color = rgba(abcdef88)' "$XDG_CONFIG_HOME/hypr/hyprlock.conf"

  /bin/rm "$XDG_CONFIG_HOME/hypr/hyprlock.conf"
  /usr/bin/mkfifo "$XDG_CONFIG_HOME/hypr/hyprlock.conf"
  run /usr/bin/timeout 5 /bin/bash "$REPO_ROOT/scripts/theme-manager/hyprlock-setup"
  [ "$status" -eq 1 ]
  [ -p "$XDG_CONFIG_HOME/hypr/hyprlock.conf" ]
}

@test "hyprlock setup reports a replaced config directory without touching its new contents" {
  export PATH="$BATS_TEST_TMPDIR/bin:$ORIGINAL_PATH"
  /bin/mkdir -p "$XDG_CONFIG_HOME/hypr"
  /bin/cat > "$BATS_TEST_TMPDIR/bin/ln" <<'EOF'
#!/bin/bash
/bin/mv "$XDG_CONFIG_HOME/hypr" "$XDG_CONFIG_HOME/hypr-moved"
/bin/mkdir "$XDG_CONFIG_HOME/hypr"
printf 'personal replacement\n' > "$XDG_CONFIG_HOME/hypr/hyprlock.conf"
exec /usr/bin/ln "$@"
EOF
  /bin/chmod +x "$BATS_TEST_TMPDIR/bin/ln"
  run /bin/bash "$REPO_ROOT/scripts/theme-manager/hyprlock-setup"
  [ "$status" -eq 1 ]
  [[ "$output" == *'config directory changed'* ]]
  [ "$(/bin/cat "$XDG_CONFIG_HOME/hypr/hyprlock.conf")" = 'personal replacement' ]
  [ -f "$XDG_CONFIG_HOME/hypr-moved/hyprlock.conf" ]
}
