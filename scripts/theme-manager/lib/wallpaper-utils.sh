#!/usr/bin/env bash
# Read personal wallpaper preferences without publishing or changing them.
THEME_WALLPAPER_CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}/theme-manager/wallpaper.conf"
if [[ -f "$THEME_WALLPAPER_CONFIG" ]]; then
    source "$THEME_WALLPAPER_CONFIG"
fi
