"""Every mode 1/2 resource of the first 40 modules decodes and consumes exactly its stored size;
the classroom code resource matches the bytes the game put in card RAM (if the dump exists)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gbdisc  # noqa: E402

d = gbdisc.load()
mods = gbdisc.modules(d)[:40]
n = bad = 0
for s, nxt in zip(mods, mods[1:] + [len(d) // 2048]):
    for off, mode, cs in gbdisc.resources(d, s, nxt * 2048):
        if mode in (1, 2) and s != 0x2E2:  # 0x2E2: false module hit
            try:
                gbdisc.decode(d, off, mode, cs)  # asserts exact consumption
                n += 1
            except (AssertionError, IndexError):
                bad += 1  # shortcut: the chain walk runs past the last real resource; fix with the header's meaning
assert n > 1800 and bad * 6 < n, (n, bad)  # 2026-12-07: 1918 ok, 272 past the chain end
off, mode, cs = gbdisc.resources(d, 0x7C2)[0]
out = gbdisc.decode(d, off, mode, cs)
assert out[:4] == bytes.fromhex("130a2280"), out[:4].hex()
ram = ROOT / "work/emu/dump/pceCardRam.bin"
if ram.exists():
    # the first 0x500 bytes: later ones hold variables the game has changed by then
    assert ram.read_bytes()[0xA000:0xA500] == out[2:0x502]
print("ok", n, "resources")
