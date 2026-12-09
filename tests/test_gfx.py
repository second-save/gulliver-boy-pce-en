"""gfx_labels: planar pixel get/set round-trip, and the redraw touches only button tiles (49-189, 196-201)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gbdisc  # noqa: E402
import gfx_labels as g  # noqa: E402

t = bytearray(64)
for v in range(16):
    g.set_px(t, (0,), 3, 9, v)
    assert g.get_px(t, (0,), 3, 9) == v
d = gbdisc.load()
for (s, k), new in g.labels(d).items():
    old = gbdisc.decode(d, *gbdisc.resources(d, s, s * 2048 + gbdisc.MODULE)[k])
    changed = {i // 32 for i in range(len(old)) if old[i] != new[i]}
    assert changed and all(49 <= n < 190 or 196 <= n < 202 for n in changed), (hex(s), sorted(changed))
import gfx_battle as b  # noqa: E402

pops = b.popups(d)
assert len(pops) > 100, len(pops)  # 0x4022 + one copy in every map module (the one the game uses)
for (s, k), new in pops.items():
    old = gbdisc.decode(d, *gbdisc.resources(d, s, s * 2048 + gbdisc.MODULE)[k])
    tile = (len(old) - b.HEAD) // b.N
    changed = {0x90 + (i - b.HEAD) // tile for i in range(b.HEAD, len(old)) if old[i] != new[i]}
    assert old[:b.HEAD] == new[:b.HEAD] and changed == set(b.ICONS) | {t for p in b.PAIRS for t in p}, (s, sorted(changed))
print("gfx ok")
