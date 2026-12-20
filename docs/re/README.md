# Gulliver Boy (PC Engine Super CD-ROM², Rev 3): reverse-engineering notes

## Disc
- Track 2 = MODE1/2352 data (2:74 pregap inside the .bin = 224 sectors), tracks 3-9 CD audio, track 10 = a second
  data track (backup copy; differs from track 2 from byte 0x881). `tools/bin2iso.py` -> `work/t02.iso` (213,144 sectors).
- Sector 0: Hudson copyright text (Shift-JIS). Sector 1: IPL header ("PC Engine CD-ROM SYSTEM ... Gulliver Hudson").
- System Card 3.0 (Super CD-ROM²): game data loaded into card RAM banks $68-$7F.

## Modules (`tools/gbdisc.py`)
Modules start on 64-sector (128 KiB) slots from sector 0x242 (some on 0x20-sector boundaries: 0x2E2 is a false hit
of the header pattern). 312 header-pattern hits.
- Header: u16 LE length n, then (n-2)/3 entries of 3 bytes (`45 02 01` = id, type?, resource number), then `FF FF`.
  The entry count is smaller than the resource count (classroom 0x7C2: 4 entries, 7+ resources). Meaning: TODO.
- Resources follow back to back: u16 LE `csize` (counts the mode byte + stream), u8 mode, stream.
  Walk until csize 0/FFFF or the slot end.
- Mode 1 = LZ, mode 2 = dual LZ (see below); other modes (3, 4, 5, 6, 8, 9 ...) not decoded yet (graphics/ADPCM?).
- Loader (classroom, frame ~17500): $5060-$5108 in the bank mapped at $4000; `JSR $3A19` + 3 inline bytes is a far
  call; for a code resource the first two decoded bytes are the size, the rest is copied to $8000 (MPR4 = $F093).

## Module loading and records (2026-12-07, session 2; code in bank $6A = card RAM $4000-$5FFF, dump d17499)
- Module i (0x40-slot area) = sectors `i*0x40 + 2`, loaded count = byte i of the table at **disc offset 0x2000**
  (boot program, RAM $267C; ~0xF9 entries; read by $3BDB/$5801/$5B5A). The classroom is i = 0x1F (0x7C2, 31
  sectors, destination bank $78 chosen by the caller via zp $00,X). Count = the chain's length in sectors for
  every checked module. Raising a count works (classroom 31 -> 32 with a grown chain: RAM matches the disc image).
  The loader copies through the **Arcade Card** ports ($1A00, $1A30-$1A39; $5B80-$5C3B): Mesen emulates one.
- Modules at 0x4002+ sit on 0x20-sector spacing and are not described by this table (battle?): TODO.
- Records (seek: far call 05/01 = $90B4): every record is u16 size + size bytes; size 0 ends the chain; the
  module header is record 0, so the header's resource numbers are 1-based record indexes. Header entry = u16 id
  (the loader compares $97/$98) + record number.
- Opening a record for reading (far call 07/00 = $8008): first byte = method < 5 -> $4015 jumps to: 0 raw ($4141),
  1 LZ ($4188), 2 dual LZ ($41D2), 3 ($4144) and 4 ($4160) bit-stream decoders (not decoded). Ring write positions
  and pending copies are reset, **the rings are not cleared**. Records read through 06/00 only have no method byte:
  a record starting with 01/02 is not necessarily LZ. Certainly LZ: header-listed records with method 1/2 and the
  message banks (validated by content).

## LZ (`tools/lz.py`), reader `$4015` (live code; `$4129` = raw byte from ($6E), refills a 256-byte buffer at $2C47?)
- 256-byte ring cleared to 0, write position 0. Flags MSB first, 1 = literal. Reference = 1 byte absolute ring
  offset + 4-bit length (+2); lengths packed two per byte, high nibble first, byte read when the first is needed.
  Same codec as Tengai Makyou II (its write position starts at $EF).
- `$4015` is self-modifying: it alternates between decoder B ($41D2, ring $5F00) and decoder A ($4183, ring $5E00).
  Mode 2 = both: even output bytes from B, odd from A; each its own ring/write position/pending copy, the raw stream,
  flag bits and length nibbles shared. For Shift-JIS, lead and trail bytes land in different rings.
