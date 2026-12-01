#!/usr/bin/env zsh
#
# file-utils.zsh - Enhanced file utilities for ZSH
#
# This file contains a collection of functions for file operations and utilities.
#

# Smart move that creates directories and moves files
smv() {
    if [[ $# -ne 2 ]]; then
        print -u2 -- "[ERROR] Usage: smv <source> <destination>"
        return 1
    fi
    
    local dest_dir="$(dirname "$2")"
    
    if [[ ! -d "$dest_dir" ]]; then
        print -- "[INFO] Creating directory: $dest_dir"
        mkdir -p "$dest_dir"
    fi
    
    mv "$1" "$2"
}

# Smart copy that creates directories and copies files  
smartcp() {
    if [[ $# -ne 2 ]]; then
        print -u2 -- "[ERROR] Usage: scp <source> <destination>"
        return 1
    fi
    
    local dest_dir="$(dirname "$2")"
    
    if [[ ! -d "$dest_dir" ]]; then
        print -- "[INFO] Creating directory: $dest_dir"
        mkdir -p "$dest_dir"
    fi
    
    cp -r "$1" "$2"
}

# Find and replace in files
findreplace() {
    if [[ $# -ne 2 ]]; then
        print -u2 -- "[ERROR] Usage: findreplace <search_pattern> <replace_pattern>"
        echo "This will replace all occurrences in current directory recursively"
        return 1
    fi
    
    print -- "[INFO] Replacing '$1' with '$2' in all files recursively..."
    if [[ "$PLATFORM" == macos ]]; then
        /usr/bin/find . -type f -not -path './.git/*' -exec /usr/bin/sed -i '' "s/$1/$2/g" {} + || return
    else
        find . -type f -not -path './.git/*' -exec sed -i "s/$1/$2/g" {} +
    fi
    print -- "[SUCCESS] Replacement complete."
}

# Create directory and cd into it
mkcd() {
    if [[ $# -ne 1 ]]; then
        print -u2 -- "[ERROR] Usage: mkcd <directory_name>"
        return 1
    fi
    
    mkdir -p "$1" && cd "$1"
}

# Extract archives based on extension
extract() {
    if [[ $# -ne 1 ]]; then
        print -u2 -- "[ERROR] Usage: extract <archive_file>"
        return 1
    fi
    
    if [[ ! -f "$1" ]]; then
        print -u2 -- "[ERROR] Error: '$1' is not a valid file"
        return 1
    fi
    
    case "$1" in
        *.tar.bz2)   tar xvjf "$1"    ;;
        *.tar.gz)    tar xvzf "$1"    ;;
        *.tar.xz)    tar xvJf "$1"    ;;
        *.bz2)       bunzip2 "$1"     ;;
        *.rar)       unrar x "$1"     ;;
        *.gz)        gunzip "$1"      ;;
        *.tar)       tar xvf "$1"     ;;
        *.tbz2)      tar xvjf "$1"    ;;
        *.tgz)       tar xvzf "$1"    ;;
        *.zip)       unzip "$1"       ;;
        *.Z)         uncompress "$1"  ;;
        *.7z)        7z x "$1"        ;;
        *.deb)       ar x "$1"        ;;
        *.tar.Z)     tar xvZf "$1"    ;;
        *.lzma)      unlzma "$1"      ;;
        *.xz)        unxz "$1"        ;;
        *)           print -u2 -- "[ERROR] Error: '$1' cannot be extracted via extract()" ;;
    esac
}

# Show file/directory sizes in current directory
dirsize() {
    du -sh * | sort -hr
}

