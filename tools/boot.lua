-- Mesen2 test-runner script: run FRAMES frames, press pad buttons on a schedule, save screenshots, exit 0.
--   TM2_OUT=dir  TM2_FRAMES=n  TM2_EVERY=n (screenshot period)
--   TM2_KEYS="300-310:run;900-905:i;1200-1260:right+i"   (frame ranges, buttons joined by +)
--   TM2_MASH="i:2000-9000:40"  (press button for 4 frames every 40 frames inside the range)
local OUT = os.getenv("TM2_OUT") or "work/emu"
local FRAMES = tonumber(os.getenv("TM2_FRAMES") or "1800")
local EVERY = tonumber(os.getenv("TM2_EVERY") or "300")
local keys = {}
for lo, hi, btn in (os.getenv("TM2_KEYS") or ""):gmatch("(%d+)-(%d+):([%w+]+)") do
  keys[#keys + 1] = { tonumber(lo), tonumber(hi), btn }
end
local mb, mlo, mhi, mper = (os.getenv("TM2_MASH") or ""):match("(%w+):(%d+)-(%d+):(%d+)")
local n = 0

--   TM2_SAVE="15400:/abs/file.mss"  save a state at that frame.  TM2_LOAD="15400:/abs/file.mss"  start from it
--   (the number sets the frame counter, so TM2_KEYS frames stay absolute). States carry old code and VRAM.
local sfr, spath = (os.getenv("TM2_SAVE") or ""):match("(%d+):(.+)")
local lfr, lpath = (os.getenv("TM2_LOAD") or ""):match("(%d+):(.+)")
-- Mesen only allows savestate calls inside an exec callback, so hook exec for the one instruction that needs it.
local function in_exec(fn)
  local ref
  ref = emu.addMemoryCallback(function()
    emu.removeMemoryCallback(ref, emu.callbackType.exec, 0x0000, 0xFFFF)
    fn()
  end, emu.callbackType.exec, 0x0000, 0xFFFF)
end
if lpath then
  in_exec(function()
    local f = assert(io.open(lpath, "rb"))
    emu.loadSavestate(f:read("a")); f:close()
    n = tonumber(lfr)
  end)
end
emu.addEventCallback(function()
  if spath and n == tonumber(sfr) then
    local p = spath; spath = nil
    in_exec(function()
      local f = assert(io.open(p, "wb"))
      f:write(emu.createSavestate()); f:close()
    end)
  end
end, emu.eventType.startFrame)

emu.addEventCallback(function()
  local inp = {}
  for _, k in ipairs(keys) do
    if n >= k[1] and n <= k[2] then
      for b in k[3]:gmatch("[^+]+") do inp[b] = true end
    end
  end
  if mb and n >= tonumber(mlo) and n <= tonumber(mhi) and n % tonumber(mper) < 4 then inp[mb] = true end
  if next(inp) then emu.setInput(inp, 0) end
end, emu.eventType.inputPolled)

--   TM2_WATCH="pceCardRam:16000:17FFF"  log who touches a memory range (memType:hex first:hex last) to OUT/watch.txt:
--   per access kind, the touched offsets as ranges and the PCs that did it (with the frame of each PC's first access)
local wtype, wlo, whi = (os.getenv("TM2_WATCH") or ""):match("(%w+):(%x+):(%x+)")
local touched = { read = {}, write = {}, exec = {} }
local pcs = { read = {}, write = {}, exec = {} }
if wtype then
  for kind in pairs(touched) do
    emu.addMemoryCallback(function(addr)
      touched[kind][addr] = true
      local pc = emu.getState()["cpu.pc"]
      if not pcs[kind][pc] then pcs[kind][pc] = n end  -- frame of the first access from that PC
    end, emu.callbackType[kind], tonumber(wlo, 16), tonumber(whi, 16), emu.cpuType.pce, emu.memType[wtype])
  end
end
local function watch_report()
  local f = io.open(OUT .. "/watch.txt", "w")
  for kind, set in pairs(touched) do
    local a = {}
    for k in pairs(set) do a[#a + 1] = k end
    table.sort(a)
    local r, i = {}, 1
    while i <= #a do
      local j = i
      while j < #a and a[j + 1] == a[j] + 1 do j = j + 1 end
      r[#r + 1] = string.format("%05X-%05X", a[i], a[j])
      i = j + 1
    end
    local p = {}
    for k, fr in pairs(pcs[kind]) do p[#p + 1] = string.format("%04X@f%d", k, fr) end
    table.sort(p)
    f:write(kind, " ", #a, " bytes: ", table.concat(r, " "), "\n  pcs: ", table.concat(p, " "), "\n")
  end
  f:close()
end

--   TM2_TRACE="E009"  log each exec of a CPU address (hex; several: "38EE,3A4E") to OUT/trace.txt: frame, VDC scanline, PC, A X Y,
--   zero page $20F8-$20FF (the System Card's _al.._dh arguments), the return address on the stack and $2716 (mXX:
--   the last module the kernel loaded)
--   TM2_TRACE_ZP="2090-2093"  log that address range instead of $20F8-$20FF
local tpcs = {}
for a in (os.getenv("TM2_TRACE") or ""):gmatch("%x+") do tpcs[#tpcs + 1] = tonumber(a, 16) end
local tpc = tpcs[1]
local zlo, zhi = (os.getenv("TM2_TRACE_ZP") or "20F8-20FF"):match("(%x+)-(%x+)")
zlo, zhi = tonumber(zlo, 16), tonumber(zhi, 16)
if tpc then
  local tf = io.open(OUT .. "/trace.txt", "w")
  local function log()
    local s = emu.getState()
    local zp = {}
    for a = zlo, zhi do zp[#zp + 1] = string.format("%02X", emu.read(a, emu.memType.pceMemory)) end
    local sp = 0x2100 + s["cpu.sp"]
    local ret = emu.read(sp + 1, emu.memType.pceMemory) + 256 * emu.read(sp + 2, emu.memType.pceMemory) + 1
    tf:write(string.format("f%d sl%d %s A%02X X%02X Y%02X zp %s ret %04X m%02X\n", n, s["vdc.scanline"], #tpcs > 1 and string.format("pc %04X", s["cpu.pc"]) or "",
      s["cpu.a"], s["cpu.x"], s["cpu.y"], table.concat(zp, " "), ret, emu.read(0x2716, emu.memType.pceMemory)))
    tf:flush()
  end
  for _, a in ipairs(tpcs) do emu.addMemoryCallback(log, emu.callbackType.exec, a, a) end
end

--   TM2_WATCH="2092"  log each write to a CPU address (hex) to OUT/watch.txt: frame, value, PC, return address
local wa = tonumber(os.getenv("TM2_WATCH") or "", 16)
if wa then
  local wf = io.open(OUT .. "/watch.txt", "w")
  emu.addMemoryCallback(function(addr, value)
    local s = emu.getState()
    local sp = 0x2100 + s["cpu.sp"]
    local ret = emu.read(sp + 1, emu.memType.pceMemory) + 256 * emu.read(sp + 2, emu.memType.pceMemory) + 1
    local code = {}  -- the live code before the write, to find the routine in whatever bank is mapped
    for a = s["cpu.pc"] - 64, s["cpu.pc"] + 15 do code[#code + 1] = string.format("%02x", emu.read(a, emu.memType.pceMemory)) end
    wf:write(string.format("f%d %02X pc %04X ret %04X code@%04X %s\n", n, value, s["cpu.pc"], ret, s["cpu.pc"] - 64,
      table.concat(code)))
    wf:flush()
  end, emu.callbackType.write, wa, wa)
end

--   TM2_NEXT="A8:9E"  when the kernel's loop ($388C) is about to load program module A8, load 9E instead (once)
local nfrom, nto = (os.getenv("TM2_NEXT") or ""):match("(%x+):(%x+)")
if nfrom then
  local ref
  ref = emu.addMemoryCallback(function()
    local s = emu.getState()
    if s["cpu.a"] == tonumber(nfrom, 16) then
      emu.setState({ ["cpu.a"] = tonumber(nto, 16) })
      emu.removeMemoryCallback(ref, emu.callbackType.exec, 0x388C, 0x388C)
    end
  end, emu.callbackType.exec, 0x388C, 0x388C)
end

--   TM2_VRAMLIVE="13000-17000"  every 10 frames in that range, note which VRAM words are non-zero and how many sprites
--   (SATB at the VDC's satb source) are on screen; at the end write OUT/vramlive.bin (1 byte a word: 1 = ever used)
--   and OUT/sprites.txt (frame, sprites in use, top y of the lowest one)
local vlo, vhi = (os.getenv("TM2_VRAMLIVE") or ""):match("(%d+)-(%d+)")
local vlive, vspr = {}, {}
if vlo then
  vlo, vhi = tonumber(vlo), tonumber(vhi)
  emu.addEventCallback(function()
    if n < vlo or n > vhi or n % 10 ~= 0 then return end
    local vt = emu.memType.pceVideoRam
    for i = 0, 65535, 2 do
      if not vlive[i] and (emu.read(i, vt) ~= 0 or emu.read(i + 1, vt) ~= 0) then vlive[i] = true end
    end
    local satb = emu.getState()["vdc.satbBlockSrc"] * 2
    local used, low = 0, 0
    for k = 0, 63 do
      local y = emu.read(satb + k * 8, vt) + 256 * (emu.read(satb + k * 8 + 1, vt) & 3)
      local x = emu.read(satb + k * 8 + 2, vt) + 256 * (emu.read(satb + k * 8 + 3, vt) & 3)
      if y > 0 and y < 64 + 240 and x > 0 and x < 32 + 256 then used = used + 1; if y > low then low = y end end
    end
    vspr[#vspr + 1] = string.format("f%d %d %d", n, used, low)
    if n + 10 > vhi then
      local b = {}
      for i = 0, 65535, 2 do b[#b + 1] = vlive[i] and "\1" or "\0" end
      local f = io.open(OUT .. "/vramlive.bin", "wb"); f:write(table.concat(b)); f:close()
      f = io.open(OUT .. "/sprites.txt", "w"); f:write(table.concat(vspr, "\n"), "\n"); f:close()
    end
  end, emu.eventType.endFrame)
end

--   TM2_SPRLINES="13000-17000"  every frame in that range, count the sprite cells (16 pixels wide; the VDC shows 16
--   a line) on each screen line from the SATB; OUT/sprlines.txt gets one row a frame: frame, then the most cells on
--   any line of each 8-line band (screen lines 0-7, 8-15, ... 232-239) as one hex digit each (G = 16 or more)
local slo, shi = (os.getenv("TM2_SPRLINES") or ""):match("(%d+)-(%d+)")
local srows = {}
if slo then
  slo, shi = tonumber(slo), tonumber(shi)
  emu.addEventCallback(function()
    if n < slo or n > shi then return end
    local vt, st = emu.memType.pceVideoRam, emu.getState()
    local satb, top = st["vdc.satbBlockSrc"] * 2, 64
    local cells = {}
    for k = 0, 63 do
      local a = satb + k * 8
      local y = emu.read(a, vt) + 256 * (emu.read(a + 1, vt) & 3)
      local attr = emu.read(a + 7, vt)
      local h = ({ 16, 32, 64, 64 })[((attr >> 4) & 3) + 1]
      local w = (attr & 1) + 1
      for line = y - top, y - top + h - 1 do
        if line >= 0 and line < 240 then cells[line] = (cells[line] or 0) + w end
      end
    end
    local r = {}
    for b = 0, 29 do
      local m = 0
      for line = b * 8, b * 8 + 7 do if (cells[line] or 0) > m then m = cells[line] end end
      r[#r + 1] = m >= 16 and "G" or string.format("%X", m)
    end
    srows[#srows + 1] = string.format("f%d %s", n, table.concat(r))
    if n == shi then
      local f = io.open(OUT .. "/sprlines.txt", "w"); f:write(table.concat(srows, "\n"), "\n"); f:close()
    end
  end, emu.eventType.endFrame)
end

--   TM2_POKE="17310:2020:08"  at that frame, OR a byte (hex) into a CPU address (hex); several joined by ;
local pokes = {}
for fr, a, v in (os.getenv("TM2_POKE") or ""):gmatch("(%d+):(%x+):(%x+)") do
  pokes[#pokes + 1] = { tonumber(fr), tonumber(a, 16), tonumber(v, 16) }
end

emu.addEventCallback(function()
  n = n + 1
  for _, p in ipairs(pokes) do
    if n == p[1] then emu.write(p[2], emu.read(p[2], emu.memType.pceMemory) | p[3], emu.memType.pceMemory) end
  end
  if n == FRAMES and wtype then watch_report() end
  if n % EVERY == 0 or n == FRAMES then
    local f = io.open(string.format("%s/f%06d.png", OUT, n), "wb")
    f:write(emu.takeScreenshot()); f:close()
  end
  if n >= FRAMES then
    -- TM2_PEEK="491B:60;E66E:40"  hex-dump CPU address ranges (hex addr:hex len) to OUT/peek.txt at the last frame
    local pf
    for a, l in (os.getenv("TM2_PEEK") or ""):gmatch("(%x+):(%x+)") do
      pf = pf or io.open(OUT .. "/peek.txt", "w")
      local t = {}
      for i = 0, tonumber(l, 16) - 1 do t[#t + 1] = string.format("%02X", emu.read(tonumber(a, 16) + i, emu.memType.pceMemory)) end
      pf:write(a, ": ", table.concat(t, " "), "\n")
    end
    if pf then pf:close() end
    -- TM2_DUMP="pceWorkRam,pceCdromRam,pceCardRam"  whole memory types to OUT/<type>.bin at the last frame
    for t in (os.getenv("TM2_DUMP") or ""):gmatch("%w+") do
      local b = {}
      for i = 0, emu.getMemorySize(emu.memType[t]) - 1 do b[#b + 1] = string.char(emu.read(i, emu.memType[t])) end
      local f = io.open(OUT .. "/" .. t .. ".bin", "wb")
      f:write(table.concat(b)); f:close()
    end
    if os.getenv("TM2_STATE") then  -- TM2_STATE=1: every emu.getState() key (CPU, VDC, VCE...) to OUT/state.txt
      local k, f = {}, io.open(OUT .. "/state.txt", "w")
      for key, v in pairs(emu.getState()) do k[#k + 1] = key .. " = " .. tostring(v) end
      table.sort(k); f:write(table.concat(k, "\n"), "\n"); f:close()
    end
    emu.stop(0)
  end
end, emu.eventType.endFrame)
