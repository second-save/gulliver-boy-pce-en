-- From GB_STATE, keep the last 200 executed PCs (with MPR4/MPR5 and A X Y); when PC reaches GB_STOP (hex), write
-- them to GB_OUT/lastpcs.txt and stop. Also stops after GB_FRAMES (default 300).
local OUT = os.getenv("GB_OUT") or "work/emu"
local STOP = tonumber(os.getenv("GB_STOP"), 16)  -- stop range GB_STOP..GB_STOP2 (default: one address)
local STOP2 = tonumber(os.getenv("GB_STOP2") or os.getenv("GB_STOP"), 16)
local FRAMES = tonumber(os.getenv("GB_FRAMES") or "300")
local ring, k, n, loaded, done = {}, 0, 0, false, false
local ref
ref = emu.addMemoryCallback(function()
  emu.removeMemoryCallback(ref, emu.callbackType.exec, 0x0000, 0xFFFF)
  local s = assert(io.open(os.getenv("GB_STATE"), "rb")); emu.loadSavestate(s:read("a")); s:close()
  loaded = true
end, emu.callbackType.exec, 0x0000, 0xFFFF)
local function dump()
  local f = io.open(OUT .. "/lastpcs.txt", "w")
  for i = 1, 200 do
    local e = ring[(k + i - 1) % 200 + 1]
    if e then f:write(e, "\n") end
  end
  f:close()
end
emu.addMemoryCallback(function(addr)
  if not loaded or done then return end
  local s = emu.getState()
  k = k % 200 + 1
  ring[k] = string.format("f%d %04X m4 %02X m5 %02X A%02X X%02X Y%02X", n, addr, s["memoryManager.mpr[4]"],
    s["memoryManager.mpr[5]"], s["cpu.a"], s["cpu.x"], s["cpu.y"])
  if addr >= STOP and addr <= STOP2 then done = true; dump(); emu.stop(0) end
end, emu.callbackType.exec, 0x0000, 0xFFFF)
emu.addEventCallback(function()
  n = n + 1
  if n >= FRAMES then dump(); emu.stop(0) end
end, emu.eventType.endFrame)
