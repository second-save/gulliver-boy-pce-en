#!/usr/bin/env python3
"""Render PC Engine VRAM tiles to a grey PNG (pixel value 0-15 -> grey), for finding graphics text.
usage: vramtiles.py pceVideoRam.bin FIRST COUNT OUT.png [--cols 16] [--zoom 3] [--pairs]
  --pairs: lay tiles out as 8x16 cells (tile n on top of n+1), the menu tab / 2-row label layout."""
import argparse, struct, zlib


def tile(v, n):
    """64 pixel values of 4bpp planar tile n (16 words: planes 0/1 rows 0-7, then planes 2/3)."""
    b = v[n * 32:n * 32 + 32]
    return [[(b[2 * y] >> (7 - x) & 1) | (b[2 * y + 1] >> (7 - x) & 1) << 1 | (b[16 + 2 * y] >> (7 - x) & 1) << 2
             | (b[17 + 2 * y] >> (7 - x) & 1) << 3 for x in range(8)] for y in range(8)]


def png(path, rows):
    h, w = len(rows), len(rows[0])
    raw = b''.join(b'\0' + bytes(r) for r in rows)
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 0, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('vram'); ap.add_argument('first', type=lambda s: int(s, 0)); ap.add_argument('count', type=lambda s: int(s, 0))
    ap.add_argument('out'); ap.add_argument('--cols', type=int, default=16); ap.add_argument('--zoom', type=int, default=3)
    ap.add_argument('--pairs', action='store_true')
    a = ap.parse_args()
    v = open(a.vram, 'rb').read()
    th = 16 if a.pairs else 8
    cells = [a.first + i * (2 if a.pairs else 1) for i in range(a.count)]
    nrows = (len(cells) + a.cols - 1) // a.cols
    img = [[40] * (a.cols * 9) for _ in range(nrows * (th + 1))]
    for i, n in enumerate(cells):
        px = tile(v, n) + (tile(v, n + 1) if a.pairs else [])
        cy, cx = i // a.cols * (th + 1), i % a.cols * 9
        for y, row in enumerate(px):
            for x, p in enumerate(row): img[cy + y][cx + x] = p * 17
    img = [[p for p in r for _ in range(a.zoom)] for r in img for _ in range(a.zoom)]
    png(a.out, img)


if __name__ == '__main__':
    main()
