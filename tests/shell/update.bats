#!/usr/bin/env bats

setup() {
  ROOT="$(cd "${BATS_TEST_DIRNAME}/../.." && pwd)"
  TEST_ROOT="$(mktemp -d)"
  export HOME="$TEST_ROOT/home" COMMAND_LOG="$TEST_ROOT/calls" INVENTORY_LOG="$TEST_ROOT/inventory"
  export DOTFILES_CHEZMOI_SYNC="$TEST_ROOT/bin/chezmoi-sync"
  export PATH="$TEST_ROOT/bin:$PATH"
  mkdir -p "$TEST_ROOT/bin" "$HOME"
  cat >"$TEST_ROOT/bin/ansible-inventory" <<'EOF'
#!/usr/bin/env python3
import json, os
with open(os.environ['INVENTORY_LOG'], 'a') as log:
    log.write('inventory\n')
profile = os.environ.get('PROFILE', 'local-profile')
remote = profile == 'remote-host'
container = profile == 'container'
home = '/remote/home/testuser' if remote else os.environ['HOME']
source = home + '/.local/share/chezmoi'
print(json.dumps(dict(
    host_desktop_stack='none',
    target_profile=profile, target_connection='ssh' if remote else 'local',
    target_home=home, target_source=source,
    platform_connection_mode='remote-ssh' if remote else 'local',
    platform_local_connection_policy='forbidden' if remote else 'required',
    platform_remote_connection_policy='required' if remote else 'forbidden',
    platform_container_policy='required' if container else 'forbidden',
    platform_container_identity='declared-local-container' if container else 'not-applicable',
    platform_controller_home_policy='forbidden', platform_unsupported_combination_policy='reject',
    platform_generic_family_fallback='forbidden',
    managed_users=[dict(name='testuser', home=home, chezmoi_source=source)])))
EOF
  cat >"$TEST_ROOT/bin/yq" <<'EOF'
#!/usr/bin/env bash
[[ "${1:-}" == --version ]] || exit 99
printf 'yq (https://github.com/mikefarah/yq/) version v4.44.3\n'
EOF
  cat >"$TEST_ROOT/bin/ansible-playbook" <<'EOF'
#!/usr/bin/env bash
printf 'playbook %s\n' "$*" >>"$COMMAND_LOG"
for arg in "$@"; do
  [[ "$arg" != */sync.json ]] || cp "$arg" "$COMMAND_LOG.payload"
done
exit "${PACKAGE_STATUS:-0}"
EOF
  for cmd in ansible chezmoi sudo apt-get pacman paru git; do
    cat >"$TEST_ROOT/bin/$cmd" <<'EOF'
#!/usr/bin/env bash
printf '%s %s\n' "${0##*/}" "$*" >>"$COMMAND_LOG"
case "${0##*/}" in sudo|apt-get|pacman|paru|git) exit 99;; esac
EOF
  done
  export SYNC_GENERATION='v1:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef'
  cat >"$DOTFILES_CHEZMOI_SYNC" <<'EOF'
#!/usr/bin/env bash
printf 'chezmoi-sync %s\n' "$*" >>"$COMMAND_LOG"
[[ $# == 5 && $1 == --host && $3 == --source-dir &&
   $4 == "$HOME/.local/share/chezmoi" && $5 == --print-apply-generation ]] || exit 96
printf 'sync progress\n' >&2
if [[ "${SYNC_OUTPUT:-}" != absent ]]; then
  printf '%s\n' "$SYNC_GENERATION"
fi
exit "${SYNC_STATUS:-0}"
EOF
  cat >"$TEST_ROOT/bin/systemd-detect-virt" <<'EOF'
#!/usr/bin/env bash
exit "${CONTAINER_STATUS:-0}"
EOF
  cat >"$TEST_ROOT/bin/python3" <<'EOF'
