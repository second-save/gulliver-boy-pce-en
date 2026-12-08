-- Load GB_STATE, run GB_FRAMES frames (default 2), dump PCE RAMs to GB_OUT/<memtype>.bin, exit.
local OUT = os.getenv("GB_OUT") or "work/emu"
local STATE = os.getenv("GB_STATE")
local FRAMES = tonumber(os.getenv("GB_FRAMES") or "2")
local n = 0
local ref
ref = emu.addMemoryCallback(function()
  emu.removeMemoryCallback(ref, emu.callbackType.exec, 0x0000, 0xFFFF)
  local f = assert(io.open(STATE, "rb")); emu.loadSavestate(f:read("a")); f:close()
end, emu.callbackType.exec, 0x0000, 0xFFFF)
emu.addEventCallback(function()
  n = n + 1
  if n < FRAMES then return end
  for _, t in ipairs({ "pceMemory", "pceWorkRam", "pceCdromRam", "pceCardRam", "pceAdpcmRam", "pceVideoRam",
                       "pceArcadeCardRam", "pceSpriteRam" }) do
    local mt = emu.memType[t]
    local size = t == "pceMemory" and 0x10000 or emu.getMemorySize(mt)
    local b = {}
    for i = 0, size - 1 do b[#b + 1] = string.char(emu.read(i, mt)) end
    local f = io.open(OUT .. "/" .. t .. ".bin", "wb"); f:write(table.concat(b)); f:close()
  end
  -- MPR bank registers
  local s = emu.getState()
  local f = io.open(OUT .. "/mpr.txt", "w")
  for i = 0, 7 do f:write(string.format("%02X ", s["memoryManager.mpr[" .. i .. "]"] or 0)) end
  f:write(string.format("\npc %04X sp %02X a %02X x %02X y %02X\n", s["cpu.pc"], s["cpu.sp"], s["cpu.a"], s["cpu.x"], s["cpu.y"]))
  f:close()
  emu.stop(0)
end, emu.eventType.endFrame)
