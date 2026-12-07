"""fixedscan.py: Shift-JIS runs outside the message banks (names, menus, banners) -> work/fixed.tsv
(module, resource, decoded?, offset, length, Japanese, Saturn English if a Saturn string has the same Japanese).

A run = 2+ full-width characters (lead 81-9F/E0-EA), with full-width spaces allowed inside. Every resource of every
module is scanned: decoded when it is LZ (header-listed or decoding cleanly), raw otherwise; message banks
(satmap.pce_messages) are skipped."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gbdisc  # noqa: E402
import lz  # noqa: E402
import satmap  # noqa: E402

SJ = re.compile(rb"(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){2,}")


def sat_strings():
    """Saturn Japanese (tags and spaces dropped) -> English, over every text file."""
    out = {}
    for f in sorted(satmap.SAT.glob("*.json")):
        try:
            data = json.loads(f.read_text())
        except ValueError:
            continue
        for e in data if isinstance(data, list) else []:
            if isinstance(e, dict) and e.get("jp") and e.get("en"):
                out.setdefault(norm(e["jp"]), e["en"])
    return out


def norm(s):
    return re.sub(r"[\s　]", "", satmap.TAG.sub("", s))


def runs(b):
    for m in SJ.finditer(b):
        try:
            t = m.group().decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(norm(t)) >= 2:
            yield m.start(), m.end() - m.start(), t


def main():
    d = gbdisc.load()
    sat = sat_strings()
    banks = {(s, k) for s, k, _, _ in satmap.pce_messages(d)}
    rows, per = [], Counter()
    for s in gbdisc.modules(d):
        res = gbdisc.resources(d, s, s * 2048 + gbdisc.MODULE)
        lzk = gbdisc.lz_listed(d, s)
        for k, (off, mode, cs) in enumerate(res):
            if (s, k) in banks:
                continue
            data, dec = d[off + 2:off + 2 + cs], 0
            if mode in (1, 2):
                try:
                    out, over = lz.decompress(d, off + 3, off + 2 + cs, rings=mode)
                    if not over or k in lzk:
                        data, dec = out, 1
                except Exception:  # noqa: BLE001 - raw data that only looks like LZ
                    pass
            for o, n, t in runs(data):
                rows.append(f"{s:#x}\t{k}\t{dec}\t{o:#x}\t{n}\t{t}\t{sat.get(norm(t), '')}")
                per[s] += 1
    (ROOT / "work/fixed.tsv").write_text("\n".join(rows) + "\n")
    hit = sum(1 for r in rows if r.split("\t")[-1])
    print(len(rows), "runs in", len(per), "modules;", hit, "match a Saturn string")


if __name__ == "__main__":
    main()