#!/usr/bin/env bash
if [[ "${1:-}" == -B && "${2:-}" == */infra/chezmoi/lib/guarded_apply.py ]]; then
  guard=$2
  shift 2
  home= source= user= stack= preflight=false generation= generation_seen=false
  while (($#)); do
    case "$1" in
      --home) home=$2; shift 2 ;;
      --source) source=$2; shift 2 ;;
      --user) user=$2; shift 2 ;;
      --desktop-stack) stack=$2; shift 2 ;;
      --source-generation) generation_seen=true; generation=$2; shift 2 ;;
      --preflight-only) preflight=true; shift ;;
      --zoom-external) shift ;;
      *) exit 97 ;;
    esac
  done
  [[ "$user" == testuser && "$stack" == none &&
     "$home" == "$HOME" && "$source" == "$HOME/.local/share/chezmoi" ]] || exit 98
  if "$preflight"; then
    ! "$generation_seen" || exit 97
    printf 'guard-preflight\n' >>"$COMMAND_LOG"
    exit "${GUARD_PREFLIGHT_STATUS:-0}"
  fi
  "$generation_seen" || exit 97
  printf 'guard-apply <%s>\n' "$generation" >>"$COMMAND_LOG"
  if [[ "${SYNC_OUTPUT:-}" == absent && -z "$generation" ]]; then
    exec /usr/bin/python3 -B "$guard" --user "$user" --home "$home" --source "$source" \
      --desktop-stack "$stack" --source-generation "$generation"
  fi
  [[ "$generation" == "$SYNC_GENERATION" ]] || exit 97
  exec chezmoi --config /dev/null --config-format toml \
    --persistent-state "$home/.config/chezmoi/chezmoistate.boltdb" \
    --source "$source" --destination "$home" apply
fi
exec /usr/bin/python3 "$@"
EOF
  chmod +x "$TEST_ROOT/bin/"*
}

teardown() {
  rm -rf "$TEST_ROOT"
}

update() {
  run "$ROOT/install" --update --host "${HOST_NAME:-fixture}" --user testuser "$@"
}

@test "update dispatches all three profiles to upgrades then declared user convergence" {
  for profile in local-profile remote-host container; do
    export PROFILE="$profile"
    HOST_NAME=fixture
    [[ "$profile" != container ]] || HOST_NAME=container-fixture
    : >"$COMMAND_LOG"
    update
    [ "$status" -eq 0 ]
    calls="$(<"$COMMAND_LOG")"
    [[ "$calls" == *"playbook "*"/playbooks/update.yml"* ]]
    [[ "$calls" == *"dotfiles_target_profile=$profile"* ]]
    [[ "$calls" != *foundation.yml* && "$calls" != *site.yml* ]]
    if [[ "$profile" == remote-host ]]; then
      [[ "$calls" == *"--connection ssh"* && "$calls" == *"--become-user root"* ]]
      [[ "$calls" == *"/remote/home/testuser/.local/share/chezmoi"* ]]
      [[ "$calls" == *"sync.json"* ]]
      [[ "$(<"$COMMAND_LOG.payload")" == *"chezmoi-sync"* ]]
    else
      [[ "$calls" == *"chezmoi-sync --host $HOST_NAME --source-dir $HOME/.local/share/chezmoi --print-apply-generation"* ]]
      [[ "$calls" == *"--connection local"* ]]
      [[ "$calls" == *"guard-preflight"*"chezmoi-sync "*"guard-apply <$SYNC_GENERATION>"* ]]
      [[ "$calls" == *"chezmoi --config /dev/null --config-format toml --persistent-state $HOME/.config/chezmoi/chezmoistate.boltdb --source $HOME/.local/share/chezmoi --destination $HOME apply"* ]]
    fi
  done
}

@test "update dry-run reports scoped plans without execution or source promotion" {
  for profile in local-profile remote-host container; do
    export PROFILE="$profile"
    HOST_NAME=fixture
    [[ "$profile" != container ]] || HOST_NAME=container-fixture
    for scope in all system user; do
      args=(--dry-run)
      [[ "$scope" != system ]] || args+=(--system-only)
      [[ "$scope" != user ]] || args+=(--user-only)
      update "${args[@]}"
      [ "$status" -eq 0 ]
      [[ "$output" == *"Update plan"* ]]
      if [[ "$scope" != user ]]; then [[ "$output" == *"update.yml"* ]]; fi
      if [[ "$scope" != system ]]; then [[ "$output" == *"chezmoi"* ]]; fi
      [ ! -s "$COMMAND_LOG" ]
      [ ! -e "$HOME/.local/share/chezmoi" ]
    done
  done
}

