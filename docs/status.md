# Status (2026-12-08, session 9 end)

- **Phase:** 7-8. `python3 -X utf8 tools/build.py` -> build/en (all text English except graphics and debug
  menus); warp tool works (tools/warp.sh); in-game QA: classroom, camp menu, a test battle. Next: shop/inn/save QA
  by warp, graphics text (see Next).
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
- (fixed in session 4) VWF builds went black: see below.

## Session 4 (2026-12-07)
- VWF works in-game (classroom dialogue, banner): three bugs fixed. (1) `wlalink -b` drops the empty space before
  the first byte, so every chunk was copied from the wrong offset: link with `-r` (whole banks). (2) $3664-$3683 is
  plane 3 of every tile ($8B13/$8B6D), kept filled by the window: never clear it. (3) an anonymous `bcc +` in the
  slot-skip loop jumped forward into `found`. Crash screens: BRK handler at $4CF0 prints and loops at $4D2D.
- `tools/build.py` -> build/en: all matched banks in English, every module fits. Modules that grow get their
  other LZ records recompressed (header-listed ones first, then unlisted mode 1/2 records that decode to their
  exact end: `gbdisc.lz_likely`, evidence not proof; build output lists them: 0x2042, 0x3542, 0x4002, 0x4022,
  0x4222, 0x4242, 0x4562, 0x4722, 0x4742 use 1-8 of them). Cold boot -> classroom English dialogue OK.
- Probes: tools/lua/lastpcs.lua (last 200 PCs before a stop range), readwatch.lua (reads/writes of a memory
  range), ramdump.lua prints PC/SP. zsh does not word-split `$r`: in loops use `${=r}`. macOS has no `timeout`.
- PCE-only messages: tools/near.py -> work/near.json (187 unique, with the closest Saturn entry).
- Fixed strings outside banks: tools/names.py (work/names.tsv; build.py applies it). Runs of Shift-JIS ending at a
  00 or a control code, in every resource and in the resident banks ($69-$6C, $70-$72, $6E/$6F raw on disc);
  the start is chosen by the translation (Saturn string with the same Japanese, or text/pce_names.json, which
  wins). 1-2 character strings only between 00/ASCII and 00 (code can look like them). Seen in-game: banner
  "School", party name, camp menu day/gold, settings screen. Character names: bank $6A pointer table at $9F29.
- Left Japanese in the menu: tab graphics (道具 ? ? 状態 ? 設定), window colour names (2-byte slots: 黒...).

## Session 5 (2026-12-08)
- PCE-only bank messages translated: text/pce_only.json keyed "0xSECTOR/res/msg" (first place a message
  appears; satmap.pce_only). 22,940 / 22,942 bank messages English (the 2 left are a false bank, 0x282/15).
  Entries with "override": true replace the Saturn English: battle template lines (0x4022/80-81, shared by every
  battle module) and two inn lines (0x2042/92) were shortened so every module fits.
- build.py recompresses only header-listed records now (no `lz_likely` step): unlisted mode 1/2 records may be
  read raw. Names patched INTO unlisted records are fine: their text exists only in the decoded data, so the game
  must decompress them (same LZ mode is kept).
- names.py: inline script strings are matched piece by piece against the Saturn entries cut at the same control
  codes (`segments`, `_skel`: same codes in the same order, else no match); starts tried at every lead byte.
  Hand entries in text/pce_names.json for pieces with no Saturn split (battle prompts "Which item?", the casino
  card game, battle debug names, the "Yet more futile fighting..." line split in 4 slots). Enemy names come from
  the Saturn list (e.g. "Killer Scorpio").
- Left Japanese on purpose: debug-only modules (debug village / test menus: 0x402, 0x442, 0x2c2, 0x382, 0x4c2,
  0x2e2, 0x302, 0x3c2, 0x3e82, 0x482, 0x282, 0x242...) and two credit/debug strings too long for their slot.
