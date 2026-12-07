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
- Font: TODO (System Card 12x12 kanji ROM via EX_GETFNT likely, as in Tengai II).

## Emulator facts
- Title ~frame 1500; New Game at 3000 (`i`); intro movies (HuVideo) to ~17000; classroom (Magic School) at ~17580,
  player in the red-haired seat; no dialogue triggers next to the teacher (unknown trigger yet).
