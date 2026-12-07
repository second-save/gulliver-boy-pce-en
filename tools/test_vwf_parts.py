"""test_vwf_parts.py PART...: build/vwf-<parts>/ with only those VWF parts (code, font) and no text change."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import disc  # noqa: E402
import gbdisc  # noqa: E402
import vwf_patch  # noqa: E402

parts = sys.argv[1:]
orig = gbdisc.load()
iso = bytearray(orig)
vwf_patch.apply(iso, parts)
cue, n = disc.build(bytes(iso), Path(__file__).resolve().parents[1] / f"build/vwf-{'-'.join(parts)}", orig)
print(cue, n, "sectors changed")
