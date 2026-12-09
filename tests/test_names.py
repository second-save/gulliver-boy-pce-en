"""Place-name banners: lone zero-delimited strings get leading spaces that centre them in the Japanese width; other
fixed strings stay left-aligned."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import names  # noqa: E402

jp = "ガリバーボーイ開発室"
assert names.centred("Gulliver Dev Room", jp, 20) == "   Gulliver Dev Room"  # 120 px vs 87 px: 4 spaces, 3 fit
assert names.centred("School", "魔法学校", 8) == "  School"
assert names.centred("A long name here", "短", 18) == "A long name here"  # wider than the Japanese: no lead
slot = bytes(4) + jp.encode("sjis") + bytes(1)
assert names.banner(slot, 4, 20, jp)
assert not names.banner(b"\x01" + slot[1:], 4, 20, jp)
assert not names.banner(bytes(4) + "ガリバー".encode("sjis") + bytes(1), 4, 8, "ガリバー")
print("ok banners")
