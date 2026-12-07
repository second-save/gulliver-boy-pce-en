"""test_onebyte.py NAME DISC_OFFSET HEXBYTES: build/one-NAME/ with those bytes written at that data-track offset."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import disc  # noqa: E402
import gbdisc  # noqa: E402

name, off, data = sys.argv[1], int(sys.argv[2], 0), bytes.fromhex(sys.argv[3])
orig = gbdisc.load()
iso = bytearray(orig)
print("was", iso[off:off + len(data)].hex())
iso[off:off + len(data)] = data
cue, n = disc.build(bytes(iso), Path(__file__).resolve().parents[1] / f"build/one-{name}", orig)
print(cue, n, "sectors changed")
