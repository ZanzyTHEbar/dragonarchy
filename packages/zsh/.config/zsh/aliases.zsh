# Comprehensive ZSH Aliases Configuration



#######################################################
# Basic Commands
#######################################################

alias c='clear'
alias q='exit'
alias ..='z ..'
alias mkdir='mkdir -pv'
alias cp='cp -iv'
alias mv='mv -iv'
alias rm='rm -iv'
[[ "$PLATFORM" == macos ]] || alias rmdir='rmdir -v'
alias grep='grep --color=auto'
alias fgrep='fgrep --color=auto'
alias egrep='egrep --color=auto'
alias findnew='findFcn'

#######################################################
# Editor Aliases
#######################################################

export EDITOR="${EDITOR-nvim}"

# Neovim/Vim aliases
if [[ "$PLATFORM" == macos ]]; then
    :  # Keep the native vi and the editor selected in profile.zsh.
elif [[ -x "$(command -v nvim)" ]]; then
    alias vi='nvim'
    alias vim='nvim'
    alias svi='sudo nvim'
    alias vis='nvim "+set si"'
    elif [[ -x "$(command -v vim)" ]]; then
    alias vi='vim'
    alias svi='sudo vim'
    alias vis='vim "+set si"'
fi

#######################################################
# Enhanced File Listing (LSD)
#######################################################

if [[ ! -x "$(command -v fd)" && -x "$(command -v fdfind)" ]]; then
    alias fd='fdfind'
fi

if [[ -x "$(command -v lsd)" ]]; then
    alias ls='lsd -F --group-dirs first'
    alias ll='lsd --all --header --long --group-dirs first'
    alias tree='lsd --tree'
    alias ldot='lsd -ld .*'
    alias lS='lsd -1FSsh'
    alias lart='lsd -1Fcart'
    alias lrt='lsd -1Fcrt'
    
    # Common shortcuts
    alias l='lsd -lFh'     # size, show type, human readable
    alias la='lsd -lAFh'   # long list, show almost all, show type, human readable
    alias lr='lsd -tRFh'   # sorted by date, recursive, show type, human readable
fi

#######################################################
# Application Aliases
#######################################################

# Bat (better cat)
if [[ -x "$(command -v bat)" ]]; then
    alias cat='bat --paging=never'
elif [[ -x "$(command -v batcat)" ]]; then
    alias bat='batcat'
    alias cat='batcat --paging=never'
fi

# Lazygit
if [[ -x "$(command -v lazygit)" ]]; then
    alias lg='lazygit'
fi

# FZF with preview
if [[ -x "$(command -v fzf)" ]]; then
    # The preview is run by a separate shell, which cannot see the bat alias.
    if whence -p bat >/dev/null 2>&1; then
        alias fzf='fzf --preview "bat --style=numbers --color=always --line-range :500 {}"'
    elif whence -p batcat >/dev/null 2>&1; then
        alias fzf='fzf --preview "batcat --style=numbers --color=always --line-range :500 {}"'
    elif [[ "$PLATFORM" == macos ]]; then
        alias fzf='fzf --preview '\''/usr/bin/sed -n "1,500p" -- {}'\'
    fi
    
    # Fuzzy find and preview files
    if [[ "$PLATFORM" == macos ]]; then
        preview() {
            local file
            file=$(fzf --info=inline --query="$*") && [[ -n "$file" ]] || return 1
            /usr/bin/open "${file:a}"
        }
    elif [[ -x "$(command -v xdg-open)" ]]; then
        alias preview='open $(fzf --info=inline --query="${@}")'
    else
        alias preview='edit $(fzf --info=inline --query="${@}")'
    fi
fi

# File launchers
if [[ "$PLATFORM" != macos && -x "$(command -v xdg-open)" ]]; then
    alias open='runfree xdg-open'
fi

if [[ "$PLATFORM" != macos && -x "$(command -v evince)" ]]; then
    alias pdf='runfree evince'
fi

#######################################################
# Network and System Information
#######################################################

# Get local IP addresses
if [[ -x "$(command -v ip)" ]]; then
    alias iplocal="ip -br -c a"
else
    alias iplocal="ifconfig | grep -Eo 'inet (addr:)?([0-9]*\.){3}[0-9]*' | grep -Eo '([0-9]*\.){3}[0-9]*' | grep -v '127.0.0.1'"
fi

# Get public IP addresses
if [[ -x "$(command -v curl)" ]]; then
    alias ipexternal="curl -s ifconfig.me && echo"
    elif [[ -x "$(command -v wget)" ]]; then
    alias ipexternal="wget -qO- ifconfig.me && echo"
fi

#######################################################
# System Administration
#######################################################

if [[ "$PLATFORM" != macos ]]; then
    alias pacman-update='sudo pacman-mirrors --geoip'
    alias gds-start='sudo systemctl start openvpn-client@gds'
    alias gds-stop='sudo systemctl stop openvpn-client@gds'
    alias update-grub='sudo grub-mkconfig -o /boot/grub/grub.cfg'
fi

#######################################################
# Development Tools
#######################################################

# Prisma Go
alias prisma-go="go run github.com/steebchen/prisma-client-go"

# LBRY
[[ "$PLATFORM" == macos ]] || alias lbrynet='/opt/LBRY/resources/static/daemon/lbrynet'
alias gh-work='GH_CONFIG_DIR=~/.config/gh-work gh'
alias gh-personal='GH_CONFIG_DIR=~/.config/gh-personal gh'

#######################################################
# Global Aliases (ZSH specific)
#######################################################

alias -g H='| head'
alias -g T='| tail'
alias -g G='| grep'
alias -g L="| less"
alias -g M="| most"
alias -g LL="2>&1 | less"
if [[ "$PLATFORM" == macos ]]; then
    alias -g CA="2>&1 | /bin/cat -vet"
else
    alias -g CA="2>&1 | cat -A"
fi
alias -g NE="2> /dev/null"
alias -g NUL="> /dev/null 2>&1"
alias -g P="2>&1| pygmentize -l pytb"

#######################################################
# Utility Aliases
#######################################################

alias zshrc='${=EDITOR} ~/.zshrc'
alias sgrep='grep -R -n -H -C 5 --exclude-dir={.git,.svn,CVS}'
alias t='tail -f'
alias dud='du -d 1 -h'
alias duf='du -sh *'
alias fdd='find . -type d -name'
alias fff='find . -type f -name'
alias h='history'
alias hgrep="fc -El 0 | grep"
alias help='man'
alias p='ps -f'
alias sortnr='sort -n -r'
alias unexport='unset'
