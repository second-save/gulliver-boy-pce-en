"""satmap.py: match PCE messages to Saturn script entries (~/develop/gulliver-sat/text/*.json) by their Japanese.

Key = the message's Japanese characters only (control codes, ASCII and page breaks dropped), so the Saturn
tag form ({z00}{o}, \\n, {P}) and the PCE byte form (z00o, n, page records) compare equal.
`python3 tools/satmap.py` prints the match rate and an estimate of every module's size with English text
(1 byte per English character, Saturn English as is) against the 64 KiB card-RAM module buffer."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import gbdisc  # noqa: E402
import lz  # noqa: E402
import survey  # noqa: E402

SAT = Path.home() / "develop/gulliver-sat/text"
TAG = re.compile(r"\{[^}]*\}")


def key(s):
    return re.sub(r"[\x00-\x7f]", "", TAG.sub("", s))


def saturn():
    m = {}
    for f in sorted(SAT.glob("*.json")):
        if f.name == "dupes.json":
            continue
        for e in json.loads(f.read_text()):
            if e.get("en") and "fixed" not in e.get("ctx", ""):
                m.setdefault(key(e["jp"]), e)
    return m


def pce_messages(d):
    """-> [(module sector, resource index, decoded bank, messages)] for every message bank."""
    mods = gbdisc.modules(d)
    out = []
    for s, nxt in zip(mods, mods[1:] + [len(d) // 2048]):
        for k, (off, mode, cs) in enumerate(gbdisc.resources(d, s, nxt * 2048)):
            try:
                b = gbdisc.decode(d, off, mode, cs)
            except (AssertionError, IndexError):
                continue
            if b is None:
                continue
            msgs = survey.parse_bank(b)
            if msgs and sum(p.count(b"\x82") for m in msgs for p in m) >= 4:
                out.append((s, k, b, msgs))
    return out


ONLY = Path(__file__).resolve().parents[1] / "text/pce_only.json"


def pce_only(d, banks=None):
    """text/pce_only.json {"0xSECTOR/resource/message": English, or {"en", "id", "override"}} (PCE-only messages,
    first place each appears) -> {key: entry} shaped like saturn(): jp = the PCE message in Saturn tag form.
    "override": true replaces the Saturn English too (lines shortened so a module fits)."""
    import textfmt
    want = json.loads(ONLY.read_text()) if ONLY.exists() else {}
    out = {}
    for s, k, _, msgs in banks or pce_messages(d):
        for i, m in enumerate(msgs):
            w = want.get(f"{s:#x}/{k}/{i}")
            if w:
                e = w if isinstance(w, dict) else {"en": w}
                jp = textfmt.msg_to_text(m).replace("{n}", "\n")
                out[key(jp)] = {"jp": jp, "en": e["en"], "id": e.get("id", f"{s:#x}/{k}/{i}"),
                                "override": e.get("override", False)}
    return out


def msg_jp(pages):
    return "".join(p.decode("cp932", "replace") for p in pages)


def en_pages(e):
    """Saturn English -> PCE-style byte pages (tags to bare letters, \\n to n); 1 byte per character."""
    pages = []
    for p in e["en"].split("{P}"):
        t = TAG.sub(lambda m: m.group()[1:-1], p).replace("\n", "n")
        pages.append(t.encode("ascii", "replace"))
    return pages


def main():
    d = gbdisc.load()
    sat = saturn()
    banks = pce_messages(d)
    tot = hit = 0
    miss = {}
    grow = {}
    for s, k, b, msgs in banks:
        new = bytearray()
        for m in msgs:
            j = key(msg_jp(m))
            tot += 1
            e = sat.get(j)
            if e:
                hit += 1
                pages = en_pages(e)
            else:
                miss[j] = msg_jp(m)
                pages = m
            new.append(len(pages))
            for p in pages:
                new.append(min(len(p), 255))
                new += p[:255]
        if b.endswith(b"\x00"):
            new.append(0)
        mode = [r for r in gbdisc.resources(d, s)][k][1]
        old_c = gbdisc.resources(d, s)[k][2] - 1
        grow[s] = grow.get(s, 0) + len(lz.compress(bytes(new), mode)) - old_c
    print(f"{len(banks)} banks, {tot} messages, {hit} matched to Saturn ({hit / tot:.1%}), {len(miss)} unique unmatched")
    Path("work/unmatched.txt").write_text("\n".join(sorted(miss.values())))
    over = 0
    for s in sorted(grow):
        end = gbdisc.chain_end(d, s) + 2
        room = -(-end // 2048) * 2048 - end
        if grow[s] > room:
            over += 1
            print(f"  module {s:#x}: chain end {end:#x}, +{grow[s]} bytes, room in last sector {room}")
    print(f"{over} of {len(grow)} modules outgrow their last sector with English "
          f"(estimate; growth total {sum(grow.values())} bytes)")


if __name__ == "__main__":
    main()
