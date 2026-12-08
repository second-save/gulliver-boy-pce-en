-- From GB_STATE, run GB_FRAMES frames (default 60) and count executed PCs with the bank mapped there (MPR of
-- that 8 KiB page): GB_OUT/profile.txt, most executed first ("count PC bank").
local OUT = os.getenv("GB_OUT") or "work/emu"
local FRAMES = tonumber(os.getenv("GB_FRAMES") or "60")
local counts, n, loaded = {}, 0, false
local ref
ref = emu.addMemoryCallback(function()
  emu.removeMemoryCallback(ref, emu.callbackType.exec, 0x0000, 0xFFFF)
  local s = assert(io.open(os.getenv("GB_STATE"), "rb")); emu.loadSavestate(s:read("a")); s:close()
  loaded = true
end, emu.callbackType.exec, 0x0000, 0xFFFF)
emu.addMemoryCallback(function(addr)
  if not loaded then return end
  local bank = emu.getState()["memoryManager.mpr[" .. (addr >> 13) .. "]"]
  local key = bank * 0x10000 + addr
  counts[key] = (counts[key] or 0) + 1
end, emu.callbackType.exec, 0x0000, 0xFFFF)
emu.addEventCallback(function()
  if not loaded then return end
  n = n + 1
  if n < FRAMES then return end
  local keys = {}
  for k in pairs(counts) do keys[#keys + 1] = k end
  table.sort(keys, function(a, b) return counts[a] > counts[b] end)
  local f = io.open(OUT .. "/profile.txt", "w")
  for _, k in ipairs(keys) do f:write(string.format("%d %04X %02X\n", counts[k], k & 0xFFFF, k >> 16)) end
  f:close()
  emu.stop(0)
end, emu.eventType.endFrame)