@test "package failure stops update before user convergence" {
  export PACKAGE_STATUS=42
  for profile in local-profile remote-host container; do
    export PROFILE="$profile"
    HOST_NAME=fixture
    [[ "$profile" != container ]] || HOST_NAME=container-fixture
    : >"$COMMAND_LOG"
    update
    [ "$status" -eq 42 ]
    [[ "$(<"$COMMAND_LOG")" == *update.yml* ]]
    [[ "$(<"$COMMAND_LOG")" != *chezmoi-sync* ]]
    [[ "$(<"$COMMAND_LOG")" != *$'\nansible '* ]]
  done
}

@test "normal install invokes site once then user convergence (site imports foundation)" {
  run "$ROOT/install" --host fixture --user testuser
  [ "$status" -eq 0 ]
  calls="$(<"$COMMAND_LOG")"
  [[ "$calls" == "playbook "*site.yml*"guard-preflight"*"chezmoi-sync "*"guard-apply"*"chezmoi "* ]]
  [[ "$calls" != *foundation.yml* ]]
  [[ "$calls" != *update.yml* ]]
}

@test "update scopes exclude the other owner and user-only needs no package sudo" {
  update --system-only
  [ "$status" -eq 0 ]
  [[ "$(<"$COMMAND_LOG")" != *chezmoi-sync* ]]
  : >"$COMMAND_LOG"
  update --user-only
  [ "$status" -eq 0 ]
  [[ "$(<"$COMMAND_LOG")" == "guard-preflight"*"chezmoi-sync "*"guard-apply"*"chezmoi "* ]]
  [[ "$(<"$COMMAND_LOG")" != *playbook* && "$(<"$COMMAND_LOG")" != *sudo* ]]
}

@test "guard preflight failure stops source convergence and apply" {
  export GUARD_PREFLIGHT_STATUS=41
  update --user-only
  [ "$status" -eq 41 ]
  [[ "$(<"$COMMAND_LOG")" == guard-preflight ]]
}

@test "a failed sync does not hand off even if it printed a generation" {
  export SYNC_STATUS=43
  update --user-only
  [ "$status" -eq 43 ]
  [ "$(<"$COMMAND_LOG")" = "$(printf 'guard-preflight\nchezmoi-sync --host fixture --source-dir %s --print-apply-generation' "$HOME/.local/share/chezmoi")" ]
  [ ! -e "$HOME/.local/share/chezmoi" ]
}

@test "the real guard rejects empty sync stdout before apply" {
  export SYNC_OUTPUT=absent
  update --user-only
  [ "$status" -eq 2 ]
  [[ "$output" == *'requires an exact --source-generation'* ]]
  [ "$(<"$COMMAND_LOG")" = "$(printf 'guard-preflight\nchezmoi-sync --host fixture --source-dir %s --print-apply-generation\nguard-apply <>' "$HOME/.local/share/chezmoi")" ]
  [ ! -e "$HOME/.local/share/chezmoi" ]
}

@test "real guard refuses a non-existent selected account without applying" {
  run /usr/bin/python3 -B "$ROOT/infra/chezmoi/lib/guarded_apply.py" \
    --user dragonarchy-nonexistent-fixture --home "$HOME" \
    --source "$HOME/.local/share/chezmoi" --desktop-stack none --preflight-only
  [ "$status" -ne 0 ]
  [[ "$output" == *'User apply failed or was blocked'* ]]
  [ ! -s "$COMMAND_LOG" ]
}

