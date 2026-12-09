"""Battle pop-ups and status/stat icons in English (ported from the Saturn's tools/gfx_battle.py).

Module 0x4022 (shared battle code) resource 63, LZ: 3 header bytes + 24 sprite patterns 16x16 (VRAM patterns
$90-$A7, 4 planes of 16 words, bit 15 = left pixel). $93 = damage digits, $98|$99 = GO|OD! (already English),
$9A = the stat arrow; the rest are Japanese. Words use gfx_labels' 3x7 caps font: ink = the tile's brightest index,
outline index 2, like the original pop-ups (ミス! at rows 2-10)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gbdisc  # noqa: E402
from gfx_labels import text_px  # noqa: E402

RES = (0x4022, 63)
HEAD, OUTLINE = 3, 2
ICONS = {0x94: "MISS", 0x95: "LOVE", 0x9B: "DRNK", 0x9C: "PSN", 0x9D: "DOZE", 0x9E: "DARK", 0x9F: "HUSH",
         0xA0: "ICE", 0xA1: "BURN", 0xA2: "SPD", 0xA3: "VIT", 0xA4: "ATK", 0xA5: "DEF", 0xA6: "LUCK", 0xA7: "INT"}
PAIRS = {(0x96, 0x97): "SHOCK!!"}
POPUPS = {0x94, 0x96, 0x97}  # pop-ups sit high in the tile, like the original


def _at(t, x, y, p):
    i = HEAD + (t - 0x90) * 128 + 2 * (p * 16 + y) + (0 if x >= 8 else 1)  # little-endian words, bit 15 = x 0
    return i, 0x80 >> (x % 8)


def px_get(d, t, x, y):
    v = 0
    for p in range(4):
        i, bit = _at(t, x, y, p)
        v |= (1 << p) if d[i] & bit else 0
    return v


def px_set(d, t, x, y, v):
    for p in range(4):
        i, bit = _at(t, x, y, p)
        d[i] = d[i] | bit if v >> p & 1 else d[i] & ~bit


def draw(d, tiles, word):
    """word centred across the tiles (side by side), old pixels cleared; 1 px outline."""
    ink = max(px_get(d, t, x, y) for t in tiles for x in range(16) for y in range(16))
    W = 16 * len(tiles)
    w, pts = text_px(word)
    assert w <= W, f"{word}: {w} px > {W}"
    x0, y0 = (W - w) // 2, 3 if tiles[0] in POPUPS else 4
    ink_at = {(x + x0, y + y0) for x, y in pts}
    for X in range(W):
        for y in range(16):
            v = ink if (X, y) in ink_at else (
                OUTLINE if any((X + i, y + j) in ink_at for i in (-1, 0, 1) for j in (-1, 0, 1)) else 0)
            px_set(d, tiles[X // 16], X % 16, y, v)


def popups(d):
    """-> {(module, resource): new decoded bytes}."""
    s, k = RES
    data = bytearray(gbdisc.decode(d, *gbdisc.resources(d, s, s * 2048 + gbdisc.MODULE)[k]))
    assert len(data) == HEAD + 24 * 128, "not the battle pop-up record"
    for t, word in ICONS.items():
        draw(data, [t], word)
    for ts, word in PAIRS.items():
        draw(data, list(ts), word)
    return {RES: bytes(data)}