- Verified in-game (cold boot, build/en): classroom dialogue, banner, camp menu, settings screen. NOT seen yet:
  any battle, shop, inn, save screen, dev room, ending: no route past the classroom (scripted walking found the
  seat but the scene does not advance; the teacher is the robot on the right).

## Session 6 (2026-12-08)
- Warp tool: `tools/warp.sh CUE OUT MAP ENTRY [FRAMES] [KEYS]` cold boots and does the game's own map change
  (docs/re/README.md "Map changes"). Reached from a cold boot of build/en: debug world (map 0x20), battle test
  (0x36) and a test battle (TM2_JMP reroutes an NPC talk handler). Any map id + entry from the lib $24 calls works.
- Battle QA (test battle vs Tektites): messages English and fit one line; fixed the enemy letter suffix (full-width
  ＡＢＣＤＥ table -> " A B C D E": "Tektite B"). Field prompt "{a0}は どの{a1}を使う？" -> "{a0}: Use {a1}?"
  via context keys in text/pce_names.json ("0|は| ": short pieces between control codes, tools/names.py _ctx_key).

- Shop/inn/save QA by warp (Yugo Port, module 0x742: map 0x233 town, 0x236 item shop, 0x237 inn; walk up from the
  door ~95 frames, press i). Saving = the inn's morning prompt (no save in the camp menu). Fixed: names.py missed
  strings whose end hid behind a misaligned pair ("…ヤキ 00": END now overlapping; +579 strings English, none
  changed: Kabayaki, enemy names, newspaper headlines); shop "× 1" (the game prints half-width ASCII '.' as its ×:
  vwf.s sends it to a new × glyph in slot 0x2A, '…' moved to slot 0x3D); save-menu "はい" (" Yes": the cursor
  cell clips a first letter, the original pads with a space); status "バリア" -> "Shield"; casino
  "BIG&SMALL: play it?". The "LV 3 / place / 0:01" slashes are the original's.

- Session 7: leftover scans of the item list (0x5012: only byte noise left) and battle modules: added きらめいた
  "sparkled", 未熟者めが… "Greenhorn…", ゴールド "Gold". Ending by warp (map 0x750 entry $10 from the classroom:
  "Huh? Hey! Misty!..." -> San Marco dev room, narration English and fits); the developers walk around, none
  talked to yet (their messages: text/pce_only.json 0x2142/22-23, 0x3a02/81-83).

## Session 8 (2026-12-08)
- Graphics text: menu/shop/battle buttons redrawn in English (tools/gfx_labels.py, ported from the Saturn; same
  224-tile record, 0x6012 rec 10 + 0x5012 rec 9; tests/test_gfx.py). Seen on a cold boot: camp tabs, shop
  BUY/SELL/EXIT. docs/re/README.md "Graphics text".

## Session 9 (2026-12-08)
- Window colour names English (Black Blue Red Green Purple Gray): VWF dictionary code `$80 n` + the list window
  widened to the full screen width (docs/re/README.md "Graphics text"). Seen on a cold boot: list fits, choosing
  Red/Gray recolours the windows and the settings row shows the name.
- Menu cursor cells: the half-width space is 8 px again (was 4: first letters hid under the cursor, "alk Speed");
  the save prompt's " Yes" pad dropped. Seen: settings screen, inn Yes/No, morning save prompt.

- Real random battle reached by warp (cave map 0x24D, recipe in docs/re/README.md "Graphics text"): battle
  messages English ("Felinor fired an arrow!"), command row HAND ? ITEMS DEF RUN STATS matches the original's 6
  buttons. tools/boot.lua TM2_POKE takes `k` + a card RAM offset.

## Session 10 (2026-12-08)
- Menu fragments: a stale VWF half-column flag merged a label into the last text (status "HP"); battle STATS
  labels At Df / In Sp / Vi (commit 899777e).
