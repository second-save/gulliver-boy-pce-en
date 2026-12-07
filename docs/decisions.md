# Decisions

PC Engine CD project (2026-12-07): copied from the Saturn project (~/develop/gulliver-sat/docs/decisions.md), whose
rulings carry over unchanged unless the user says otherwise. Glossary likewise copied from the Saturn repo.

The user asked for the work to run unattended with a report at the end (2026-11-27), so these are the
project defaults earlier translation projects settled on, applied without asking. Revisit any of them on request.

| Topic | Default applied | Alternatives |
|---|---|---|
| Names | 1995 Toei anime English spellings (Gulliver, Misty, Edison, Phoebe, Judau, Gecko) | Hepburn romanization (Jūdō…) |
| Honorifics | none; name order Western | keep -san/-sama |
| Abbreviations | none; fit text with the VWF and box/line changes first, abbreviate only as a flagged last resort | |
| Tone | idiomatic, natural English; jokes and wordplay keep their punch over literal meaning; character voices kept (rough innkeeper, etc.) | literal |
| Credits | left in Japanese unless they are plain text in the script | translate |
| Graphics text | in scope, but done after the script; listed in docs/re/graphics.md | |
| Release | patch + README only, never the game data; publish only on the user's say-so | |
| Fixed names (PCE) | replaced in their own slot (English + zero-width PAD up to the Japanese byte length), so pointers and 00-counting lookups both keep working; ~70 names longer than their slot are shortened in text/pce_names.json (e.g. Bondage Wax, Fire/Ice/Mind/Ward Tag, Decoy, status Psn/Po/Hex/KO/Daze, coin unit "G") | repack whole lists (needs the lookup code: not found yet) |
| Battle/inn lines (PCE) | 11 Saturn lines shortened ("The party won the battle!", "{a0}: critical hit!"...) in text/pce_only.json so modules fit without recompressing records of unproven format | recompress more records (risky) |
| Debug menus (PCE) | left Japanese (not reachable in normal play); the dev room reached after the ending IS translated | translate them too |
| Credits (PCE) | staff names translated where the Saturn script has them; centring spaces dropped when they do not fit | |
