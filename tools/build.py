"""build.py: English build -> build/en/ (cue + patched data track, audio tracks linked).

VWF patch (tools/vwf_patch.py), then every message-bank message whose Japanese matches a Saturn script entry gets
the Saturn English, fitted (tools/fit.py: retimed, wrapped to 232 px, 3 lines a page) and encoded
(tools/en_encode.py); other messages stay Japanese for now. Modules are rebuilt with tools/gbdisc.rewrite_module;
a module's loaded sector count may rise inside the 8 KiB banks it already used (tested case, docs/status.md).
usage: build.py [--only SECTOR,...] [--out DIR]   -> prints stats, failures (module too big) are listed."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import disc  # noqa: E402
import en_encode  # noqa: E402
import fit  # noqa: E402
import gbdisc  # noqa: E402
import gfx_battle  # noqa: E402
import gfx_labels  # noqa: E402
import movsub  # noqa: E402
import names  # noqa: E402
import satmap  # noqa: E402
import survey  # noqa: E402
import textfmt  # noqa: E402
import vwf_patch  # noqa: E402


def english(e):
    """Saturn entry -> PCE pages (bytes)."""
    pages = textfmt.text_to_msg(fit.fit(e["en"], e["jp"], e.get("id")), en_encode.encode_text)
    assert all(len(p) < 256 for p in pages), e["id"]
    return pages


def squeeze_steps(orig, s, new):
    """-> (label, squeeze set) tries for a module, smallest change first. Only header-listed records are
    recompressed: unlisted mode 1/2 records may be read raw (06/00 path), so modules that would need them get
    shorter English instead (text/pce_only.json "override")."""
    yield "", ()
    yield "listed", gbdisc.lz_listed(orig, s) - set(new)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma-separated module sectors")
    ap.add_argument("--out", default=str(ROOT / "build/en"))
    a = ap.parse_args()
    orig = gbdisc.load()
    iso = bytearray(orig)
    vwf_patch.apply(iso)
    movsub.apply(iso)  # movie subtitles (raw player sectors + movie header sectors)
    sat = satmap.saturn()
    by_mod = {}
    banks = satmap.pce_messages(orig)
    for s, k, b, msgs in banks:
        by_mod.setdefault(s, []).append((k, msgs))
    for kk, e in satmap.pce_only(orig, banks).items():  # PCE-only messages (text/pce_only.json)
        if e["override"] or kk not in sat:
            sat[kk] = e
    only = {int(x, 0) for x in a.only.split(",")} if a.only else None
    # fixed names (tools/names.py): raw records patched in place now, LZ ones join their module's rewrite
    name_new, nskip = {}, set()
    for (s, k), (dec, found, data) in names.strings(orig).items():
        if s != "raw" and only and s not in only:
            continue
        out, skipped = names.patch(data, found)
        nskip |= {jp for _, jp, en, why in skipped if en}  # no English = noise or untranslated (names.tsv)
        if out == data:
            continue
        if dec:
            name_new.setdefault(s, {})[k] = out
            by_mod.setdefault(s, [])
            continue
        # raw: write back only the string slots (the VWF patch already changed other bytes of banks $6B/$70)
        base = k if s == "raw" else gbdisc.resources(orig, s, s * 2048 + gbdisc.MODULE)[k][0] + 2
        for o, n, _ in found:
            iso[base + o:base + o + n] = out[o:o + n]
    if nskip:
        print("names not replaced (too long):", sorted(nskip))
    if not only or 0x6012 in only:  # window colour names: 2-byte dictionary codes (tools/vwf_patch.py WORDS)
        cur = name_new.get(0x6012, {}).get(6) or gbdisc.decode(orig, *gbdisc.resources(orig, 0x6012, 0x6012 * 2048 + gbdisc.MODULE)[6])
        name_new.setdefault(0x6012, {})[6] = vwf_patch.dict_words(cur)
        by_mod.setdefault(0x6012, [])
    # play-time clock (camp SETUP screen; two copies of the menu code): `ROR A / LDA #':' / BCC +2 / LDA #' '`
    # blinks the colon to a half-width space, 8 px in the VWF against 2 px for ':', so the minutes jumped every
    # second (issue #2). LDA #' ' -> LDA #':': a steady colon.
    for s in (0x5012, 0x6012):
        if not only or s in only:
            cur = name_new.get(s, {}).get(6) or gbdisc.decode(orig, *gbdisc.resources(orig, s, s * 2048 + gbdisc.MODULE)[6])
            blink = bytes.fromhex("6aa93a9002a920")
            assert cur.count(blink) == 1, hex(s)
            name_new.setdefault(s, {})[6] = cur.replace(blink, bytes.fromhex("6aa93a9002a93a"))
            by_mod.setdefault(s, [])
    for (s, k), tiles in (gfx_labels.labels(orig) | gfx_battle.popups(orig)).items():  # buttons, battle pop-ups
        if not only or s in only:
            name_new.setdefault(s, {})[k] = tiles
            by_mod.setdefault(s, [])
    hit = tot = 0
    fails, squeezed = [], []
    for s, banks in sorted(by_mod.items()):
        if only and s not in only:
            continue
        new = dict(name_new.get(s, {}))
        for k, msgs in banks:
            out = []
            for m in msgs:
                tot += 1
                e = sat.get(satmap.key(satmap.msg_jp(m)))
                if e:
                    try:
                        out.append(english(e))
                        hit += 1
                        continue
                    except ValueError as err:  # a character outside the font
                        print(f"  {s:#x} {e['id']}: {err}")
                out.append(m)
            new[k] = survey.bank_bytes(out)
        cnt = iso[gbdisc.COUNTS + (s - 2) // 64] if s < 0x4002 else 0
        # too big: recompress the module's other LZ records (our compressor is ~2% tighter), the header-listed
        # ones first, then unlisted ones that decode cleanly, fewest first
        for n in squeeze_steps(orig, s, new):  # (), listed, listed + 1, 2, 4... likely ones
            try:
                gbdisc.rewrite_module(iso, s, new, max_count=-(-cnt // 4) * 4, squeeze=n[1])
                if n[0]:
                    squeezed.append(f"{s:#x}:{n[0]}")
                break
            except AssertionError as err:
                last = str(err)
        else:
            fails.append(last)
    print(f"{hit}/{tot} messages in English; other records recompressed in:", ", ".join(squeezed))
    print(f"{len(fails)} modules left Japanese:")
    for f in fails:
        print("  " + f)
    cue, n = disc.build(bytes(iso), Path(a.out), orig)
    print(cue, n, "sectors changed")


if __name__ == "__main__":
    main()
