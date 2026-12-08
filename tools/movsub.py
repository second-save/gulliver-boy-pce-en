"""movsub.py: movie subtitles (tools/vwf/movsub.s + text/fmv/Gxx.json) -> the disc image.

    apply(iso: bytearray) -> patches the movie player (raw sectors 0x102-0x103, $4800-$57FF) and writes each
                             subtitled movie's data into its header sector + the 3 free sectors after it.
    python3 tools/movsub.py -> self-check (sizes, layout) for every movie

Data (8 KiB from the header sector, copied to VRAM $4000 by the player patch; byte b = word $4000 + b/2):
  $00-$1F HuVideo header (kept); $20 cue count; $22 cues: start, end (frames), line 0, line 1 (VRAM word address,
  0 = none); then the lines: word x0 | count << 8, one glyph per word; $0F00 advance per glyph (word);
  $1000 font: glyph g = 16 words at $1000 + g*32 (rows 0-11, MSB = left pixel). Glyph 0 is unused."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import en_encode  # noqa: E402
import huvideo  # noqa: E402

PLAYER = 0x81000            # disc offset of $4800 (sectors 0x102-0x103)
FREE = (0x50B6, 0x54B7)     # zero block of the player
ORIG = {0x49A9: b"\x01", 0x49B0: bytes.fromhex("207955"), 0x4DC1: bytes.fromhex("1f6e0817")}
VRAM = 0x4000
ADV, FONT, TEXT_END = 0x0F00, 0x1000, 0x0F00
WIDTH = 240                 # pixels per line (sprites cover 256; the code needs pen < 248)
X_LEFT = 8                  # line start = X_LEFT + (WIDTH - line width) / 2


def assemble():
    with tempfile.TemporaryDirectory() as t:
        obj, link, out = (os.path.join(t, n) for n in ("m.o", "m.link", "m.bin"))
        subprocess.run(["wla-huc6280", "-o", obj, "movsub.s"], cwd=HERE / "vwf", check=True)
        Path(link).write_text(f"[objects]\n{obj}\n")
        subprocess.run(["wlalink", "-S", "-r", link, out], check=True, capture_output=True)
        binary = Path(out).read_bytes()
        sym = {}
        for line in Path(out[:-4] + ".sym").read_text().splitlines():
            p = line.split()
            if len(p) == 2 and ":" in p[0]:
                sym[p[1]] = int(p[0].split(":")[1], 16)
    assert sym["end"] <= FREE[1], f"movsub code ends at {sym['end']:#x}"
    ranges = [(0x49A9, 1), (0x49B0, 3), (0x4DC1, 5), (FREE[0], sym["end"] - FREE[0])]
    return [(a, binary[a - 0x4000:a - 0x4000 + n]) for a, n in ranges]


def wrap(text):
    """-> 1 or 2 lines, each <= WIDTH px (an explicit newline is kept when both halves fit)."""
    parts = [p.strip() for p in text.split("\n")]
    if len(parts) == 2 and all(en_encode.measure(p) <= WIDTH for p in parts):
        return parts
    text = " ".join(parts)
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = f"{cur} {w}" if cur else w
        if en_encode.measure(t) <= WIDTH:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) > 2:  # balance into 2 lines by moving the split
        raise ValueError(f"cue needs {len(lines)} lines: {text!r}")
    if len(lines) == 2:  # balance the two lines
        best = None
        for k in range(1, len(words)):
            a, b = " ".join(words[:k]), " ".join(words[k:])
            wa, wb = en_encode.measure(a), en_encode.measure(b)
            if max(wa, wb) <= WIDTH and (best is None or max(wa, wb) < best[0]):
                best = (max(wa, wb), [a, b])
        lines = best[1]
    return lines


def movie_data(cues, frames):
    font = en_encode.load_font()
    chars = sorted({c for cue in cues for c in cue["en"].replace("’", "'")} - {" ", "\n"}) + [" "]
    gi = {c: i + 1 for i, c in enumerate(chars)}
    assert len(gi) < 128
    out = bytearray(0x2000)
    out[0x20] = len(cues)
    pos = 0x22 + 8 * len(cues)
    for n, c in enumerate(cues):
        end = min(c["end"], cues[n + 1]["start"] if n + 1 < len(cues) else frames - 2)
        addr = []
        for ln in wrap(c["en"].replace("’", "'")):
            w = en_encode.measure(ln)
            body = bytes([X_LEFT + (WIDTH - w) // 2, len(ln)]) + b"".join(bytes([gi[ch], 0]) for ch in ln)
            out[pos:pos + len(body)] = body
            addr.append(VRAM + pos // 2)
            pos += len(body)
        addr += [0] * (2 - len(addr))
        out[0x22 + 8 * n:0x2A + 8 * n] = b"".join(v.to_bytes(2, "little") for v in (c["start"], end, *addr))
    assert pos <= TEXT_END, f"subtitle text too long: {pos:#x}"
    for ch, g in gi.items():
        adv, rows = font[ch]
        out[ADV + 2 * g] = adv
        for r, pat in enumerate(rows):
            out[FONT + 32 * g + 2 * r] = sum(0x80 >> i for i, p in enumerate(pat) if p == "#")
    return bytes(out)


def subtitled():
    """-> {movie index: cues} from text/fmv/Gxx.json (movie i = Saturn G{i+1})."""
    return {int(p.stem[1:]) - 1: json.loads(p.read_text()) for p in sorted((ROOT / "text/fmv").glob("G*.json"))}


def apply(iso):
    for a, data in assemble():
        o = PLAYER + a - 0x4800
        want = ORIG.get(a, b"\0" * len(data))
        assert iso[o:o + len(want)] == want, f"player {a:#x} not original"
        iso[o:o + len(data)] = data
    ms = huvideo.movies(bytes(iso))
    for i, cues in subtitled().items():
        sector, frames = ms[i]
        o = sector * 2048
        assert not any(iso[o + 0x20:o + 0x2000]), f"movie {i} header area not free"
        iso[o + 0x20:o + 0x2000] = movie_data(cues, frames)[0x20:]


if __name__ == "__main__":
    code = assemble()
    print("code:", [(hex(a), len(d)) for a, d in code])
    d = huvideo.ISO.read_bytes()
    ms = huvideo.movies(d)
    for i, cues in subtitled().items():
        data = movie_data(cues, ms[i][1])
        print(f"G{i + 1:02d}: {len(cues)} cues, text to {max(k for k in range(0x0F00) if data[k]) + 1:#x}")
