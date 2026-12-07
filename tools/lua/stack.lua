-- Load GB_STATE; press GB_KEYS (e.g. "10-14:ii"); on each exec of GB_PC (hex), log A X Y, zp $20F8-$20FF, the
-- MPR banks and the top 16 stack bytes to GB_OUT/stack.txt (first GB_MAX hits, default 20). Stops at GB_FRAMES.
local OUT = os.getenv("GB_OUT") or "work/emu"
local PC = tonumber(os.getenv("GB_PC"), 16)
local MAX = tonumber(os.getenv("GB_MAX") or "20")
local FRAMES = tonumber(os.getenv("GB_FRAMES") or "200")
local keys = {}
for lo, hi, btn in (os.getenv("GB_KEYS") or ""):gmatch("(%d+)-(%d+):([%w+]+)") do keys[#keys + 1] = { tonumber(lo), tonumber(hi), btn } end
local n, hits = 0, 0
local f = io.open(OUT .. "/stack.txt", "w")
local ref
ref = emu.addMemoryCallback(function()
  emu.removeMemoryCallback(ref, emu.callbackType.exec, 0x0000, 0xFFFF)
  local s = assert(io.open(os.getenv("GB_STATE"), "rb")); emu.loadSavestate(s:read("a")); s:close()
end, emu.callbackType.exec, 0x0000, 0xFFFF)
emu.addMemoryCallback(function()
  if hits >= MAX then return end
  hits = hits + 1
  local s = emu.getState()
  if hits == 1 then
    local kf = io.open(OUT .. "/statekeys.txt", "w")
    for k, v in pairs(s) do kf:write(k, "=", tostring(v), "\n") end
    kf:close()
  end
  local m = emu.memType.pceMemory
  local st = {}
  for a = 0x2100 + s["cpu.sp"] + 1, math.min(0x21FF, 0x2100 + s["cpu.sp"] + 16) do st[#st + 1] = string.format("%02X", emu.read(a, m)) end
  local zp = {}
  for a = 0x20F8, 0x20FF do zp[#zp + 1] = string.format("%02X", emu.read(a, m)) end
  local mpr = {}
  for i = 0, 7 do mpr[#mpr + 1] = string.format("%02X", s["memoryManager.mpr[" .. i .. "]"] or 0) end
  f:write(string.format("f%d A%02X X%02X Y%02X zp %s mpr %s stack %s\n", n, s["cpu.a"], s["cpu.x"], s["cpu.y"],
    table.concat(zp, " "), table.concat(mpr, ""), table.concat(st, " ")))
  f:flush()
end, emu.callbackType.exec, PC, PC)
emu.addEventCallback(function()
  local inp = {}
  for _, k in ipairs(keys) do
    if n >= k[1] and n <= k[2] then for b in k[3]:gmatch("[^+]+") do inp[b] = true end end
  end
  if next(inp) then emu.setInput(inp, 0) end
end, emu.eventType.inputPolled)
emu.addEventCallback(function()
  n = n + 1
  if n >= FRAMES then f:close(); emu.stop(0) end
end, emu.eventType.endFrame)