- Verified: 1,023+ mode 1/2 resources consume exactly csize-1 stream bytes; the classroom code resource matches
  card RAM $A000 byte for byte (dump at class.mss).

## Text
- Shift-JIS with the Saturn port's control codes (ASCII letters: `n` newline, `zNN` speed, `o` choice, `cD` colour,
  `aD` variable, `gNN` glyph, `{NNN` item name, `k1`... see ~/develop/gulliver-sat/docs/re/script.md).
- Message bank (a whole resource): `message* 00`; message = u8 page_count, then pages: u8 len, len bytes of text
  (no 00 after a page, unlike the Saturn). `tools/survey.py` finds 872 banks, 25,444 pages, 9,821 unique (314,507
  JP chars); 9,376 of them (95%) are verbatim Saturn pages.
- Not yet covered: text outside banks (item/enemy/spell names, menus: plain Shift-JIS in code/data, e.g. the item
  prompt strings at disc 0x2802E56, 00-terminated, `k1c5`/`a0` codes), the ~445 PCE-only pages, graphics text.
## Text engine (bank $6B, card RAM, mapped at $8000; on disc raw at 0x25000; dump work/emu/dd = dialogue open)
- `$8563` draws the string at `$E000,Y`: 00 ends; < $60 half-width ASCII: `$84` bit 6 set -> software 8 px font
  (`$8588`: A-$20 -> `$8657` -> `$8849`), clear -> pre-loaded VRAM tiles (`$8826`); $60-$7F control codes via
  `JMP ($8790,X)`; >= $80 Shift-JIS -> `$88ED`: BIOS EX_GETFNT 12x12 (`$E060`, zp $FF = 1) into `$3644`.
- Bitmap text: every 8 px column of a window gets its own tile pair (top, top+$10 words) from a per-window pool
  (`$87C4`, BRK "KANJI_OVERFLOW" when `$F01E` reaches `$EDFD`); `$85` = next fresh column, `$86` = row, `$82` =
  window, `$84` bit 4 = column `$85`-1 half filled (kanji = 12 px = 1.5 columns), `$F08A/B` = that column's tile.
  `$8B13 X` writes buffer column X as a fresh tile, `$8B6D X` ORs it in (reads VRAM back), `$8A25` sets the BAT
  cell. Colour = `$84` bits 0-2 (self-modified STA/STZ per plane), plane 3 = shadow buffer `$3664` (`$83` bit 6).
- Dialogue window: `$83` = $1A (no shadow), `$84` = $47; 30 columns (240 px), 3 lines; Japanese lines <= 228 px.
- Half-width font = system chain records 3 (2 tile indexes per char) and 4 (1bpp 8x8 tiles), fetched with
  `$8022 A` (record A of the chain at bank `$68+$EDF8` = $74, disc 0x3009000 = module 0x6002+0x10 sectors).
- Resident bank $70 (`$6000`) = module 0x6002 (boot loads 12 sectors at 0x6002 into bank $70, 16 at 0x6012
  into $74, 8 at 0x6032 into $6E: loader `$92DF` = base + $6000 sectors). Its padding $7EEB-$7FFF is FF.
  Disc copies at 0x5002/0x5012 differ and are never loaded (boot -> classroom trace).

## VWF (`tools/vwf/vwf.s`, `tools/vwf_patch.py`, encoding `tools/en_encode.py`)
- Hook at `$856D` (bytes >= $80): $A0-$DF and $EB-$FF are English, slot = byte & $7F; the old half-width
  routines (`$8849-$88E7`, `$8AB8-$8B12`, only caller `$8658`) are replaced, half-width ASCII c draws slot c
  (space: slot 1, 8 px); `$80 n` draws dictionary word n (`vwf_patch.WORDS`, for 2-byte slots);
  draw/state code in bank $70's padding at `$7EF0`. Font = Saturn's hand-drawn latin12 in records 3 (128 header
  bytes: advance<<4 | first row) and 4 (ink rows, bit 0 = last row), both chain copies.
- Fill state: v_cur (pixels used in column `$85`-1), valid while `$84` bit 4 is set and `$85` = v_col;
  otherwise 4 (after a kanji) or 0. No drop shadow (shadow plane cleared).

