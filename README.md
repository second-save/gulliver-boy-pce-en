# Kuusou Kagaku Sekai Gulliver Boy (PC Engine CD): English translation

An unofficial fan translation of Hudson Soft's 1995 PC Engine Super CD-ROM² RPG *Kuusou Kagaku Sekai Gulliver Boy*
(空想科学世界ガリバーボーイ), based on the *Gulliver Boy* anime. The patch holds no game data: you need your own
dump of the Japanese disc (Rev 3).

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. A screenshot and
where it happened help most.

![Dialogue](docs/media/dialogue.gif) ![Intro movie with subtitles](docs/media/movie.gif)

| | |
|---|---|
| ![Title](docs/media/title.png) | ![Dialogue](docs/media/dialogue.png) |
| ![Shop](docs/media/shop.png) | ![Camp menu](docs/media/menu.png) |
| ![Battle commands](docs/media/battle.png) | ![Battle pop-up](docs/media/battle2.png) |
| ![Movie subtitles](docs/media/movie.png) | ![Movie subtitles](docs/media/movie2.png) |

## Translation status

| Part | Status |
|---|---|
| Story and dialogue | English (the whole script) |
| Menus, items, skills, enemies, places | English |
| Movies | English subtitles in the 24 movies with dialogue, drawn under the picture |
| Text drawn as graphics | English: menu, shop and battle buttons, battle pop-ups and status icons |
| Title screen | English in the original |
| Logos, copyright screen | Japanese, left as drawn |
| Debug menus | Japanese (not reachable in normal play) |

Names follow the 1995 Toei anime's English spellings (Gulliver, Misty, Edison, Phoebe, Judau, Gecko); no honorifics.
The script is the one from the [Saturn translation](https://github.com/second-save/gulliver-boy-saturn-en): the PC
Engine game is the same story, and almost all of its text matches the Saturn script.

## Patching

Download the release zip: one xdelta patch plus `README.txt` with step-by-step instructions. Only Track 02 (the data
track) changes. Apply the patch to it with any xdelta3 patcher (Delta Patcher, xdelta UI, or
`xdelta3 -d -s ORIGINAL PATCH OUTPUT`), put the result in place of Track 02 under the original file name, and load
the original `.cue`.

Base image (Redump, BIN/CUE): `Kuusou Kagaku Sekai Gulliver Boy (Japan) (Rev 3) (Track 02).bin`, 501,841,536 bytes,
CRC32 67289f7b, SHA-1 4d4ff6f8fa1202b8dd2a799b21a0553b6ef2ab6d. Patched (v1.0.1): CRC32 c48b85ca, SHA-1
27370babe9c8577c505da8f247abc6805daa80d9. MD5s are in the zip's README.

Needs a Super CD-ROM² System Card 3.0, like the original. Tested in Mesen 2. Start a new game: savestates made
before patching keep the old code and won't show the translation.

## Known issues

- Movie subtitles are timed from the Saturn version's subtitles, matched to these movies by picture: a line can
  stay up a moment into the next shot.
- The copyright screen, logos and hidden debug menus are still in Japanese, by choice.

## What's here

| Path | What it is |
|---|---|
| `text/` | PC Engine-only text (`pce_only.json`, `pce_names.json`) and movie subtitle timings (`fmv/`). The rest of the English comes from the Saturn project's script. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: disc and module tools, text insertion, the variable-width font and movie-subtitle code (`tools/vwf/`), patch maker. |
| `tests/` | Checks run before every commit. |
| `docs/re/` | Reverse-engineering notes (disc, modules, text engine, VWF, movies). |
| `docs/decisions.md`, `docs/status.md` | Rulings with their reasons; progress notes. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |

## Building from source

Needs Python 3, `xdelta3`, `wla-huc6280`/`wlalink` (WLA-DX), the original disc in the folder named in `rom.sha1`,
and a checkout of the Saturn project at `~/develop/gulliver-sat` (the English script).

    python3 tools/bin2iso.py "<Track 02>.bin" work/t02.iso
    python3 -X utf8 tools/build.py                                    # -> build/en (cue + patched Track 02)
    for t in tests/test_*.py; do python3 -X utf8 $t || break; done    # all must pass
    python3 tools/make_patch.py                                       # -> build/release

## Credits

- Translation, hacking and testing: Antoine Clerc-Renaud (second-save).
- Made with the help of AI (Anthropic's Claude) for reverse engineering, tools, translation drafts and review.
- English font drawn for this patch, public domain (CC0).

*Kuusou Kagaku Sekai Gulliver Boy* belongs to Hudson Soft and its other rights holders. This is an unofficial,
non-commercial fan work, not affiliated with or endorsed by them. No pre-patched images, please.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/second_save)

## Licence

Tools and docs: MIT (see LICENSE). The English font is public domain (CC0). The game itself is not included.