@test "invalid scopes and nonliteral hosts fail before inventory or execution" {
  update --system-only --user-only
  [ "$status" -ne 0 ]
  [[ "$output" == *"mutually exclusive"* ]]
  [ ! -e "$INVENTORY_LOG" ]
  for host in 'all:*' 'fixture,other' '@hosts' 'fixture[0]' 'fixture other' '../fixture'; do
    HOST_NAME="$host" update
    [ "$status" -ne 0 ]
    [[ "$output" == *"literal"* ]]
    [ ! -e "$INVENTORY_LOG" ]
  done
  [ ! -s "$COMMAND_LOG" ]
}

@test "tuple mismatches fail after inventory but before any execution" {
  for args in '--connection ssh' '--target remote-host' '--home /wrong' '--source-dir /wrong' '--user unknown'; do
    read -r -a options <<<"$args"
    update "${options[@]}"
    [ "$status" -ne 0 ]
    [[ "$output" != *"Unknown option"* ]]
    [ -s "$INVENTORY_LOG" ]
    [ ! -s "$COMMAND_LOG" ]
  done
}

@test "container update outside a container fails closed including user-only and dry-run" {
  export PROFILE=container CONTAINER_STATUS=1
  HOST_NAME=container-fixture
  for scope in --system-only --user-only --dry-run; do
    update "$scope"
    [ "$status" -ne 0 ]
    [[ "$output" == *"requires execution inside a detected container"* ]]
    [ ! -s "$COMMAND_LOG" ]
  done
}

@test "update wrapper enforces the site tuple and extra-vars restrictions" {
  tuple="dotfiles_target_profile=local-profile dotfiles_target_user=testuser dotfiles_target_home=$HOME dotfiles_target_source=$HOME/.local/share/chezmoi dotfiles_target_connection=local"
  wrapper="$ROOT/infra/ansible/run-playbook.sh"
  run "$wrapper" playbooks/update.yml --limit fixture --extra-vars "$tuple"
  [ "$status" -eq 0 ]
  for extra in 'ansible_connection=ssh' 'other=value' '@vars.yml' '{"x":1}'; do
    : >"$COMMAND_LOG"
    run "$wrapper" playbooks/update.yml --limit fixture --extra-vars "$tuple" -e "$extra"
    [ "$status" -ne 0 ]
    [ ! -s "$COMMAND_LOG" ]
  done
  run "$wrapper" playbooks/update.yml --limit fixture
  [ "$status" -ne 0 ]
  run "$wrapper" playbooks/update.yml --limit fixture --extra-vars "${tuple/testuser/unknown}"
  [ "$status" -ne 0 ]
  run "$wrapper" playbooks/update.yml --extra-vars "$tuple"
  [ "$status" -ne 0 ]
  run "$wrapper" playbooks/update.yml --limit fixture --connection ssh --extra-vars "$tuple"
  [ "$status" -ne 0 ]
  run "$wrapper" playbooks/update.yml --limit 'fixture:*' --extra-vars "$tuple"
  [ "$status" -ne 0 ]
  [ ! -s "$COMMAND_LOG" ]
}

