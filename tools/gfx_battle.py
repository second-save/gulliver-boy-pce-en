"""Battle pop-ups and status/stat icons in English (ported from the Saturn's tools/gfx_battle.py).

The 24 sprite patterns 16x16 loaded to VRAM patterns $90-$A7 in battle exist as LZ records in two layouts:
module 0x4022 res 63 (3 header bytes + 24 x 4 planes) and one record in every map module (header 18 00 07 + 24 x 3
planes, plane 3 = 0): the game uses the map module's copy. A plane = 16 words, bit 15 = left pixel.
$93 = damage digits, $98|$99 = GO|OD! (already English), $9A = the stat arrow; the rest are Japanese. Words use
gfx_labels' 3x7 caps font: ink = the tile's brightest index, outline index 2, like the original pop-ups."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gbdisc  # noqa: E402
import lz  # noqa: E402
from gfx_labels import text_px  # noqa: E402

HEAD, OUTLINE, N = 3, 2, 24
ICONS = {0x94: "MISS", 0x95: "LOVE", 0x9B: "DRNK", 0x9C: "PSN", 0x9D: "DOZE", 0x9E: "DARK", 0x9F: "HUSH",
         0xA0: "ICE", 0xA1: "BURN", 0xA2: "SPD", 0xA3: "VIT", 0xA4: "ATK", 0xA5: "DEF", 0xA6: "LUCK", 0xA7: "INT"}
PAIRS = {(0x96, 0x97): "SHOCK!!"}
POPUPS = {0x94, 0x96, 0x97}  # pop-ups sit high in the tile, like the original
MISS_ROWS = bytes.fromhex("000000000000e2612218226042184200a0601219")  # plane 0 of ミス!, rows 0-9 (signature)


class Tiles:
    """One record: planes = 3 or 4 (from its size)."""

    def __init__(self, data):
        self.d = bytearray(data)
        self.planes = (len(data) - HEAD) // (N * 32)
        assert HEAD + N * 32 * self.planes == len(data) and self.planes in (3, 4), len(data)

    def _at(self, t, x, y, p):
        i = HEAD + (t - 0x90) * 32 * self.planes + 2 * (p * 16 + y) + (0 if x >= 8 else 1)  # little-endian words
        return i, 0x80 >> (x % 8)

    def get(self, t, x, y):
        v = 0
        for p in range(self.planes):
            i, bit = self._at(t, x, y, p)
            v |= (1 << p) if self.d[i] & bit else 0
        return v

    def set(self, t, x, y, v):
        assert v < 1 << self.planes
        for p in range(self.planes):
            i, bit = self._at(t, x, y, p)
            self.d[i] = self.d[i] | bit if v >> p & 1 else self.d[i] & ~bit


def draw(tl, tiles, word):
    """word centred across the tiles (side by side), old pixels cleared; 1 px outline."""
    ink = max(tl.get(t, x, y) for t in tiles for x in range(16) for y in range(16))
    W = 16 * len(tiles)
    w, pts = text_px(word)
    assert w <= W, f"{word}: {w} px > {W}"
    x0, y0 = (W - w) // 2, 3 if tiles[0] in POPUPS else 4
    ink_at = {(x + x0, y + y0) for x, y in pts}
    for X in range(W):
        for y in range(16):
            v = ink if (X, y) in ink_at else (
                OUTLINE if any((X + i, y + j) in ink_at for i in (-1, 0, 1) for j in (-1, 0, 1)) else 0)
            tl.set(tiles[X // 16], X % 16, y, v)


def redraw(data):
    tl = Tiles(data)
    for t, word in ICONS.items():
        draw(tl, [t], word)
    for ts, word in PAIRS.items():
        draw(tl, list(ts), word)
    return bytes(tl.d)


def records(d):
    """-> [(module, resource, decoded)] of every pop-up record (ミス! plane 0 at tile 4, either layout)."""
    out = []
    for s in gbdisc.modules(d):
        for k, (off, mode, cs) in enumerate(gbdisc.resources(d, s, s * 2048 + gbdisc.MODULE)):
            if mode not in (1, 2) or d.find(MISS_ROWS[6:10], off, off + 2 + cs) < 0:  # its literal run: cheap filter
                continue
            try:
                data, over = lz.decompress(d, off + 3, off + 2 + cs, rings=mode)
            except Exception:  # noqa: BLE001 - raw data that only looks like LZ
                continue
            for planes in (3, 4):
                if not over and len(data) == HEAD + N * 32 * planes and \
                        data[HEAD + 4 * 32 * planes:].startswith(MISS_ROWS):
                    out.append((s, k, data))
    return out


def popups(d):
    """-> {(module, resource): new decoded bytes} for every copy."""
    return {(s, k): redraw(data) for s, k, data in records(d)}
