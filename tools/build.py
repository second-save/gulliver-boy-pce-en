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
import satmap  # noqa: E402
import survey  # noqa: E402
import textfmt  # noqa: E402
import vwf_patch  # noqa: E402


def english(e):
    """Saturn entry -> PCE pages (bytes)."""
    pages = textfmt.text_to_msg(fit.fit(e["en"], e["jp"], e.get("id")), en_encode.encode_text)
    assert all(len(p) < 256 for p in pages), e["id"]
    return pages


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma-separated module sectors")
    ap.add_argument("--out", default=str(ROOT / "build/en"))
    a = ap.parse_args()
    orig = gbdisc.load()
    iso = bytearray(orig)
    vwf_patch.apply(iso)
    sat = satmap.saturn()
    by_mod = {}
    for s, k, b, msgs in satmap.pce_messages(orig):
        by_mod.setdefault(s, []).append((k, msgs))
    only = {int(x, 0) for x in a.only.split(",")} if a.only else None
    hit = tot = 0
    fails = []
    for s, banks in sorted(by_mod.items()):
        if only and s not in only:
            continue
        new = {}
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
        try:
            gbdisc.rewrite_module(iso, s, new, max_count=-(-cnt // 4) * 4)
        except AssertionError as err:
            fails.append(str(err))
    print(f"{hit}/{tot} messages in English, {len(fails)} modules left Japanese:")
    for f in fails:
        print("  " + f)
    cue, n = disc.build(bytes(iso), Path(a.out), orig)
    print(cue, n, "sectors changed")


if __name__ == "__main__":
    main()