# Quick backup function
backup() {
    if [[ $# -ne 1 ]]; then
        print -u2 -- "[ERROR] Usage: backup <file_or_directory>"
        return 1
    fi
    
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_name="${1}.backup_${timestamp}"
    
    cp -r "$1" "$backup_name"
    print -- "[SUCCESS] Backup created: $backup_name"
}

# Find large files
findlarge() {
    local size=${1:-100M}
    print -- "[INFO] Finding files larger than $size..."
    # BSD find spells the mebibyte and gibibyte suffixes in lowercase.
    [[ "$PLATFORM" != macos ]] || size="${size:l}"
    find . -type f -size +$size -exec ls -lh {} \; | awk '{ print $9 ": " $5 }'
}

# Find empty directories
findempty() {
    find . -type d -empty
}

# Safe delete (move to trash)
trash() {
    local trash_dir="$HOME/.local/share/Trash/files"
    if [[ "$PLATFORM" == macos ]]; then
        trash_dir="$HOME/.Trash"
        [[ -d "$trash_dir" && ! -L "$trash_dir" ]] || return 1
    fi
    
    if [[ ! -d "$trash_dir" ]]; then
        mkdir -p "$trash_dir"
    fi
    
    for item in "$@"; do
        if [[ -e "$item" ]]; then
            local timestamp=$(date +%Y%m%d_%H%M%S)
            local basename=$(basename "$item")
            if [[ "$PLATFORM" == macos ]]; then
                local destination="$trash_dir/${basename}_${timestamp}"
                [[ ! -e "$destination" && ! -L "$destination" ]] || return 1
                /bin/mv -n "${item:a}" "$destination" && [[ ! -e "$item" ]] || return 1
            else
                mv "$item" "$trash_dir/${basename}_${timestamp}"
            fi
            print -- "[SUCCESS] Moved '$item' to trash"
        else
            print -u2 -- "[ERROR] Error: '$item' does not exist"
        fi
    done
}

# Restore from trash
untrash() {
    local trash_dir="$HOME/.local/share/Trash/files"
    if [[ "$PLATFORM" == macos ]]; then
        trash_dir="$HOME/.Trash"
        [[ ! -L "$trash_dir" && "${1:-}" != (.|..|*/*) ]] || return 1
    fi
    
    if [[ ! -d "$trash_dir" ]]; then
        print -u2 -- "[ERROR] Trash directory does not exist"
        return 1
    fi
    
    print -- "[INFO] Files in trash:"
    ls -la "$trash_dir"
    
    if [[ $# -eq 1 ]]; then
        local file_to_restore="$1"
        if [[ -e "$trash_dir/$file_to_restore" ]]; then
            mv "$trash_dir/$file_to_restore" .
            print -- "[SUCCESS] Restored '$file_to_restore' from trash"
        else
            print -u2 -- "[ERROR] Error: '$file_to_restore' not found in trash"
        fi
    fi
}

# Open file/directory with appropriate application
open_with() {
    if [[ $# -eq 0 ]]; then
        print -u2 -- "[ERROR] Usage: open_with <file_or_directory> [application]"
        return 1
    fi
    
    local file="$1"
    local app="${2:-}"
    
    if [[ ! -e "$file" ]]; then
        print -u2 -- "[ERROR] Error: '$file' does not exist"
        return 1
    fi
    
    case "$(uname)" in
        Darwin*)
            if [[ -n "$app" ]]; then
                open -a "$app" "$file"
            else
                open "$file"
            fi
            ;;
        Linux*)
            if [[ -n "$app" ]]; then
                "$app" "$file" &
            else
                xdg-open "$file" &
            fi
            ;;
        *)
            print -u2 -- "[ERROR] Unsupported platform"
            return 1
            ;;
    esac
}

# Quick file search
qfind() {
    if [[ $# -eq 0 ]]; then
        print -u2 -- "[ERROR] Usage: qfind <pattern> [directory]"
        return 1
    fi
    
    local pattern="$1"
    local search_dir="${2:-.}"
    
    find "$search_dir" -iname "*$pattern*" -type f
}

# Quick directory search
qdir() {
    if [[ $# -eq 0 ]]; then
        print -u2 -- "[ERROR] Usage: qdir <pattern> [directory]"
        return 1
    fi
    
    local pattern="$1"
    local search_dir="${2:-.}"
    
    find "$search_dir" -iname "*$pattern*" -type d
}

# Start a program but immediately disown it and detach it from the terminal
function runfree() {
	"$@" > /dev/null 2>&1 & disown
}

# Copy file with a progress bar
function cpp() {
	if [[ "$PLATFORM" == macos ]]; then
		/usr/bin/rsync -ah --progress -- "$@"
	elif [[ -x "$(command -v rsync)" ]]; then
		# rsync -avh --progress "${1}" "${2}"
		rsync -ah --info=progress2 "${1}" "${2}"
	else
		set -e
		strace -q -ewrite cp -- "${1}" "${2}" 2>&1 \
		| awk '{
		count += $NF
		if (count % 10 == 0) {
			percent = count / total_size * 100
			printf "%3d%% [", percent
			for (i=0;i<=percent;i++)
				printf "="
				printf ">"
				for (i=percent;i<100;i++)
					printf " "
					printf "]\r"
				}
			}
		END { print "" }' total_size=$(stat -c '%s' "${1}") count=0
	fi
}

# Copy and go to the directory
function cpg() {
	if [[ -d "$2" ]];then
		cp "$1" "$2" && cd "$2"
	else
		cp "$1" "$2"
	fi
}

# Move and go to the directory
function mvg() {
	if [[ -d "$2" ]];then
		mv "$1" "$2" && cd "$2"
	else
		mv "$1" "$2"
	fi
}

# Create and go to the directory
function mkdirg() {
	mkdir -p "$@" && cd "$@"
}

# Archive extractor function
ex() {
    if [ -f $1 ] ; then
        case $1 in
            *.tar.bz2)   tar xjf $1   ;;
            *.tar.gz)    tar xzf $1   ;;
            *.tar.xz)    tar xJf $1   ;;
            *.bz2)       bunzip2 $1   ;;
            *.rar)       unrar x $1     ;;
            *.gz)        gunzip $1    ;;
            *.tar)       tar xf $1    ;;
            *.tbz2)      tar xjf $1   ;;
            *.tgz)       tar xzf $1   ;;
            *.zip)       unzip $1     ;;
            *.Z)         uncompress $1;;
            *.7z)        7z x $1      ;;
            *)           echo "'$1' cannot be extracted via ex()" ;;
        esac
    else
        echo "'$1' is not a valid file"
    fi
}

# Find function for new files
findFcn() {
    if [[ $# -ne 1 ]]; then
        print -u2 -- "Usage: findnew <reference-file>"
        return 2
    fi
    setopt localoptions pipefail
    find . -cnewer "$1" |
        command rg --no-config --text --smart-case --invert-match '.config|.cache|.mozilla|.local/share|.git' |
        cat -n | less
}

#######################################################
# Tree function with depth control
#######################################################

if [[ -x "$(command -v lsd)" ]]; then
    # Tree function with depth control
    # Usage: lst <depth> [max_lines] [path]
    #   lst 2              -> depth 2, cwd, max 99 lines
    #   lst 2 ~/.cursor    -> depth 2, ~/.cursor, max 99 lines
    #   lst 2 50           -> depth 2, cwd, max 50 lines
    #   lst 2 50 ~/.cursor -> depth 2, ~/.cursor, max 50 lines
    lst() {
        if [[ ! $1 =~ ^[0-9]+$ ]]; then
            echo "Error: Please provide a valid positive number for the depth."
            return 1
        fi
        local depth=$1
        local max_lines dir
        if [[ ${2:-} =~ ^[0-9]+$ ]]; then
            max_lines=$2
            dir=${3:-.}
        else
            dir=${2:-.}
            max_lines=${3:-99}
        fi
        (
            export PATH="/usr/bin:/bin:/usr/local/bin${HOME:+/:$HOME/.cargo/bin}${PATH:+:$PATH}"
            lsd --color always --icon always --tree --ignore-glob node_modules --depth "$depth" -- "$dir" | sed "${max_lines}q" | cat -n
        )
        echo
        echo truncated at "$max_lines" lines - see alias lst for details.
    }
fi
