"""survey.py: decode every mode 1/2 resource, find message banks, report text totals and the overlap with the
Saturn script (~/develop/gulliver-sat/text). Writes work/survey.tsv (module, resource, message, page, text).

Message bank (guess from the classroom bank, same as the Saturn chunk format minus the 00 terminators):
  bank = message* [00];  message = u8 page_count, page * page_count;  page = u8 len, len bytes of text."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import gbdisc  # noqa: E402

SAT = Path.home() / "develop/gulliver-sat/text"


def parse_bank(b):
    """-> list of messages (lists of page bytes) if b parses exactly as a message bank, else None."""
    i, msgs = 0, []
    while i < len(b):
        n = b[i]
        i += 1
        if n == 0:
            return msgs if i == len(b) else None  # banks end in a 00
        pages = []
        for _ in range(n):
            if i >= len(b):
                return None
            ln = b[i]
            pages.append(b[i + 1:i + 1 + ln])
            i += 1 + ln
        if i > len(b):
            return None
        msgs.append(pages)
    return msgs


def bank_bytes(msgs):
    """Inverse of parse_bank."""
    out = bytearray()
    for pages in msgs:
        out.append(len(pages))
        for p in pages:
            assert len(p) < 256, p
            out += bytes([len(p)]) + p
    return bytes(out + b"\0")


def jp_only(s):
    return re.sub(r"[\x00-\x7f]", "", re.sub(r"\{[^}]*\}", "", s))


def main():
    d = gbdisc.load()
    mods = gbdisc.modules(d)
    rows, nres, nbank = [], 0, 0
    for s, nxt in zip(mods, mods[1:] + [len(d) // 2048]):
        for k, (off, mode, cs) in enumerate(gbdisc.resources(d, s, nxt * 2048)):
            try:
                out = gbdisc.decode(d, off, mode, cs)
            except (AssertionError, IndexError):
                continue
            if out is None:
                continue
            nres += 1
            msgs = parse_bank(out)
            if not msgs or sum(p.count(b"\x82") for m in msgs for p in m) < 4:
                continue
            nbank += 1
            for mi, m in enumerate(msgs):
                for pi, p in enumerate(m):
                    rows.append((f"{s:#x}", k, mi, pi, p.decode("cp932", "backslashreplace")))
    Path("work/survey.tsv").write_text("".join("\t".join(map(str, r)).replace("\n", "\\n") + "\n" for r in rows))
    pce = Counter(jp_only(r[4]) for r in rows if len(jp_only(r[4])) >= 2)
    print(f"{nres} decoded resources, {nbank} message banks, {len(rows)} pages, {len(pce)} unique JP pages,"
          f" {sum(len(k) for k in pce)} JP chars")
    sat = {}
    for f in SAT.glob("*.json"):
        if f.name == "dupes.json":
            continue
        for e in json.loads(f.read_text()):
            for page in e["jp"].split("{P}"):
                j = jp_only(page.replace("\n", ""))
                if len(j) >= 2:
                    sat.setdefault(j, e)
    hit = [k for k in pce if k in sat]
    print(f"Saturn unique pages {len(sat)}; PCE pages found verbatim in Saturn: {len(hit)} / {len(pce)}"
          f" ({sum(len(k) for k in hit)} / {sum(len(k) for k in pce)} chars)")


if __name__ == "__main__":
    main()
