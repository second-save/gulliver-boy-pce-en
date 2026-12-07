# Kuusou Kagaku Sekai Gulliver Boy (PC Engine Super CD-ROM², Hudson 1995, Rev 3) English translation

Skill: translate-retro-game (`~/.claude/skills/translate-retro-game`; `python3 tools/skill.py` prints it). Read it
before disc, text or QA work. Sister project: the Saturn port, finished and released, in `~/develop/gulliver-sat`
(its English script, glossary and decisions are the source for this one: 95% of the PCE pages are verbatim there).

Read `docs/status.md` first, then `docs/decisions.md` before asking the user anything.

## Commands (repo root, python3 -X utf8)
- Data track to 2048-byte image: `python3 tools/bin2iso.py "<Track 02>.bin" work/t02.iso` (track 10 = backup copy, differs).
- Modules/resources: `python3 tools/gbdisc.py ls` / `dump SECTOR IDX`. Text survey: `python3 tools/survey.py` -> work/survey.tsv.
- Check: `for t in tests/test_*.py; do python3 -X utf8 $t || exit 1; done` (pre-commit runs it).
- Emulator: shared Mesen at `tools/mesen` (symlink to ~/develop/tools/mesen; never download another copy).
  `TM2_FRAMES=n TM2_KEYS="300-305:run;..." TM2_LOAD="frame:/abs/x.mss" TM2_SAVE=... tools/run_emu.sh CUE OUTDIR`
  (env prefix TM2_ kept from the Tengai II harness; options at the top of tools/boot.lua). RAM dump:
  `GB_STATE=x.mss GB_FRAMES=n GB_OUT=dir Mesen --testRunner CUE tools/lua/ramdump.lua`; `tools/rammap.py DIR`.
  run_emu.sh deletes only this game's .sav in the shared Saves/.
- Disassembly: `python3 tools/dis6280.py DUMP.bin ADDR ADDR [COUNT]`.
- Warp (debug tool): `tools/warp.sh CUE OUTDIR MAP ENTRY [FRAMES] [KEYS]` (cold boot + map change; maps and the
  test-battle recipe in its header and docs/re/README.md "Map changes").

## Paths
- Original disc (never modified): `Kso-Kagaku-Sekai-Gulliver-Boy_TurboGrafx-CD_JA_Rev-3/` (hashes in rom.sha1).
- RE notes: `docs/re/README.md`. Savestates: `work/emu/*.mss` (classroom: class.mss @34800, pre-classroom f17000.mss).

## Rulings
- Edit source files only with the file-edit tool (the guard hook blocks sed -i / heredocs / python -c rewrites).
- Pad buttons in Mesen PCE: i, ii (II opens the camp menu), select, run, up/down/left/right.
