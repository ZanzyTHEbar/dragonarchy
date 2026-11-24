-- Native Hyprland >= 0.57.2. No upstream config writer or compatibility loader.
hl.layer_rule({
    name = "workspace-indicator",
    match = { namespace = "workspace-indicator" },
    blur = true,
    ignore_alpha = 0.3,
})
-- The foreground service owns the transient display; peek targets that exact
-- systemd MainPID using upstream's SIGUSR1 protocol, never an unverified PID file.
hl.bind("SUPER + grave",
    hl.dsp.exec_cmd("systemctl --user kill --kill-whom=main --signal=SIGUSR1 workspace-indicator.service"),
    { description = "Show workspace indicator" })
