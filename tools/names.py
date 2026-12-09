"""names.py: fixed Japanese strings outside the message banks (item/enemy/spell names, menu words).

A string = the bytes between two 00s, all full-width Shift-JIS (2+ characters, full-width spaces allowed), in a
resource that holds 3 or more of them (fewer = graphics noise). Each one is replaced IN ITS OWN SLOT: English
(tools/en_encode.py) then PAD bytes (zero-width glyph) up to the original length, the 00 kept, so neither a pointer
to the string nor a lookup that counts 00s moves.

usage: names.py            -> work/names.tsv: module, resource, offset, bytes, Japanese, English (Saturn match
                              by Japanese, else text/pce_names.json, else empty), fits?
       (library) strings(d) / english(jp) / patch(data, rows) used by tools/build.py"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import en_encode  # noqa: E402
import fixedscan  # noqa: E402
import gbdisc  # noqa: E402
import lz  # noqa: E402
import satmap  # noqa: E402

OWN = ROOT / "text/pce_names.json"  # {Japanese: English} for names with no Saturn match
# resident banks loaded raw at boot (card RAM bank -> disc): $69-$6C, $70-$72, $6E/$6F; character names are in $6A
RESIDENT = ((0x21000, 0x29000), (0x3001000, 0x3007000), (0x3019000, 0x301D000))


# every candidate end, overlapping: "83 84 83 4c 00" (ヤキ) also matches "84 83" + "4c", which would hide the real end
END = re.compile(rb"(?=[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc][\x00-\x7f])")  # zero-width: end = start + 2


def _lead(c):
    return 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xEA


def find(data):
    """-> [(offset, bytes, Japanese)]: Shift-JIS runs that end at a 00 or a control code (ASCII byte). Byte
    pairing is ambiguous (a pointer byte, a control letter after a lead-like byte, or a trail byte that looks like
    ASCII), so the run is read backwards from its end and the start is chosen by the translation: the longest
    aligned suffix that has English; with none, the longest one (listed, never patched)."""
    out, taken = [], -1
    for m in END.finditer(data):
        z = m.start() + 2
        p0 = z
        while p0 >= 2 and _lead(data[p0 - 2]) and 0x40 <= data[p0 - 1] <= 0xFC and data[p0 - 1] != 0x7F:
            p0 -= 2
        best, hit = None, False
        for p in range(max(p0, taken), z - 1):
            # every byte, not every pair: the backward pairing can go odd (る = 82 e9, then control 'n' = 6e:
            # "e9 6e" looks like a pair) and then no aligned start is right
            if not _lead(data[p]) or (z - p) % 2:
                continue
            try:
                jp = data[p:z].decode("cp932")
            except UnicodeDecodeError:
                continue
            ctx = _ctx_key(data, p, z, jp)
            if ctx:  # a hand entry for this exact context ("0|は| " in pce_names.json)
                best, hit = (p, z - p, ctx), True
                break
            if english(jp) is not None:
                # 1-2 characters are 2-4 bytes that code can hold too (攻撃 = 8d 55 8c 82 = STA/CLX): only a
                # string closed by 00 and opened by 00 or an ASCII byte
                if len(fixedscan.norm(jp)) > 2 or (z < len(data) and data[z] == 0 and (p == 0 or data[p - 1] < 0x80)):
                    best, hit = (p, z - p, jp), True
                break
            if best is None and (len(fixedscan.norm(jp)) >= 2):
                best = (p, z - p, jp)  # listed only
        if best:
            out.append(best)
        if hit:
            taken = z  # a later run must not reuse these bytes
    return out


def _ctx_key(data, p, z, jp):
    """Short pieces between control codes ("{a0}は どの{a1}を使う？") fail the 00-bounded rule; pce_names.json can
    name them with 1-2 ASCII bytes of context on each side: "0|は| ". -> that key if present, else None."""
    for kb in (2, 1):
        for ka in (2, 1):
            if p >= kb and all(b < 0x80 for b in data[p - kb:p] + data[z:z + ka]):
                key = f"{data[p - kb:p].decode('latin1')}|{jp}|{data[z:z + ka].decode('latin1')}"
                if key in own():
                    return key
    return None


def own():
    global _own
    if _own is None:
        _own = json.loads(OWN.read_text()) if OWN.exists() else {}
    return _own


def strings(d):
    """-> {(module, resource) or ("raw", disc offset): (decoded?, [(offset, bytes, Japanese)], data)}. Strings without
    a translation are never patched, so graphics bytes that look like text stay as they are."""
    banks = {(s, k) for s, k, _, _ in satmap.pce_messages(d)}
    out = {("raw", a): (False, find(d[a:b]), d[a:b]) for a, b in RESIDENT}
    for s in gbdisc.modules(d):
        lzk = gbdisc.lz_listed(d, s)
        for k, (off, mode, cs) in enumerate(gbdisc.resources(d, s, s * 2048 + gbdisc.MODULE)):
            if (s, k) in banks:
                continue
            data, dec = d[off + 2:off + 2 + cs], False
            if mode in (1, 2):
                try:
                    o2, over = lz.decompress(d, off + 3, off + 2 + cs, rings=mode)
                    if not over or k in lzk:
                        data, dec = o2, True
                except Exception:  # noqa: BLE001 - raw data that only looks like LZ
                    pass
            found = find(data)
            if found:
                out[(s, k)] = (dec, found, data)
    return out


_sat = _own = _seg = None


def english(jp):
    """Japanese name -> English (text/pce_names.json first: shortened or PCE-only, else the Saturn string with the
    same Japanese), or None."""
    global _sat, _seg
    if _sat is None:
        _sat, _seg = {}, {}
        for f in sorted(satmap.SAT.glob("*.json")):
            try:
                data = json.loads(f.read_text())
            except ValueError:
                continue
            for e in data if isinstance(data, list) else []:
                if isinstance(e, dict) and e.get("jp") and e.get("en"):
                    _sat.setdefault(fixedscan.norm(e["jp"]), (satmap.TAG.sub("", e["jp"]), e["en"]))
                    for kj, ke in segments(e["jp"], e["en"]):
                        _seg.setdefault(kj, ke)
    if not fixedscan.norm(jp):
        return None  # spaces only: leave them
    e = own().get(jp) or own().get(fixedscan.norm(jp))
    if e:
        return e
    if fixedscan.norm(jp) not in _sat:
        return _seg.get(satmap.key(jp))
    sjp, e = _sat[fixedscan.norm(jp)]
    e = satmap.TAG.sub("", e)
    # keep the Saturn spacing (battle templates join onto a name), except a leading space that belonged to a
    # leading space of the Saturn Japanese which this PCE slot does not hold (" バット" vs "バット")
    if sjp[:1] in (" ", "　") and jp[:1] not in (" ", "　"):
        e = e.lstrip()
    return e


SEP_JP = re.compile(r"(?:\{[^}]*\}|[\x00-\x7f])+")
SEP_EN = re.compile(r"(?:\{(?!\$)[^}]*\}|\n)+")


def segments(sjp, sen):
    """Saturn entry -> [(key, English)] for the pieces the PCE stores as separate strings (split at control codes
    and ASCII: "{k1}{z08}{r}ミスティの写真{w40}{n}{z06}焼き増し…" -> 2 pieces), when the English splits into as many
    pieces at its own codes/newlines. A single piece ("キラースコーピオ!" / "Killer Scorpio{$21}") loses the ASCII
    punctuation the PCE keeps outside the string."""
    sen = sen.replace("{$21}", "!").replace("{$3f}", "?")
    js = [s for s in SEP_JP.split(sjp) if satmap.key(s)]
    es = [s.strip() for s in SEP_EN.split(sen) if s.strip()]
    if _skel(sjp, True) != _skel(sen, False):  # same codes between the same number of pieces, in the same order
        return []
    if len(js) == 1 and len(es) == 1:
        tail = re.search(r"[!?.]+$", satmap.TAG.sub("", sjp).rstrip())
        if tail and es[0].endswith(tail.group()):
            es[0] = es[0][:-len(tail.group())]
    if len(js) != len(es) or "{" in "".join(es):
        return []
    return [(satmap.key(j), e) for j, e in zip(js, es) if len(satmap.key(j)) >= 2]


def _skel(s, jp):
    """Codes and text pieces in order ("T" per piece; timing codes dropped). Japanese pieces also end at ASCII,
    so "{a0}は どの道具を使う？" (T T) never pairs with "Which item for {a0}?"."""
    out = []
    for t in re.findall(r"\{[^}]*\}|\n|[^{\n]+", s):
        if t.startswith("{"):
            if t[1] not in "zw":
                out.append(t)
        elif t == "\n":
            out.append(t)
        elif jp:
            out += ["T"] * len([p for p in re.split(r"[\x00-\x7f]+", t) if satmap.key(p)])
        elif t.strip():
            out.append("T")
    return out


def encode(en, size):
    """English -> exactly `size` bytes (PAD-filled), or None if it does not fit. Leading spaces (Saturn centring of
    credits) are dropped when that makes it fit."""
    en = en.replace("’", "'")
    if len(en) > size:
        en = en.lstrip()
    if any(c not in en_encode.ENC for c in en):
        return None
    b = bytes(en_encode.ENC[c] for c in en)
    return b + bytes([en_encode.ENC[en_encode.PAD]]) * (size - len(b)) if len(b) <= size else None


def _stat_labels():
    """Battle STATS labels 攻　防　{x-6}{y+2}賢　早　{x-6}{y+2}体 (every map module + 0x4022): each label is a 2-byte
    slot and each 　 after it a buff-arrow slot the game rewrites at run time, so only the kanji change (Saturn
    wording). "At" + 12 px + "Df" + 12 px = 46 px: still 6 columns for {x-6}."""
    jp = en = "攻　防　".encode("sjis") + b"x-6y+2" + "賢　早　".encode("sjis") + b"x-6y+2" + "体".encode("sjis")
    for k, e in zip("攻防賢早体", ("At", "Df", "In", "Sp", "Vi")):
        en = en.replace(k.encode("sjis"), encode(e, 2))
    return jp, en


NOT_BANNERS = {"ガリバー", "ジュドー", "オスカル", "マッスル"}  # names in name fields: stay left-aligned


def banner(data, off, n, jp):
    """Place-name banners (map entry): a lone string, 00 00 00 00 before and 00 after, 6+ bytes. The game centres
    them for the Japanese width (12 px a character), so the English gets leading spaces to stay centred."""
    return (n >= 6 and off >= 4 and data[off - 4:off] == bytes(4) and off + n < len(data) and data[off + n] == 0
            and jp not in NOT_BANNERS)


def centred(en, jp, n):
    """English with leading spaces (4 px each) centring it in the Japanese text's width, within n bytes."""
    lead = round((12 * len(jp) - en_encode.measure(en)) / 2 / en_encode.WIDTH[" "])
    return " " * max(0, min(lead, n - len(en))) + en


