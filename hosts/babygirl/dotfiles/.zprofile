# macOS path_helper in /etc/zprofile runs after .zshenv, including with zsh -lc.
(( $+functions[dragon_darwin_path] )) && dragon_darwin_path
