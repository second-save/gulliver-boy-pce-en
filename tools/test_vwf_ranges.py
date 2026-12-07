"""test_vwf_ranges.py I...: build/vwfr-<I...>/ with only bank-6B code ranges number I (0 hook, 1 nop, 2 chunk A,
3 chunk B) plus the bank-70 code and the font (bisecting boot failures)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import disc  # noqa: E402
import gbdisc  # noqa: E402
import vwf_patch  # noqa: E402

pick = [int(x) for x in sys.argv[1:]]
orig = gbdisc.load()
iso = bytearray(orig)
vwf_patch.apply(iso, ("font", "code70"))
code6b, _ = vwf_patch.assemble()
for i in pick:
    a, data = code6b[i]
    o = vwf_patch.BANK6B + a - 0x8000
    iso[o:o + len(data)] = data
cue, n = disc.build(bytes(iso), Path(__file__).resolve().parents[1] / f"build/vwfr-{''.join(map(str, pick))}", orig)
print(cue, n, "sectors changed")
