"""huvideo.py: the 38 HuVideo movies of the data track (docs/re/README.md "Movies").

Header sector "HuVideo\\0": +16 u16 frames, +18 width (192), +20 height (112), +24 vsyncs per frame (6). The stream
starts 4 sectors after it: 6 sectors per frame = tiles (24x14 4bpp, 0x2A00) + 16 palettes (0x200) + one palette
nibble per tile (168 bytes, high nibble first) + OKI ADPCM at 16 kHz (~801 bytes, then 08 padding; the sector
ends with 20 bytes of trailer).

usage: huvideo.py ls                  -> movies: index, sector, frames, seconds
       huvideo.py wav N OUT.wav       -> movie N's audio (16-bit mono)
       huvideo.py png N FRAME OUT.png -> one frame (needs ImageMagick)"""
import struct
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISO = ROOT / "work/t02.iso"
FRAME = 6 * 2048
TILES, PALS, MAP = 0x2A00, 0x200, 168
VSYNC = 6 / 59.94  # seconds per movie frame
RATE = 16000
ADPCM = round(RATE * VSYNC / 2)  # bytes of audio per frame (801)


def movies(d):
    """-> [(header sector, frames)] in disc order."""
    out, i = [], 0
    while (i := d.find(b"HuVideo\0", i)) >= 0:
        if i % 2048 == 0:
            out.append((i // 2048, d[i + 16] | d[i + 17] << 8))
        i += 1
    return out


def frame(d, sector, n):
    o = (sector + 4) * 2048 + n * FRAME
    return d[o:o + FRAME]


_STEP = [int(16 * 1.1 ** i) for i in range(49)]
_ADJ = [-1, -1, -1, -1, 2, 4, 6, 8]


def adpcm(data):
    """OKI MSM5205 4-bit ADPCM (low nibble first) -> 16-bit samples."""
    out, v, k = [], 0, 0
    for b in data:
        for nib in (b & 15, b >> 4):
            s = _STEP[k]
            diff = s >> 3
            if nib & 1:
                diff += s >> 2
            if nib & 2:
                diff += s >> 1
            if nib & 4:
                diff += s
            v = max(-2048, min(2047, v - diff if nib & 8 else v + diff))
            k = max(0, min(48, k + _ADJ[nib & 7]))
            out.append(v * 16)
    return out


def audio(d, sector, frames):
    return b"".join(struct.pack(f"<{len(s)}h", *s) for s in
                    (adpcm(frame(d, sector, n)[TILES + PALS + MAP:][:ADPCM]) for n in range(frames)))


def image(d, sector, n):
    """-> 192x112 RGB bytes."""
    f = frame(d, sector, n)
    pals = struct.unpack("<256H", f[TILES:TILES + PALS])
    rgb = bytearray(192 * 112 * 3)
    for t in range(336):
        ty, tx, pal = t // 24, t % 24, f[TILES + PALS + t // 2] >> (0 if t & 1 else 4) & 15
        tile = f[t * 32:t * 32 + 32]
        for y in range(8):
            p0, p1, p2, p3 = tile[2 * y], tile[2 * y + 1], tile[16 + 2 * y], tile[17 + 2 * y]
            for x in range(8):
                bit = 7 - x
                c = (p0 >> bit & 1) | (p1 >> bit & 1) << 1 | (p2 >> bit & 1) << 2 | (p3 >> bit & 1) << 3
                w = pals[pal * 16 + c]
                o = ((ty * 8 + y) * 192 + tx * 8 + x) * 3
                rgb[o:o + 3] = bytes(((w >> 3 & 7) * 36, (w >> 6 & 7) * 36, (w & 7) * 36))
    return bytes(rgb)


def main():
    d = ISO.read_bytes()
    ms = movies(d)
    a = sys.argv[1:]
    if a[0] == "ls":
        for i, (s, n) in enumerate(ms):
            print(i, hex(s), n, round(n * VSYNC, 1))
    elif a[0] == "wav":
        s, n = ms[int(a[1])]
        with wave.open(a[2], "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(audio(d, s, n))
    elif a[0] == "png":
        s, _ = ms[int(a[1])]
        subprocess.run(["magick", "-size", "192x112", "-depth", "8", "rgb:-", a[3]],
                       input=image(d, s, int(a[2])), check=True)


if __name__ == "__main__":
    main()
