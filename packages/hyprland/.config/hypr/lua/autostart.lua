-- Existing installed owners only; no checkout commands or compatibility dispatch.
-- Native 0.57.2 events, not topology polling or an extra socket watcher.
-- try-restart cannot start an owner before the session importer has run.
for _, event in ipairs({"monitor.added", "monitor.removed"}) do
    hl.on(event, function()
        hl.exec_cmd("systemctl --user try-restart dynamic-monitors.service")
    end)
end
hl.on("hyprland.shutdown", function()
    hl.exec_cmd('"$HOME/.local/bin/dragon-desktop-session" stop')
end)
hl.on("hyprland.start", function()
    hl.exec_cmd('"$HOME/.local/bin/dragon-desktop-session" start')
end)
