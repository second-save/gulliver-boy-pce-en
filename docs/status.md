# Status (2026-12-07, session 1 end)

- **Phase:** 1-3 (recon done for text; identity/repack path proven on one resource). No English build yet.
- **Existing translations:** none for the PC Engine CD version (2026-12-07 search).

## Done
- Repo set up (template, guard hook, pre-commit runs tests/, shared Mesen linked, rom.sha1 pins the 11 files).
- Disc format, LZ modes 1/2 (decoder + compressor, `tools/lz.py`), modules/resources (`tools/gbdisc.py`),
  disc writer with EDC/ECC (`tools/disc.py`, self-check passes), tests/test_lz.py + tests/test_compress.py.
- Saturn reuse: `tools/satmap.py`: 22,679 / 22,942 bank messages (98.9%) match a Saturn entry by their Japanese;
  186 unique unmatched (some are false banks) -> work/unmatched.txt. English (1 byte/char) compresses ~14 KB
  smaller than the Japanese over all banks, but some modules grow by ~200 bytes.
- Repack proven in the emulator (tools/test_banner.py none|same|ascii -> build/banner-*): a resource recompressed
  in place boots and plays identically, IF (1) the stream is exactly the old length (`lz.compress(target=)`;
  zero padding after the stream = black screen: the chain is read without seeking) and (2) no reference points into
  never-written ring slots (the ring is not cleared between resources).
- The ASCII banner test ("Magic School" in place of 魔法学校, module 0x7C2 res 0 fixed string) boots but the banner
  is not drawn: that routine likely takes 2-byte Shift-JIS only.

## Module layout facts (docs/re/README.md)
- Each 64-sector slot = a 64 KiB module (first 32 sectors, loaded whole into card RAM $20000-$2FFFF = banks
  $78-$7F; RAM $2F800+ is reused after loading) + 64 KiB of other data (16-bit samples? not in ADPCM RAM).
- Only 101 modules end their chain with `00 00` inside 64 KiB: modes other than 1/2 are probably not
  "csize + stream" records, so the walk misreads them. Needed before resources can grow/move.
- Module loading does not use BIOS CD_READ ($E009 is only called for the boot program at sector $42): the game
  has its own CD streaming; `$4221` refills the raw reader from somewhere via far call `$4032`.

## Session 2 (2026-12-07)
- Record format, method byte, module count table (disc 0x2000) found: docs/re/README.md "Module loading".
- `lz.compress` now uses an optimal parse (0.979x Hudson's size) and can hit an exact length.
- `gbdisc.rewrite_module(iso, sector, {k: data}, max_count=)` rebuilds a chain and raises the count;
  tested in the emulator: classroom +1500 bytes, count 31 -> 32, RAM identical to the image, room plays normally.
- Room with the Saturn English (estimate, tools/satmap.py): every table module fits when its count is rounded up to
  a multiple of 4 sectors (same number of 8 KiB banks, the tested case), except 0x3542 (~2 bytes short: noise;
  recompress more records or trim). The 0x20-spaced modules from 0x4002 (battle?) are loaded another way: TODO.

## Session 3 (2026-12-07)
- Dialogue reached: classroom, walk to the left column, face up, `i` -> classmate (0x7C2 res 4 msg 3).
  `tools/route_talk.sh CUE OUT [X] [cold|STATE]`. Cold boots: empty backup RAM, never in parallel (every build
  shares one .sav name: a save moves the title cursor to Continue and breaks fixed-frame routes).
- Text engine documented (docs/re/README.md "Text engine"); ASCII already renders (8 px, 30 chars/line).
- VWF written: tools/vwf/vwf.s (wla-huc6280), tools/vwf_patch.py, encoding tools/en_encode.py (PCE slot layout),
  Saturn latin12 font; tests/test_vwf.py. tools/build.py inserts the Saturn English into every matched bank
  (22,679/22,942 messages; 16 modules do not fit yet: 0x2042, 0x3542 and 14 battle modules >= 0x4002).
- OPEN: VWF builds go black around frame 17000 (before the classroom); bisecting (tools/test_vwf_parts.py,
  test_vwf_ranges.py, tools/lua/execrange.lua). The location banner uses the half-width path ($8849, frame 17543).

## Next
1. Find the resource-chain parser by mode (the loader around $5060-$5108 dispatches on the mode byte; dump at
   work/emu/d17499/pceMemory.bin) -> correct record sizes for every mode -> true chain end and free space per module.
2. Growth: once the chain end is known, shift later resources (free space = 0xF800 - chain end?).
3. Dialogue renderer + font: find a reachable dialogue (talk to classmates: player must face an NPC; II = menu).
   Then VWF / 1-byte English encoding like the Saturn (lower-case ASCII = control codes, so map letters elsewhere).
4. Non-bank text: names/menus/location banners (fixed strings in code resources, e.g. 魔法学校 in 0x7C2 res 0).
5. Insert Saturn English into the matched banks (satmap.py en_pages) once the encoding exists; translate the rest.
