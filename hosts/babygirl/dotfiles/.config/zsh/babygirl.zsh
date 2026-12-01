# Apple Silicon Zsh: Apple startup, Zsh built-ins and the selected local tools.
[[ -o interactive ]] || return 0
unsetopt nounset
source "$HOME/.config/zsh/profile.zsh"
ZSH_TTY_UI=false
[[ -t 0 && -t 1 ]] && ZSH_TTY_UI=true
source "$HOME/.config/zsh/init.zsh"
[[ "$ZSH_TTY_UI" == true ]] || return 0

for dragon_module in app-launchers file-utils git-utils misc-utils rm-bg; do
    source "$HOME/.config/zsh/functions/$dragon_module.zsh"
done
unset dragon_module
source "$HOME/.config/zsh/fzf.zsh"
source "$HOME/.config/zsh/aliases.zsh"

# Limit the CoW workflow to a normal clone and fresh sibling on the Data volume.
# Twig can still delegate after admission; its trace, not just status, is required.
twignew() {
    emulate -L zsh
    setopt pipefail
    if (( $# != 2 )) || [[ ! "$2" =~ '^[A-Za-z0-9][A-Za-z0-9._-]*$' ]]; then
        print -u2 'Usage: twignew <new-branch> <sibling-name>'
        return 2
    fi
    local root="$PWD" parent="${PWD:h}" destination="${PWD:h}/$2"
    local directory data_device key revision trace result=0
    for key in GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR \
            GIT_ATTR_SOURCE GIT_REPLACE_REF_BASE GIT_CONFIG_COUNT GIT_CONFIG_PARAMETERS GIT_EXEC_PATH; do
        if (( ${+parameters[$key]} )); then
            print -u2 "twignew: unset $key before using the managed worktree layout."
            return 1
        fi
    done
    if [[ "$root" != "${root:A}" || "$root" != "$HOME"/Developer/*/main ||
          "${parent:h}" != "$HOME/Developer" || -e "$destination" || -L "$destination" ]]; then
        print -u2 'twignew: use a main checkout and a fresh sibling under ~/Developer/<project>.'
        return 1
    fi
    data_device=$(/usr/bin/stat -f '%d' /System/Volumes/Data) || return
    if [[ $(/usr/sbin/diskutil info -plist /System/Volumes/Data |
            /usr/bin/plutil -extract FilesystemType raw -o - -) != apfs ]]; then
        print -u2 'twignew: cannot prove the local APFS Data volume.'
        return 1
    fi
    for directory in "$parent" "$root" "$root/.git"; do
        if [[ ! -d "$directory" || -L "$directory" || ! -O "$directory" ||
              $(/usr/bin/stat -f '%d' "$directory") != "$data_device" ]]; then
            print -u2 'twignew: checkout, Git metadata and destination parent must share the APFS Data volume.'
            return 1
        fi
    done
    if [[ $(/usr/bin/git rev-parse --show-toplevel) != "$root" ||
          $(/usr/bin/git rev-parse --path-format=absolute --git-common-dir) != "$root/.git" ]]; then
        print -u2 'twignew: use the main checkout with its own .git directory.'
        return 1
    fi
    revision=$(/usr/bin/git rev-parse --verify 'HEAD^{commit}') || return
    /usr/bin/git check-ref-format "refs/heads/$1" || return
    if [[ ! -x "$HOME/.local/bin/git-twig" || -L "$HOME/.local/bin/git-twig" ]]; then
        print -u2 'twignew: the pinned Dragonarchy git-twig is required.'
        return 1
    fi
    trace=$(TWIG_TRACE=1 PATH=/usr/bin:/bin "$HOME/.local/bin/git-twig" new -b "$1" "$destination" "$revision" 2>&1) || result=$?
    print -u2 -r -- "$trace"
    (( result == 0 )) || return "$result"
    if [[ $'\n'"$trace"$'\n' != *$'\ngit-twig: APFS CoW: verified tracked files\n'* ||
          $'\n'"$trace" == *$'\ngit-twig: stock Git:'* ]]; then
        print -u2 'twignew: native CoW was not confirmed; inspect the retained worktree before retrying.'
        return 1
    fi
}
