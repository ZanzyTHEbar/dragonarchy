-- The output owner pins the compositor's lifetime (including crashes), so no
-- asynchronous shutdown command can arrive late and stop a replacement.
for _, event in ipairs({"monitor.added", "monitor.removed"}) do
    hl.on(event, function()
        hl.exec_cmd('"$HOME/.local/bin/dragon-session-outputs" hotplug')
    end)
end
hl.on("hyprland.start", function()
    local start = '"$HOME/.local/bin/dragon-desktop-session" start'
    if dragon_vm_candidate then
        -- Hyprland's detached exec child discards its original stderr.
        start = "/usr/bin/systemd-cat --identifier=dragon-desktop-session " .. start
    end
    hl.exec_cmd(start)
end)
