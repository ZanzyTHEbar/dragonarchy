-- The output owner pins the compositor's lifetime (including crashes), so no
-- asynchronous shutdown command can arrive late and stop a replacement.
for _, event in ipairs({"monitor.added", "monitor.removed"}) do
    hl.on(event, function()
        hl.exec_cmd('"$HOME/.local/bin/dragon-session-outputs" hotplug')
    end)
end
hl.on("hyprland.start", function()
    hl.exec_cmd('"$HOME/.local/bin/dragon-desktop-session" start')
end)