def patch(data, found):
    """-> (new data, [(offset, Japanese, English, reason)] not replaced)."""
    jp, en = _stat_labels()
    data, skipped = bytearray(data.replace(jp, en)), []
    for off, n, jp in found:
        en = english(jp)
        if en and banner(data, off, n, jp):
            en = centred(en, jp, n)
        b = encode(en, n) if en else None
        if b is None:
            skipped.append((off, jp, en, "no English" if not en else "too long"))
            continue
        data[off:off + n] = b
    return bytes(data), skipped


def main():
    d = gbdisc.load()
    rows = []
    for (s, k), (dec, found, _) in sorted(strings(d).items(), key=lambda x: str(x[0])):
        for off, n, jp in found:
            en = english(jp) or ""
            where = f"raw\t{s and k:#x}" if s == "raw" else f"{s:#x}\t{k}"
            rows.append(f"{where}\t{int(dec)}\t{off:#x}\t{n}\t{jp}\t{en}\t{'' if not en else 'ok' if encode(en, n) else 'LONG'}")
    (ROOT / "work/names.tsv").write_text("\n".join(rows) + "\n")
    hit = [r for r in rows if r.split("\t")[6]]
    long_ = {r.split("\t")[5] for r in rows if r.endswith("LONG")}
    print(len(rows), "candidate strings,", len(hit), "with English (", len({r.split('\t')[5] for r in hit}),
          "unique ),", len(long_), "too long")


if __name__ == "__main__":
    main()
