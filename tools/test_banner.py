"""test_banner.py: experiment build. Replace the classroom banner (module 0x7C2, resource 0) with ASCII and write
build/banner/. Shows whether repacking works and how ASCII renders in the location window."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import disc  # noqa: E402
import gbdisc  # noqa: E402

orig = gbdisc.load()
iso = bytearray(orig)
off, mode, cs = gbdisc.resources(orig, 0x7C2)[0]
data = bytearray(gbdisc.decode(orig, off, mode, cs))
kind = sys.argv[1] if len(sys.argv) > 1 else "ascii"  # none | same | ascii
i = data.find("魔法学校".encode("cp932"))
if kind == "ascii":
    data[i - 6:i + 8 + 5] = b"Magic School Ab"[:19].ljust(19)
if kind != "none":
    print("spare", gbdisc.replace(iso, off, mode, cs, data))
cue, n = disc.build(bytes(iso), Path(__file__).resolve().parents[1] / f"build/banner-{kind}", orig)
print(cue, n, "sectors changed")
