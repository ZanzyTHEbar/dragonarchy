-- Native Hyprland >= 0.57.2. No upstream config writer or compatibility loader.
hl.layer_rule({
    name = "workspace-indicator",
    match = { namespace = "workspace-indicator" },
    blur = true,
    ignore_alpha = 0.3,
})
-- Peek routes to the current compositor's owned workspace worker.
hl.bind("SUPER + grave",
    hl.dsp.exec_cmd('"$HOME/.local/bin/dragon-session-outputs" peek'),
    { description = "Show workspace indicator" })
