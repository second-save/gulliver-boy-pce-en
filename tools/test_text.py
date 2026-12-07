"""test_text.py: experiment build. Replace pages of one bank message and write build/text-<name>/.
usage: test_text.py NAME SECTOR RES MSG 'page1|page2'
  raw bytes (python escapes allowed, e.g. \\x41), or with --en: English, '/' = new line, VWF patched in."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import disc  # noqa: E402
import en_encode  # noqa: E402
import gbdisc  # noqa: E402
import survey  # noqa: E402
import vwf_patch  # noqa: E402

args = [a for a in sys.argv[1:] if a != "--en"]
en = "--en" in sys.argv
name, sector, res, mi, text = args[0], int(args[1], 0), int(args[2]), int(args[3]), args[4]
orig = gbdisc.load()
iso = bytearray(orig)
msgs = survey.parse_bank(gbdisc.decode(orig, *gbdisc.resources(orig, sector)[res]))
if en:
    vwf_patch.apply(iso)
    msgs[mi] = [b"n".join(en_encode.encode_text(line) for line in p.split("/")) for p in text.split("|")]
    for line in text.replace("|", "/").split("/"):
        print(en_encode.measure(line), "px", line)
else:
    msgs[mi] = [p.encode("latin-1").decode("unicode_escape").encode("latin-1") for p in text.split("|")]
print("free", gbdisc.rewrite_module(iso, sector, {res: survey.bank_bytes(msgs)}, max_count=255))
cue, n = disc.build(bytes(iso), Path(__file__).resolve().parents[1] / f"build/text-{name}", orig)
print(cue, n, "sectors changed")
