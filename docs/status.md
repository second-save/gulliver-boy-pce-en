# Status (2026-12-07)

- **Phase:** 1 (recon), main blockers solved. No build yet.
- **Existing translations:** none for the PC Engine CD version (2026-12-07 search: romhacking.net lists only the
  SNES game by Stealth/Dynamic Designs and the user's own Saturn patch).

## Done
- Repo set up (template, guard hook active, pre-commit runs tests/, shared Mesen linked, rom.sha1 pins the 11 files).
- Headless boot in Mesen: title, New Game, intro movies, classroom (states in work/emu, see AGENTS.md).
- Disc format: modules, resources, LZ modes 1 and 2 (docs/re/README.md, tools/lz.py, tools/gbdisc.py, tests/test_lz.py).
- Text: message banks found (tools/survey.py): 9,821 unique pages, 95% verbatim in the Saturn script, so the
  Saturn English (~/develop/gulliver-sat/text/*.json) can be reused for most of the game.

## Next
1. Resource chain end: learn the header entries' meaning (the walk runs past real resources in ~12% of cases).
2. LZ compressor for modes 1 and 2 + identity rebuild (repack every module, data track byte-identical or at least
   decoding identically), then the disc writer (2352-byte sectors, EDC/ECC) and size budget per 64-sector slot.
3. Text outside banks: names/menus in code and data (00-terminated Shift-JIS), and how the bank is addressed
   (by message index?) so that pages can grow.
4. Font and renderer: 12x12 System Card kanji (EX_GETFNT?) or own font; VWF plan (as Saturn: proportional, one
   byte per English character). Find the text window code by tracing a dialogue (need a scene with dialogue:
   the classroom teacher doesn't talk from class.mss; try the other students / leaving the room).
5. Map PCE pages to Saturn entries (verbatim pages: copy the English; the ~445 others: translate).