@test "upgrade structure preserves target identity package selection and safety gates (not live proof)" {
  run python3 - "$ROOT" <<'PY'
import pathlib, sys, yaml
root = pathlib.Path(sys.argv[1]) / 'infra/ansible'
play, = yaml.safe_load((root / 'playbooks/update.yml').read_text())
assert play['gather_facts'] and play['any_errors_fatal']
assert 'roles' not in play and 'import_playbook' not in play
assert play['pre_tasks'][0]['ansible.builtin.import_role'] == {'name': 'common', 'tasks_from': 'contract'}
assert all('ansible.builtin.assert' in t for t in yaml.safe_load(
    (root / 'roles/common/tasks/contract.yml').read_text()))
tasks = yaml.safe_load((root / 'roles/packages/tasks/upgrade.yml').read_text())
text = (root / 'roles/packages/tasks/upgrade.yml').read_text()
assert 'host_platform_family' in text and 'ansible_os_family' in text
assert 'ansible_virtualization_type' in text
debian = next(t for t in tasks if t.get('when') == "host_platform_family == 'debian'" and 'block' in t)
assert debian['become'] and debian['become_user'] == 'root'
debian_commands = [t.get('ansible.builtin.command', {}).get('argv') for t in debian['block']]
assert ['apt-get', 'update'] in debian_commands
assert ['apt-get', 'upgrade', '-y', '--no-remove'] in debian_commands
assert any('git-libsecret-apt-upgrade.py' in str(t.get('ansible.builtin.script')) for t in debian['block'])
arch_import = next(t for t in tasks if t.get('ansible.builtin.import_tasks') == 'arch-upgrade.yml')
assert arch_import['when'] == "host_platform_family == 'arch'"
native = yaml.safe_load((root / 'roles/packages/tasks/arch-native.yml').read_text())
native_import = next(i for i, t in enumerate(native) if t.get('ansible.builtin.import_tasks') == 'arch-upgrade.yml')
native_install = next(i for i, t in enumerate(native) if 'community.general.pacman' in t)
assert native_import < native_install
assert not any('ansible.builtin.command' in t or 'community.general.pacman' in t for t in native[:native_import])
shared = yaml.safe_load((root / 'roles/packages/tasks/arch-upgrade.yml').read_text())
assert shared[0]['ansible.builtin.import_tasks'] == 'arch-upgrade-admission.yml'
arch = shared[1]
assert arch['become'] and arch['become_user'] == '{{ dotfiles_target_user }}'
assert arch['environment']['HOME'] == '{{ dotfiles_target_home }}'
admission, = yaml.safe_load((root / 'roles/packages/tasks/arch-upgrade-admission.yml').read_text())
assert admission['become'] and admission['become_user'] == '{{ dotfiles_target_user }}'
assert admission['environment']['HOME'] == '{{ dotfiles_target_home }}'
assert admission['when'] == "host_platform_family == 'arch'"
admission_block = admission['block']
admission_commands = [t.get('ansible.builtin.command', {}).get('argv') for t in admission_block]
sudo = admission_commands.index(['sudo', '-n', 'true'])
foreign = admission_commands.index(['pacman', '-Qmq'])
assert admission_block[sudo]['when'] == 'upgrade_paru.rc == 0'
assert admission_block[foreign]['when'] == 'upgrade_paru.rc == 1'
assert admission_block[foreign]['check_mode'] is False and admission_block[foreign]['changed_when'] is False
assert admission_block[foreign]['failed_when'] == 'upgrade_foreign.rc not in [0, 1] or upgrade_foreign.stderr | length > 0'
guard = next(t for t in admission_block[foreign + 1:] if 'ansible.builtin.assert' in t)
assert guard['when'] == 'upgrade_paru.rc == 1'
assert guard['ansible.builtin.assert']['that'] == ['upgrade_foreign.stdout | length == 0']
assert any('upgrade_uid.stdout' in str(t.get('ansible.builtin.assert')) for t in admission_block[:sudo])
tranche = yaml.safe_load((root / 'playbooks/hot-path-tranche-1.yml').read_text())[1]
assert tranche['roles'][0]['role'] == 'base'
assert any(t.get('ansible.builtin.import_role') == {
    'name': 'packages', 'tasks_from': 'arch-upgrade-admission'
} and t.get('when') == "host_platform_family == 'arch'" for t in tranche['pre_tasks'])
block = arch['block']
commands = [t.get('ansible.builtin.command', {}).get('argv') for t in block]
paru = commands.index(['{{ upgrade_paru.stdout }}', '-Syu', '--noconfirm'])
pacman = commands.index(['pacman', '-Syu', '--noconfirm'])
assert block[paru]['when'] == 'upgrade_paru.rc == 0'
assert block[pacman]['when'] == 'upgrade_paru.rc == 1'
assert block[pacman]['become_user'] == 'root'
for t in [block[paru], block[pacman]]:
    assert not t.get('check_mode') is False
assert not any(word in text for word in ['autoremove', 'reboot', 'dist-upgrade', 'with-new-pkgs'])
PY
  [ "$status" -eq 0 ]
}
