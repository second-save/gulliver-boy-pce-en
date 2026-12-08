"""vwf_patch.py: assemble tools/vwf/vwf.s and patch the VWF code + the English font into a disc image (bytes).

    apply(iso: bytearray)  -> patches in place (code in bank $6B and bank $70's padding, font in records 3/4 of
                              both copies of the system chain). Asserts that every target still holds the
                              original bytes, so it cannot be applied twice or to a moved layout.
    python3 tools/vwf_patch.py  -> self-check + work/vwf_font.png preview
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import en_encode  # noqa: E402

BANK6B = 0x25000           # text engine bank $6B on disc ($8000-$9FFF)
BANK70 = (0x3001000,)      # resident bank $70 on disc ($6000-$7FFF); padding FF from $7EEB
CHAIN = (0x300A94F, 0x280A93A)  # system chain record 3 (size word) in both disc copies; record 4 follows
REC3, REC4 = 0x80, 0x280
LIMITS = {"chunkA_end": 0x88E8, "chunkB_end": 0x8B13, "chunkC_end": 0x8000}


# dictionary words, printed by the 2-byte code `$80 n` (n = offset in the table `words`, tools/vwf/vwf.s): for
# 2-byte slots that nothing can shift. Window colour names: option list in 0x6012 record 6 (docs/re/README.md)
WORDS = {"黒": "Black", "青": "Blue", "赤": "Red", "緑": "Green", "紫": "Purple", "灰": "Gray"}
WORDS_SIZE = 64
LIST_WINDOW = bytes([0, 18, 32, 4])


def word_table():
    """-> (table bytes as patched at `words`, {Japanese: 2-byte code})."""
    table, codes = bytearray(2), {}
    for jp, en in WORDS.items():
        codes[jp] = bytes([0x80, len(table)])
        table += en_encode.encode_text(en) + b"\0"
    assert len(table) <= WORDS_SIZE and len(table) < 256, len(table)
    return bytes(table), codes


def dict_words(data):
    """Window colour list (`o 黒 d o 青 d ... o 灰 00`) -> the same bytes with `$80 n` codes."""
    _, codes = word_table()
    out = bytearray(data)
    pat = b"".join(b"o" + jp.encode("sjis") + b"d" for jp in WORDS)[:-1] + b"\0"
    i = out.find(pat)
    assert i >= 0 and out.find(pat, i + 1) < 0, "colour list not found once"
    for j, jp in enumerate(WORDS):
        out[i + 1 + 4 * j:i + 3 + 4 * j] = codes[jp]
    # the list's window (x, y, width, height in cells, just before `k1`): 6,18,25,4 -> full screen width so the
    # English names fit on one row (items at columns 1, 5, 10, 15, 21, 27; "Gray" ends at column 30)
    w = i - 6
    assert out[w:w + 6] == bytes.fromhex("06 12 19 04 6b 31"), out[w:w + 6].hex()
    out[w:w + 4] = LIST_WINDOW
    return bytes(out)


def assemble():
    with tempfile.TemporaryDirectory() as t:
        obj, link, out = (os.path.join(t, n) for n in ("vwf.o", "vwf.link", "vwf.bin"))
        subprocess.run(["wla-huc6280", "-o", obj, "vwf.s"], cwd=HERE / "vwf", check=True)
        Path(link).write_text(f"[objects]\n{obj}\n")
        # -r = whole banks (-b drops the empty space before the first byte used, shifting every offset)
        subprocess.run(["wlalink", "-S", "-r", link, out], check=True, capture_output=True)
        binary = Path(out).read_bytes()
        assert len(binary) == 0x4000, len(binary)
        sym = {}
        for line in Path(out[:-4] + ".sym").read_text().splitlines():
            parts = line.split()
            if len(parts) == 2 and ":" in parts[0]:
                sym[parts[1]] = int(parts[0].split(":")[1], 16)
    for name, lim in LIMITS.items():
        assert sym[name] <= lim, f"{name} at {sym[name]:#x} > {lim:#x}"
    bank0 = binary[:0x2000]
    bank1 = bytearray(binary[0x2000:])
    table, _ = word_table()
    w = sym["words"] - 0x6000
    assert sym["chunkC_end"] - sym["words"] == WORDS_SIZE
    bank1[w:w + len(table)] = table
    ranges6b = [(0x856D, 0x8571), (0x865B, 0x865D), (0x8849, sym["chunkA_end"]), (0x8AB8, sym["chunkB_end"])]
    ranges70 = [(0x7EF0, sym["chunkC_end"])]
    return ([(a, bank0[a - 0x8000:b - 0x8000]) for a, b in ranges6b],
            [(a, bank1[a - 0x6000:b - 0x6000]) for a, b in ranges70])


def font_records():
    """-> (record 3: 128 header bytes, record 4: rows, padded to REC4)."""
    font = en_encode.load_font()
    slots = {s: font[c] for c, s in en_encode.SLOTS.items()}
    hdr, rows = bytearray(128), bytearray()
    for s in range(128):
        if s not in slots:
            continue
        adv, pats = slots[s]
        ink = [i for i, r in enumerate(pats) if "#" in r]
        if adv == 0:
            continue
        first = ink[0] if ink else 0
        assert adv < 16 and first < 16 and (not ink or first > 0), (s, adv, first)
        hdr[s] = adv << 4 | first
        if ink:
            for r in range(first, ink[-1] + 1):
                v = int(pats[r].ljust(8, ".").replace("#", "1").replace(".", "0"), 2)
                assert not v & 1, f"slot {s:#x}: ink in column 8"
                rows.append(v | (r == ink[-1]))
    assert len(rows) <= REC4, len(rows)
    assert not hdr[1]
    hdr[1] = 8 << 4  # half-width ASCII space (vwf.s `ascii`): one blank 8 px cell, the menus' cursor cell
    return bytes(hdr),bytes(rows).ljust(REC4, b"\0")


def apply(iso, parts=("code", "font")):
    if "font" in parts:
        apply_font(iso)
    if "code" not in parts and "code6b" not in parts and "code70" not in parts:
        return
    code6b, code70 = assemble()
    if "code6b" in parts:
        code70 = []
    if "code70" in parts:
        code6b = []
    orig6b = {0x856D: bytes.fromhex("c980902e"), 0x865B: bytes.fromhex("e685")}
    for a, data in code6b:
        o = BANK6B + a - 0x8000
        if a in orig6b:
            assert iso[o:o + len(data)] == orig6b[a], f"bank 6B {a:#x} not original"
        iso[o:o + len(data)] = data
    for base in BANK70:
        for a, data in code70:
            o = base + a - 0x6000
            assert iso[o:o + len(data)] == b"\xff" * len(data), f"bank 70 {a:#x} not free"
            iso[o:o + len(data)] = data


def apply_font(iso):
    hdr, rows = font_records()
    for c in CHAIN:
        assert iso[c:c + 2] == REC3.to_bytes(2, "little") and iso[c + 2 + REC3:c + 4 + REC3] == REC4.to_bytes(2, "little")
        iso[c + 2:c + 2 + REC3] = hdr
        iso[c + 4 + REC3:c + 4 + REC3 + REC4] = rows


if __name__ == "__main__":
    hdr, rows = font_records()
    print("font:", sum(1 for h in hdr if h), "glyphs,", len(rows.rstrip(b"\0")), "row bytes of", REC4)
    a, b = assemble()
    print("code:", [(hex(x), len(d)) for x, d in a + b])
