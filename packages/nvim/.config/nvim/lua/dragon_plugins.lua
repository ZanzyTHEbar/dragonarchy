local M = {}

local ai_slots = { opencode = true, codecompanion = true }

local function regular(path)
  local info = (vim.uv or vim.loop).fs_lstat(path)
  return info and info.type == 'file' and info
end

function M.imports()
  local names, specs = {}, {}
  -- An incumbent home can still have the former shipped modules. Do not let
  -- Lazy's automatic import read those slots, even when the new specs are on.
  for _, dir in ipairs(vim.api.nvim_get_runtime_file('lua/custom/plugins', true)) do
    for file, kind in vim.fs.dir(dir) do
      local name = file:match('^(.+)%.lua$')
      if not name and kind == 'directory' and regular(dir .. '/' .. file .. '/init.lua') then
        name = file
      end
      if name and not ai_slots[name] then
        names[name] = true
      end
    end
  end
  for _, name in ipairs(vim.fn.sort(vim.tbl_keys(names))) do
    specs[#specs + 1] = { import = 'custom.plugins.' .. name }
  end

  local root = vim.env.HOME .. '/.config/dragon'
  local marker = root .. '/activation/opencode'
  local enabled = 'dragonarchy-opencode-enabled-v1\n'
  local info = regular(marker)
  local stream = info and info.size == #enabled and io.open(marker, 'rb')
  if not stream then
    return specs
  end
  local state = stream:read(#enabled + 1)
  stream:close()
  if state == enabled and vim.fn.executable('opencode') == 1 then
    for _, name in ipairs { 'opencode', 'codecompanion' } do
      local path = root .. '/opencode/nvim/' .. name .. '.lua'
      if regular(path) then
        specs[#specs + 1] = {
          name = 'dragon.opencode.' .. name,
          import = function()
            return assert(loadfile(path))()
          end,
        }
      end
    end
  end
  return specs
end

return M