- Movie subtitles (docs/re/README.md "Movies and subtitles"): 24 movies, 221 cues from the Saturn script, sprites
  in the black band under the picture. Seen: the whole intro (G01) subtitled, classroom sprites fine afterwards.
  Not seen yet: the other 23 subtitled movies (timings are picture-matched, offsets in text/fmv/Gxx.json).

## Session 11 (2026-12-09): v1.0 release prep
- Visual QA round (docs/visual-qa-brief.md, work/qa/): fixed the shop list (rows after the first started 8 px
  right: control code $64 now clears the VWF half-column flag), place-name banners centred (tools/names.py
  `banner`: leading spaces for the Japanese width), battle pop-ups and status icons redrawn (tools/gfx_battle.py,
  0x4022 res 63). Checked against the original: the camp STATS screen is that empty there too.
- Release: tools/make_patch.py (xdelta for Track 02 + zip with docs/release_readme.txt), README media in docs/media.
- Pop-ups were still Japanese in game: battles use the 3-plane copy in every map module (103), now all redrawn.
- QA round 2 (26 full-size sheets, work/qa/tour from tour3): all ok, qa_gate check passes on the release build.
- v1.0 published 2026-12-09 at github.com/second-save/gulliver-boy-pce-en.

## Session 12 (2026-12-26): v1.0.1 (built, not published) for GitHub issues #1 and #2
- #1 save slot prompt "Save here. Is that OK?" showed はい: the `"o|はい| "` context key (text/pce_names.json) was
  deleted in fab75d9 when its " Yes" pad was meant to be dropped; restored as "Yes" (inline `o はい o いいえ` in
  every map module's save script, decoded offsets 0x249/0x31c). Other `oはい` hits are debug modules only.
- #2 SETUP play time: the menu code (0x6012 rec 6 + 0x5012 rec 6, `ROR A / LDA #':' / BCC / LDA #' '`) blinks
  the colon to a half-width space = 8 px VWF cell vs 2 px ':' -> minutes jumped. build.py now loads ':' both ways
  (steady colon; no free ASCII slot for a 2 px blank).
- Seen on a cold boot (warp 237 10, walk up, mash i; camp menu -> SETUP): "Yes No" with cursor, steady "0:01".
  Test runs used a renamed cue (gbtest.cue) so the shared Mesen Saves/ .sav of this game was never touched.
- tools/make_patch.py VERSION 1.0.1, README patched hashes updated. Release zip in build/release, not published.

## Next
0. Watch the other subtitled movies (warp to their story points or play them in the player with TM2_JMP).
0. More QA by warp: battle submenus (HAND targets, ITEMS, STATS) from the cave battle, a story battle with a boss line, other towns' shops (prices/item lists), selling, the
   dev room staff talks (reroute a talk handler with TM2_JMP rather than chasing walkers); map ids/entries from the lib $24 call scan; NPCs by walking (tools/step.sh) or rerouted
   talk handlers (TM2_JMP, handlers from the module's event table).
0b. Graphics text: the "?" camp menu tabs, title, battle command icons.
   Saturn's tools/gfx_labels.py approach; PCE tiles in VRAM (dump with Mesen).

## Older next steps (sessions 1-3, mostly done)
1. Find the resource-chain parser by mode (the loader around $5060-$5108 dispatches on the mode byte; dump at
   work/emu/d17499/pceMemory.bin) -> correct record sizes for every mode -> true chain end and free space per module.
2. Growth: once the chain end is known, shift later resources (free space = 0xF800 - chain end?).
3. Dialogue renderer + font: find a reachable dialogue (talk to classmates: player must face an NPC; II = menu).
   Then VWF / 1-byte English encoding like the Saturn (lower-case ASCII = control codes, so map letters elsewhere).
4. Non-bank text: names/menus/location banners (fixed strings in code resources, e.g. 魔法学校 in 0x7C2 res 0).
5. Insert Saturn English into the matched banks (satmap.py en_pages) once the encoding exists; translate the rest.
