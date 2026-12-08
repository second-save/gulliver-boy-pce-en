"""VWF font packing and encoding: the 6280 routine's lookup (tools/vwf/vwf.s), done in Python on the packed records,
must give back every glyph of tools/vwf/latin12.txt; the code must assemble inside its gaps."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import en_encode  # noqa: E402
import vwf_patch  # noqa: E402

hdr, rows = vwf_patch.font_records()
assert len(hdr) == vwf_patch.REC3 and len(rows) == vwf_patch.REC4


def glyph(slot):
    """Mirror of vwf.s index/found/row: -> (advance, 12 row bytes)."""
    h = hdr[slot]
    if not h:
        return 0, [0] * 12
    p = 0
    for s in range(slot):
        if hdr[s] & 15:
            while not rows[p] & 1:
                p += 1
            p += 1
    out = [0] * 12
    if h & 15:
        r = h & 15
        while True:
            out[r] = rows[p] & 0xFE
            r += 1
            p += 1
            if rows[p - 1] & 1:
                break
    return h >> 4, out


font = en_encode.load_font()
for ch, code in en_encode.ENC.items():
    adv, pats = font[ch] if ch in font else font["'"]  # ’ is drawn as '
    want = [int(r.ljust(8, ".").replace("#", "1").replace(".", "0"), 2) for r in pats]
    got = glyph(code & 0x7F)
    assert got == (adv, want), (ch, got, adv, want)
    assert 0xA0 <= code < 0xE0 or code >= 0xEB, ch
for c in "0123456789ABCDEZ ":
    assert en_encode.ENC[c] & 0x7F == ord(c), c  # half-width ASCII path draws slot = ASCII
s = "Hello, Gulliver! “It’s café time…” 100%"
assert en_encode.decode_text(en_encode.encode_text(s)) == s.replace("’", "'")
assert len(en_encode.encode_text("abc")) % 2 == 0
code6b, code70 = vwf_patch.assemble()  # asserts the chunk limits
hook = dict(code6b)
assert hook[0x856D] == bytes.fromhex("4cb88aea") and hook[0x865B] == bytes.fromhex("eaea"), hook[0x856D].hex()
assert hook[0x8AB8][:2] == bytes.fromhex("c980") and dict(code70)[0x7EF0][:4] == bytes.fromhex("000000ff")
table, codes = vwf_patch.word_table()  # `$80 n` words: 00-terminated at offset n, inside the patched chunk C
c70 = dict(code70)[0x7EF0]
assert c70.endswith(table.ljust(vwf_patch.WORDS_SIZE, b"\0"))
for jp, en in vwf_patch.WORDS.items():
    n = codes[jp][1]
    assert en_encode.decode_text(table[n:table.index(0, n)]) == en, jp
lst = bytes([6, 18, 25, 4]) + b"k1" + b"".join(b"o" + jp.encode("sjis") + b"d" for jp in vwf_patch.WORDS)[:-1] + b"\0"
assert vwf_patch.dict_words(lst) == vwf_patch.LIST_WINDOW + b"k1" + b"d".join(b"o" + codes[jp] for jp in vwf_patch.WORDS) + b"\0"
print("ok", sum(1 for h in hdr if h), "glyphs,", len(rows.rstrip(b"\0")), "row bytes")
