-- Native services own their watches. Hokum alone owns notification content.
local vm_core = fact.vm_core == true
local function workstation_watch(name, listener)
    if not vm_core then sys.watch(name, listener) end
end
if vm_core then
    text.volume = "No audio"
    text.network = "Network unavailable"
    text.idle = "Idle unavailable"
end
fact.panel_owner = 0
emit("reset")
local names, generations, desks = {}, {}, {}
local focused, title = "", ""
local function distribute()
    local rows = {}
    for k = 0, 7 do
        local active = 0
        for _, ws in ipairs(desks) do
            if names[k] ~= "" and ws.monitor == names[k] and ws.active then active = ws.id end
        end
        rows[k + 1] = {active = active, title = names[k] == focused and title or ""}
    end
    model.mon = rows
end
for k = 0, 7 do
    names[k] = text["screen." .. k .. ".name"]
    generations[k] = fact["screen." .. k .. ".generation"]
    on("text:screen." .. k .. ".name", function(value) names[k] = value; distribute() end)
    on("fact:screen." .. k .. ".generation", function(value) generations[k] = value end)
end
on("peek", function()
    if focused == "" then return end
    local target
    for k = 0, 7 do
        if names[k] == focused then
            if target ~= nil then return end
            target = k
        end
    end
    if target == nil then return end
    local generation = generations[target]
    if type(generation) == "number" and generation >= 1 and generation <= 1000000 then
        emit("peek_copy", generation * 8 + target)
    end
end)
sys.watch("workspaces", function(v)
    fact.workspace_available = v.available == true
    desks = fact.workspace_available and v.list or {}
    model.spaces = desks
    distribute()
end)
sys.watch("window", function(v)
    focused, title = v.available == true and v.monitor or "", v.available == true and v.title or ""
    distribute()
end)
on("workspace_go", function(id)
    if fact.workspace_available and id >= 1 and id <= 2147483647 and id == math.floor(id) then sys.call("workspaces.focus", id) end
end)
workstation_watch("audio", function(v)
    fact.audio_available = v.available == true and type(v.volume) == "number" and v.volume >= 0
    text.volume = not fact.audio_available and "VOL --" or (v.muted and "VOL muted" or string.format("VOL %.0f%%", v.volume * 100))
end)
on("audio_mute", function() if fact.audio_available then sys.call("audio.mute") end end)
on("audio_step", function(n)
    if fact.audio_available and type(n) == "number" and n == n then sys.call("audio.step", math.clamp(n * 0.05, -0.15, 0.15)) end
end)
workstation_watch("network", function(v)
    text.network = v.available ~= true and "Network unavailable" or (v.online and ("Network · " .. (v.name or v.kind)) or "Network offline")
end)
workstation_watch("bluetooth", function(v)
    text.bluetooth = v.available ~= true and "Bluetooth unavailable" or (not v.present and "No Bluetooth adapter" or (not v.powered and "Bluetooth off" or string.format("Bluetooth · %d connected on primary adapter", v.connected_count or 0)))
end)
local menu_key, menu_rows, menu_generation = nil, {}, 0
local ticket_counter = fact.next_tray_ticket
local tickets, tray_items = {}, {}
workstation_watch("tray", function(v)
    local rows, next_tickets, next_items = {}, {}, {}
    for _, item in ipairs(v) do
        if #rows >= 24 then break end
        local ticket = tickets[item.key]
        if not ticket and ticket_counter < 65535 then
            ticket_counter += 1
            fact.next_tray_ticket = ticket_counter
            ticket = ticket_counter
        end
        if ticket then
            next_tickets[item.key] = ticket
            next_items[ticket] = item
            table.insert(rows, {key = item.key, title = item.title, icon = item.icon, ticket = ticket})
        end
    end
    tickets, tray_items = next_tickets, next_items
    fact.tray_overflow = math.max(0, #v - #rows)
    model.icons = rows
    if menu_key then
        local found = false
        for _, item in ipairs(v) do if item.key == menu_key then found = true end end
        if not found then
            menu_key, menu_rows = nil, {}
            model.menu = {{label = "Application unavailable", enabled = false, generation = menu_generation}}
        end
    end
end)
local function tray(index, command)
    local item = tray_items[index]
    if item then
        fact.panel_owner = 0
        sys.call(command, item.key)
    end
end
on("tray_activate", function(i) tray(i, "tray.activate") end)
on("tray_secondary", function(i) tray(i, "tray.secondary") end)
on("tray_context", function(generation)
    if generation < 1 or generation > 65535 or generation ~= fact.menu_generation then return end
    menu_generation = generation
    menu_key, menu_rows = nil, {}
    model.menu = {{label = "Loading application menu...", enabled = false, generation = generation}}
    local item = tray_items[fact.selected_tray_ticket]
    if not item then
        model.menu = {{label = "Application unavailable", enabled = false, generation = generation}}
        return
    end
    menu_key = item.key
    local ok, entries = pcall(function() return sys.ask("tray.menu", item.key) end)
    if not ok or type(entries) ~= "table" then
        model.menu = {{label = "Application menu unavailable", enabled = false, generation = generation}}
        return
    end
    local function append(list, depth, parent_enabled)
        for _, entry in ipairs(list or {}) do
            if #menu_rows >= 127 then return end
            local enabled = parent_enabled and entry.enabled ~= false
            if not entry.separator then
                local children = entry.children or {}
                table.insert(menu_rows, {
                    id = entry.id,
                    label = string.rep("  ", depth) .. (entry.checked and "[x] " or "") .. (entry.label or ""),
                    enabled = enabled and #children == 0,
                    generation = generation,
                })
                if depth < 6 then append(children, depth + 1, enabled) end
            end
        end
    end
    append(entries, 0, true)
    if #menu_rows >= 127 then table.insert(menu_rows, {label = "Menu exceeds the supported 127 entries", enabled = false, generation = generation}) end
    model.menu = #menu_rows > 0 and menu_rows or {{label = "Application menu empty", enabled = false, generation = generation}}
end)
on("tray_menu_pick", function(request)
    local generation, i = math.floor(request / 128), request % 128
    if generation ~= menu_generation or generation ~= fact.menu_generation then return end
    local entry = menu_rows[i + 1]
    if menu_key and entry and entry.enabled then sys.call("tray.menu_click", menu_key, entry.id) end
end)
on("tray_scroll", function(n)
    local item = tray_items[math.abs(n)]
    if item then sys.call("tray.scroll", item.key, n > 0 and 1 or -1) end
end)

local function notification_label()
    if fact.notification_notice then
        text.notification_label = "Notification request needs attention; open details"
    elseif fact.notification_pending then
        text.notification_label = "Notification request pending"
    elseif fact.notifications_available then
        text.notification_label = "Notification center; right-click Do Not Disturb"
    else
        text.notification_label = "Notifications unavailable"
    end
end
local notification_request = 0
-- A logic reload retains facts but loses run callbacks.
if fact.notification_pending then
    fact.notification_pending = false
    fact.notification_notice = true
    text.notification_message = "Notification request outcome unknown after bar reload. It may still take effect. Inspect state before acknowledging and retrying."
end
local function notifications_unavailable()
    fact.notifications_available = false
    fact.unread = -1
    fact.dnd = false
    notification_label()
end
notifications_unavailable()
local notifications_delay = 1000
local notifications_generation = 0
local start_notifications
local function retry_notifications()
    notifications_unavailable()
    after(notifications_delay, start_notifications)
    notifications_delay = math.min(notifications_delay * 2, 30000)
end
start_notifications = function()
    notifications_generation += 1
    local generation = notifications_generation
    local stable_timer, watchdog, child
    local watchdog_generation = 0
    local function arm_watchdog()
        watchdog_generation += 1
        local current = watchdog_generation
        if watchdog then cancel(watchdog) end
        watchdog = after(20000, function()
            if generation ~= notifications_generation or current ~= watchdog_generation then return end
            notifications_generation += 1
            notifications_unavailable()
            if stable_timer then cancel(stable_timer) end
            if child then kill(child) end
            retry_notifications()
        end)
    end
    local ok, result = pcall(spawn, "dragon-notifications", {"watch"}, function(line)
        if generation ~= notifications_generation then return end
        local parsed, v = pcall(json.decode, line)
        if not parsed or type(v) ~= "table" or type(v.available) ~= "boolean" then
            notifications_unavailable()
            return
        end
        if not v.available then
            notifications_unavailable()
            arm_watchdog()
            return
        end
        if type(v.dnd) ~= "boolean" or type(v.history_enabled) ~= "boolean"
            or (v.history_enabled and (type(v.unread) ~= "number" or v.unread < 0
                or v.unread > 4294967295 or v.unread ~= math.floor(v.unread))) then
            notifications_unavailable()
            return
        end
        fact.notifications_available = true
        fact.dnd = v.dnd
        fact.unread = v.history_enabled and v.unread or -1
        notification_label()
        arm_watchdog()
    end, function()
        if generation ~= notifications_generation then return end
        notifications_generation += 1
        if watchdog then cancel(watchdog) end
        if stable_timer then cancel(stable_timer) end
        retry_notifications()
    end)
    if ok then
        child = result
        arm_watchdog()
        stable_timer = after(30000, function()
            if generation == notifications_generation then notifications_delay = 1000 end
        end)
    else
        retry_notifications()
    end
end
-- Run after logic replacement has retired the previous watch.
after(1, start_notifications)
local function request_notification(args, center)
    if not fact.notifications_available or fact.notification_pending or fact.notification_notice then return end
    notification_request += 1
    local request = notification_request
    fact.notification_pending = true
    notification_label()
    local timer
    local ok = pcall(run, "dragon-notifications", args, function(out, code)
        if request ~= notification_request then return end
        if timer then cancel(timer) end
        local was_late = fact.notification_notice
        fact.notification_pending = false
        if code == 0 then
            if was_late then
                text.notification_message = "The notification request was acknowledged after the wait. Check the current state; acknowledgement is not a rendering guarantee."
            end
        else
            fact.notification_notice = true
            local cancelled = center and code == 1 and out ==
                "dragon-notifications: org.freedesktop.DBus.Error.Failed: center: cancelled before execution\n" ..
                "dragon-notifications: a requested change may have taken effect; inspect state before retrying"
            if cancelled then
                text.notification_message = "Notification center request cancelled before execution. Acknowledge before trying again."
            else
                text.notification_message = "Notification request outcome unknown. It may have taken effect or still take effect. Inspect state before acknowledging and retrying."
            end
        end
        notification_label()
    end, {errors = true})
    if not ok then
        fact.notification_pending = false
        fact.notification_notice = true
        text.notification_message = "Notification command could not be launched. Acknowledge before trying again."
        notification_label()
        return
    end
    if request == notification_request and fact.notification_pending then
        timer = after(15000, function()
            if request ~= notification_request or not fact.notification_pending then return end
            fact.notification_notice = true
            text.notification_message = "Still waiting: outcome unknown. The request may still run. Inspect state; acknowledging permits another request even if this one has not finished."
            notification_label()
        end)
    end
end
on("notification_ack", function()
    if not fact.notification_notice then return end
    -- Explicit acknowledgement is the only escape if a run callback never arrives.
    notification_request += 1
    fact.notification_pending = false
    fact.notification_notice = false
    text.notification_message = ""
    notification_label()
end)
on("bell", function()
    if fact.notifications_available and not fact.notification_pending and not fact.notification_notice then
        fact.panel_owner = 0
        request_notification({"toggle"}, true)
    end
end)
on("dnd_toggle", function() request_notification({"dnd", "toggle"}, false) end)

local function status_unavailable()
    for _, key in ipairs({"keyboard", "thermals", "disk", "cpu", "power"}) do text[key] = key .. " unavailable" end
    text.calendar = ""
    text.timezone = "Timezone unavailable"
    for _, key in ipairs({"keyboard", "power", "thermals"}) do fact[key .. "_available"] = false end
    fact.bluetooth_manager_available = false
end
status_unavailable()
local status_delay = 1000
local start_status
local function retry_status()
    status_unavailable()
    after(status_delay, start_status)
    status_delay = math.min(status_delay * 2, 30000)
end
start_status = function()
    local stable_timer
    local ok = pcall(spawn, "dragon-orbit-status", {if vm_core then "watch-core" else "watch"}, function(line)
        local parsed, v = pcall(json.decode, line)
        if not parsed or type(v) ~= "table" then status_unavailable(); return end
        for _, key in ipairs({"keyboard", "thermals", "disk", "cpu", "power"}) do
            text[key] = type(v[key]) == "string" and v[key] or key .. " unavailable"
        end
        for _, key in ipairs({"keyboard", "power", "thermals"}) do fact[key .. "_available"] = v[key .. "_available"] == true end
        fact.bluetooth_manager_available = v.bluetooth_manager_available == true
        text.calendar = type(v.calendar) == "string" and v.calendar or ""
        text.timezone = type(v.timezone) == "string" and v.timezone or "Timezone unavailable"
    end, function()
        if stable_timer then cancel(stable_timer) end
        retry_status()
    end)
    if ok then
        stable_timer = after(30000, function() status_delay = 1000 end)
    else
        retry_status()
    end
end
-- Start only after the old logic has stopped its status watcher.
after(1, start_status)
local idle_revision = 0
workstation_watch("orbit.session", function(v)
    idle_revision += 1
    local requested = idle_revision
    fact.idle_available = false
    text.idle = "Idle unavailable"
    if v.available ~= true then return end
    run("dragon-orbit-status", {"idle"}, function(out, code)
        if requested ~= idle_revision then return end
        local ok, state = pcall(json.decode, out)
        if code == 0 and ok and type(state) == "table" and type(state.idle) == "string" then
            fact.idle_available = state.idle_available == true
            text.idle = state.idle
        end
    end)
end)
local workstation_actions = {[1] = true, [2] = true, [3] = true, [5] = true, [6] = true,
                             [8] = true, [11] = true, [12] = true}
on("action", function(id)
    if type(id) == "number" and id >= 1 and id <= 16 and id ~= 15 and id == math.floor(id) then
        if vm_core and workstation_actions[id] then return end
        if (id == 14 or id == 16) and not fact.workspace_available then return end
        if id == 3 and not fact.bluetooth_manager_available then return end
        fact.panel_owner = 0
        run("dragon-orbit-action", {tostring(id)}, function(_, code)
            if code ~= 0 then log("System action unavailable", id, code) end
        end)
    end
end)
