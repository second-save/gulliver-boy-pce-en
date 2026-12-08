#!/usr/bin/env python3
"""Redraw the Japanese menu/battle command buttons in English (docs/re/README.md "Graphics text").
Ported from the Saturn project (~/develop/gulliver-sat/tools/gfx_labels.py): the PC Engine button record has the
same 224 tiles in the same order, as PCE planar 4bpp tiles. It sits in two modules: 0x5012 record 9 and 0x6012
record 10 (LZ mode 2, not header-listed: the game decompresses it, the tiles exist only decoded).
A 3-column button is tiles s..s+5, column c = tiles s+2c (top) and s+2c+1 (bottom). The frame is kept; the inner
20x12 px are cleared and the word drawn in a 3x7 caps font, ink colour 7 on 1 (the original's own colours).
    labels(d) -> {(sector, record): new tiles}   (build.py rewrites those modules)
usage: gfx_labels.py OUT.png   preview of every button"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gbdisc
from vramtiles import png

RECORDS = ((0x5012, 9), (0x6012, 10))
INK, BG = 7, 1
# first tile -> English (3-column buttons only).
LABELS = {49: 'HAND', 55: 'RING', 61: 'COIL', 67: 'MAGIC', 73: 'SONG', 79: 'INFO', 85: 'ITEMS', 91: 'USE',
          97: 'EQUIP', 103: 'SKILL', 109: 'TRADE', 115: 'STATS', 121: 'SORT', 127: 'DEL', 133: 'FAIRY',
          139: 'SETUP', 145: 'DEF', 151: 'RUN', 196: 'INFO'}
# PCE differs from the Saturn from tile 202 on (a plain fill tile, no マップ button): not drawn.
# 190-194: a 3-column button (金 + ?), screen unknown on both versions: left Japanese.
# 157 is "？": already readable.
# Shop buttons (name table seen in the shop, VDP2 VRAM 0x44000): own columns s, s+2, then the third column of
# 使う/守る/捨てる (う/る + right frame). The shared column is left blank, so both buttons keep their word in
# the first two columns (14 px): hence DEF and DEL instead of GUARD and DROP.
SHOP = {178: ('BUY', 91), 182: ('SEll', 145), 186: ('EXIT', 127)}
# Storage buttons (screen not reached yet, layout read from the tiles): 与え = 163, 165 + a borrowed "る" column;
# 出す = 167, 169, 171 (own frame); 預け = 173, 175 + a column whose top is tile 177 ("る" + frame) and whose
# bottom is borrowed. The borrowed parts are taken to be "る" columns of 守る/捨てる/逃げる, so all three of
# those are kept blank (RUN too), and the words stay in the first two columns. Unverified on screen.
STORAGE2 = {163: 'GIVE', 173: 'PUT'}
NARROW = {s for _, s in SHOP.values()} | {151}

FONT = {  # 7 rows each, '#' = ink
    'A': ['.#.', '#.#', '#.#', '###', '#.#', '#.#', '#.#'],
    'B': ['##.', '#.#', '#.#', '##.', '#.#', '#.#', '##.'],
    'C': ['.##', '#..', '#..', '#..', '#..', '#..', '.##'],
    'D': ['##.', '#.#', '#.#', '#.#', '#.#', '#.#', '##.'],
    'E': ['###', '#..', '#..', '##.', '#..', '#..', '###'],
    'F': ['###', '#..', '#..', '##.', '#..', '#..', '#..'],
    'G': ['.##', '#..', '#..', '#.#', '#.#', '#.#', '.##'],
    'H': ['#.#', '#.#', '#.#', '###', '#.#', '#.#', '#.#'],
    'I': ['#', '#', '#', '#', '#', '#', '#'],
    'K': ['#.#', '#.#', '##.', '#..', '##.', '#.#', '#.#'],
    'L': ['#..', '#..', '#..', '#..', '#..', '#..', '###'],
    'M': ['#...#', '##.##', '#.#.#', '#.#.#', '#...#', '#...#', '#...#'],
    'N': ['#..#', '##.#', '##.#', '#.##', '#.##', '#..#', '#..#'],
    'O': ['.#.', '#.#', '#.#', '#.#', '#.#', '#.#', '.#.'],
    'P': ['##.', '#.#', '#.#', '##.', '#..', '#..', '#..'],
    'Q': ['.#.', '#.#', '#.#', '#.#', '#.#', '##.', '.##'],
    'R': ['##.', '#.#', '#.#', '##.', '#.#', '#.#', '#.#'],
    'S': ['.##', '#..', '#..', '.#.', '..#', '..#', '##.'],
    'T': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '.#.'],
    'V': ['#.#', '#.#', '#.#', '#.#', '#.#', '.#.', '.#.'],
    'U': ['#.#', '#.#', '#.#', '#.#', '#.#', '#.#', '.#.'],
    'X': ['#.#', '#.#', '#.#', '.#.', '#.#', '#.#', '#.#'],
    'Y': ['#.#', '#.#', '#.#', '.#.', '.#.', '.#.', '.#.'],
    'l': ['#.', '#.', '#.', '#.', '#.', '#.', '##'],  # narrow L (SEll)
    'Z': ['###', '..#', '..#', '.#.', '#..', '#..', '###'],
    '!': ['#', '#', '#', '#', '#', '.', '#'],
}


def text_px(word):
    """-> (width, set of (x, y) ink pixels), 1 px between letters."""
    pts, x = set(), 0
    for ch in word:
        g = FONT[ch]
        pts |= {(x + i, y) for y, row in enumerate(g) for i, c in enumerate(row) if c == '#'}
        x += len(g[0]) + 1
    return x - 1, pts


def set_px(t, cols, x, y, v):
    """cols: top tile of each 8x16 column of the button (the bottom tile follows it)."""
    i, bit = (cols[x // 8] + y // 8) * 32 + (y % 8) * 2, 0x80 >> (x % 8)  # planes 0/1 at +0/+1, 2/3 at +16/+17
    for p, o in enumerate((0, 1, 16, 17)):
        t[i + o] = t[i + o] | bit if v >> p & 1 else t[i + o] & ~bit


def get_px(t, cols, x, y):
    i, s = (cols[x // 8] + y // 8) * 32 + (y % 8) * 2, 7 - x % 8
    return sum((t[i + o] >> s & 1) << p for p, o in enumerate((0, 1, 16, 17)))


def draw(tiles, cols, word, last=21):
    """word centred in the 24x16 button, kept within x <= last; clears x 2..21 and redraws the frame
    columns of the columns it owns."""
    w, pts = text_px(word)
    assert w <= last - 1, f'{word}: {w} px > {last - 1}'
    x0, y0 = min(2 + (20 - w + 1) // 2, last + 1 - w), 4
    for y in range(2, 14):
        for x in range(2, 8 * len(cols) - 2 if len(cols) == 3 else 16):
            set_px(tiles, cols, x, y, INK if (x - x0, y - y0) in pts else BG)
        for x, v in ((0, 7), (1, 15), (22, 2), (23, 7))[:4 if len(cols) == 3 else 2]:  # kanji strokes ran into it
            set_px(tiles, cols, x, y, v)


def redraw(tiles):
    tiles = bytearray(tiles)
    assert len(tiles) == 7168, 'not the button tile record'
    for s, word in LABELS.items():
        draw(tiles, (s, s + 2, s + 4), word, 15 if s in NARROW else 21)
    for s, (word, _) in SHOP.items():  # own two columns only; the shared third one was cleared above
        draw(tiles, (s, s + 2), word, 15)
    for s, word in STORAGE2.items():
        draw(tiles, (s, s + 2), word, 15)
    draw(tiles, (167, 169, 171), 'TAKE')
    for y in range(2, 8):  # tile 177: top of 預ける's last column, "る" + frame -> blank + frame
        for x in range(16, 24):
            set_px(tiles, (0, 0, 177), x, y, {22: 2, 23: 7}.get(x, BG))
    return bytes(tiles)


def labels(d):
    out = {}
    for s, k in RECORDS:
        off, mode, cs = gbdisc.resources(d, s, s * 2048 + gbdisc.MODULE)[k]
        out[(s, k)] = redraw(gbdisc.decode(d, off, mode, cs))
    return out


def main():
    tiles = next(iter(labels(gbdisc.load()).values()))
    L = [(s, s + 2, s + 4) for s in sorted(LABELS)] + [(s, s + 2, o + 4) for s, (_, o) in SHOP.items()] + [(163, 165, 131), (167, 169, 171), (173, 175, 177)]
    w = len(L) * 28
    img = [[0] * w for _ in range(16)]
    for i, c in enumerate(L):
        for y in range(16):
            for x in range(24):
                img[y][i * 28 + x] = get_px(tiles, c, x, y) * 17
    png(sys.argv[1], [[p for p in r for _ in range(4)] for r in img for _ in range(4)])


if __name__ == '__main__':
    main()
