-- Log reads (GB_TYPE=read, default) or writes (GB_TYPE=write) of GB_MEM (Mesen memType name, e.g. pceCardRam)
-- offsets [GB_LO, GB_HI] (hex), first GB_MAX hits (default 40), with frame, PC, MPRs. Cold boot + GB_KEYS, or
-- GB_STATE. Stops at GB_FRAMES. Output GB_OUT/watch.txt.
local OUT = os.getenv("GB_OUT") or "work/emu"
local LO, HI = tonumber(os.getenv("GB_LO"), 16), tonumber(os.getenv("GB_HI"), 16)
local MEM = emu.memType[os.getenv("GB_MEM") or "pceCardRam"]
local TYPE = emu.callbackType[os.getenv("GB_TYPE") or "read"]
local MAX = tonumber(os.getenv("GB_MAX") or "40")
local FRAMES = tonumber(os.getenv("GB_FRAMES") or "600")
local keys = {}
for lo, hi, btn in (os.getenv("GB_KEYS") or ""):gmatch("(%d+)-(%d+):([%w+]+)") do keys[#keys + 1] = { tonumber(lo), tonumber(hi), btn } end
local n, hits = 0, 0
local f = io.open(OUT .. "/watch.txt", "w")
if os.getenv("GB_STATE") then
  local ref
  ref = emu.addMemoryCallback(function()
    emu.removeMemoryCallback(ref, emu.callbackType.exec, 0x0000, 0xFFFF)
    local s = assert(io.open(os.getenv("GB_STATE"), "rb")); emu.loadSavestate(s:read("a")); s:close()
  end, emu.callbackType.exec, 0x0000, 0xFFFF)
end
emu.addMemoryCallback(function(addr, value)
  if hits >= MAX then return end
  hits = hits + 1
  local s = emu.getState()
  local mpr = {}
  for i = 0, 7 do mpr[#mpr + 1] = string.format("%02X", s["memoryManager.mpr[" .. i .. "]"] or 0) end
  f:write(string.format("f%d off %05X val %02X pc %04X mpr %s\n", n, addr, value or 0, s["cpu.pc"], table.concat(mpr, "")))
  f:flush()
end, TYPE, LO, HI, emu.cpuType.pce, MEM)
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
