"""lz.compress round trip on real resources (modes 1 and 2) and synthetic edge cases; size vs the originals."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gbdisc  # noqa: E402
import lz  # noqa: E402


def rt(data, rings):
    raw = lz.compress(data, rings)
    back, over = lz.decompress(raw, 0, len(raw), rings, size=len(data))
    assert back == data, (rings, len(data))
    assert over <= 0, over
    return raw


for rings in (1, 2):
    for data in (b"", b"a", b"\0" * 300, bytes(range(256)) * 3, os.urandom(1000), b"ab" * 500):
        rt(data, rings)

d = gbdisc.load()
mods = gbdisc.modules(d)[:60]
orig = new = n = 0
for s, nxt in zip(mods, mods[1:] + [len(d) // 2048]):
    for off, mode, cs in gbdisc.resources(d, s, nxt * 2048):
        if mode not in (1, 2):
            continue
        try:
            data = gbdisc.decode(d, off, mode, cs)
        except (AssertionError, IndexError):
            continue
        raw = rt(data, mode)
        if n % 50 == 0 and len(raw) < cs - 1:  # exact-length mode, as used for in-place replacement
            ex = lz.compress(data, mode, target=cs - 1)
            assert len(ex) == cs - 1
            assert lz.decompress(ex, 0, len(ex), mode, size=len(data))[0] == data
        orig += cs - 1
        new += len(raw)
        n += 1
print(f"ok {n} resources, compressed {new} vs original {orig} bytes ({new / orig:.3f}x)")
assert new <= orig * 1.03, "compressor much worse than Hudson's"
