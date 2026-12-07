"""near.py: every PCE message with no exact Saturn match, with its closest Saturn entry (Japanese + English) by
similarity of the Japanese key -> work/near.json (list of {where, n, jp, ratio, sat_id, sat_jp, sat_en}).
Used to translate the PCE-only text (text/pce_only.json) by adapting the Saturn English."""
import difflib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gbdisc  # noqa: E402
import satmap  # noqa: E402

d = gbdisc.load()
sat = satmap.saturn()
keys = list(sat)
count, where = Counter(), {}
for s, k, _, msgs in satmap.pce_messages(d):
    for i, m in enumerate(msgs):
        jp = satmap.msg_jp(m)
        if satmap.key(jp) not in sat:
            count[jp] += 1
            where.setdefault(jp, f"{s:#x}/{k}/{i}")
out = []
for jp, n in count.most_common():
    kj = satmap.key(jp)
    best = max(keys, key=lambda x: difflib.SequenceMatcher(None, kj, x, autojunk=False).quick_ratio())
    best = max(difflib.get_close_matches(kj, keys, n=3, cutoff=0) or [best],
               key=lambda x: difflib.SequenceMatcher(None, kj, x, autojunk=False).ratio())
    r = difflib.SequenceMatcher(None, kj, best, autojunk=False).ratio()
    e = sat[best]
    out.append({"where": where[jp], "n": n, "jp": jp, "ratio": round(r, 2), "sat_id": e.get("id"),
                "sat_jp": e["jp"], "sat_en": e["en"]})
(ROOT / "work/near.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(len(out), "messages;", sum(1 for o in out if o["ratio"] >= 0.8), "with a Saturn entry >= 0.8 similar")
