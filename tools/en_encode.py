#!/usr/bin/env python3
"""English text encoding for the Gulliver Boy VWF patch (see docs/re/encoding-en.md).

One byte per character, in bytes the game never uses as Shift-JIS lead bytes:
  0xA0-0xDF  <pad> space A-Z a-z 0-9
  0xEB-0xFE  . , ! ? ' " - : ; ( ) … & / % + “ ” ‘ é      (’ is encoded as ')
Every scanner in the game treats a byte >= 0x80 as the first half of a 2-byte character, so an
English run must have an even length: encode_text() appends the zero-width <pad> (0xA0) when needed.

    encode_text(s) -> bytes     plain text only (no control codes); raises ValueError on other chars
    measure(s) -> int           rendered width in pixels
    decode_text(b) -> str       inverse of encode_text (pads dropped)
"""
import os

FONT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vwf', 'latin12.txt')
PAD = '<pad>'
# PC Engine layout (differs from the Saturn's): byte = glyph slot | 0x80, slots 0x20-0x5F and 0x6B-0x7F (bytes
# A0-DF, EB-FF: never Shift-JIS lead bytes the game uses). Slots 0x20-0x5F follow ASCII where ASCII has the
# character, because the game's half-width ASCII path draws ASCII code c with slot c (tools/vwf/vwf.s).
# '×' in slot 0x2A: the game prints half-width ASCII '.' as its × (shop "× 1"; the old font drew × there), and
# tools/vwf/vwf.s sends ASCII '.' to this slot; English '.' (byte 0xAE) keeps slot 0x2E
SLOTS = {' ': 0x20, PAD: 0x24, '…': 0x3D, '×': 0x2A, '“': 0x3C, '”': 0x3E, '‘': 0x40, 'é': 0x23}
SLOTS.update({c: ord(c) for c in '!"\'()+,-./0123456789:;?%&ABCDEFGHIJKLMNOPQRSTUVWXYZ'})
SLOTS.update({c: s for c, s in zip('abcdefghijklmnopqrstuvwxyz', [*range(0x5B, 0x60), *range(0x6B, 0x80)])})
CHARSET = list(SLOTS)
CODES = [s | 0x80 for s in SLOTS.values()]
assert len(set(CODES)) == len(CHARSET) == 85 and all(0xA0 <= b < 0xE0 or b >= 0xEB for b in CODES)
ENC = dict(zip(CHARSET, CODES))
ENC['’'] = ENC["'"]
DEC = {v: k for k, v in zip(CHARSET, CODES)}

# Box geometry (pixels). Dialogue window: 30 cells of text (240 px). The Japanese never exceeds 19 x 12 = 228 px
# (29 cells); the engine allocates 2 tiles per 8 px column from a per-window pool sized for the Japanese and BRKs
# with "KANJI_OVERFLOW" when it runs out, so English stays <= 232 px (29 cells) per line as on the Saturn.
BOX_WIDTH_PX = 232
LINES_PER_BOX = 3          # Japanese pages have at most 3 lines, as on the Saturn
LINE_HEIGHT_PX = 16
JP_GLYPH_PX = 12           # advance of an untranslated Shift-JIS glyph (half-width ASCII: 8)


def load_font(path=FONT_FILE):
    """{char: (advance, [12 row strings])} from the hand-drawn font file."""
    font, cur = {}, None
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line or line.startswith('#'): continue
        if ':' in line and line.split(':', 1)[0].replace('-', '').isdigit():
            rows, pat = line.split(':', 1)
            a, b = (int(x) for x in rows.split('-')) if '-' in rows else (int(rows),) * 2
            for r in range(a, b + 1): cur[1][r] = pat
            continue
        ch, adv = line.rsplit(' ', 1)
        ch = {'<sp>': ' '}.get(ch, ch)
        cur = font[ch] = (int(adv), [''] * 12)
    for ch, (adv, rows) in font.items():
        assert all(len(r) <= max(adv - 1, 0) for r in rows), f'glyph {ch!r} wider than advance-1'
    return font


WIDTH = {ch: adv for ch, (adv, _) in load_font().items()}
WIDTH['’'] = WIDTH["'"]


def encode_text(s):
    try:
        out = bytes(ENC[c] for c in s)
    except KeyError as e:
        raise ValueError(f'character {e.args[0]!r} not in the English font') from None
    return out + bytes([ENC[PAD]]) if len(out) % 2 else out


def decode_text(b):
    return ''.join(DEC[x] for x in b if x != ENC[PAD])


def measure(s):
    return sum(WIDTH[c] for c in s)


if __name__ == '__main__':
    import sys
    s = ' '.join(sys.argv[1:]) or 'Hello, Gulliver! “It’s café time…”'
    print(encode_text(s).hex(' '), measure(s), 'px')
    assert decode_text(encode_text(s)) == s.replace('’', "'")
