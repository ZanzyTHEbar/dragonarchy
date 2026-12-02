-- Dragonarchy supports the current Hyprland Lua API only. No Hyprlang loader.
local version = hl.version()
local major, minor, patch = version:match("^v?(%d+)%.(%d+)%.(%d+)")
assert(major, "Cannot identify Hyprland release: " .. version)
local release = tonumber(major) * 1000000 + tonumber(minor) * 1000 + tonumber(patch)
assert(release >= 57002, "Dragonarchy requires Hyprland >= 0.57.2; upgrade Hyprland before starting this session")

local root = (os.getenv("XDG_CONFIG_HOME") or os.getenv("HOME") .. "/.config") .. "/hypr/"
-- Presence only suppresses workstation bindings/exports. The startup owner
-- separately authenticates the root enrollment and this exact UWSM invocation.
dragon_vm_candidate = os.execute([[
    for entry in /etc/dragonarchy/quiet-orbit-machine-id \
        "$HOME/.local/bin/dragonarchy-desktop" "${XDG_RUNTIME_DIR:-/run}/dragonarchy-desktop"; do
        if [ -e "$entry" ] || [ -L "$entry" ]; then exit 0; fi
    done
    exit 1
]]) == true
-- Missing modules and invalid/future APIs are errors, never fallback triggers.
require(root .. "colors-theme.lua")
for _, module in ipairs({"environment", "settings", "animations", "bindings", "rules", "workspace-indicator", "autostart"}) do
    require(root .. "lua/" .. module .. ".lua")
end
-- Required managed system input; never generated from console files at login.
-- Shared settings precede it, mutable personal keyboard overrides follow it.
require("/etc/dragonarchy/keyboard.lua")
-- Capture personal monitor rules once, without re-running user/host side effects
-- whenever the automatic owner changes topology or power policy.
local monitor = hl.monitor
local personal_monitors = {}
hl.monitor = function(rule)
    local saved = {}
    for key, value in pairs(rule) do saved[key] = value end
    personal_monitors[#personal_monitors + 1] = saved
    monitor(rule)
end
-- These are mutable personal inputs, initialized once by theme-bootstrap.
for _, module in ipairs({"monitor", "keyboard", "cursor", "user", "host"}) do
    require(root .. "local/" .. module .. ".lua")
end
hl.monitor = monitor
function dragon_monitor_layout(rules)
    for _, rule in ipairs(rules) do monitor(rule) end
    for _, rule in ipairs(personal_monitors) do monitor(rule) end
end
function dragon_monitor_partial_layout(rules)
    -- A partial update must not reapply personal rules to the omitted internal
    -- output, or override personal rules whose selector may match an external.
    if #personal_monitors > 0 then
        error("Partial monitor layout deferred: personal monitor rules need review")
    end
    for _, rule in ipairs(rules) do monitor(rule) end
end
-- Only dynamic-monitors publishes this output; never a personal override.
local monitor_runtime = io.open(root .. "monitor-runtime.lua", "r")
if monitor_runtime then
    monitor_runtime:close()
    require(root .. "monitor-runtime.lua")
end
