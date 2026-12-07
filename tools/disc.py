"""disc.py: write a modified 2048-byte data image back as Track 02, EDC/ECC regenerated for changed sectors.

build(iso_bytes, out_dir) -> path of the .cue in out_dir. The other tracks are symlinked from the original folder
(the release ships only an xdelta of Track 02). EDC/ECC (ECMA-130) from the Saturn project's build_disc.py."""
import os
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "Kso-Kagaku-Sekai-Gulliver-Boy_TurboGrafx-CD_JA_Rev-3"
NAME = "Kuusou Kagaku Sekai Gulliver Boy (Japan) (Rev 3)"
DATA_TRACK = SRC / f"{NAME} (Track 02).bin"
PREGAP = 224  # sectors of pregap inside the Track 02 .bin

EDC = []
for i in range(256):
    e = i
    for _ in range(8):
        e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
    EDC.append(e)
F = [0] * 256
B = [0] * 256
for i in range(256):
    j = (i << 1) ^ (0x11D if i & 0x80 else 0)
    F[i] = j & 0xFF
    B[i ^ j & 0xFF] = i


def edc(data):
    e = 0
    for b in data:
        e = EDC[(e ^ b) & 0xFF] ^ (e >> 8)
    return e


def ecc_block(sec, major, minor, mmul, minc, dest):
    size = major * minor
    for ma in range(major):
        idx = (ma >> 1) * mmul + (ma & 1)
        a = b = 0
        for mi in range(minor):
            t = sec[12 + idx]
            idx += minc
            if idx >= size:
                idx -= size
            a ^= t
            b ^= t
            a = F[a]
        a = B[F[a] ^ b]
        sec[dest + ma] = a
        sec[dest + ma + major] = a ^ b


def reseal(sec):
    """Recompute EDC and ECC of a MODE1/2352 sector (bytearray) in place."""
    struct.pack_into("<I", sec, 0x810, edc(sec[0:0x810]))
    sec[0x814:0x81C] = bytes(8)
    ecc_block(sec, 86, 24, 2, 86, 0x81C)
    ecc_block(sec, 52, 43, 86, 88, 0x8C8)


def build(iso, out_dir, orig_iso=None):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = bytearray(DATA_TRACK.read_bytes())
    orig_iso = orig_iso or (ROOT / "work/t02.iso").read_bytes()
    assert len(iso) == len(orig_iso), "the data track keeps its size"
    changed = 0
    for s in range(len(iso) // 2048):
        new = iso[s * 2048:(s + 1) * 2048]
        if new != orig_iso[s * 2048:(s + 1) * 2048]:
            o = (PREGAP + s) * 2352
            sec = bytearray(raw[o:o + 2352])
            sec[16:2064] = new
            reseal(sec)
            raw[o:o + 2352] = sec
            changed += 1
    (out_dir / DATA_TRACK.name).write_bytes(raw)
    for f in SRC.iterdir():
        dst = out_dir / f.name
        if f.suffix in (".bin", ".cue") and f.name != DATA_TRACK.name and not dst.exists():
            os.symlink(f, dst)
    return out_dir / f"{NAME}.cue", changed


if __name__ == "__main__":
    # self-check: resealing untouched sectors reproduces the original EDC/ECC
    raw = DATA_TRACK.read_bytes()
    for s in (0, 1, 1000, 100000):
        o = (PREGAP + s) * 2352
        sec = bytearray(raw[o:o + 2352])
        reseal(sec)
        assert bytes(sec) == raw[o:o + 2352], s
    print("edc/ecc ok")