## Map changes, warps, debug world (session 6, `tools/warp.sh`, options in `tools/boot.lua`)
- Far call `JSR $3A19 .db 83 LIB FN`: library LIB (bank from $2B82,X, table $2BC2/$2C02), function FN.
- Map change = lib $24 fn 0: `LDA #$33 STA $F8`, X/Y = map id (16-bit resource id = a module header entry), A =
  entry point ($10, $12, $21...). 1,634 such calls (scan: far calls with LIB 24). Title New Game = lib $24 fn $0C
  (map 0x245 = classroom, called at cold-boot frame ~2740; it also starts the game, so redirecting it skips setup).
- Resource request: $4FC9/$4FEE (bank $69) with $97/$98 = id; the directory at bank ($04) $B800 + id*2 gives module
  index + record. Module loader $9241 (bank $6A) A = module index, $3882,X = module in slot X.
- Map main loop: $428D-$429B (bank $69): JSR $4505 (vsync), $2B80 != 0 leaves, JSR $47E2 (tasks). TM2_GOTO /
  TM2_CALL inject a far call there through a stub at $3FE0 (unused RAM).
- Debug maps: 0x20 entry $10 = "田辺氏ワールド" (module 0x402, DEVMAP0: NPCs warp to every area with story states);
  0x36 = battle test (module 0x4C2). Its event table (code + 4: type $41 = talk handler) gives the old man $8124
  (back to DEVLOP0) and an NPC $8156 = battle menu: lib $35 fn 1, A = 0/1/2 (it crashes when injected from the main
  loop: it needs the NPC's task). Rerouting the old man's handler with TM2_JMP starts a test battle.
- Battle test mode shows debug menus (終わる/戦う, 勝ち/負け/逃げる) in every battle module: debug only, left Japanese.
- Battle modules are copied to Arcade Card RAM early: a savestate of an older build keeps the old battle text, so
  warp from a cold boot (`tools/warp.sh` does).

## Graphics text (session 8)
- Menu/battle/shop buttons: one 224-tile record (7,168 bytes, LZ mode 2, not header-listed), same tiles and order
  as the Saturn's SYSDATA chunk: 0x6012 record 10 (live, loaded to VRAM tile $2C0) and 0x5012 record 9 (unused
  copy). 3-column buttons at tiles 49..157 + 196 (説明); shop 買う/売る/やめる = 178/182/186 + a borrowed column.
  Unlike the Saturn, tile 202 is a fill tile (no マップ button). 190-194 (金 + ?) unknown, left Japanese.
  `tools/gfx_labels.py` (ported from the Saturn) redraws them; build.py applies it. `tools/vramtiles.py` renders
  VRAM/record tiles (pairs layout for 8x16 columns).
- Seen on screen (cold boot): camp tabs ITEMS ? ? STATS ? SETUP, shop BUY SELL EXIT, battle command row
  HAND ? ITEMS DEF RUN STATS (original 左手 ? 道具 守る 逃げる 状態: the "?" is the original's).
- Real battle recipe (session 9): `tools/warp.sh CUE OUT 24d 10 450` (module 0x782 = maps 0x24D-0x251, a cave),
  then from its warp.mss `TM2_KEYS="10-200:up;210-400:down;410-600:up"` (current build: every range +31 frames, see
  below) -> "Felinor appeared!" at ~560; in battle
  only short presses register (`TM2_MASH="i:700-920:60"`, held keys are ignored); the command row shows at ~1900
  with `TM2_MASH="i:1300-2600:90"` from frame 925. Same frames on the original disc.
- The battle-test map's (0x36) battles are demo battles ("模範バトル"): its map event type $10 ($8C5B, looked up by
  the dispatcher at $5189 in bank $69) shows the debug menus instead of the command row; poking the table after
  the battle starts does nothing (looked up earlier). Use the cave above for real battles.
