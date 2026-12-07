-- Log execution in [GB_LO, GB_HI] (hex CPU addresses) only while MPR slot (GB_LO >> 13) holds bank GB_BANK (hex).
-- Optional GB_STATE to start from; runs GB_FRAMES frames (default 600), logs the first GB_MAX hits (default 30)
-- with A X Y, MPRs and 12 stack bytes to GB_OUT/exec.txt. Cold boot: leave GB_STATE unset, press GB_KEYS.
local OUT = os.getenv("GB_OUT") or "work/emu"
local LO, HI = tonumber(os.getenv("GB_LO"), 16), tonumber(os.getenv("GB_HI"), 16)
local BANK = tonumber(os.getenv("GB_BANK"), 16)
local MAX = tonumber(os.getenv("GB_MAX") or "30")
local FRAMES = tonumber(os.getenv("GB_FRAMES") or "600")
local SLOT = LO >> 13
local keys = {}
for lo, hi, btn in (os.getenv("GB_KEYS") or ""):gmatch("(%d+)-(%d+):([%w+]+)") do keys[#keys + 1] = { tonumber(lo), tonumber(hi), btn } end
local n, hits = 0, 0
local f = io.open(OUT .. "/exec.txt", "w")
if os.getenv("GB_STATE") then
  local ref
  ref = emu.addMemoryCallback(function()
    emu.removeMemoryCallback(ref, emu.callbackType.exec, 0x0000, 0xFFFF)
    local s = assert(io.open(os.getenv("GB_STATE"), "rb")); emu.loadSavestate(s:read("a")); s:close()
  end, emu.callbackType.exec, 0x0000, 0xFFFF)
end
emu.addMemoryCallback(function(addr)
  if hits >= MAX then return end
  local s = emu.getState()
  if s["memoryManager.mpr[" .. SLOT .. "]"] ~= BANK then return end
  hits = hits + 1
  local m = emu.memType.pceMemory
  local st = {}
  for a = 0x2100 + s["cpu.sp"] + 1, math.min(0x21FF, 0x2100 + s["cpu.sp"] + 12) do st[#st + 1] = string.format("%02X", emu.read(a, m)) end
  local mpr = {}
  for i = 0, 7 do mpr[#mpr + 1] = string.format("%02X", s["memoryManager.mpr[" .. i .. "]"] or 0) end
  f:write(string.format("f%d pc %04X A%02X X%02X Y%02X mpr %s stack %s\n", n, addr, s["cpu.a"], s["cpu.x"], s["cpu.y"],
    table.concat(mpr, ""), table.concat(st, " ")))
  f:flush()
end, emu.callbackType.exec, LO, HI)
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
