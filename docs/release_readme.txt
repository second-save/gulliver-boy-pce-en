Kuusou Kagaku Sekai Gulliver Boy (PC Engine Super CD-ROM2) - English translation patch v{version}
==================================================================================================

An unofficial fan translation of Hudson Soft's 1995 PC Engine CD RPG "Kuusou Kagaku Sekai Gulliver Boy",
based on the anime "Gulliver Boy". This patch contains no game data: you need your own copy of the
Japanese disc (Rev 3). Do not ask for, or share, pre-patched images.


WHAT IS TRANSLATED
------------------
  Story and dialogue ................ English (the whole script)
  Menus, items, skills, enemies ..... English
  Movie subtitles ................... English subtitles in the 24 movies with dialogue
  Text drawn as graphics ............ English (menu, shop and battle buttons, battle pop-ups and
                                      status icons)
  Title screen ...................... already English in the original
  Logos, copyright screen ........... left as drawn (Japanese)
  Debug menus ....................... left in Japanese (not reachable in normal play)

Names follow the English spellings of the 1995 Toei anime (Gulliver, Misty, Edison, Phoebe, Judau, Gecko).
No honorifics; Western name order. The script is shared with the Saturn translation by the same author.


HOW TO PATCH
------------
You need the Redump dump of the disc (BIN/CUE, one .bin per track). Only Track 02 (the data track)
changes; the audio tracks and the .cue file stay as they are. Check your Track 02 against the hashes at
the end of this file first. If you have a CHD, turn it back into BIN/CUE first
(chdman extractcd -i game.chd -o game.cue), or use your original BIN/CUE.

1. Copy the whole game folder (all .bin files and the .cue) somewhere new, to keep the original safe.
2. Apply the patch to Track 02 with any xdelta3 patcher:
     - Windows: Delta Patcher, or xdelta UI
     - macOS / Linux: xdelta3 on the command line, for example
         xdelta3 -d -s "Kuusou Kagaku Sekai Gulliver Boy (Japan) (Rev 3) (Track 02).bin" \
             "Gulliver Boy EN (Track 02).xdelta" "patched.bin"
3. In the copied folder, replace the original Track 02 .bin with the patched file, under the SAME file
   name as the original Track 02 (the .cue file refers to it by name).
4. Load the .cue in your emulator, or convert it as usual (CHD: chdman createcd -i file.cue -o file.chd).


PLAYING
-------
- Needs a Super CD-ROM2 System Card (3.0), like the original. Tested in Mesen 2 (Arcade Card emulated).
- Start a new game. Emulator savestates made before patching will not show the translation: they keep
  the old game code in memory. In-game saves (backup RAM) are fine.
- After New Game the story opens with a long movie (about 4 minutes), now subtitled.


KNOWN ISSUES
------------
- Movie subtitles are timed from the Saturn version's subtitles, matched to the PC Engine movies by
  picture; a line can stay up a moment into the next shot.
- The copyright screen, the logos and the hidden debug menus are still in Japanese (by choice).
Please report anything else (with a screenshot and where it happened).


CREDITS
-------
- Translation, hacking and testing: Antoine Clerc-Renaud (second-save)
- Made with the help of AI (Anthropic's Claude) for reverse engineering, tools, translation drafts and
  review.
- English font: drawn for this patch (public domain).
- Kuusou Kagaku Sekai Gulliver Boy belongs to Hudson Soft and its other rights holders. This patch is
  an unofficial, non-commercial fan work, not affiliated with or endorsed by them.
- Support: https://ko-fi.com/second_save


FILE HASHES
-----------
{hashes}