- Window colour names (黒 青 赤 緑 紫 灰): inline option list in 0x6012 rec 6 (`06 12 19 04` = window x, y, width,
  height in cells, then `k1o黒do青do...` then 4 zero bytes, 6 handler pointers, code): 2 bytes per name. Done
  (session 9) with the VWF dictionary code `$80 n` (word at offset n of the table `words` in chunk C,
  `vwf_patch.WORDS`) and the window widened to 0,18,32,4: items are laid out one after another (cursor cell +
  word), at columns 1, 5, 10, 15, 21, 27. Title logo kept as drawn (as on the Saturn).
- Menus print a half-width ASCII space as each item's cursor cell; the VWF draws it as slot 1, a blank 8 px cell
  like the old font (a 4 px space put every first letter under the cursor: "alk Speed").

- Battle pop-ups/icons (session 11): 24 sprite patterns at VRAM $90-$A7 (ミス! 魅 ショ|ック!! GO|OD! arrow 酔 毒 眠 盲
  黙 氷 燃 早 体 攻 防 運 賢). The game decodes them from a 3-plane LZ copy in **every map module** (103 copies, header
  18 00 07); module 0x4022 res 63 holds a 4-plane copy that is not what battles show. tools/gfx_battle.py redraws all.
- Random encounters shift when a map module's bytes change (load timing feeds the RNG): re-find the recipe's key
  offset (a cold warp + up/down from frame 10+d; d = 31 gave a battle after the pop-up change).
- Text control code $64 sets the position without clearing $84 bit 4; the next code then skips a column when the
  bit is set. Narrow English leaves it set at line ends, so the VWF's ctrl hook clears it on $64.
- Place-name banners are centred by the game for the Japanese length (12 px a character from a fixed start):
  tools/names.py pads English with leading spaces (lone 00-delimited strings of 6+ bytes).

## Movies and subtitles (session 10; `tools/huvideo.py`, `tools/fmv_align.py`, `tools/movsub.py`, `tools/vwf/movsub.s`)
- 38 HuVideo movies (scan for "HuVideo\0"): header +16 frames, 192x112, +24 = 6 vsyncs a frame. Header sector:
  32 bytes then zeros, 3 more zero sectors; the stream starts 4 sectors on, 6 sectors a frame (tiles 0x2A00, 16
  palettes 0x200, palette nibbles 168 high-first, OKI ADPCM 16 kHz). Movie i = Saturn G{i+1:02d} (i 0-33), 34 = OPN.
- Both players load to $4800-$57FF in bank $69. Arcade Card: raw sectors 0x102-0x103, $50B6-$54B6 free.
  Header read `$49A8 a9 01 85 f8 / $49B0 JSR $5579` into Arcade RAM 0 (port 0). Frame counter `$75/$76`, end
  `$77/$78`. IRQ new-frame path at $4DC1. Video BAT rows 7-20; all 16 BG palettes used; sprites free.
- Super CD without Arcade Card: sectors 0x202-0x203. The count at $49B2 feeds CD_READ into the bank
  already mapped at $8000. Hook $49BE after the error check, then replay LDA $8010 on both paths.
  Keep the fade routine through $50D8 intact. Code starts at $50DA, state at $54B6. The frame IRQ
  at $4D98 calls $4FB1 and $4EFC. To test a movie, break at $4994 in this player and set $206A-$206C
  to the three sector bytes from the desired four-byte entry at $48D6 (ID followed by little-endian LBA).
- Subtitles: the header read takes 4 sectors (our data in the 3 free ones: cues, wrapped lines, per-movie glyphs),
  copied to VRAM $4000-$4FFF; at a cue start one line a frame is drawn into a buffer at $4228 (zero block of the
  sector loaded at $4000) and uploaded as sprite cells at VRAM $7000, SATB $7F00, sprite palette 0 colour 1 white.
  Movies without cues (OPN: its logo is sprites) leave VRAM alone. The game sets its own SATB after a movie.
- Cue times: Saturn cues placed by picture matching (`fmv_align.py`, numpy venv): text/fmv/Gxx.json (PCE frames).
- wla-huc6280 assembles `$0002` as zero page (= RAM $2002 on the HuC6280): VDC ports need `$0002.w`.

## Emulator facts
- Title ~frame 1500; New Game at 3000 (`i`); intro movies (HuVideo) to ~17000; classroom (Magic School) at ~17580,
  player in the red-haired seat; no dialogue triggers next to the teacher (unknown trigger yet).
