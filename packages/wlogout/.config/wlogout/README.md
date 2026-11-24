# Retained power menu

`session-core.manifest` installs this native Wlogout object-stream layout, GTK3
CSS and six local SVG icons. No Stow, checkout, Wleave schema or distribution
icon path is needed. Labels and the l/e/u/h/r/s keyboard bindings remain visible;
Escape cancels. `power-menu` selects these files explicitly and imports optional
runtime-owned `wlogout/wlogout.css` after the static style without owning it.
Theme publication is separate; the static menu works without that theme file.

Wlogout is the selected GUI and must be installed. Missing GUI/config fails
clearly; there is no implicit Wleave/gum fallback. `power-menu --tui` and the
retained `DRAGON_TUI_ONLY` environment variable explicitly select optional gum.
Every frontend calls the same `power-menu --action` boundary. Lock requires a
readable personal/managed canonical Hyprlock config and the shipped config's
theme input; opening this menu never runs `hyprlock-setup`, generates a fallback,
or changes PAM. Logout uses the selected UWSM session lifecycle.

The Hibernate button offers a request, not a claim of host support: its action
checks logind `CanHibernate`, explains unavailable/unsupported hosts and does
not force-enable anything. Native swap/resume, policy, authentication and
sleep/wake behavior still require separately authorized host qualification.

The curated `hypridle.service` shadows the vendor service to add a cooperative
per-user lifetime lock and unknown-process refusal. The session entry imports
the graphical environment then calls `toggle-idle --start`; toggle/status use
that exact unit. Unknown daemons, existing overrides, failed/transitional units
require inspection/approved cutover, never kill/adoption. One graphical session
per user is the bounded ownership model, not a defense against uncooperative
same-UID programs racing startup. Do not replace the currently active legacy
owner/override or enable a second daemon without approved cutover and recovery.
