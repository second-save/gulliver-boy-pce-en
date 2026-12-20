"""Exercise both HuVideo player hooks without a disc image."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import movsub  # noqa: E402

iso = bytearray(0x102000)
for base, (_, _, hooks) in movsub.PLAYERS.items():
    for addr, original in hooks.items():
        pos = base + addr - 0x4800
        iso[pos:pos + len(original)] = original

for base, count, header, irq in ((0x81000, 0x49A9, 0x49B0, 0x4DC1),
                                 (0x101000, 0x49B2, 0x49BE, 0x4D98)):
    before = iso[base:base + 4096]
    movsub.patch_player(iso, base)
    player = iso[base:base + 4096]
    assert player[count - 0x4800] == 4
    for hook in (header, irq):
        i = hook - 0x4800
        assert player[i] == 0x20
        dest = int.from_bytes(player[i + 1:i + 3], "little") - 0x4800
        assert 0 <= dest < len(player)
        if hook == irq:
            assert player[i + 3:i + 5] == b"\x80\x06"
            assert player[dest:dest + 11] == before[i:i + 11]
        elif base == 0x101000:
            assert player[dest:dest + 3] == bytes.fromhex("ad2080")  # cue count in RAM
            assert player[0x8B6:0x8DA] == before[0x8B6:0x8DA]
            assert bytes.fromhex("ad001a") not in player[0x8DA:0xCD9]
        else:
            assert player[dest:dest + 3] == bytes.fromhex("207955")
print("ok: Arcade Card and Super CD movie players")
