-- Per-monitor data, workspace activation and output audio through Pleamar.
-- No notification service or shell command permission is requested here.
local monitors, generations, desks = {}, {}, {}
local focused_monitor, focused_title = "", ""

local function distribute()
    local records = {}
    for k = 0, 7 do
        local name = monitors[k]
        local active = 0
        local extra = {}
        if name and name ~= "" then
            for _, desk in ipairs(desks) do
                if desk.monitor == name then
                    if desk.active then active = desk.id end
                    if type(desk.id) == "number" and desk.id >= 6 and desk.id <= 10 then
                        extra[desk.id] = true
                    end
                end
            end
        end
        records[k + 1] = {
            active = active,
            title = name and name ~= "" and name == focused_monitor and focused_title or "",
            w6 = extra[6] or false, w7 = extra[7] or false,
            w8 = extra[8] or false, w9 = extra[9] or false,
            w10 = extra[10] or false,
        }
    end
    model.mon = records
end

for k = 0, 7 do
    monitors[k] = text["screen." .. k .. ".name"]
    generations[k] = fact["screen." .. k .. ".generation"]
    on("text:screen." .. k .. ".name", function(name)
        monitors[k] = name
        distribute()
    end)
    on("fact:screen." .. k .. ".generation", function(generation)
        generations[k] = generation
    end)
end

distribute()
-- The request carries a connector, never a compositor monitor ID or a copy
-- index. This resolves the latest known connector, not a physical output
-- identity: a same-name reconnect before resolution can be targeted. The
-- generation only guards reassignment after resolution. Unknown or ambiguous
-- names fail closed.
on("text:peek_target", function(name)
    if type(name) ~= "string" or name == "" then return end
    local found = nil
    for k = 0, 7 do
        if monitors[k] == name then
            if found ~= nil then
                log("peek: ambiguous monitor name")
                return
            end
            found = k
        end
    end
    if found == nil then
        log("peek: monitor has no active scene copy")
        return
    end
    local generation = generations[found]
    -- Tokens fit exactly in Pleamar's f32 numeric payload; fail closed rather
    -- than wrap if the lifetime counter has exhausted that range.
    if type(generation) ~= "number" or generation < 1 or generation > 1000000 or generation ~= math.floor(generation) then
        log("peek: monitor generation unavailable")
        return
    end
    emit("peek_toggle", generation * 8 + found)
end)
local has_workspaces = sys.watch("workspaces", function(value)
    desks = value.list or {}
    distribute()
end)
fact.workspaces_available = has_workspaces
if not has_workspaces then
    log("workspaces unavailable; no workspace is marked active")
end
on("workspace_go", function(id)
    if has_workspaces and type(id) == "number" and id >= 1 and id <= 10 and id == math.floor(id) then
        sys.call("workspaces.focus", id)
    end
end)
on("audio_mute", function()
    sys.call("audio.mute")
end)
on("audio_step", function(notches)
    if type(notches) == "number" and notches == notches then
        sys.call("audio.step", math.max(-0.15, math.min(0.15, notches * 0.05)))
    end
end)
if not sys.watch("window", function(value)
    focused_monitor, focused_title = value.monitor or "", value.title or ""
    distribute()
end) then
    log("active-window service unavailable")
end
